# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs

"""A day's state and the operations on it. Reads and writes no file."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any
from uuid import UUID, uuid5

from rature.core import validation as check
from rature.core.models import (
    EPOCH,
    Deletion,
    Origin,
    PreparedTask,
    RecurringItem,
    ReserveItem,
    ReserveSource,
    Task,
    Trace,
    TraceList,
    newest,
    trace_order,
    utc,
)
from rature.core.recurrence import (
    Cadence,
    announced_for,
    due_on,
    follows_cadence,
    held_back_on,
    start_monday,
)


class LockedError(Exception):
    """An operation was refused because the list is frozen."""


def reference_date(now: datetime) -> date:
    """The day a moment belongs to; the boundary is 04:00 local time."""
    return (now - timedelta(hours=4)).date()


def _norm(text: str) -> str:
    """Trim the ends and casefold; for the rollover duplicate check only."""
    return text.strip().casefold()


def _stamp(now: datetime) -> datetime:
    if now.tzinfo is None:
        raise ValueError("now must carry a UTC offset")
    return now


# What Day.to_dict writes. The main file and each archive hold these keys
# next to others (version, reserve...): storage checks the file's whole
# key set and hands Day.from_dict only these. In the main file, "removed"
# also holds the traces of the reserve, Tomorrow and the templates: each
# trace names its list (storage.Store).
DAY_KEYS = frozenset(
    {
        "date",
        "counter",
        "locked",
        "tasks",
        "deletions",
        "removed",
        "order_modified",
        "locked_modified",
    }
)
_ONE_MICROSECOND = timedelta(microseconds=1)
_TOMORROW_TRACE_MARGIN = timedelta(days=2)

# docs/adr/0010, "A deterministic day rollover": the root of every
# identifier the rollover derives. Written once and never changed: another
# value would make two versions of Rature roll the same day over into
# different items, which the merge would then keep both.
_ROLLOVER_NAMESPACE = UUID("8ada4776-5e56-4a74-a129-17dc8a144a57")


def _derived_id(day: date, kind: str, source_id: str) -> str:
    """The identifier the rollover gives an item, the same on every device.

    ``day`` is the date of the day that opens for a recurring task and of
    the day that ends for a new reserve item (docs/adr/0010): two devices
    rolling over through different intermediate dates agree on both.
    """
    return str(uuid5(_ROLLOVER_NAMESPACE, f"{day.isoformat()}:{kind}:{source_id}"))


def scheduled_task_id(day: date, item_id: str) -> str:
    """The identifier of the task a scheduled reserve item becomes on ``day``.

    docs/adr/0012: derived from the date of the day that opens and from
    the item, so that two devices rolling over to that day make the same
    task, and the merge can tell such a task from one drawn by hand.
    """
    return _derived_id(day, "scheduled", item_id)


def _reserve_id_of(task: Task | PreparedTask | Deletion, ending: date) -> str | None:
    """The reserve item the rollover of ``ending`` would make of ``task``.

    Its source for a task drawn from the reserve, a derived identifier for
    a task born in the day, None for a recurring task, which the rollover
    drops.
    """
    if task.source is not None:
        return task.source.id
    if task.origin == Origin.DAY:
        return _derived_id(ending, "reserve", task.id)
    return None


def deletion_order(entry: Deletion) -> tuple[datetime, str]:
    """The order of the deletion journal on disk and after a merge.

    By time, then id (docs/adr/0010, "The day"). Undo names its entry by
    identifier, so the order in memory never matters.
    """
    return (entry.deleted_at, entry.id)


def _leave(traces: list[Trace], item_id: str, scope: TraceList, now: datetime) -> None:
    """Record that ``item_id`` left ``scope`` at ``now`` (docs/adr/0010)."""
    traces.append(Trace(id=item_id, list=scope, at=now))


def _enter(
    traces: list[Trace], item_id: str, scope: TraceList, now: datetime
) -> datetime:
    """The modification time of ``item_id`` as it comes back into ``scope``.

    docs/adr/0010, "Removals": strictly later than any trace it left
    there, the trace plus one microsecond if the clock says otherwise,
    or that trace would remove it at the next merge. The trace has no
    use left once the item is back, and goes.
    """
    modified = utc(now)
    for trace in [t for t in traces if t.id == item_id and t.list == scope]:
        modified = max(modified, trace.at + _ONE_MICROSECOND)
        traces.remove(trace)
    return modified


@dataclass(kw_only=True)
class Day:
    """The counter, the lock, the tasks and the deletion journal of one day."""

    date: date
    counter: int = 1
    locked: bool = False
    tasks: list[Task] = field(default_factory=list)
    deletions: list[Deletion] = field(default_factory=list)
    # docs/adr/0010: the traces of the tasks that left this day other than
    # by a deletion, which the journal already records; when the order was
    # last changed; when the list was last frozen or unfrozen.
    removed: list[Trace] = field(default_factory=list)
    order_modified: datetime = EPOCH
    locked_modified: datetime = EPOCH

    def __post_init__(self) -> None:
        if any(trace.list != TraceList.DAY for trace in self.removed):
            raise ValueError("a day only holds traces of its own list")
        self.order_modified = utc(self.order_modified)
        self.locked_modified = utc(self.locked_modified)

    def to_dict(self) -> dict[str, Any]:
        return {
            "date": self.date.isoformat(),
            "counter": self.counter,
            "locked": self.locked,
            "tasks": [task.to_dict() for task in self.tasks],
            # Written in a fixed order, like the traces (models.trace_order).
            "deletions": [
                entry.to_dict() for entry in sorted(self.deletions, key=deletion_order)
            ],
            "removed": [
                trace.to_dict() for trace in sorted(self.removed, key=trace_order)
            ],
            "order_modified": self.order_modified.isoformat(),
            "locked_modified": self.locked_modified.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Day:
        check.exact_keys(data, DAY_KEYS)
        return cls(
            date=date.fromisoformat(check.text(data, "date")),
            counter=check.integer(data, "counter"),
            locked=check.flag(data, "locked"),
            tasks=[Task.from_dict(task) for task in check.objects(data, "tasks")],
            deletions=[
                Deletion.from_dict(entry) for entry in check.objects(data, "deletions")
            ],
            removed=[
                Trace.from_dict(trace) for trace in check.objects(data, "removed")
            ],
            order_modified=datetime.fromisoformat(check.text(data, "order_modified")),
            locked_modified=datetime.fromisoformat(check.text(data, "locked_modified")),
        )


class Session:
    """Operations on a day, its reserve and its recurring templates."""

    def __init__(
        self,
        day: Day,
        *,
        reserve: list[ReserveItem] | None = None,
        tomorrow: list[PreparedTask] | None = None,
        recurring: list[RecurringItem] | None = None,
        removed: list[Trace] | None = None,
        reserve_order_modified: datetime = EPOCH,
        tomorrow_order_modified: datetime = EPOCH,
    ) -> None:
        self.day = day
        self.reserve = reserve if reserve is not None else []
        self.tomorrow = tomorrow if tomorrow is not None else []
        self.recurring = recurring if recurring is not None else []
        # docs/adr/0010: the traces of the reserve, Tomorrow and the
        # templates, and when the reserve and Tomorrow were last reordered.
        self.removed = removed if removed is not None else []
        if any(trace.list == TraceList.DAY for trace in self.removed):
            raise ValueError("the day's traces belong to the day")
        self.reserve_order_modified = utc(reserve_order_modified)
        self.tomorrow_order_modified = utc(tomorrow_order_modified)

    @property
    def struck(self) -> list[Task]:
        return [task for task in self.day.tasks if task.done]

    @property
    def active(self) -> list[Task]:
        return [task for task in self.day.tasks if not task.done]

    def view(self) -> list[Task]:
        """Display order: the struck block on top, then the active tasks."""
        return self.struck + self.active

    def _task(self, task_id: str) -> Task:
        for task in self.day.tasks:
            if task.id == task_id:
                return task
        raise KeyError(task_id)

    def add(self, text: str, *, now: datetime) -> Task:
        if self.day.locked:
            raise LockedError("the list is frozen")
        task = Task(num=self.day.counter, text=text, origin=Origin.DAY, modified=now)
        self.day.counter += 1
        self.day.tasks.append(task)
        return task

    def add_struck(self, text: str, *, now: datetime) -> Task:
        """Add a task already struck: SPECIFICATION.md §2.4's retroactive
        logging in one gesture instead of add then strike.

        Same as add() plus an immediate strike; view() lifts it into the
        struck block. Refused on a frozen list, like any add (§2.1
        point 3).
        """
        if self.day.locked:
            raise LockedError("the list is frozen")
        task = Task(
            num=self.day.counter,
            text=text,
            origin=Origin.DAY,
            done=True,
            done_at=_stamp(now),
            modified=now,
        )
        self.day.counter += 1
        self.day.tasks.append(task)
        return task

    def strike(self, task_id: str, *, now: datetime) -> None:
        task = self._task(task_id)
        if task.done:
            raise ValueError(f"task {task.num} is already struck")
        task.done = True
        task.done_at = _stamp(now)
        self._date(task, now)

    def unstrike(self, task_id: str, *, now: datetime) -> None:
        task = self._task(task_id)
        if not task.done:
            raise ValueError(f"task {task.num} is not struck")
        task.done = False
        task.done_at = None
        self._date(task, now)

    def rename(self, task_id: str, text: str, *, now: datetime) -> None:
        task = self._task(task_id)
        task.text = text
        self._date(task, now)

    def set_priority(self, task_id: str, *, priority: bool, now: datetime) -> None:
        """Mark or unmark a task. SPECIFICATION.md §2.5: a marker only.

        Never touches the order or the number. Allowed on a frozen list
        and on a struck task, like a rename (§2.1 point 3).
        """
        task = self._task(task_id)
        task.priority = priority
        self._date(task, now)

    def _date(self, task: Task, now: datetime) -> None:
        """Date a gesture on a day task: ``now``, with one exception.

        A task the rollover made from a scheduled item gives way, at a
        merge, to anything later about that item (docs/adr/0012). A gesture
        on it must therefore never date it before what the reserve holds
        about its item, the trace its own entry left there first of all,
        whatever this device's clock says: the task would be taken out of
        the day under the user's hands.
        """
        task.modified = self._after_its_item(utc(now), task.id, task.source)

    def _made_from_scheduled(self, task_id: str, source: ReserveSource | None) -> bool:
        return source is not None and task_id == scheduled_task_id(
            self.day.date, source.id
        )

    def _after_its_item(
        self, modified: datetime, task_id: str, source: ReserveSource | None
    ) -> datetime:
        """``modified``, later than the reserve's trace of a scheduled task's item.

        For a task the rollover made from a scheduled item, touched or
        brought back into the day by a gesture (see _date). Any other task
        keeps ``modified``.
        """
        if source is None or not self._made_from_scheduled(task_id, source):
            return modified
        for trace in self.removed:
            if trace.id == source.id and trace.list == TraceList.RESERVE:
                modified = max(modified, trace.at + _ONE_MICROSECOND)
        for item in self.reserve:
            if item.id == source.id:
                modified = max(modified, item.modified + _ONE_MICROSECOND)
        return modified

    def delete(self, task_id: str, *, now: datetime) -> None:
        # The journal entry is the deletion's trace (docs/adr/0010):
        # nothing goes to day.removed.
        task = self._task(task_id)
        index = self.day.tasks.index(task)
        self.day.deletions.append(
            Deletion(
                id=task.id,
                num=task.num,
                text=task.text,
                origin=task.origin,
                source=task.source,
                template_id=task.template_id,
                done=task.done,
                done_at=task.done_at,
                priority=task.priority,
                index=index,
                deleted_at=_stamp(now),
            )
        )
        self.day.tasks.remove(task)

    def undo_deletion(self, task_id: str, *, now: datetime) -> Task:
        """Restore one deleted task and drop its journal entry, nothing else.

        SPECIFICATION.md §3.2: the task reappears at its recorded index
        with its original number, struck iff it was struck. The entry
        leaves the journal so the §2.6 count stays exact (ADR 0005). The
        index is clamped: adds, other deletes or a reorder since may have
        left no slot at the original position. The counter is untouched,
        so the freed number is still never reused (§2.4). Named by
        identifier, since the last entry may come from another device
        (ADR 0009). An identifier not in the journal raises KeyError.
        The task is dated after its deletion, whatever the clock says, so
        that the merge reads the deletion as undone (docs/adr/0010).

        After a merge, the journal can hold one entry per device that
        deleted the task (docs/adr/0010, "The day"), and the day a trace of
        it: the latest entry is restored, every entry of the task leaves
        the journal, and the task follows the return rule of the day
        (_back_in_the_day). Its number taken by a task from the other
        device, it gets the next one, as the merge would give it.
        """
        entries = [entry for entry in self.day.deletions if entry.id == task_id]
        if not entries:
            raise KeyError(task_id)
        entry = max(entries, key=deletion_order)
        modified = self._after_its_item(
            self._back_in_the_day(task_id, now), task_id, entry.source
        )
        num = entry.num
        if any(t.num == num and t.id != task_id for t in self.day.tasks):
            num = self.day.counter
            self.day.counter += 1
        task = Task(
            id=entry.id,
            num=num,
            text=entry.text,
            origin=entry.origin,
            done=entry.done,
            done_at=entry.done_at,
            source=entry.source,
            template_id=entry.template_id,
            priority=entry.priority,
            modified=modified,
        )
        self.day.tasks.insert(min(entry.index, len(self.day.tasks)), task)
        return task

    def _back_in_the_day(self, task_id: str, at: datetime) -> datetime:
        """The modification time of ``task_id`` as it comes back into the day.

        The return rule (_enter) on both traces of the day: ``removed``
        and the deletion journal, the trace of a deletion (docs/adr/0010).
        After a merge, a task deleted here can come back from Tomorrow,
        where the other device moved it first: its entry goes, as the
        merge drops the entry of a task present and changed since.
        """
        modified = _enter(self.day.removed, task_id, TraceList.DAY, at)
        for entry in [e for e in self.day.deletions if e.id == task_id]:
            modified = max(modified, utc(entry.deleted_at) + _ONE_MICROSECOND)
            self.day.deletions.remove(entry)
        return modified

    def reorder(self, ordered_ids: list[str], *, now: datetime) -> None:
        by_id = {task.id: task for task in self.day.tasks}
        if len(ordered_ids) != len(by_id) or set(ordered_ids) != set(by_id):
            raise ValueError("reorder needs a permutation of the current task ids")
        self._set_day_order([by_id[task_id] for task_id in ordered_ids], now)

    def _set_day_order(self, tasks: list[Task], now: datetime) -> None:
        # docs/adr/0010: only a real change dates the order, or a dropped
        # drag would win over a reorder made on the other device.
        if [task.id for task in tasks] != [task.id for task in self.day.tasks]:
            self.day.order_modified = utc(now)
        self.day.tasks = tasks

    def move_before(
        self, task_id: str, target_id: str | None, *, now: datetime
    ) -> None:
        """Reorder day.tasks so task_id sits right before target_id.

        target_id=None moves the task to the end of day.tasks. task_id
        == target_id is a silent no-op: a drag-and-drop that drops a
        row back where it was picked up.

        day.tasks only orders the display within its own block: view()
        always puts the struck tasks above the active ones. Moving an
        active task "before" a struck one has no visible effect until
        it is struck too.
        """
        self._set_day_order(_moved_before(self.day.tasks, task_id, target_id), now)

    def lock(self, *, now: datetime) -> None:
        self._set_locked(locked=True, now=now)

    def unlock(self, *, now: datetime) -> None:
        self._set_locked(locked=False, now=now)

    def _set_locked(self, *, locked: bool, now: datetime) -> None:
        # Dated only when it changes, like the order.
        if self.day.locked != locked:
            self.day.locked_modified = utc(now)
        self.day.locked = locked

    def _reserve_item(self, item_id: str) -> ReserveItem:
        for item in self.reserve:
            if item.id == item_id:
                return item
        raise KeyError(item_id)

    def add_to_reserve(self, text: str, *, today: date, now: datetime) -> ReserveItem:
        # SPECIFICATION.md §2.7.4: manual reserve entries are never de-duplicated.
        item = ReserveItem(text=text, created=today, modified=now)
        self.reserve.append(item)
        return item

    def rename_reserve(self, item_id: str, text: str, *, now: datetime) -> None:
        item = self._reserve_item(item_id)
        item.text = text
        item.modified = utc(now)
        self._outlive_its_scheduled_task(item.id, item.modified)

    def set_reserve_priority(
        self, item_id: str, *, priority: bool, now: datetime
    ) -> None:
        """Mark or unmark a reserve item; never moves it (§2.5)."""
        item = self._reserve_item(item_id)
        item.priority = priority
        item.modified = utc(now)
        self._outlive_its_scheduled_task(item.id, item.modified)

    def schedule_reserve(
        self, item_id: str, day: date, *, today: date, now: datetime
    ) -> None:
        """Give a reserve item the date it enters the day, SPECIFICATION.md §2.5.

        Always a later day than ``today``, the reference date: the item
        enters at a rollover, and today's has happened. Never moves the
        item: a date sorts nothing.
        """
        item = self._reserve_item(item_id)
        if day <= today:
            raise ValueError("a reserve item is scheduled for a later day")
        item.scheduled = day
        item.modified = utc(now)
        self._outlive_its_scheduled_task(item.id, item.modified)

    def unschedule_reserve(self, item_id: str, *, now: datetime) -> None:
        """Take the date off a reserve item; it stays where it is (§2.5)."""
        item = self._reserve_item(item_id)
        if item.scheduled is None:
            raise ValueError("the reserve item has no date")
        item.scheduled = None
        item.modified = utc(now)
        self._outlive_its_scheduled_task(item.id, item.modified)

    def scheduled_for_tomorrow(self, today: date) -> list[ReserveItem]:
        """The items a rollover to the day after ``today`` would bring in.

        What the Tomorrow view lists after the templates, read-only
        (SPECIFICATION.md §2.5, §3.16), in reserve order. An earlier date
        counts too: an item that reached this device through a merge,
        after its rollover.
        """
        tomorrow = today + timedelta(days=1)
        return [
            item
            for item in self.reserve
            if item.scheduled is not None and item.scheduled <= tomorrow
        ]

    def _take_from_reserve(self, item: ReserveItem, now: datetime) -> None:
        self.reserve.remove(item)
        _leave(self.removed, item.id, TraceList.RESERVE, now)
        self._outlive_its_scheduled_task(item.id, utc(now))

    def _put_in_reserve(
        self, item: ReserveItem, now: datetime, *, after: datetime | None = None
    ) -> None:
        """Put ``item`` back in the reserve, dated by the return rule.

        ``after`` is for the item of a task the rollover made from a
        scheduled item: never dated before that task, whatever the clock
        says (_after_its_scheduled_task).
        """
        item.modified = _enter(self.removed, item.id, TraceList.RESERVE, now)
        if after is not None:
            item.modified = max(item.modified, after)
        kept = _keep_one(self.reserve, item)
        self._outlive_its_scheduled_task(kept.id, kept.modified)

    def _outlive_its_scheduled_task(self, item_id: str, at: datetime) -> None:
        """Take out of the day the task the rollover made from this item.

        docs/adr/0012, "A task gives way to its item": the merge removes
        such a task, not struck, once the reserve holds anything later
        about its item. A gesture on the item is something later, so the
        task goes at once, as the merge would remove it; otherwise merging
        a version with itself would change it. The two only meet after a
        merge left the item both in the reserve and in the day. The trace
        is dated by the task, not by the gesture: it removes this version
        and the older ones, never a strike made elsewhere since.
        """
        task_id = scheduled_task_id(self.day.date, item_id)
        for task in self.day.tasks:
            if task.id == task_id and not task.done and task.modified < at:
                self.day.tasks.remove(task)
                _leave(self.day.removed, task_id, TraceList.DAY, task.modified)
                return

    def delete_from_reserve(self, item_id: str, *, now: datetime) -> None:
        """Remove a reserve item for good.

        Not through _take_from_reserve: after a merge left the item both
        in the reserve and in the day, as the task the rollover made from
        it, deleting the copy in the reserve must not take the task along
        (docs/adr/0012). Nothing would be left of it, and nothing to undo.
        The task stays, dated after the deletion.
        """
        item = self._reserve_item(item_id)
        self.reserve.remove(item)
        _leave(self.removed, item.id, TraceList.RESERVE, now)
        task_id = scheduled_task_id(self.day.date, item.id)
        for task in self.day.tasks:
            if task.id == task_id and not task.done:
                task.modified = self._after_its_item(
                    task.modified, task.id, task.source
                )

    def move_reserve_before(
        self, item_id: str, target_id: str | None, *, now: datetime
    ) -> None:
        """Reorder the reserve so item_id sits right before target_id.

        SPECIFICATION.md §2.5 and §3.3: same rule as move_before,
        target_id=None moves the item to the end. Allowed on a frozen day,
        which only stops the day's composition.
        """
        moved = _moved_before(self.reserve, item_id, target_id)
        if [item.id for item in moved] != [item.id for item in self.reserve]:
            self.reserve_order_modified = utc(now)
        self.reserve = moved

    def draw_from_reserve(self, item_id: str, *, now: datetime) -> Task:
        if self.day.locked:
            raise LockedError("the list is frozen")
        item = self._reserve_item(item_id)
        # SPECIFICATION.md §2.5: a move, not a copy; the source links back.
        task = Task(
            num=self.day.counter,
            text=item.text,
            origin=Origin.RESERVE,
            source=ReserveSource(id=item.id, created=item.created),
            priority=item.priority,
            modified=now,
        )
        self.day.counter += 1
        self.day.tasks.append(task)
        self._take_from_reserve(item, now)
        return task

    def send_to_reserve(
        self, task_id: str, *, today: date, now: datetime
    ) -> ReserveItem:
        """Move an active task back to the end of the reserve.

        SPECIFICATION.md §2.5's manual send-back: the draw in reverse.
        Allowed on a frozen list, like a delete; refused where
        Task.can_go_back_to_reserve says so. The task
        leaves no trace in the day and its number is never reused.
        """
        task = self._task(task_id)
        if not task.can_go_back_to_reserve:
            raise ValueError(f"task {task.num} cannot go back to the reserve")
        item = _returning_item(task, today)
        self._leave_day(task, now)
        self._put_in_reserve(
            item, now, after=_after_its_scheduled_task(utc(now), task, self.day.date)
        )
        return item

    def _leave_day(self, task: Task, now: datetime) -> None:
        self.day.tasks.remove(task)
        _leave(self.day.removed, task.id, TraceList.DAY, now)

    # The Tomorrow list, SPECIFICATION.md §2.5. Nothing here checks
    # day.locked: freezing the day stops its composition, and Tomorrow is
    # not the day.

    def _prepared(self, task_id: str) -> PreparedTask:
        for task in self.tomorrow:
            if task.id == task_id:
                return task
        raise KeyError(task_id)

    def add_to_tomorrow(self, text: str, *, now: datetime) -> PreparedTask:
        # SPECIFICATION.md §2.5: never de-duplicated, an explicit gesture.
        task = PreparedTask(text=text, origin=Origin.DAY, modified=now)
        self.tomorrow.append(task)
        return task

    def rename_tomorrow(self, task_id: str, text: str, *, now: datetime) -> None:
        task = self._prepared(task_id)
        task.text = text
        task.modified = utc(now)

    def set_tomorrow_priority(
        self, task_id: str, *, priority: bool, now: datetime
    ) -> None:
        """Mark or unmark a prepared task; never moves it (§2.5)."""
        task = self._prepared(task_id)
        task.priority = priority
        task.modified = utc(now)

    def _take_from_tomorrow(self, task: PreparedTask, now: datetime) -> None:
        self.tomorrow.remove(task)
        _leave(self.removed, task.id, TraceList.TOMORROW, now)

    def delete_from_tomorrow(self, task_id: str, *, now: datetime) -> None:
        """Remove a prepared task for good, SPECIFICATION.md §2.7.9.

        No journal entry and no undo: the journal belongs to the day. A task
        drawn from the reserve takes its original item with it (§2.7.3).
        """
        self._take_from_tomorrow(self._prepared(task_id), now)

    def move_tomorrow_before(
        self, task_id: str, target_id: str | None, *, now: datetime
    ) -> None:
        """Reorder Tomorrow with move_before's rule (SPECIFICATION.md §3.16)."""
        moved = _moved_before(self.tomorrow, task_id, target_id)
        if [task.id for task in moved] != [task.id for task in self.tomorrow]:
            self.tomorrow_order_modified = utc(now)
        self.tomorrow = moved

    def move_to_tomorrow(self, task_id: str, *, now: datetime) -> PreparedTask:
        """Move an active day task to the end of Tomorrow, SPECIFICATION.md §2.5.

        Same restrictions as send_to_reserve and allowed on a frozen list
        like it. The task keeps its id, origin, reserve link and priority,
        loses its number, and leaves no trace in the day.
        """
        task = self._task(task_id)
        if not task.can_go_back_to_reserve:
            raise ValueError(f"task {task.num} cannot move to tomorrow")
        prepared = PreparedTask(
            id=task.id,
            text=task.text,
            origin=task.origin,
            source=task.source,
            priority=task.priority,
            modified=_enter(self.removed, task.id, TraceList.TOMORROW, now),
        )
        self._leave_day(task, now)
        return _keep_one(self.tomorrow, prepared)

    def move_reserve_to_tomorrow(self, item_id: str, *, now: datetime) -> PreparedTask:
        """Move a reserve item to the end of Tomorrow, SPECIFICATION.md §2.5.

        A move like draw_from_reserve, linked back by its source, but allowed
        on a frozen day.
        """
        item = self._reserve_item(item_id)
        prepared = PreparedTask(
            text=item.text,
            origin=Origin.RESERVE,
            source=ReserveSource(id=item.id, created=item.created),
            priority=item.priority,
            modified=now,
        )
        self._take_from_reserve(item, now)
        self.tomorrow.append(prepared)
        return prepared

    def move_to_today(self, task_id: str, *, now: datetime) -> Task:
        """Bring a prepared task to the end of the day, SPECIFICATION.md §2.5.

        Refused on a frozen list, like a draw. The task gets the next number
        and keeps its id, origin, reserve link and priority.
        """
        if self.day.locked:
            raise LockedError("the list is frozen")
        prepared = self._prepared(task_id)
        task = self._enter_day(prepared, self._back_in_the_day(prepared.id, now))
        self._take_from_tomorrow(prepared, now)
        return task

    def _enter_day(self, prepared: PreparedTask, modified: datetime) -> Task:
        """Append ``prepared`` to the day with the next number.

        Shared by move_to_today and the rollover's step 7: same id, origin,
        reserve link and priority. Leaves Tomorrow to the caller. A version
        of the task already in the day, left there by a merge, makes one
        task with it (_keep_one).
        """
        task = Task(
            id=prepared.id,
            num=self.day.counter,
            text=prepared.text,
            origin=prepared.origin,
            source=prepared.source,
            priority=prepared.priority,
            modified=self._after_its_item(modified, prepared.id, prepared.source),
        )
        self.day.counter += 1
        return _keep_one(self.day.tasks, task)

    def send_tomorrow_to_reserve(
        self, task_id: str, *, today: date, now: datetime
    ) -> ReserveItem:
        """Move a prepared task to the end of the reserve, like send_to_reserve."""
        prepared = self._prepared(task_id)
        item = _returning_item(prepared, today)
        self._take_from_tomorrow(prepared, now)
        self._put_in_reserve(item, now)
        return item

    def _recurring_item(self, item_id: str) -> RecurringItem:
        for item in self.recurring:
            if item.id == item_id:
                return item
        raise KeyError(item_id)

    def add_recurring(
        self,
        text: str,
        weekdays: list[int],
        *,
        cadence: Cadence = Cadence.WEEKLY,
        month_day: int | None = None,
        paused: bool = False,
        today: date | None = None,
        now: datetime,
    ) -> RecurringItem:
        """Append a template. ``today`` is required for every other week.

        Cadence.MONTHLY takes ``month_day`` and no weekday; every other
        cadence takes ``weekdays`` (SPECIFICATION.md §2.5).
        """
        monthly = cadence is Cadence.MONTHLY
        item = RecurringItem(
            text=text,
            weekdays=[] if monthly else list(weekdays),
            every_other_week_from=start_monday(cadence, today),
            month_day=_month_day_for(cadence, month_day),
            paused=paused,
            modified=now,
        )
        self.recurring.append(item)
        return item

    def edit_recurring(
        self,
        item_id: str,
        *,
        text: str | None = None,
        weekdays: list[int] | None = None,
        cadence: Cadence | None = None,
        month_day: int | None = None,
        paused: bool | None = None,
        today: date | None = None,
        now: datetime,
    ) -> RecurringItem:
        """Replace the fields given; None keeps the current value.

        A cadence replaces the other kind: Cadence.MONTHLY drops the
        weekdays, any other drops the day of the month. The skipped dates
        stay, and the pause only changes when ``paused`` says so: resuming
        moves neither the days nor the parity (SPECIFICATION.md §2.5).
        """
        old = self._recurring_item(item_id)
        start = old.every_other_week_from
        days = list(old.weekdays if weekdays is None else weekdays)
        day_of_month = old.month_day if month_day is None else month_day
        if cadence is not None:
            start = start_monday(cadence, today, start)
            day_of_month = _month_day_for(cadence, day_of_month)
            if cadence is Cadence.MONTHLY:
                days = []
        new = RecurringItem(
            id=old.id,
            text=old.text if text is None else text,
            weekdays=days,
            every_other_week_from=start,
            month_day=day_of_month,
            skipped=list(old.skipped),
            paused=old.paused if paused is None else paused,
            modified=now,
        )
        self.recurring[self.recurring.index(old)] = new
        return new

    def skip_recurring(
        self, item_id: str, day: date, *, today: date, now: datetime
    ) -> None:
        """Keep a template from being injected on ``day``, and only then.

        SPECIFICATION.md §2.5: a later day than ``today`` that the template
        applies on, not skipped already. Nothing else of the template moves.
        """
        item = self._recurring_item(item_id)
        if day <= today or not follows_cadence(item, day) or day in item.skipped:
            raise ValueError("the template cannot skip that day")
        item.skipped = sorted([*item.skipped, day])
        item.modified = utc(now)

    def restore_recurring(self, item_id: str, day: date, *, now: datetime) -> None:
        """Undo skip_recurring for ``day`` (SPECIFICATION.md §2.5)."""
        item = self._recurring_item(item_id)
        if day not in item.skipped:
            raise ValueError("the template does not skip that day")
        item.skipped.remove(day)
        item.modified = utc(now)

    def delete_recurring(self, item_id: str, *, now: datetime) -> None:
        self.recurring.remove(self._recurring_item(item_id))
        _leave(self.removed, item_id, TraceList.RECURRING, now)

    def inject_recurring(self, day: date) -> list[Task]:
        """Append the templates due on ``day`` to the day, numbered.

        Each task gets the identifier derived from ``day`` and its template,
        and the template's modification time (docs/adr/0010): two devices
        injecting the same day make the same tasks.
        """
        if self.day.locked:
            raise LockedError("the list is frozen")
        created: list[Task] = []
        for template in due_on(day, self.recurring):
            task_id = _derived_id(day, "recurring", template.id)
            # The return rule of docs/adr/0010, kept for its own sake: no
            # trace of the day ever names a derived recurring task as the
            # day opens.
            task = Task(
                id=task_id,
                num=self.day.counter,
                text=template.text,
                origin=Origin.RECURRING,
                template_id=template.id,
                modified=self._back_in_the_day(task_id, template.modified),
            )
            self.day.counter += 1
            self.day.tasks.append(task)
            created.append(task)
        return created

    def recurring_due_tomorrow(self, today: date) -> list[RecurringItem]:
        """The templates due the day after ``today``, in injection order.

        What the Tomorrow view shows (SPECIFICATION.md §2.5, §3.16): one
        that skips that day is still listed, a paused one never is. An
        indication only: after several days unopened, the rollover injects
        the templates of the day that actually opens.
        """
        return announced_for(today + timedelta(days=1), self.recurring)

    def rollover_due(self, now: datetime) -> bool:
        return reference_date(now) > self.day.date

    def roll_over(self, now: datetime) -> Day:
        """Run the SPECIFICATION.md §2.5 rollover to ``now``'s reference date.

        Returns the old day. Archiving it and saving the new one is the
        caller's job: App keeps the old day until the first gesture writes
        both (§2.5).
        """
        if not self.rollover_due(now):
            raise ValueError("no rollover is due")
        return self.roll_over_to(reference_date(now))

    def roll_over_to(self, new_date: date) -> Day:
        """Run the seven steps of the §2.5 rollover to ``new_date``.

        Reads no clock: every identifier and time it sets comes from the
        data, so that two devices rolling the same day over to the same
        date get the same result (docs/adr/0010, "A deterministic day
        rollover"). ``new_date`` can be another version's date, not only
        the clock's. Returns the old day.
        """
        old = self.day
        if new_date <= old.date:
            raise ValueError("the rollover only moves forward")
        self._trace_what_left_the_day(old)
        self._give_back_to_the_reserve(old, new_date)
        self.day = Day(
            date=new_date,
            removed=self._tomorrow_traces_for(old) + self._held_back_traces(new_date),
        )
        for template in self.recurring:
            # docs/adr/0012: the skips before the day that opens have no
            # use left. Its own skip stays, for a device rolling over
            # later; no modification time moves.
            template.skipped = [day for day in template.skipped if day >= new_date]
        self.inject_recurring(new_date)
        self._inject_scheduled(new_date)
        # Step 7: the prepared list enters the new day after the recurring
        # tasks, as if dictated first thing. Numbers are given here (§2.4).
        # A prepared task has no trace of Tomorrow, hence none of the day:
        # entering it consumed it. The return rule stays all the same.
        for prepared in self.tomorrow:
            self._enter_day(
                prepared, self._back_in_the_day(prepared.id, prepared.modified)
            )
            self._trace(prepared.id, TraceList.TOMORROW, prepared.modified)
        self.tomorrow = []
        return old

    def _held_back_traces(self, new_date: date) -> list[Trace]:
        """Traces of the tasks the paused or skipping templates do not make.

        docs/adr/0012: a device that had not received the pause or the
        skip injects that task from its older version of the template;
        dated by this version, the trace removes it at the merge. A
        template resumed or restored elsewhere, later, outlives it.
        """
        return [
            Trace(
                id=_derived_id(new_date, "recurring", template.id),
                list=TraceList.DAY,
                at=template.modified,
            )
            for template in held_back_on(new_date, self.recurring)
        ]

    def _inject_scheduled(self, new_date: date) -> None:
        """Step 6 bis of the §2.5 rollover: the reserve items whose date came.

        Each enters the day like a draw by hand, with an identifier and a
        time that come from the data alone (docs/adr/0012): the same task
        on every device that rolls over to ``new_date``. A date that
        passed while Rature was closed is not lost.
        """
        due = [
            item
            for item in self.reserve
            if item.scheduled is not None and item.scheduled <= new_date
        ]
        for item in due:
            task_id = scheduled_task_id(new_date, item.id)
            self.reserve.remove(item)
            self._trace(item.id, TraceList.RESERVE, item.modified)
            self.day.tasks.append(
                Task(
                    id=task_id,
                    num=self.day.counter,
                    text=item.text,
                    origin=Origin.RESERVE,
                    source=ReserveSource(id=item.id, created=item.created),
                    priority=item.priority,
                    modified=self._back_in_the_day(task_id, item.modified),
                )
            )
            self.day.counter += 1

    def _trace_what_left_the_day(self, old: Day) -> None:
        """The derived reserve traces of docs/adr/0010 for the day ``old``.

        One per struck task, deletion entry and trace of the day, on the
        reserve item that task would have become: the other device, which
        may not have seen it struck, deleted or moved, gives that item back
        at its own rollover, and the merge removes it there. A trace of the
        day does not say where its task came from: Tomorrow does if the
        task is there, otherwise it was born in the day.
        """
        prepared = {task.id: task for task in self.tomorrow}
        # docs/adr/0012: the traces of the templates held back that day
        # name tasks of recurring origin, which become nothing here.
        held_back = {
            _derived_id(old.date, "recurring", template.id)
            for template in self.recurring
        }
        left: list[tuple[str | None, datetime]] = [
            (_reserve_id_of(task, old.date), task.modified)
            for task in old.tasks
            if task.done
        ]
        left += [
            (_reserve_id_of(entry, old.date), entry.deleted_at)
            for entry in old.deletions
        ]
        left += [
            (
                _reserve_id_of(prepared[trace.id], old.date)
                if trace.id in prepared
                else _derived_id(old.date, "reserve", trace.id),
                trace.at,
            )
            for trace in old.removed
            if trace.id not in held_back
        ]
        for item_id, at in left:
            if item_id is not None:
                self._trace_reserve_item(item_id, at)

    def _trace_reserve_item(self, item_id: str, at: datetime) -> None:
        """Trace ``item_id`` in the reserve at ``at``, unless it is back.

        docs/adr/0010, "A deterministic day rollover": no trace when the
        item is already in the reserve with a time at least as recent,
        given back by a send-back by hand. An older item is removed at
        once, as the merge would remove it ("Merging one item").
        """
        for item in self.reserve:
            if item.id == item_id:
                if item.modified >= utc(at):
                    return
                self.reserve.remove(item)
                break
        self._trace(item_id, TraceList.RESERVE, at)

    def _trace(self, item_id: str, scope: TraceList, at: datetime) -> None:
        """Add a file-level trace, one per item and list, the latest kept."""
        for trace in self.removed:
            if trace.id == item_id and trace.list == scope:
                if trace.at >= utc(at):
                    return
                self.removed.remove(trace)
                break
        self.removed.append(Trace(id=item_id, list=scope, at=at))

    def _tomorrow_traces_for(self, old: Day) -> list[Trace]:
        """The recent traces of Tomorrow, as traces of the day that opens.

        docs/adr/0010: a prepared task keeps its identifier when it
        enters the day, so a task deleted or sent back from Tomorrow here
        must not come back through the other device's rollover. It hands
        on the traces set during the ending day or after; which local day
        a UTC time falls in depends on a time zone the data does not hold
        (rule 2). Two days of margin cover every zone, UTC-12 to UTC+14,
        and hand a trace on three times at most, not every day for its 30.
        """
        since = old.date - _TOMORROW_TRACE_MARGIN
        return [
            Trace(id=trace.id, list=TraceList.DAY, at=trace.at)
            for trace in self.removed
            if trace.list == TraceList.TOMORROW and trace.at.date() >= since
        ]

    def _give_back_to_the_reserve(self, old: Day, new_date: date) -> None:
        """Steps 2 and 3 of the §2.5 rollover, with derived identifiers."""
        for task in old.tasks:
            if not task.done and task.source is not None:
                # docs/adr/0010, the return rule: the item comes back dated
                # by the task, strictly after the trace its draw left.
                _keep_one(
                    self.reserve,
                    ReserveItem(
                        id=task.source.id,
                        text=task.text,
                        created=task.source.created,
                        priority=task.priority,
                        modified=_after_its_scheduled_task(
                            _enter(
                                self.removed,
                                task.source.id,
                                TraceList.RESERVE,
                                task.modified,
                            ),
                            task,
                            old.date,
                        ),
                    ),
                )
        # The first item per normalised text: the one a duplicate is
        # compared against, and the one it hands its priority to
        # (SPECIFICATION.md §2.7.8).
        seen: dict[str, ReserveItem] = {}
        for item in self.reserve:
            seen.setdefault(_norm(item.text), item)
        for task in old.tasks:
            if not task.done and task.origin == Origin.DAY:
                key = _norm(task.text)
                if key in seen:
                    kept = seen[key]
                    if task.priority and not kept.priority:
                        # docs/adr/0010: dated by the later of the
                        # two, never by the clock; only when it changes.
                        kept.priority = True
                        kept.modified = max(kept.modified, task.modified)
                    continue
                item_id = _derived_id(old.date, "reserve", task.id)
                seen[key] = _keep_one(
                    self.reserve,
                    ReserveItem(
                        id=item_id,
                        text=task.text,
                        created=new_date,
                        priority=task.priority,
                        modified=_enter(
                            self.removed, item_id, TraceList.RESERVE, task.modified
                        ),
                    ),
                )


