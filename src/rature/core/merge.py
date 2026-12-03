# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs

"""Merge two versions of the data, item by item, like KeePass.

docs/adr/0010-merge-across-devices.md. Reads no file and no clock: the
result depends on the two versions only, so that both devices get the
same one (rule 2), and it is the same whichever version comes first.
"""

from __future__ import annotations

import copy
import json
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any, Protocol

from rature.core.models import (
    Deletion,
    PreparedTask,
    RecurringItem,
    ReserveItem,
    Task,
    Trace,
    TraceList,
    newest,
    trace_order,
)
from rature.core.session import Day, deletion_order
from rature.core.storage import Store

# docs/adr/0010, "Removals leave a trace": how long a file-level trace is
# kept, counted from the date of the day, never from the clock.
TRACE_DAYS = 30


class _Item(Protocol):
    id: str
    modified: datetime

    def to_dict(self) -> dict[str, Any]: ...


@dataclass(frozen=True, kw_only=True)
class Merged:
    """The merge of two versions, and the day it ended, if any.

    ``ended`` is the day of the older version, rolled over to the other's
    date before the merge (docs/adr/0010, "Two versions at different
    dates"): the caller archives it, merging it with the archive of its
    date if there is one already (merge_days).
    """

    store: Store
    ended: Day | None


def merge(first: Store, second: Store) -> Merged:
    """The merge of two versions of the main file (docs/adr/0010).

    Leaves both arguments untouched. Versions of different dates: the
    older is rolled over to the other's date first, then both merge.
    """
    first, second = copy.deepcopy(first), copy.deepcopy(second)
    ended = None
    if first.day.date < second.day.date:
        first, ended = _rolled_over(first, second.day.date)
    elif second.day.date < first.day.date:
        second, ended = _rolled_over(second, first.day.date)
    traces = _latest_traces(first.removed + second.removed)
    reserve = _merge_list(
        first.reserve,
        second.reserve,
        _gone(traces, TraceList.RESERVE),
        (first.reserve_order_modified, second.reserve_order_modified),
    )
    tomorrow = _merge_list(
        first.tomorrow,
        second.tomorrow,
        _gone(traces, TraceList.TOMORROW),
        (first.tomorrow_order_modified, second.tomorrow_order_modified),
    )
    # The templates are never reordered: no reorder time, always the tie.
    recurring = _merge_list(
        first.recurring,
        second.recurring,
        _gone(traces, TraceList.RECURRING),
        None,
    )
    kept: dict[TraceList, Iterable[_Item]] = {
        TraceList.RESERVE: reserve,
        TraceList.TOMORROW: tomorrow,
        TraceList.RECURRING: recurring,
    }
    day = merge_days(first.day, second.day)
    store = Store(
        day=day,
        reserve=reserve,
        tomorrow=tomorrow,
        recurring=recurring,
        removed=purged(_unused(traces, kept), day.date),
        reserve_order_modified=max(
            first.reserve_order_modified, second.reserve_order_modified
        ),
        tomorrow_order_modified=max(
            first.tomorrow_order_modified, second.tomorrow_order_modified
        ),
    )
    return Merged(store=store, ended=ended)


def merge_days(first: Day, second: Day) -> Day:
    """The merge of two versions of one day (docs/adr/0010, "The day").

    For the current day and for an archive alike. Leaves both arguments
    untouched.
    """
    if first.date != second.date:
        raise ValueError("only two versions of the same day merge")
    first, second = copy.deepcopy(first), copy.deepcopy(second)
    traces = _latest_traces(first.removed + second.removed)
    deletions = _union_of_deletions(first.deletions + second.deletions)
    # The deletion journal is the trace of a deleted task (docs/adr/0010).
    gone = _gone(traces, TraceList.DAY)
    for entry in deletions:
        gone[entry.id] = max(gone.get(entry.id, entry.deleted_at), entry.deleted_at)
    tasks = _merge_list(
        first.tasks,
        second.tasks,
        gone,
        (first.order_modified, second.order_modified),
        pick=_newest_task,
    )
    present = {task.id for task in tasks}
    if first.locked_modified != second.locked_modified:
        last = max(first, second, key=lambda day: day.locked_modified)
        locked = last.locked
    else:
        # CADRAGE-FUSION.md A3: on a tie, not frozen, unless both agree.
        locked = first.locked and second.locked
    day = Day(
        date=first.date,
        counter=max(first.counter, second.counter),
        locked=locked,
        tasks=tasks,
        # An entry whose task is present was undone on the other device:
        # the task is only present if it changed after the deletion.
        deletions=[entry for entry in deletions if entry.id not in present],
        removed=_unused(traces, {TraceList.DAY: tasks}),
        order_modified=max(first.order_modified, second.order_modified),
        locked_modified=max(first.locked_modified, second.locked_modified),
    )
    _renumber(day)
    return day


def purged(traces: list[Trace], day: date) -> list[Trace]:
    """``traces`` without those more than TRACE_DAYS before ``day``.

    docs/adr/0010: measured from the date of the day being written, never
    from the clock (rule 2). For the file-level traces, at every merge
    and every write; a day's own traces leave with its archive.
    """
    since = day - timedelta(days=TRACE_DAYS)
    return [trace for trace in traces if trace.at.date() >= since]


