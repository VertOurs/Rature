# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs

"""The merge of two versions of the data (docs/adr/0010, CADRAGE-FUSION.md).

R3 to R5 and the data part of R7 of the scoping sheet, with its tests T1
(symmetry), T2 (idempotence), T3 (convergence), T7 (deletion against
change, return by source) and T8 (numbers, order). The random tests use
the random module with fixed seeds: the same pairs on every run.
"""

from __future__ import annotations

import copy
import inspect
import random
import re
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from uuid import UUID

import pytest

from rature.core import merge as merge_module
from rature.core import models
from rature.core.merge import Changes, Merged, changes, merge, merge_days, purged
from rature.core.models import (
    EPOCH,
    PreparedTask,
    RecurringItem,
    ReserveItem,
    Task,
    Trace,
    TraceList,
)
from rature.core.recurrence import Cadence
from rature.core.session import Day, LockedError, Session, scheduled_task_id
from rature.core.storage import Store

MONDAY = date(2026, 12, 7)
TUESDAY = date(2026, 12, 8)
THURSDAY = date(2026, 12, 10)
MORNING = datetime(2026, 12, 7, 8, 0, tzinfo=UTC)
NOON = datetime(2026, 12, 7, 11, 0, tzinfo=UTC)
EVENING = datetime(2026, 12, 7, 20, 0, tzinfo=UTC)
ONE_MICROSECOND = timedelta(microseconds=1)


def _store(**fields: object) -> Store:
    fields.setdefault("day", Day(date=MONDAY))
    return Store(**fields)  # type: ignore[arg-type]


def _both_ways(first: Store, second: Store) -> Merged:
    """merge(first, second), checked equal to merge(second, first) (T1)."""
    result = merge(first, second)
    other = merge(second, first)
    assert result.store.to_dict() == other.store.to_dict()
    assert _ended(result) == _ended(other)
    return result


def _ended(result: Merged) -> dict[str, object] | None:
    return result.ended.to_dict() if result.ended is not None else None


def _texts(items: list[ReserveItem] | list[Task] | list[PreparedTask]) -> list[str]:
    return [item.text for item in items]


def _copy(store: Store) -> Store:
    return copy.deepcopy(store)


# R3: one item.


def test_the_later_version_of_an_item_wins_whole() -> None:
    old = ReserveItem(id="r", text="fix the bike", created=MONDAY, modified=MORNING)
    new = ReserveItem(
        id="r", text="fix the bikes", created=MONDAY, priority=True, modified=NOON
    )
    result = _both_ways(_store(reserve=[old]), _store(reserve=[new]))
    assert result.store.reserve == [new]


def test_a_perfect_tie_keeps_the_smaller_canonical_json() -> None:
    first = ReserveItem(id="r", text="a", created=MONDAY, modified=NOON)
    second = ReserveItem(id="r", text="b", created=MONDAY, modified=NOON)
    result = _both_ways(_store(reserve=[first]), _store(reserve=[second]))
    assert _texts(result.store.reserve) == ["a"]


def test_an_item_only_one_version_has_is_kept() -> None:
    item = ReserveItem(text="fix the bike", created=MONDAY, modified=NOON)
    result = _both_ways(_store(reserve=[item]), _store())
    assert result.store.reserve == [item]


@pytest.mark.parametrize("trace_at", [NOON, NOON + ONE_MICROSECOND])
def test_a_trace_at_least_as_recent_removes_the_item(trace_at: datetime) -> None:
    item = ReserveItem(id="r", text="fix the bike", created=MONDAY, modified=NOON)
    trace = Trace(id="r", list=TraceList.RESERVE, at=trace_at)
    result = _both_ways(_store(reserve=[item]), _store(removed=[trace]))
    assert result.store.reserve == []
    assert result.store.removed == [trace]


def test_an_item_changed_after_its_trace_survives_and_the_trace_goes() -> None:
    item = ReserveItem(id="r", text="fix the bike", created=MONDAY, modified=NOON)
    trace = Trace(id="r", list=TraceList.RESERVE, at=NOON - ONE_MICROSECOND)
    result = _both_ways(_store(reserve=[item]), _store(removed=[trace]))
    assert result.store.reserve == [item]
    assert result.store.removed == []


def test_a_trace_only_removes_an_item_of_its_own_list() -> None:
    task = PreparedTask(id="x", text="call the bank", origin=models.Origin.DAY)
    trace = Trace(id="x", list=TraceList.RESERVE, at=NOON)
    result = _both_ways(_store(tomorrow=[task]), _store(removed=[trace]))
    assert result.store.tomorrow == [task]
    assert result.store.removed == [trace]