def _month_day_for(cadence: Cadence, month_day: int | None) -> int | None:
    if cadence is not Cadence.MONTHLY:
        return None
    if month_day is None:
        raise ValueError("a monthly template needs its day of the month")
    return month_day


def _after_its_scheduled_task(modified: datetime, task: Task, day: date) -> datetime:
    """The time of an item a task gives back, never the task's own or less.

    Only for a task the rollover of ``day`` made from a scheduled item
    (docs/adr/0012): on a device that made its own from an older file,
    that task gives way to an item strictly later than it. The trace of
    the entry usually sees to it (_enter); an item scheduled long ago
    leaves a trace old enough to be purged at the next write.
    """
    if task.source is None or task.id != scheduled_task_id(day, task.source.id):
        return modified
    return max(modified, task.modified + _ONE_MICROSECOND)


def _keep_one[T: (Task, PreparedTask, ReserveItem)](items: list[T], item: T) -> T:
    """Append ``item`` to ``items``, never a second one with its id.

    After a merge, an item can be in two lists at once (docs/adr/0010,
    "Removals leave a trace", known limit): the task a gesture or the
    rollover moves, or the item a task returns to, can already be in the
    list it enters. The two versions are one item, and the merge's rule
    keeps one of them, in place (docs/adr/0010, "Merging one item").
    Returns the version kept.
    """
    for index, present in enumerate(items):
        if present.id == item.id:
            kept = newest(present, item)
            items[index] = kept
            return kept
    items.append(item)
    return item