def _rolled_over(store: Store, new_date: date) -> tuple[Store, Day]:
    session = store.into_session()
    ended = session.roll_over_to(new_date)
    return Store.from_session(session), ended


def _latest_traces(traces: list[Trace]) -> list[Trace]:
    """One trace per item and list, the latest (docs/adr/0010)."""
    latest: dict[tuple[TraceList, str], Trace] = {}
    for trace in traces:
        key = (trace.list, trace.id)
        if key not in latest or trace.at > latest[key].at:
            latest[key] = trace
    return list(latest.values())


def _gone(traces: list[Trace], scope: TraceList) -> dict[str, datetime]:
    return {trace.id: trace.at for trace in traces if trace.list == scope}


def _unused(traces: list[Trace], kept: dict[TraceList, Iterable[_Item]]) -> list[Trace]:
    """The traces whose item is not kept.

    An item survives its trace only if it changed after it; the trace then
    has no use left and goes (docs/adr/0010, "Merging one item").
    """
    present = {(scope, item.id) for scope, items in kept.items() for item in items}
    unused = [trace for trace in traces if (trace.list, trace.id) not in present]
    return sorted(unused, key=trace_order)


def _union_of_deletions(entries: list[Deletion]) -> list[Deletion]:
    """The union of two journals by ``(id, deleted_at)``, in journal order.

    Two entries with the same key come from the same deletion: should they
    differ, the smaller canonical JSON is kept, the same on both devices.
    """
    union: dict[tuple[str, datetime], Deletion] = {}
    for entry in entries:
        key = (entry.id, entry.deleted_at)
        if key not in union or _canonical(entry.to_dict()) < _canonical(
            union[key].to_dict()
        ):
            union[key] = entry
    return sorted(union.values(), key=deletion_order)


def _merge_list[T: (Task, PreparedTask, ReserveItem, RecurringItem)](
    first: list[T],
    second: list[T],
    gone: dict[str, datetime],
    order_times: tuple[datetime, datetime] | None,
    *,
    pick: Callable[[T, T], T] = newest,
) -> list[T]:
    """One list merged: the items kept, in the merged order.

    Each item in its latest version (``pick``), unless a trace of the list
    is at least as recent (docs/adr/0010, "Merging one item"). The order
    is that of the version reordered last, then the items it does not
    know, in the other's order ("The order of the lists").
    """
    versions: dict[str, T] = {}
    for item in first + second:
        present = versions.get(item.id)
        versions[item.id] = item if present is None else pick(present, item)
    kept = {
        item_id: item
        for item_id, item in versions.items()
        if item_id not in gone or gone[item_id] < item.modified
    }
    first_ids = _kept_ids(first, kept)
    second_ids = _kept_ids(second, kept)
    base, other = _base_order(first_ids, second_ids, order_times)
    known = set(base)
    return [kept[item_id] for item_id in base + [i for i in other if i not in known]]


def _kept_ids(items: list[Any], kept: dict[str, Any]) -> list[str]:
    """The identifiers of ``items`` the merge keeps, each once, in order."""
    ids = [item.id for item in items if item.id in kept]
    return list(dict.fromkeys(ids))


def _base_order(
    first: list[str],
    second: list[str],
    order_times: tuple[datetime, datetime] | None,
) -> tuple[list[str], list[str]]:
    """The base order and the other one (docs/adr/0010).

    The version reordered last; on a tie, the one whose sequence of kept
    identifiers has the smaller canonical JSON. Kept, not all: compared
    on the items it removed, a version would win, then lose to the
    merge's own result, and the merge would not be idempotent.
    """
    if order_times is not None and order_times[0] != order_times[1]:
        return (first, second) if order_times[0] > order_times[1] else (second, first)
    return (
        (first, second) if _canonical(first) <= _canonical(second) else (second, first)
    )


def _newest_task(first: Task, second: Task) -> Task:
    """newest for two versions of one day task.

    A renumbered task keeps its ``modified`` (docs/adr/0010, "The day"), so
    on a tie the number is left out of the comparison, then the higher
    number wins: a number given by a merge is the higher, and it stays.
    Otherwise the next merge with the version before it would give the
    old number back, then a new one.
    """
    if first.modified != second.modified:
        return newest(first, second)
    return min(first, second, key=lambda task: (_canonical_unnumbered(task), -task.num))


def _canonical_unnumbered(task: Task) -> str:
    data = task.to_dict()
    del data["num"]
    return _canonical(data)


def _canonical(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _renumber(day: Day) -> None:
    """Give each task a number of its own (docs/adr/0010, "The day").

    The task with the smaller ``(modified, id)`` keeps a shared number;
    the others, in that order, take the counter. ``counter`` is never
    below the highest number plus one, and renumbering leaves
    ``modified`` alone.
    """
    day.counter = max([day.counter, *(task.num + 1 for task in day.tasks)])
    taken: set[int] = set()
    for task in sorted(day.tasks, key=lambda task: (task.modified, task.id)):
        if task.num in taken:
            task.num = day.counter
            day.counter += 1
        taken.add(task.num)