def test_traces_of_one_item_keep_the_latest() -> None:
    early = Trace(id="r", list=TraceList.RESERVE, at=MORNING)
    late = Trace(id="r", list=TraceList.RESERVE, at=NOON)
    result = _both_ways(_store(removed=[early]), _store(removed=[late]))
    assert result.store.removed == [late]


def test_the_merge_leaves_both_versions_untouched() -> None:
    first = _store(day=Day(date=MONDAY, counter=2, tasks=[_task("t", 1, NOON)]))
    second = _store(day=Day(date=TUESDAY))
    before = (first.to_dict(), second.to_dict())
    merge(first, second)
    assert (first.to_dict(), second.to_dict()) == before


# T7: a deletion against a change (D3), the return of a reserve item.


def _task(task_id: str, num: int, modified: datetime, text: str = "call") -> Task:
    return Task(
        id=task_id, num=num, text=text, origin=models.Origin.DAY, modified=modified
    )


def _deleted(task_id: str, at: datetime) -> Day:
    session = Session(Day(date=MONDAY, counter=2, tasks=[_task(task_id, 1, MORNING)]))
    session.delete(task_id, now=at)
    return session.day


def test_a_deletion_removes_a_task_not_changed_since() -> None:
    kept = _store(day=Day(date=MONDAY, counter=2, tasks=[_task("t", 1, MORNING)]))
    result = _both_ways(kept, _store(day=_deleted("t", NOON)))
    assert result.store.day.tasks == []
    assert [entry.id for entry in result.store.day.deletions] == ["t"]


def test_a_task_changed_after_its_deletion_survives_and_the_entry_goes() -> None:
    renamed = _task("t", 1, EVENING, text="call the bank")
    kept = _store(day=Day(date=MONDAY, counter=2, tasks=[renamed]))
    result = _both_ways(kept, _store(day=_deleted("t", NOON)))
    assert result.store.day.tasks == [renamed]
    # The statistics count it as added, not as deleted (§2.6).
    assert result.store.day.deletions == []


def test_a_deletion_undone_on_one_device_stays_undone() -> None:
    session = Session(Day(date=MONDAY, counter=2, tasks=[_task("t", 1, MORNING)]))
    session.delete("t", now=NOON)
    deleted = _copy(Store.from_session(session))
    session.undo_deletion("t", now=NOON)
    result = _both_ways(Store.from_session(session), deleted)
    assert [task.id for task in result.store.day.tasks] == ["t"]
    assert result.store.day.deletions == []


def _deleted_on_both_devices() -> tuple[Session, Session]:
    """One task, renamed then deleted on one device, deleted on the other."""
    here = Session(Day(date=MONDAY, counter=2, tasks=[_task("t", 1, MORNING)]))
    there = Session(copy.deepcopy(here.day))
    here.delete("t", now=NOON)
    there.rename("t", "call the bank", now=NOON)
    there.delete("t", now=NOON + timedelta(minutes=5))
    return here, there


def test_a_task_deleted_on_both_devices_keeps_both_entries() -> None:
    # R5: the union by (id, deleted_at); the statistics count both
    # (journal, decision to validate).
    here, there = _deleted_on_both_devices()
    merged = _both_ways(Store.from_session(here), Store.from_session(there))
    assert [entry.deleted_at for entry in merged.store.day.deletions] == [
        NOON,
        NOON + timedelta(minutes=5),
    ]


def test_undoing_a_deletion_made_on_both_devices_restores_the_latest() -> None:
    here, there = _deleted_on_both_devices()
    merged = merge(Store.from_session(here), Store.from_session(there))
    session = merged.store.into_session()
    restored = session.undo_deletion("t", now=EVENING)
    assert restored.text == "call the bank"
    assert session.day.deletions == []
    assert session.day.tasks == [restored]


def test_undoing_a_deletion_follows_the_return_rule_of_the_day() -> None:
    # The other device moved the task to Tomorrow late: the merge keeps its
    # trace in the day, and the task restored here must outlive it.
    here = Session(Day(date=MONDAY, counter=2, tasks=[_task("t", 1, MORNING)]))
    there = Session(copy.deepcopy(here.day))
    here.delete("t", now=NOON)
    there.move_to_tomorrow("t", now=EVENING)
    session = merge(Store.from_session(here), Store.from_session(there))
    session = session.store.into_session()
    restored = session.undo_deletion("t", now=NOON)
    assert restored.modified == EVENING + ONE_MICROSECOND
    assert session.day.removed == []
    store = Store.from_session(session)
    assert merge(store, store).store.to_dict() == store.to_dict()