def _returning_item(task: Task | PreparedTask, today: date) -> ReserveItem:
    """The reserve item a task becomes when sent back by hand (§2.5).

    Shared by send_to_reserve and send_tomorrow_to_reserve.
    """
    if task.source is not None:
        # Same as the rollover's point 2: the original item comes back,
        # renamed text included (SPECIFICATION.md §2.7.1). A source exists
        # exactly for a reserve-origin task (models._check_source).
        return ReserveItem(
            id=task.source.id,
            text=task.text,
            created=task.source.created,
            priority=task.priority,
        )
    # SPECIFICATION.md §2.7.4: an explicit gesture, never de-duplicated,
    # unlike the rollover's point 3.
    return ReserveItem(text=task.text, created=today, priority=task.priority)


def _moved_before[T: (Task, ReserveItem, PreparedTask)](
    items: list[T], item_id: str, target_id: str | None
) -> list[T]:
    """items with item_id moved right before target_id, or to the end on None.

    The one rule behind Session.move_before, move_reserve_before and
    move_tomorrow_before.
    item_id == target_id returns the list unchanged: a drag-and-drop that
    drops a row back where it was picked up. Unknown ids raise KeyError.
    """
    by_id = {item.id: item for item in items}
    moving = by_id[item_id]
    if item_id == target_id:
        return items
    if target_id is not None and target_id not in by_id:
        raise KeyError(target_id)
    moved = [item for item in items if item.id != item_id]
    index = (
        len(moved)
        if target_id is None
        else [item.id for item in moved].index(target_id)
    )
    moved.insert(index, moving)
    return moved
