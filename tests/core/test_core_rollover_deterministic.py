# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs

"""The deterministic day rollover (docs/adr/0010, CADRAGE-FUSION.md R6, A1 to A4).

Two devices rolling the same data over to the same date get the same
items, whatever the moment and the clock: the merge then recognises them.
T5, T12 and the rollover part of T6 of the scoping sheet.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta, timezone
from uuid import UUID, uuid5
from zoneinfo import ZoneInfo

import pytest

from rature.core.models import (
    EPOCH,
    RecurringItem,
    ReserveItem,
    Task,
    Trace,
    TraceList,
    newest,
)
from rature.core.session import Day, Session, reference_date
from rature.core.storage import Store

PARIS = timezone(timedelta(hours=1))
PARIS_TZ = ZoneInfo("Europe/Paris")
MONDAY = date(2026, 12, 7)
TUESDAY = date(2026, 12, 8)
THURSDAY = date(2026, 12, 10)
MORNING = datetime(2026, 12, 7, 9, 0, tzinfo=PARIS)
NOON = datetime(2026, 12, 7, 12, 0, tzinfo=PARIS)
EVENING = datetime(2026, 12, 7, 21, 0, tzinfo=PARIS)
ONE_MICROSECOND = timedelta(microseconds=1)

# Copied from session.py on purpose: a test that recomputed it from the
# code would not notice the namespace changing.
NAMESPACE = UUID("8ada4776-5e56-4a74-a129-17dc8a144a57")


def _utc(moment: datetime) -> datetime:
    return moment.astimezone(UTC)


def _reserve_id(ending: date, task_id: str) -> str:
    return str(uuid5(NAMESPACE, f"{ending.isoformat()}:reserve:{task_id}"))


def _recurring_id(opening: date, template_id: str) -> str:
    return str(uuid5(NAMESPACE, f"{opening.isoformat()}:recurring:{template_id}"))


def _reserve_traces(session: Session) -> dict[str, datetime]:
    return {trace.id: trace.at for trace in session.removed if trace.list == "reserve"}


def _a_full_monday() -> Session:
    """A Monday that exercises every step of the rollover."""
    session = Session(Day(date=MONDAY))
    session.add_recurring("water the plants", list(range(7)), now=MORNING)
    session.inject_recurring(MONDAY)
    for text in ["fix the bike", "call the plumber", "sort the mail", "pay rent"]:
        session.add_to_reserve(text, today=MONDAY, now=MORNING)
    bike, plumber, mail, rent = session.reserve
    session.draw_from_reserve(bike.id, now=MORNING)
    struck_draw = session.draw_from_reserve(plumber.id, now=MORNING)
    session.strike(struck_draw.id, now=NOON)
    sent_draw = session.draw_from_reserve(mail.id, now=MORNING)
    session.send_to_reserve(sent_draw.id, today=MONDAY, now=NOON)
    prepared_draw = session.draw_from_reserve(rent.id, now=MORNING)
    session.move_to_tomorrow(prepared_draw.id, now=NOON)
    session.add("buy bread", now=MORNING)
    struck = session.add("answer the email", now=MORNING)
    session.strike(struck.id, now=EVENING)
    deleted = session.add("book a table", now=MORNING)
    session.delete(deleted.id, now=EVENING)
    sent = session.add("tidy the desk", now=MORNING)
    session.send_to_reserve(sent.id, today=MONDAY, now=NOON)
    duplicate = session.add("Fix the bike ", now=MORNING)
    session.set_priority(duplicate.id, priority=True, now=NOON)
    prepared = session.add_to_tomorrow("plan the week", now=NOON)
    gone = session.add_to_tomorrow("cancelled plan", now=MORNING)
    session.delete_from_tomorrow(gone.id, now=NOON)
    session.set_tomorrow_priority(prepared.id, priority=True, now=EVENING)
    return session


def _copy(session: Session) -> Session:
    return Store.from_dict(Store.from_session(session).to_dict()).into_session()


def _as_dict(session: Session) -> dict:
    return Store.from_session(session).to_dict()


# T5: two devices roll the same day over the same data.


@pytest.mark.parametrize(
    "later",
    [
        datetime(2026, 12, 8, 4, 0, tzinfo=PARIS),
        datetime(2026, 12, 8, 23, 59, tzinfo=PARIS),
        datetime(2026, 12, 9, 3, 59, tzinfo=timezone(timedelta(hours=-5))),
    ],
)
def test_two_devices_rolling_the_same_day_get_the_same_data(later: datetime) -> None:
    shared = _a_full_monday()
    laptop, desktop = _copy(shared), _copy(shared)

    laptop_old = laptop.roll_over(datetime(2026, 12, 8, 9, 0, tzinfo=PARIS))
    desktop_old = desktop.roll_over(later)

    assert desktop.day.date == laptop.day.date == TUESDAY
    assert _as_dict(laptop) == _as_dict(desktop)
    assert laptop_old.to_dict() == desktop_old.to_dict()


def test_rolling_over_through_an_intermediate_date_gives_the_same_items() -> None:
    # CADRAGE-FUSION.md A2: the ending date names the reserve items, the
    # opening date the recurring tasks.
    data = Session(Day(date=MONDAY))
    data.add_recurring("water the plants", list(range(7)), now=MORNING)
    data.add("buy bread", now=MORNING)
    data.add_to_reserve("fix the bike", today=MONDAY, now=MORNING)
    item = data.reserve[0]
    data.draw_from_reserve(item.id, now=NOON)
    step_by_step, at_once = _copy(data), _copy(data)

    step_by_step.roll_over_to(TUESDAY)
    step_by_step.roll_over_to(THURSDAY)
    at_once.roll_over_to(THURSDAY)

    def items(session: Session) -> list[tuple[str, str, datetime]]:
        return [(item.id, item.text, item.modified) for item in session.reserve]

    assert items(step_by_step) == items(at_once)
    assert step_by_step.day.to_dict() == at_once.day.to_dict()
    assert step_by_step.removed == at_once.removed
    # Only the creation date of a new reserve item tells them apart: the
    # date of the day that opened (SPECIFICATION.md §2.5, step 3). The
    # merge settles it by its tie-break.
    assert [item.created for item in at_once.reserve] == [MONDAY, THURSDAY]
    assert [item.created for item in step_by_step.reserve] == [MONDAY, TUESDAY]


def test_the_rollover_reads_no_clock() -> None:
    session = _a_full_monday()
    before = _copy(session)
    session.roll_over_to(TUESDAY)
    before.roll_over(datetime(2026, 12, 8, 17, 30, tzinfo=PARIS))
    assert _as_dict(session) == _as_dict(before)


def test_roll_over_to_only_moves_forward() -> None:
    session = Session(Day(date=TUESDAY))
    with pytest.raises(ValueError, match="forward"):
        session.roll_over_to(TUESDAY)
    with pytest.raises(ValueError, match="forward"):
        session.roll_over_to(MONDAY)


# The identifiers the rollover derives.


def test_the_namespace_never_changes() -> None:
    session = Session(Day(date=MONDAY))
    session.recurring = [RecurringItem(id="template", text="x", weekdays=[0])]
    (task,) = session.inject_recurring(MONDAY)
    assert task.id == "a66f4cdd-ccaf-50c4-8218-d498bd67db41"
    assert task.id == _recurring_id(MONDAY, "template")


def test_a_recurring_task_is_named_by_its_template_and_the_opening_date() -> None:
    session = Session(Day(date=MONDAY))
    template = session.add_recurring("water the plants", list(range(7)), now=MORNING)
    session.roll_over_to(TUESDAY)
    (task,) = session.day.tasks
    assert task.id == _recurring_id(TUESDAY, template.id)
    assert task.modified == _utc(MORNING)


def test_a_day_task_becomes_a_reserve_item_named_by_the_ending_date() -> None:
    session = Session(Day(date=MONDAY))
    task = session.add("buy bread", now=MORNING)
    session.rename(task.id, "buy rye bread", now=NOON)
    session.roll_over_to(THURSDAY)
    (item,) = session.reserve
    assert item.id == _reserve_id(MONDAY, task.id)
    assert item.modified == _utc(NOON)
    assert item.created == THURSDAY


# Derived traces (R6, A1).


def test_a_struck_task_traces_the_item_it_would_have_become() -> None:
    session = Session(Day(date=MONDAY))
    task = session.add("answer the email", now=MORNING)
    session.strike(task.id, now=EVENING)
    session.roll_over_to(TUESDAY)
    assert _reserve_traces(session) == {_reserve_id(MONDAY, task.id): _utc(EVENING)}
    assert session.reserve == []


def test_a_struck_drawn_task_traces_its_source() -> None:
    session = Session(Day(date=MONDAY))
    item = session.add_to_reserve("call the plumber", today=MONDAY, now=MORNING)
    task = session.draw_from_reserve(item.id, now=MORNING)
    session.strike(task.id, now=EVENING)
    session.roll_over_to(TUESDAY)
    # The draw left a trace at MORNING; the strike is later and wins.
    assert _reserve_traces(session) == {item.id: _utc(EVENING)}


def test_a_deleted_task_traces_at_its_deletion() -> None:
    session = Session(Day(date=MONDAY))
    task = session.add("book a table", now=MORNING)
    session.delete(task.id, now=EVENING)
    session.roll_over_to(TUESDAY)
    assert _reserve_traces(session) == {_reserve_id(MONDAY, task.id): _utc(EVENING)}


def test_a_recurring_task_leaves_no_derived_trace() -> None:
    session = Session(Day(date=MONDAY))
    session.add_recurring("water the plants", list(range(7)), now=MORNING)
    session.add_recurring("feed the cat", list(range(7)), now=MORNING)
    struck, deleted = session.inject_recurring(MONDAY)
    session.strike(struck.id, now=NOON)
    session.delete(deleted.id, now=NOON)
    session.roll_over_to(TUESDAY)
    assert _reserve_traces(session) == {}


def test_a_drawn_task_sent_back_by_hand_keeps_its_item() -> None:
    # The case that blocked E3 (CADRAGE-FUSION.md A1): the item given back
    # by hand is already in the reserve, as recent as the trace.
    session = Session(Day(date=MONDAY))
    item = session.add_to_reserve("sort the mail", today=MONDAY, now=MORNING)
    task = session.draw_from_reserve(item.id, now=MORNING)
    session.send_to_reserve(task.id, today=MONDAY, now=NOON)
    session.roll_over_to(TUESDAY)
    assert [kept.id for kept in session.reserve] == [item.id]
    assert item.id not in _reserve_traces(session)


def test_a_day_task_sent_back_by_hand_traces_its_derived_item_only() -> None:
    session = Session(Day(date=MONDAY))
    task = session.add("tidy the desk", now=MORNING)
    returned = session.send_to_reserve(task.id, today=MONDAY, now=NOON)
    session.roll_over_to(TUESDAY)
    assert [kept.id for kept in session.reserve] == [returned.id]
    assert _reserve_traces(session) == {_reserve_id(MONDAY, task.id): _utc(NOON)}


def test_a_drawn_task_moved_to_tomorrow_traces_its_source() -> None:
    # Its day trace does not say where it came from: Tomorrow does.
    session = Session(Day(date=MONDAY))
    item = session.add_to_reserve("pay rent", today=MONDAY, now=MORNING)
    task = session.draw_from_reserve(item.id, now=MORNING)
    session.move_to_tomorrow(task.id, now=NOON)
    session.roll_over_to(TUESDAY)
    assert _reserve_traces(session)[item.id] == _utc(NOON)
    assert [entered.id for entered in session.day.tasks] == [task.id]


def test_a_derived_trace_removes_an_older_item_still_in_the_reserve() -> None:
    # Only a merge can leave such an item: removing it at once is what the
    # merge would do, so that merging a version with itself changes nothing.
    item_id = _reserve_id(MONDAY, "t1")
    session = Session(Day(date=MONDAY))
    session.add_to_reserve("answer the email", today=MONDAY, now=MORNING)
    session.reserve[0].id = item_id
    task = session.add("answer the email", now=MORNING)
    task.id = "t1"
    session.strike(task.id, now=EVENING)
    session.roll_over_to(TUESDAY)
    assert session.reserve == []
    assert _reserve_traces(session) == {item_id: _utc(EVENING)}


def test_no_derived_trace_on_an_item_back_in_the_reserve_and_more_recent() -> None:
    # CADRAGE-FUSION.md A1, read on the data only: the item is there, as
    # recent as the trace would be, so it was given back.
    session = Session(Day(date=MONDAY))
    item = session.add_to_reserve("call the plumber", today=MONDAY, now=MORNING)
    task = session.draw_from_reserve(item.id, now=MORNING)
    session.strike(task.id, now=NOON)
    # What a merge with a device that renamed the item in the evening
    # leaves: the item back, more recent than the strike, and no draw
    # trace, which the item outlives.
    session.reserve.append(item)
    session.removed.clear()
    session.rename_reserve(item.id, "call the electrician", now=EVENING)
    session.roll_over_to(TUESDAY)
    assert [kept.id for kept in session.reserve] == [item.id]
    assert _reserve_traces(session) == {}


def test_no_derived_trace_on_an_item_back_as_recent_as_the_trace() -> None:
    # A1 says "at least equal": a tie keeps the item.
    session = Session(Day(date=MONDAY))
    item = session.add_to_reserve("call the plumber", today=MONDAY, now=MORNING)
    task = session.draw_from_reserve(item.id, now=MORNING)
    session.strike(task.id, now=NOON)
    session.reserve.append(item)
    session.removed.clear()
    item.modified = _utc(NOON)
    session.roll_over_to(TUESDAY)
    assert [kept.id for kept in session.reserve] == [item.id]
    assert _reserve_traces(session) == {}


def test_a_derived_trace_keeps_the_latest_time() -> None:
    session = Session(
        Day(date=MONDAY),
        removed=[
            Trace(id=_reserve_id(MONDAY, "t1"), list=TraceList.RESERVE, at=EVENING)
        ],
    )
    task = session.add("answer the email", now=MORNING)
    task.id = "t1"
    session.strike(task.id, now=NOON)
    session.roll_over_to(TUESDAY)
    assert _reserve_traces(session) == {_reserve_id(MONDAY, "t1"): _utc(EVENING)}


# T6, the rollover part: the more up-to-date previous day wins.


def test_a_task_struck_late_removes_what_the_other_device_gives_back() -> None:
    shared = Session(Day(date=MONDAY))
    shared.add("answer the email", now=MORNING)
    item = shared.add_to_reserve("call the plumber", today=MONDAY, now=MORNING)
    shared.draw_from_reserve(item.id, now=MORNING)
    late, stale = _copy(shared), _copy(shared)
    for task in late.day.tasks:
        late.strike(task.id, now=EVENING)

    late.roll_over_to(TUESDAY)
    stale.roll_over_to(TUESDAY)

    traces = _reserve_traces(late)
    assert {item.id for item in stale.reserve} == set(traces)
    for given_back in stale.reserve:
        assert traces[given_back.id] >= given_back.modified


# Times with no source (A3).


def test_the_new_day_has_no_order_or_freeze_time() -> None:
    session = Session(Day(date=MONDAY))
    first = session.add("first", now=MORNING)
    session.add("second", now=MORNING)
    session.move_before(first.id, None, now=NOON)
    session.lock(now=NOON)
    session.roll_over_to(TUESDAY)
    assert session.day.order_modified == EPOCH
    assert session.day.locked_modified == EPOCH


def test_a_duplicate_hands_its_priority_with_the_later_time() -> None:
    session = Session(Day(date=MONDAY))
    item = session.add_to_reserve("fix the bike", today=MONDAY, now=MORNING)
    task = session.add("Fix the bike", now=MORNING)
    session.set_priority(task.id, priority=True, now=EVENING)
    session.roll_over_to(TUESDAY)
    assert session.reserve == [item]
    assert item.priority
    assert item.modified == _utc(EVENING)


def test_a_duplicate_without_priority_changes_nothing() -> None:
    session = Session(Day(date=MONDAY))
    item = session.add_to_reserve("fix the bike", today=MONDAY, now=MORNING)
    session.add("Fix the bike", now=EVENING)
    session.roll_over_to(TUESDAY)
    assert session.reserve == [item]
    assert not item.priority
    assert item.modified == _utc(MORNING)


def test_a_duplicate_does_not_date_an_item_that_already_has_priority() -> None:
    # Nothing changes, so nothing is dated: a later date would win over a
    # rename made on the other device.
    session = Session(Day(date=MONDAY))
    item = session.add_to_reserve("fix the bike", today=MONDAY, now=MORNING)
    session.set_reserve_priority(item.id, priority=True, now=MORNING)
    task = session.add("Fix the bike", now=MORNING)
    session.set_priority(task.id, priority=True, now=EVENING)
    session.roll_over_to(TUESDAY)
    assert item.priority
    assert item.modified == _utc(MORNING)


def test_a_duplicate_keeps_the_item_time_when_it_is_later() -> None:
    session = Session(Day(date=MONDAY))
    task = session.add("fix the bike", now=MORNING)
    session.set_priority(task.id, priority=True, now=MORNING)
    item = session.add_to_reserve("fix the bike", today=MONDAY, now=EVENING)
    session.roll_over_to(TUESDAY)
    assert item.modified == _utc(EVENING)


# Tomorrow (A4).


def test_tomorrow_enters_the_day_dated_by_each_prepared_task() -> None:
    session = Session(Day(date=MONDAY))
    prepared = session.add_to_tomorrow("plan the week", now=NOON)
    session.roll_over_to(TUESDAY)
    (task,) = session.day.tasks
    assert (task.id, task.modified) == (prepared.id, _utc(NOON))
    assert session.removed == [Trace(id=prepared.id, list=TraceList.TOMORROW, at=NOON)]
    assert session.day.removed == []


def test_a_trace_of_tomorrow_becomes_a_trace_of_the_new_day() -> None:
    session = Session(Day(date=MONDAY))
    gone = session.add_to_tomorrow("cancelled plan", now=MORNING)
    session.delete_from_tomorrow(gone.id, now=NOON)
    session.roll_over_to(TUESDAY)
    assert session.day.removed == [Trace(id=gone.id, list=TraceList.DAY, at=NOON)]
    assert session.day.tasks == []


def test_the_other_devices_prepared_task_meets_that_trace() -> None:
    shared = Session(Day(date=MONDAY))
    prepared = shared.add_to_tomorrow("cancelled plan", now=MORNING)
    here, there = _copy(shared), _copy(shared)
    here.delete_from_tomorrow(prepared.id, now=NOON)

    here.roll_over_to(TUESDAY)
    there.roll_over_to(TUESDAY)

    (entered,) = there.day.tasks
    (trace,) = here.day.removed
    assert entered.id == trace.id
    assert trace.at >= entered.modified


def test_a_trace_of_tomorrow_is_handed_on_three_times_at_most() -> None:
    # Handing it on at every rollover would add a new derived reserve trace
    # every day for each trace of Tomorrow, for its 30 days.
    session = Session(Day(date=MONDAY))
    gone = session.add_to_tomorrow("cancelled plan", now=MORNING)
    session.delete_from_tomorrow(gone.id, now=NOON)
    handed_on = []
    for day in range(8, 13):
        session.roll_over_to(date(2026, 12, day))
        handed_on.append(bool(session.day.removed))
    assert handed_on == [True, True, True, False, False]
    assert len(_reserve_traces(session)) == 3


def test_a_trace_of_tomorrow_reaches_a_day_two_rollovers_later() -> None:
    # The other device may roll over straight from Monday to Wednesday,
    # where the prepared task enters: Wednesday must carry the trace too.
    session = Session(Day(date=MONDAY))
    gone = session.add_to_tomorrow("cancelled plan", now=MORNING)
    session.delete_from_tomorrow(gone.id, now=NOON)
    session.roll_over_to(TUESDAY)
    session.roll_over_to(date(2026, 12, 9))
    assert session.day.removed == [Trace(id=gone.id, list=TraceList.DAY, at=NOON)]


def test_a_trace_of_tomorrow_merged_in_later_is_handed_on() -> None:
    # Set on the ending day, it arrived after that day's own rollover.
    session = Session(Day(date=TUESDAY))
    late = Trace(id="prepared", list=TraceList.TOMORROW, at=NOON)
    session.removed.append(late)
    session.roll_over_to(date(2026, 12, 9))
    assert session.day.removed == [Trace(id="prepared", list=TraceList.DAY, at=NOON)]


# One version per identifier: after a merge, the item a task returns to
# can already be in the reserve, or two tasks can share a source.


def _drawn_on_both_devices() -> Session:
    shared = Session(Day(date=MONDAY))
    item = shared.add_to_reserve("fix the bike", today=MONDAY, now=MORNING)
    shared.draw_from_reserve(item.id, now=NOON)
    other = Task.from_dict(shared.day.tasks[0].to_dict())
    other.id, other.num, other.text = "other", 2, "fix the bike tyre"
    other.modified = _utc(EVENING)
    shared.day.tasks.append(other)
    return shared


def test_two_tasks_from_one_source_give_back_one_item() -> None:
    session = _drawn_on_both_devices()
    session.roll_over_to(TUESDAY)
    (item,) = session.reserve
    assert (item.text, item.modified) == ("fix the bike tyre", _utc(EVENING))


def test_a_task_returns_to_an_item_already_back_in_the_reserve() -> None:
    session = Session(Day(date=MONDAY))
    item = session.add_to_reserve("fix the bike", today=MONDAY, now=MORNING)
    task = session.draw_from_reserve(item.id, now=MORNING)
    # The other device renamed the item in the evening, after the draw.
    renamed = ReserveItem(
        id=item.id, text="fix the bikes", created=MONDAY, modified=EVENING
    )
    session.reserve.append(renamed)
    session.roll_over_to(TUESDAY)
    assert session.reserve == [renamed]
    assert task.modified < renamed.modified


def test_a_task_sent_back_to_an_item_already_in_the_reserve() -> None:
    session = Session(Day(date=MONDAY))
    item = session.add_to_reserve("fix the bike", today=MONDAY, now=MORNING)
    task = session.draw_from_reserve(item.id, now=MORNING)
    session.reserve.append(
        ReserveItem(id=item.id, text="fix the bikes", created=MONDAY, modified=NOON)
    )
    returned = session.send_to_reserve(task.id, today=MONDAY, now=EVENING)
    assert session.reserve == [returned]
    assert returned.text == "fix the bike"


def test_a_task_moved_to_tomorrow_where_a_version_already_waits() -> None:
    # A merge left the task in the day and in Tomorrow (docs/adr/0010,
    # known limit of "Removals leave a trace"): moving it makes one task.
    session = Session(Day(date=MONDAY))
    task = session.add("call the bank", now=MORNING)
    session.move_to_tomorrow(task.id, now=NOON)
    session.day.tasks.append(Task.from_dict(task.to_dict()))
    prepared = session.move_to_tomorrow(task.id, now=EVENING)
    assert session.tomorrow == [prepared]
    assert prepared.modified == _utc(EVENING)
    assert session.day.tasks == []


def test_a_task_moved_to_today_where_a_version_already_is() -> None:
    session = Session(Day(date=MONDAY))
    task = session.add("call the bank", now=MORNING)
    session.move_to_tomorrow(task.id, now=NOON)
    stale = Task.from_dict(task.to_dict())
    session.day.tasks.append(stale)
    entered = session.move_to_today(task.id, now=EVENING)
    assert session.day.tasks == [entered]
    assert (entered.num, entered.modified) == (2, _utc(EVENING))
    # The number the stale version held is not given again (§2.4).
    assert session.day.counter == 3


def test_a_version_waiting_in_tomorrow_and_more_recent_is_kept() -> None:
    # This device's clock is behind the other's: the version already in
    # Tomorrow is the more recent, and stays.
    session = Session(Day(date=MONDAY))
    task = session.add("call the bank", now=MORNING)
    waiting = session.move_to_tomorrow(task.id, now=EVENING)
    session.day.tasks.append(Task.from_dict(task.to_dict()))
    kept = session.move_to_tomorrow(task.id, now=NOON)
    assert kept is waiting
    assert session.tomorrow == [waiting]


def test_a_version_in_the_day_and_more_recent_is_kept() -> None:
    session = Session(Day(date=MONDAY))
    task = session.add("call the bank", now=MORNING)
    session.move_to_tomorrow(task.id, now=NOON)
    renamed = Task.from_dict(task.to_dict())
    renamed.text, renamed.modified = "call the bank again", _utc(EVENING)
    session.day.tasks.append(renamed)
    kept = session.move_to_today(task.id, now=NOON + ONE_MICROSECOND)
    assert kept is renamed
    assert session.day.tasks == [renamed]
    assert session.tomorrow == []


def test_newest_keeps_the_latest_version_whichever_comes_first() -> None:
    old = ReserveItem(id="r", text="old", created=MONDAY, modified=MORNING)
    new = ReserveItem(id="r", text="new", created=MONDAY, modified=NOON)
    assert newest(old, new) is new
    assert newest(new, old) is new


def test_newest_breaks_a_tie_by_the_smaller_canonical_json() -> None:
    first = ReserveItem(id="r", text="a", created=MONDAY, modified=NOON)
    second = ReserveItem(id="r", text="b", created=MONDAY, modified=NOON)
    assert newest(first, second) is first
    assert newest(second, first) is first


# T12: the 04:00 boundary and the clock changes.


def test_no_rollover_before_four() -> None:
    session = Session(Day(date=MONDAY))
    assert not session.rollover_due(datetime(2026, 12, 8, 3, 59, 59, tzinfo=PARIS))
    assert session.rollover_due(datetime(2026, 12, 8, 4, 0, tzinfo=PARIS))


@pytest.mark.parametrize(
    ("ending", "at_four", "later"),
    [
        # Spring forward: 02:00 becomes 03:00 on the night of 28 to 29 March.
        (
            date(2026, 3, 28),
            datetime(2026, 3, 29, 4, 0, tzinfo=PARIS_TZ),
            datetime(2026, 3, 29, 22, 0, tzinfo=PARIS_TZ),
        ),
        # Fall back: 03:00 becomes 02:00 on the night of 24 to 25 October.
        (
            date(2026, 10, 24),
            datetime(2026, 10, 25, 4, 0, tzinfo=PARIS_TZ),
            datetime(2026, 10, 25, 22, 0, tzinfo=PARIS_TZ),
        ),
    ],
)
def test_a_clock_change_night_rolls_over_the_same_way(
    ending: date, at_four: datetime, later: datetime
) -> None:
    morning = datetime.combine(ending, datetime.min.time(), PARIS_TZ) + timedelta(
        hours=9
    )
    shared = Session(Day(date=ending))
    shared.add_recurring("water the plants", list(range(7)), now=morning)
    shared.add("buy bread", now=morning)
    struck = shared.add("answer the email", now=morning)
    shared.strike(struck.id, now=morning + timedelta(hours=2))
    early, late = _copy(shared), _copy(shared)

    assert not early.rollover_due(at_four - timedelta(seconds=1))
    early.roll_over(at_four)
    late.roll_over(later)

    assert early.day.date == late.day.date == reference_date(later)
    assert _as_dict(early) == _as_dict(late)


def test_the_hour_repeated_in_autumn_belongs_to_the_previous_day() -> None:
    # 02:30 happens twice on 25 October; both are before 04:00.
    session = Session(Day(date=date(2026, 10, 24)))
    first = datetime(2026, 10, 25, 2, 30, tzinfo=PARIS_TZ)
    second = datetime(2026, 10, 25, 2, 30, fold=1, tzinfo=PARIS_TZ)
    assert not session.rollover_due(first)
    assert not session.rollover_due(second)


def test_the_full_monday_rolls_over_as_the_rules_say() -> None:
    # A readable check of _a_full_monday, used by T5 above.
    session = _a_full_monday()
    session.roll_over_to(TUESDAY)
    # Drawn and active: back by source. Sent back by hand: already there.
    # Born in the day and active: a new item, unless a duplicate.
    assert sorted(item.text for item in session.reserve) == [
        "buy bread",
        "fix the bike",
        "sort the mail",
        "tidy the desk",
    ]
    bike = next(item for item in session.reserve if item.text == "fix the bike")
    assert bike.priority
    assert [task.text for task in session.day.tasks] == [
        "water the plants",
        "pay rent",
        "plan the week",
    ]
    assert [trace.at for trace in session.day.removed] == [_utc(NOON)]