def test_a_task_deleted_here_and_back_from_tomorrow_leaves_the_journal() -> None:
    # The other device moved the task to Tomorrow before it was deleted
    # here: back in the day, its entry goes, as a merge would drop it, and
    # there is nothing left to undo.
    here = Session(Day(date=MONDAY, counter=2, tasks=[_task("t", 1, MORNING)]))
    there = Session(copy.deepcopy(here.day))
    there.move_to_tomorrow("t", now=MORNING + ONE_MICROSECOND)
    here.delete("t", now=NOON)
    session = merge(Store.from_session(here), Store.from_session(there))
    session = session.store.into_session()
    back = session.move_to_today("t", now=NOON - ONE_MICROSECOND)
    assert back.modified == NOON + ONE_MICROSECOND
    assert session.day.deletions == []
    with pytest.raises(KeyError):
        session.undo_deletion("t", now=EVENING)
    store = Store.from_session(session)
    assert merge(store, store).store.to_dict() == store.to_dict()


def test_undoing_a_deletion_whose_number_was_taken_gives_the_next() -> None:
    # Two tasks numbered 1 on two devices, one deleted then restored after
    # the merge: it takes the next number, as the merge would give it.
    here = Session(Day(date=MONDAY))
    there = Session(Day(date=MONDAY))
    kept = here.add("call the bank", now=MORNING)
    gone = there.add("water the plants", now=MORNING)
    there.delete(gone.id, now=NOON)
    merged = merge(Store.from_session(there), Store.from_session(here)).store
    session = merged.into_session()
    restored = session.undo_deletion(gone.id, now=EVENING)
    assert (kept.num, restored.num, session.day.counter) == (1, 2, 3)
    store = Store.from_session(session)
    assert merge(store, store).store.to_dict() == store.to_dict()


def test_a_reserve_item_deleted_here_and_renamed_later_there_survives() -> None:
    session = Session(Day(date=MONDAY))
    item = session.add_to_reserve("fix the bike", today=MONDAY, now=MORNING)
    other = _copy(Store.from_session(session))
    session.delete_from_reserve(item.id, now=NOON)
    other.reserve[0].text, other.reserve[0].modified = "fix the bikes", EVENING
    result = _both_ways(Store.from_session(session), other)
    assert _texts(result.store.reserve) == ["fix the bikes"]
    assert result.store.removed == []


def test_a_template_deleted_here_and_edited_earlier_there_goes() -> None:
    session = Session(Day(date=MONDAY))
    item = session.add_recurring("water the plants", [0], now=MORNING)
    other = _copy(Store.from_session(session))
    other.recurring[0].text, other.recurring[0].modified = "water the cactus", NOON
    session.delete_recurring(item.id, now=EVENING)
    result = _both_ways(Store.from_session(session), other)
    assert result.store.recurring == []


def test_a_drawn_item_leaves_the_other_devices_reserve() -> None:
    session = Session(Day(date=MONDAY))
    item = session.add_to_reserve("fix the bike", today=MONDAY, now=MORNING)
    untouched = _copy(Store.from_session(session))
    session.draw_from_reserve(item.id, now=NOON)
    result = _both_ways(Store.from_session(session), untouched)
    assert result.store.reserve == []
    assert _texts(result.store.day.tasks) == ["fix the bike"]


def test_an_item_back_by_its_source_is_one_item_on_both_devices() -> None:
    session = Session(Day(date=MONDAY))
    item = session.add_to_reserve("fix the bike", today=MONDAY, now=MORNING)
    untouched = _copy(Store.from_session(session))
    task = session.draw_from_reserve(item.id, now=NOON)
    session.rename(task.id, "fix the bikes", now=NOON)
    session.send_to_reserve(task.id, today=MONDAY, now=EVENING)
    result = _both_ways(Store.from_session(session), untouched)
    (back,) = result.store.reserve
    assert (back.id, back.text) == (item.id, "fix the bikes")
    assert result.store.removed == []
    assert result.store.day.tasks == []


def test_an_item_renamed_there_while_drawn_here_is_in_both_places() -> None:
    # docs/adr/0010, known limit of "Removals leave a trace" (rule 1).
    session = Session(Day(date=MONDAY))
    item = session.add_to_reserve("fix the bike", today=MONDAY, now=MORNING)
    other = _copy(Store.from_session(session))
    session.draw_from_reserve(item.id, now=NOON)
    other.reserve[0].text, other.reserve[0].modified = "fix the bikes", EVENING
    result = _both_ways(Store.from_session(session), other)
    assert _texts(result.store.reserve) == ["fix the bikes"]
    assert _texts(result.store.day.tasks) == ["fix the bike"]


# R4 and T8: the order of the lists.


def _items(*names: str, at: datetime = MORNING) -> list[ReserveItem]:
    return [
        ReserveItem(id=name, text=name, created=MONDAY, modified=at) for name in names
    ]


def test_the_list_reordered_last_gives_the_order() -> None:
    reordered = _store(reserve=_items("c", "a", "b"), reserve_order_modified=NOON)
    other = _store(reserve=_items("a", "b", "c", "d"), reserve_order_modified=MORNING)
    result = _both_ways(reordered, other)
    assert _texts(result.store.reserve) == ["c", "a", "b", "d"]
    assert result.store.reserve_order_modified == NOON


def test_items_the_base_order_does_not_know_follow_in_the_others_order() -> None:
    reordered = _store(reserve=_items("b", "a"), reserve_order_modified=NOON)
    other = _store(reserve=_items("a", "e", "b", "d"))
    result = _both_ways(reordered, other)
    assert _texts(result.store.reserve) == ["b", "a", "e", "d"]


def test_an_order_tie_keeps_the_smaller_sequence_of_kept_items() -> None:
    first = _store(reserve=_items("b", "a"))
    second = _store(reserve=_items("a", "b"))
    assert _texts(_both_ways(first, second).store.reserve) == ["a", "b"]


def test_an_order_tie_compares_the_items_kept_not_those_removed() -> None:
    # The decision of step E4 (journal): on all the items, "0" would make
    # the first version the base, and the next merge with the second one
    # would turn the order back.
    first = _store(reserve=_items("0", "b", "a"))
    trace = Trace(id="0", list=TraceList.RESERVE, at=NOON)
    second = _store(reserve=_items("a", "b"), removed=[trace])
    once = _both_ways(first, second).store
    assert _texts(once.reserve) == ["a", "b"]
    assert merge(once, second).store.to_dict() == once.to_dict()


def test_the_templates_always_follow_the_tie_rule() -> None:
    def template(name: str) -> RecurringItem:
        return RecurringItem(id=name, text=name, weekdays=[0], modified=MORNING)

    first = _store(recurring=[template("b"), template("a")])
    second = _store(recurring=[template("a"), template("c")])
    result = _both_ways(first, second)
    assert [item.id for item in result.store.recurring] == ["a", "c", "b"]


def test_the_day_and_tomorrow_follow_their_own_reorder_times() -> None:
    def prepared(name: str) -> PreparedTask:
        return PreparedTask(id=name, text=name, origin=models.Origin.DAY)

    first = _store(
        day=Day(
            date=MONDAY,
            counter=3,
            tasks=[_task("a", 1, MORNING), _task("b", 2, MORNING)],
        ),
        tomorrow=[prepared("p"), prepared("q")],
        tomorrow_order_modified=NOON,
    )
    second = _store(
        day=Day(
            date=MONDAY,
            counter=3,
            tasks=[_task("b", 2, MORNING), _task("a", 1, MORNING)],
            order_modified=NOON,
        ),
        tomorrow=[prepared("q"), prepared("p")],
    )
    result = _both_ways(first, second).store
    assert [task.id for task in result.day.tasks] == ["b", "a"]
    assert [task.id for task in result.tomorrow] == ["p", "q"]
    assert result.day.order_modified == NOON
    assert result.tomorrow_order_modified == NOON


# R5 and T8: the day, its numbers, its lock, its journal.


def test_two_tasks_with_one_number_get_two_numbers() -> None:
    earlier = _task("e", 3, MORNING, text="call the bank")
    later = _task("l", 3, NOON, text="water the plants")
    first = _store(day=Day(date=MONDAY, counter=4, tasks=[earlier]))
    second = _store(day=Day(date=MONDAY, counter=4, tasks=[later]))
    day = _both_ways(first, second).store.day
    numbers = {task.id: task.num for task in day.tasks}
    assert numbers == {"e": 3, "l": 4}
    assert day.counter == 5
    # Renumbering does not date the task.
    assert next(task for task in day.tasks if task.id == "l").modified == NOON


def test_a_number_tie_on_time_goes_by_identifier() -> None:
    first = _store(day=Day(date=MONDAY, counter=2, tasks=[_task("b", 1, NOON)]))
    second = _store(day=Day(date=MONDAY, counter=2, tasks=[_task("a", 1, NOON)]))
    day = _both_ways(first, second).store.day
    assert {task.id: task.num for task in day.tasks} == {"a": 1, "b": 2}


def test_a_number_given_by_a_merge_stays_at_the_next_merge() -> None:
    # The decision of step E4 (journal): the renumbered task has the same
    # time as the version before it; on the canonical JSON alone, the old
    # number would come back, then a third one.
    first = _store(day=Day(date=MONDAY, counter=4, tasks=[_task("e", 3, MORNING)]))
    second = _store(day=Day(date=MONDAY, counter=4, tasks=[_task("l", 3, NOON)]))
    once = _both_ways(first, second).store
    assert merge(once, second).store.to_dict() == once.to_dict()
    assert merge(once, first).store.to_dict() == once.to_dict()


def test_the_counter_is_the_greater_and_above_every_number() -> None:
    first = _store(day=Day(date=MONDAY, counter=7))
    second = _store(day=Day(date=MONDAY, counter=2, tasks=[_task("t", 9, NOON)]))
    assert _both_ways(first, second).store.day.counter == 10


def test_the_lock_changed_last_wins() -> None:
    frozen = _store(day=Day(date=MONDAY, locked=True, locked_modified=NOON))
    unfrozen = _store(day=Day(date=MONDAY, locked=False, locked_modified=EVENING))
    day = _both_ways(frozen, unfrozen).store.day
    assert (day.locked, day.locked_modified) == (False, EVENING)
    later = _store(day=Day(date=MONDAY, locked=True, locked_modified=EVENING))
    assert _both_ways(later, _store()).store.day.locked


def test_a_lock_tie_is_not_frozen_unless_both_are() -> None:
    frozen = _store(day=Day(date=MONDAY, locked=True, locked_modified=NOON))
    unfrozen = _store(day=Day(date=MONDAY, locked=False, locked_modified=NOON))
    assert not _both_ways(frozen, unfrozen).store.day.locked
    assert _both_ways(frozen, _copy(frozen)).store.day.locked


def test_the_journals_unite_by_identifier_and_time() -> None:
    session = Session(Day(date=MONDAY))
    for text in ("call the bank", "water the plants", "fix the bike"):
        session.add(text, now=MORNING)
    first_task, second_task, third_task = session.day.tasks
    other = Session(copy.deepcopy(session.day))
    session.delete(first_task.id, now=EVENING)
    session.delete(second_task.id, now=NOON)
    other.delete(second_task.id, now=NOON)
    other.delete(third_task.id, now=EVENING + ONE_MICROSECOND)
    day = _both_ways(Store.from_session(session), Store.from_session(other)).store.day
    assert [entry.id for entry in day.deletions] == [
        second_task.id,
        first_task.id,
        third_task.id,
    ]
    assert day.tasks == []


def test_two_entries_of_one_deletion_that_differ_keep_one() -> None:
    first = _deleted("t", NOON)
    second = copy.deepcopy(first)
    second.deletions[0].text = "buy bread"
    day = merge_days(first, second)
    assert day == merge_days(second, first)
    # Every other key is equal: "buy bread" sorts before "call".
    assert [entry.text for entry in day.deletions] == ["buy bread"]


def test_the_days_own_traces_merge_like_the_others() -> None:
    task = _task("t", 1, MORNING)
    trace = Trace(id="t", list=TraceList.DAY, at=NOON)
    first = Day(date=MONDAY, counter=2, tasks=[task])
    second = Day(date=MONDAY, counter=2, removed=[trace])
    day = merge_days(first, second)
    assert (day.tasks, day.removed) == ([], [trace])
    renamed = _task("t", 1, EVENING, text="call the bank")
    first.tasks = [renamed]
    day = merge_days(first, second)
    assert (day.tasks, day.removed) == ([renamed], [])


def test_only_two_versions_of_one_day_merge() -> None:
    with pytest.raises(ValueError, match="same day"):
        merge_days(Day(date=MONDAY), Day(date=TUESDAY))


# R7, the data part: two dates, the purge of the traces.


def test_the_older_version_rolls_over_to_the_others_date_first() -> None:
    session = Session(Day(date=MONDAY))
    session.add("call the bank", now=MORNING)
    older = Store.from_session(session)
    newer = _store(day=Day(date=THURSDAY))
    result = _both_ways(older, newer)
    assert result.store.day.date == THURSDAY
    assert result.ended is not None
    assert result.ended.date == MONDAY
    assert _texts(result.ended.tasks) == ["call the bank"]
    # The task went back to the reserve, as at a rollover.
    assert _texts(result.store.reserve) == ["call the bank"]


def test_versions_of_one_date_end_no_day() -> None:
    assert merge(_store(), _store()).ended is None


def test_a_rollover_on_both_devices_and_a_catch_up_agree() -> None:
    # The other device opened Tuesday, then Thursday; this one catches up
    # from Monday at once. A prepared task enters only once (A4).
    session = Session(Day(date=MONDAY))
    session.add_to_tomorrow("call the bank", now=EVENING)
    session.add_recurring("water the plants", [0, 1, 2, 3, 4, 5, 6], now=MORNING)
    here = _copy(Store.from_session(session))
    session.roll_over_to(TUESDAY)
    session.roll_over_to(THURSDAY)
    result = _both_ways(here, Store.from_session(session)).store
    texts = _texts(result.day.tasks) + _texts(result.reserve)
    assert sorted(texts) == ["call the bank", "water the plants"]
    assert result.tomorrow == []


def test_old_traces_are_purged_from_the_days_date() -> None:
    day = date(2026, 12, 31)
    kept = Trace(id="k", list=TraceList.RESERVE, at=datetime(2026, 12, 1, tzinfo=UTC))
    gone = Trace(
        id="g", list=TraceList.TOMORROW, at=datetime(2026, 11, 30, 23, 59, tzinfo=UTC)
    )
    assert purged([kept, gone], day) == [kept]
    old_day = Day(date=day, removed=[Trace(id="d", list=TraceList.DAY, at=EPOCH)])
    result = _both_ways(_store(day=old_day, removed=[kept]), _store(day=Day(date=day)))
    assert result.store.removed == [kept]
    # A day's own traces leave with its archive, never purged here.
    assert len(result.store.day.removed) == 1
    later = _store(day=Day(date=day + timedelta(days=1)), removed=[kept])
    assert _both_ways(later, later).store.removed == []


# T1, T2, T3: random gestures from one file on two devices.

# The ValueErrors of Session that refuse a gesture on a task.
_REFUSED = re.compile(
    r"is already struck|is not struck|cannot (go back|move)"
    r"|has no date|cannot skip that day|does not skip that day"
)
TEXTS = ("call the bank", "water the plants", "fix the bike", "buy bread", "read")


class _Device:
    """A Session driven by random gestures, with its own clock."""

    def __init__(self, store: Store, rng: random.Random, now: datetime) -> None:
        self.session = _copy(store).into_session()
        self.rng = rng
        self.now = now

    def store(self) -> Store:
        return _copy(Store.from_session(self.session))

    def receive(self, store: Store) -> None:
        self.session = _copy(store).into_session()

    def act(self, count: int) -> None:
        for _ in range(count):
            # Whole minutes from the same start: the two devices often
            # share a time, which the tie-breaks must handle.
            self.now += timedelta(minutes=self.rng.randint(1, 3))
            gesture = self.rng.choice(_GESTURES)
            # A gesture refused, as the interface would refuse it, or with
            # nothing to act on, changes nothing. Any other error fails.
            try:
                gesture(self)
            except ValueError as error:
                if not _REFUSED.search(str(error)):
                    raise
            except (LockedError, IndexError):
                pass

    def text(self) -> str:
        return self.rng.choice(TEXTS)

    def pick(self, items: list[object]) -> str:
        return self.rng.choice(items).id  # type: ignore[attr-defined]


def _roll_over(device: _Device) -> None:
    if device.rng.random() < 0.3:
        session = device.session
        session.roll_over_to(session.day.date + timedelta(days=1))


def _reorder(device: _Device, items: list[object], move: Callable[..., None]) -> None:
    target = device.rng.choice([*items, None])
    move(device.pick(items), getattr(target, "id", None), now=device.now)


_GESTURES: list[Callable[[_Device], None]] = [
    lambda d: d.session.add(d.text(), now=d.now),
    lambda d: d.session.add_struck(d.text(), now=d.now),
    lambda d: d.session.strike(d.pick(d.session.day.tasks), now=d.now),
    lambda d: d.session.unstrike(d.pick(d.session.day.tasks), now=d.now),
    lambda d: d.session.rename(d.pick(d.session.day.tasks), d.text(), now=d.now),
    lambda d: d.session.set_priority(
        d.pick(d.session.day.tasks), priority=d.rng.random() < 0.5, now=d.now
    ),
    lambda d: d.session.delete(d.pick(d.session.day.tasks), now=d.now),
    lambda d: d.session.undo_deletion(d.pick(d.session.day.deletions), now=d.now),
    lambda d: _reorder(d, d.session.day.tasks, d.session.move_before),
    lambda d: d.session.lock(now=d.now),
    lambda d: d.session.unlock(now=d.now),
    lambda d: d.session.add_to_reserve(d.text(), today=d.session.day.date, now=d.now),
    lambda d: d.session.rename_reserve(d.pick(d.session.reserve), d.text(), now=d.now),
    lambda d: d.session.set_reserve_priority(
        d.pick(d.session.reserve), priority=True, now=d.now
    ),
    lambda d: d.session.delete_from_reserve(d.pick(d.session.reserve), now=d.now),
    lambda d: _reorder(d, d.session.reserve, d.session.move_reserve_before),
    lambda d: d.session.draw_from_reserve(d.pick(d.session.reserve), now=d.now),
    lambda d: d.session.send_to_reserve(
        d.pick(d.session.day.tasks), today=d.session.day.date, now=d.now
    ),
    lambda d: d.session.add_to_tomorrow(d.text(), now=d.now),
    lambda d: d.session.rename_tomorrow(
        d.pick(d.session.tomorrow), d.text(), now=d.now
    ),
    lambda d: d.session.set_tomorrow_priority(
        d.pick(d.session.tomorrow), priority=True, now=d.now
    ),
    lambda d: d.session.delete_from_tomorrow(d.pick(d.session.tomorrow), now=d.now),
    lambda d: _reorder(d, d.session.tomorrow, d.session.move_tomorrow_before),
    lambda d: d.session.move_to_tomorrow(d.pick(d.session.day.tasks), now=d.now),
    lambda d: d.session.move_reserve_to_tomorrow(d.pick(d.session.reserve), now=d.now),
    lambda d: d.session.move_to_today(d.pick(d.session.tomorrow), now=d.now),
    lambda d: d.session.send_tomorrow_to_reserve(
        d.pick(d.session.tomorrow), today=d.session.day.date, now=d.now
    ),
    lambda d: d.session.add_recurring(
        d.text(), d.rng.sample(range(7), d.rng.randint(1, 7)), now=d.now
    ),
    lambda d: d.session.edit_recurring(
        d.pick(d.session.recurring), text=d.text(), now=d.now
    ),
    lambda d: d.session.delete_recurring(d.pick(d.session.recurring), now=d.now),
    _roll_over,
    # Format 6 (docs/adr/0012): a date on a reserve item, and the monthly,
    # skipped and paused templates.
    lambda d: d.session.schedule_reserve(
        d.pick(d.session.reserve),
        d.session.day.date + timedelta(days=d.rng.randint(1, 2)),
        today=d.session.day.date,
        now=d.now,
    ),
    lambda d: d.session.unschedule_reserve(d.pick(d.session.reserve), now=d.now),
    lambda d: d.session.add_recurring(
        d.text(),
        [],
        cadence=Cadence.MONTHLY,
        month_day=(d.session.day.date + timedelta(days=d.rng.randint(1, 2))).day,
        now=d.now,
    ),
    lambda d: d.session.edit_recurring(
        d.pick(d.session.recurring), paused=d.rng.random() < 0.5, now=d.now
    ),
    lambda d: d.session.skip_recurring(
        d.pick(d.session.recurring),
        d.session.day.date + timedelta(days=1),
        today=d.session.day.date,
        now=d.now,
    ),
    lambda d: d.session.restore_recurring(
        d.pick(d.session.recurring), d.session.day.date + timedelta(days=1), now=d.now
    ),
]


@pytest.fixture
def seeded_ids(monkeypatch: pytest.MonkeyPatch) -> Callable[[int], None]:
    """Make the identifiers of new items depend on a seed, for repeatable runs."""

    def seed(value: int) -> None:
        ids = random.Random(value)  # noqa: S311 (repeatable test data)
        monkeypatch.setattr(models, "uuid4", lambda: UUID(int=ids.getrandbits(128)))

    return seed


def _two_devices(seed: int) -> tuple[_Device, _Device, Store]:
    """Two devices from one random file, each after its own gestures."""
    rng = random.Random(seed)  # noqa: S311 (repeatable test data)
    start = datetime(2026, 12, 7, 7, 0, tzinfo=UTC)
    shared = _Device(Store(day=Day(date=MONDAY)), rng, start)
    shared.act(rng.randint(0, 40))
    base = shared.store()
    first = _Device(base, rng, shared.now)
    # The second device's clock is often behind the first's, by minutes,
    # hours or more than a day: a gesture made there can be dated before
    # what it changes (docs/adr/0012).
    skew = rng.choice(
        [timedelta(0), timedelta(minutes=7), timedelta(hours=5), timedelta(hours=30)]
    )
    second = _Device(base, rng, shared.now - skew)
    first.act(rng.randint(0, 30))
    second.act(rng.randint(0, 30))
    return first, second, base


SEEDS = range(60)


@pytest.mark.parametrize("seed", SEEDS)
def test_t1_the_merge_is_symmetric(seed: int, seeded_ids) -> None:
    seeded_ids(seed)
    first, second, _ = _two_devices(seed)
    _both_ways(first.store(), second.store())


@pytest.mark.parametrize("seed", SEEDS)
def test_t2_the_merge_is_idempotent(seed: int, seeded_ids) -> None:
    seeded_ids(seed)
    first, second, _ = _two_devices(seed)
    a, b = first.store(), second.store()
    assert merge(a, a).store.to_dict() == a.to_dict()
    once = merge(a, b)
    assert merge(once.store, b).store.to_dict() == once.store.to_dict()
    assert merge(once.store, a).store.to_dict() == once.store.to_dict()


@pytest.mark.parametrize("seed", SEEDS)
def test_t3_two_devices_converge_after_a_round_trip(seed: int, seeded_ids) -> None:
    seeded_ids(seed)
    first, second, _ = _two_devices(seed)
    for _ in range(4):
        # The first device reads the second's file and writes the merge;
        # the second reads that back.
        written = merge(first.store(), second.store()).store
        read_back = merge(second.store(), written).store
        assert read_back.to_dict() == written.to_dict()
        first.receive(written)
        second.receive(read_back)
        first.act(first.rng.randint(0, 15))
        second.act(second.rng.randint(0, 15))
        # T2 again, on what gestures make of merged data.
        for device in (first, second):
            state = device.store()
            assert merge(state, state).store.to_dict() == state.to_dict()


def test_the_random_devices_reach_every_list(seeded_ids) -> None:
    # A guard on the generator: the properties above mean something only
    # if the random files hold all the kinds of items and traces.
    seen: set[str] = set()
    for seed in SEEDS:
        seeded_ids(seed)
        first, second, _ = _two_devices(seed)
        for store in (first.store(), second.store()):
            day = store.day
            seen |= {"tasks"} if day.tasks else set()
            seen |= {"deletions"} if day.deletions else set()
            seen |= {"day traces"} if day.removed else set()
            seen |= {"reserve"} if store.reserve else set()
            seen |= {"tomorrow"} if store.tomorrow else set()
            seen |= {"recurring"} if store.recurring else set()
            seen |= {f"{trace.list.value} traces" for trace in store.removed}
            seen |= {"rolled over"} if day.date > MONDAY else set()
            seen |= {"locked"} if day.locked else set()
            # Format 6 (docs/adr/0012).
            seen |= {"scheduled"} if any(i.scheduled for i in store.reserve) else set()
            seen |= {"monthly"} if any(t.month_day for t in store.recurring) else set()
            seen |= {"skipped"} if any(t.skipped for t in store.recurring) else set()
            seen |= {"paused"} if any(t.paused for t in store.recurring) else set()
            seen |= (
                {"scheduled tasks"}
                if any(
                    task.source is not None
                    and task.id == scheduled_task_id(day.date, task.source.id)
                    for task in day.tasks
                )
                else set()
            )
    assert seen == {
        "tasks",
        "deletions",
        "day traces",
        "reserve",
        "tomorrow",
        "recurring",
        "reserve traces",
        "tomorrow traces",
        "recurring traces",
        "rolled over",
        "locked",
        "scheduled",
        "monthly",
        "skipped",
        "paused",
        "scheduled tasks",
    }


def test_the_merge_module_reads_no_clock() -> None:
    # Rule 2: the result depends on the data only.
    source = inspect.getsource(merge_module)
    assert "now(" not in source
    assert "today(" not in source


# R11: what the technical log counts.


def test_changes_counts_each_kind_of_change_by_item() -> None:
    before = _store(
        day=Day(
            date=MONDAY,
            counter=6,
            tasks=[
                _task("a", 1, MORNING),
                _task("b", 2, MORNING),
                _task("c", 3, MORNING),
                _task("e", 5, MORNING),
            ],
        ),
        reserve=[ReserveItem(id="r", text="fix", created=MONDAY, modified=MORNING)],
    )
    after = _store(
        day=Day(
            date=MONDAY,
            counter=8,
            tasks=[
                _task("b", 6, MORNING),
                _task("c", 3, NOON, text="call back"),
                _task("e", 7, NOON, text="call later"),
                _task("d", 4, NOON),
            ],
        )
    )

    assert changes(before, after) == Changes(
        added=1, removed=2, replaced=2, renumbered=1
    )


def test_the_random_merges_make_scheduled_tasks_give_way(seeded_ids) -> None:
    # The same guard for the one rule that reads two lists (docs/adr/0012):
    # the properties above cover it only if some merge applies it.
    applied = 0
    for seed in SEEDS:
        seeded_ids(seed)
        first, second, _ = _two_devices(seed)
        a, b = first.store(), second.store()
        merged = merge(a, b).store
        kept = {task.id for task in merged.day.tasks}
        for store in (a, b):
            if store.day.date != merged.day.date:
                continue
            applied += sum(
                task.id not in kept
                and any(trace.id == task.id for trace in merged.day.removed)
                and not any(trace.id == task.id for trace in a.day.removed)
                and not any(trace.id == task.id for trace in b.day.removed)
                for task in store.day.tasks
                if task.source is not None
                and task.id == scheduled_task_id(store.day.date, task.source.id)
            )
    assert applied > 0
