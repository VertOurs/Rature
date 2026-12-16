# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs

"""A reserve item scheduled for a date (SPECIFICATION.md §2.5, docs/adr/0012).

The date is not a deadline: it says at which rollover the item enters the
day by itself. The rollover stays deterministic, and a task it made from
an item gives way, at a merge, to a later version of that item.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta, timezone
from pathlib import Path
from uuid import UUID, uuid5

import pytest

from rature.core.app import App
from rature.core.merge import merge, merge_days, purged
from rature.core.models import Origin, Task, Trace, TraceList
from rature.core.session import Day, Session, scheduled_task_id
from rature.core.storage import Store, load

MONDAY = date(2026, 12, 7)
TUESDAY = date(2026, 12, 8)
WEDNESDAY = date(2026, 12, 9)
THURSDAY = date(2026, 12, 10)
MORNING = datetime(2026, 12, 7, 8, 0, tzinfo=UTC)
NOON = datetime(2026, 12, 7, 11, 0, tzinfo=UTC)
EVENING = datetime(2026, 12, 7, 20, 0, tzinfo=UTC)
ONE_MICROSECOND = timedelta(microseconds=1)

# Copied from session.py on purpose, like the other derived identifiers.
NAMESPACE = UUID("8ada4776-5e56-4a74-a129-17dc8a144a57")


def _task_id(opening: date, item_id: str) -> str:
    return str(uuid5(NAMESPACE, f"{opening.isoformat()}:scheduled:{item_id}"))


def _session(*texts: str) -> Session:
    session = Session(Day(date=MONDAY))
    for text in texts:
        session.add_to_reserve(text, today=MONDAY, now=MORNING)
    return session


def _scheduled(day: date = TUESDAY, at: datetime = NOON) -> tuple[Session, str]:
    """A Monday whose reserve holds one item scheduled for ``day``."""
    session = _session("call the dentist")
    item = session.reserve[0]
    session.schedule_reserve(item.id, day, today=MONDAY, now=at)
    return session, item.id


def _copy(session: Session) -> Session:
    return Store.from_dict(Store.from_session(session).to_dict()).into_session()


def _reserve_traces(session: Session) -> dict[str, datetime]:
    return {t.id: t.at for t in session.removed if t.list == TraceList.RESERVE}


# The gestures.


def test_scheduling_dates_the_item_and_leaves_it_in_place() -> None:
    session = _session("sort the photos", "call the dentist", "book the train")
    dentist = session.reserve[1]

    session.schedule_reserve(dentist.id, THURSDAY, today=MONDAY, now=NOON)

    assert dentist.scheduled == THURSDAY
    assert dentist.modified == NOON
    assert [item.text for item in session.reserve] == [
        "sort the photos",
        "call the dentist",
        "book the train",
    ]


@pytest.mark.parametrize("day", [MONDAY, date(2026, 12, 6)])
def test_only_a_later_day_than_the_reference_date_is_accepted(day: date) -> None:
    session = _session("call the dentist")
    item = session.reserve[0]

    with pytest.raises(ValueError, match="a later day"):
        session.schedule_reserve(item.id, day, today=MONDAY, now=NOON)

    assert item.scheduled is None
    assert item.modified == MORNING


def test_changing_the_date_is_scheduling_again() -> None:
    session, item_id = _scheduled(TUESDAY)

    session.schedule_reserve(item_id, THURSDAY, today=MONDAY, now=EVENING)

    assert session.reserve[0].scheduled == THURSDAY
    assert session.reserve[0].modified == EVENING


def test_removing_the_date_is_a_change_like_another() -> None:
    session, item_id = _scheduled()

    session.unschedule_reserve(item_id, now=EVENING)

    assert session.reserve[0].scheduled is None
    assert session.reserve[0].modified == EVENING


def test_an_item_without_a_date_has_none_to_remove() -> None:
    session = _session("call the dentist")
    with pytest.raises(ValueError, match="has no date"):
        session.unschedule_reserve(session.reserve[0].id, now=NOON)


def test_an_unknown_item_cannot_be_scheduled() -> None:
    session = _session()
    with pytest.raises(KeyError):
        session.schedule_reserve("gone", TUESDAY, today=MONDAY, now=NOON)
    with pytest.raises(KeyError):
        session.unschedule_reserve("gone", now=NOON)


def test_the_date_is_written_and_read_back() -> None:
    session, _item_id = _scheduled(THURSDAY)
    data = Store.from_session(session).to_dict()
    assert data["reserve"][0]["scheduled"] == "2026-12-10"
    assert Store.from_dict(data).reserve[0].scheduled == THURSDAY


def test_a_draw_by_hand_before_the_date_takes_the_item_as_usual() -> None:
    session, item_id = _scheduled(THURSDAY)

    task = session.draw_from_reserve(item_id, now=EVENING)
    back = session.send_to_reserve(task.id, today=MONDAY, now=EVENING)

    # The date went with the item: a send-back never gives one back.
    assert back.id == item_id
    assert back.scheduled is None


# The rollover, step 6 bis.


def test_the_item_enters_the_day_on_its_date_like_a_draw() -> None:
    session, item_id = _scheduled(TUESDAY)
    session.set_reserve_priority(item_id, priority=True, now=NOON)
    created = session.reserve[0].created

    session.roll_over_to(TUESDAY)

    (task,) = session.day.tasks
    assert (task.text, task.num, task.origin) == ("call the dentist", 1, Origin.RESERVE)
    assert task.source is not None
    assert (task.source.id, task.source.created) == (item_id, created)
    assert task.priority
    assert not task.done
    assert session.reserve == []
    assert session.day.counter == 2


def test_an_item_scheduled_for_later_stays_in_the_reserve() -> None:
    session, _ = _scheduled(THURSDAY)

    session.roll_over_to(TUESDAY)

    assert session.day.tasks == []
    assert session.reserve[0].scheduled == THURSDAY


def test_a_date_that_passed_while_rature_was_closed_is_not_lost() -> None:
    session, item_id = _scheduled(TUESDAY)

    session.roll_over_to(THURSDAY)

    (task,) = session.day.tasks
    assert task.source is not None
    assert task.source.id == item_id
    assert session.reserve == []


def test_scheduled_items_come_after_the_templates_and_before_tomorrow() -> None:
    session = _session("sort the photos", "call the dentist", "book the train")
    photos, _dentist, train = session.reserve
    # Scheduled in another order than the reserve's: the reserve's wins.
    session.schedule_reserve(train.id, TUESDAY, today=MONDAY, now=NOON)
    session.schedule_reserve(photos.id, TUESDAY, today=MONDAY, now=EVENING)
    session.add_recurring("water the plants", list(range(7)), now=MORNING)
    session.add_to_tomorrow("prepared the evening before", now=EVENING)

    session.roll_over_to(TUESDAY)

    assert [(task.num, task.text) for task in session.day.tasks] == [
        (1, "water the plants"),
        (2, "sort the photos"),
        (3, "book the train"),
        (4, "prepared the evening before"),
    ]
    assert [item.text for item in session.reserve] == ["call the dentist"]


def test_not_done_the_task_goes_back_to_the_reserve_without_a_date() -> None:
    session, item_id = _scheduled(TUESDAY)
    session.roll_over_to(TUESDAY)

    session.roll_over_to(WEDNESDAY)

    (item,) = session.reserve
    assert (item.id, item.text) == (item_id, "call the dentist")
    assert item.scheduled is None
    # Not scheduled any more: it does not enter Wednesday.
    assert session.day.tasks == []


def test_struck_the_task_takes_its_item_with_it() -> None:
    session, _item_id = _scheduled(TUESDAY)
    session.roll_over_to(TUESDAY)
    session.strike(session.day.tasks[0].id, now=EVENING + timedelta(days=1))

    session.roll_over_to(WEDNESDAY)

    assert session.reserve == []
    assert session.day.tasks == []


def test_sent_back_by_hand_the_item_comes_back_without_a_date() -> None:
    session, item_id = _scheduled(TUESDAY)
    session.roll_over_to(TUESDAY)

    back = session.send_to_reserve(
        session.day.tasks[0].id, today=TUESDAY, now=EVENING + timedelta(days=1)
    )

    assert back.id == item_id
    assert back.scheduled is None


# The rollover stays deterministic.


def test_the_task_gets_the_derived_identifier_and_the_items_time() -> None:
    session, item_id = _scheduled(TUESDAY, at=NOON)

    session.roll_over_to(TUESDAY)

    (task,) = session.day.tasks
    assert task.id == _task_id(TUESDAY, item_id) == scheduled_task_id(TUESDAY, item_id)
    assert task.modified == NOON
    # The item's own version leaves the reserve of the other device too.
    assert _reserve_traces(session) == {item_id: NOON}


def test_two_devices_rolling_over_make_the_same_day() -> None:
    first, _ = _scheduled(TUESDAY)
    first.add_recurring("water the plants", list(range(7)), now=MORNING)
    second = _copy(first)

    first.roll_over_to(TUESDAY)
    second.roll_over_to(TUESDAY)

    assert Store.from_session(first).to_dict() == Store.from_session(second).to_dict()


def test_the_identifier_depends_on_the_day_that_opens() -> None:
    late, item_id = _scheduled(TUESDAY)
    late.roll_over_to(THURSDAY)
    assert late.day.tasks[0].id == _task_id(THURSDAY, item_id)
    assert late.day.tasks[0].id != _task_id(TUESDAY, item_id)


def test_the_returning_item_is_dated_after_its_task_even_without_the_trace() -> None:
    # An item scheduled long ago: the trace of its entry, dated by the
    # item, is more than 30 days old and goes at the first write.
    long_ago = datetime(2026, 10, 1, 9, 0, tzinfo=UTC)
    session, _item_id = _scheduled(TUESDAY, at=long_ago)
    session.roll_over_to(TUESDAY)
    session.removed = purged(session.removed, session.day.date)
    assert _reserve_traces(session) == {}

    session.roll_over_to(WEDNESDAY)

    assert session.reserve[0].modified == long_ago + ONE_MICROSECOND


def test_sent_back_by_hand_with_a_slow_clock_the_item_is_still_dated_after() -> None:
    session, _item_id = _scheduled(TUESDAY, at=EVENING)
    session.roll_over_to(TUESDAY)
    session.removed = []  # the trace of the entry is gone
    task = session.day.tasks[0]

    # This device's clock is behind the one that scheduled the item.
    back = session.send_to_reserve(task.id, today=TUESDAY, now=MORNING)

    assert back.modified == EVENING + ONE_MICROSECOND


def test_a_task_drawn_by_hand_returns_with_its_own_time() -> None:
    session = _session("call the dentist")
    task = session.draw_from_reserve(session.reserve[0].id, now=NOON)
    session.removed = []

    back = session.send_to_reserve(task.id, today=MONDAY, now=EVENING)

    assert back.modified == EVENING


# Tomorrow lists what the next rollover would bring in.


def test_tomorrow_lists_the_items_dated_tomorrow_or_before_in_reserve_order() -> None:
    session = _session("sort the photos", "call the dentist", "book the train")
    photos, dentist, train = session.reserve
    session.schedule_reserve(train.id, TUESDAY, today=MONDAY, now=NOON)
    session.schedule_reserve(dentist.id, THURSDAY, today=MONDAY, now=NOON)
    session.schedule_reserve(photos.id, TUESDAY, today=MONDAY, now=NOON)

    listed = session.scheduled_for_tomorrow(MONDAY)

    assert [item.text for item in listed] == ["sort the photos", "book the train"]
    # A date already reached, come through a merge after the rollover.
    assert [item.text for item in session.scheduled_for_tomorrow(THURSDAY)] == [
        "sort the photos",
        "call the dentist",
        "book the train",
    ]


# The merge: each field travels with its item.


def test_a_date_removed_later_wins_over_the_version_that_holds_it() -> None:
    there, item_id = _scheduled(TUESDAY, at=NOON)
    here = _copy(there)
    here.unschedule_reserve(item_id, now=EVENING)

    for first, second in ((here, there), (there, here)):
        merged = merge(Store.from_session(first), Store.from_session(second)).store
        assert merged.reserve[0].scheduled is None


def test_a_date_set_later_wins_over_the_version_without_one() -> None:
    there = _session("call the dentist")
    here = _copy(there)
    here.schedule_reserve(here.reserve[0].id, THURSDAY, today=MONDAY, now=EVENING)

    merged = merge(Store.from_session(there), Store.from_session(here)).store

    assert merged.reserve[0].scheduled == THURSDAY


# The merge: a task made from a scheduled item gives way to its item.


def _stale_device(base: Session, opening: date) -> Session:
    """A device that rolls over to ``opening`` on the data of ``base``."""
    stale = _copy(base)
    stale.roll_over_to(opening)
    return stale


def _merged(first: Session, second: Session) -> Store:
    """The merge of two versions, the same whichever comes first, and stable."""
    one = merge(Store.from_session(first), Store.from_session(second)).store
    other = merge(Store.from_session(second), Store.from_session(first)).store
    assert one.to_dict() == other.to_dict()
    for version in (first, second):
        again = merge(one, Store.from_session(version)).store
        assert again.to_dict() == one.to_dict()
    return one


def test_an_item_struck_the_day_before_does_not_come_back() -> None:
    base, item_id = _scheduled(TUESDAY)
    # This device opens every day: the item enters Tuesday and is struck.
    here = _copy(base)
    here.roll_over_to(TUESDAY)
    here.strike(here.day.tasks[0].id, now=datetime(2026, 12, 8, 10, 0, tzinfo=UTC))
    here.roll_over_to(WEDNESDAY)
    # The other one was off on Tuesday and wakes on Wednesday before the
    # sync tool has delivered anything.
    there = _stale_device(base, WEDNESDAY)
    assert [task.text for task in there.day.tasks] == ["call the dentist"]

    merged = _merged(here, there)

    assert merged.day.tasks == []
    assert merged.reserve == []
    assert [trace.id for trace in merged.day.removed] == [_task_id(WEDNESDAY, item_id)]


def test_an_item_back_in_the_reserve_is_not_in_the_day_as_well() -> None:
    base, item_id = _scheduled(TUESDAY)
    here = _copy(base)
    here.roll_over_to(TUESDAY)
    here.roll_over_to(WEDNESDAY)  # not done: back in the reserve, no date
    there = _stale_device(base, WEDNESDAY)

    merged = _merged(here, there)

    assert merged.day.tasks == []
    assert [(item.id, item.scheduled) for item in merged.reserve] == [(item_id, None)]


def test_an_item_scheduled_long_ago_is_settled_without_its_old_trace() -> None:
    long_ago = datetime(2026, 10, 1, 9, 0, tzinfo=UTC)
    base, item_id = _scheduled(TUESDAY, at=long_ago)
    here = _copy(base)
    here.roll_over_to(TUESDAY)
    here.removed = purged(here.removed, here.day.date)  # as every write does
    here.roll_over_to(WEDNESDAY)
    there = _stale_device(base, WEDNESDAY)
    there.removed = purged(there.removed, there.day.date)

    merged = _merged(here, there)

    assert merged.day.tasks == []
    assert [item.id for item in merged.reserve] == [item_id]


def test_a_date_taken_off_elsewhere_reaches_a_device_that_rolled_over() -> None:
    base, item_id = _scheduled(TUESDAY, at=NOON)
    here = _copy(base)
    here.unschedule_reserve(item_id, now=EVENING)
    here.roll_over_to(TUESDAY)
    # The other device rolls over without the removal.
    there = _stale_device(base, TUESDAY)
    assert len(there.day.tasks) == 1

    merged = _merged(here, there)

    # A removal spreads as well as an addition: no task, the item as left.
    assert merged.day.tasks == []
    assert [(item.id, item.scheduled) for item in merged.reserve] == [(item_id, None)]


def test_a_date_changed_elsewhere_keeps_the_item_for_its_new_date() -> None:
    base, item_id = _scheduled(TUESDAY, at=NOON)
    here = _copy(base)
    here.schedule_reserve(item_id, THURSDAY, today=MONDAY, now=EVENING)
    here.roll_over_to(TUESDAY)
    there = _stale_device(base, TUESDAY)

    merged = _merged(here, there)

    assert merged.day.tasks == []
    assert [(item.id, item.scheduled) for item in merged.reserve] == [
        (item_id, THURSDAY)
    ]


def test_an_item_deleted_elsewhere_before_its_date_stays_deleted() -> None:
    base, item_id = _scheduled(TUESDAY, at=NOON)
    here = _copy(base)
    here.delete_from_reserve(item_id, now=EVENING)
    here.roll_over_to(TUESDAY)
    there = _stale_device(base, TUESDAY)

    merged = _merged(here, there)

    assert merged.day.tasks == []
    assert merged.reserve == []


def test_an_item_drawn_by_hand_elsewhere_is_one_task_not_two() -> None:
    base, item_id = _scheduled(TUESDAY, at=NOON)
    here = _copy(base)
    here.roll_over_to(TUESDAY)
    there = _copy(base)
    drawn = there.draw_from_reserve(item_id, now=EVENING)
    there.roll_over_to(TUESDAY)  # the drawn task, not done, goes back...
    again = there.draw_from_reserve(item_id, now=datetime(2026, 12, 8, 9, tzinfo=UTC))

    merged = _merged(here, there)

    # ... and is drawn again on Tuesday: that task stays, the rollover's goes.
    assert drawn.id != again.id
    assert [task.id for task in merged.day.tasks] == [again.id]
    assert merged.reserve == []


def test_the_same_version_rolled_over_on_both_devices_keeps_its_task() -> None:
    base, item_id = _scheduled(TUESDAY)
    here = _stale_device(base, TUESDAY)
    there = _stale_device(base, TUESDAY)

    merged = _merged(here, there)

    assert [task.id for task in merged.day.tasks] == [_task_id(TUESDAY, item_id)]
    assert merged.day.removed == []


def test_a_struck_task_never_gives_way() -> None:
    base, item_id = _scheduled(TUESDAY, at=NOON)
    here = _copy(base)
    here.unschedule_reserve(item_id, now=EVENING)
    here.roll_over_to(TUESDAY)
    there = _stale_device(base, TUESDAY)
    # Struck on the late device, before the item's removal of date in
    # time: the item is later, but something done is never dropped.
    there.strike(there.day.tasks[0].id, now=NOON + timedelta(hours=1))

    merged = _merged(here, there)

    assert [task.done for task in merged.day.tasks] == [True]
    assert [item.id for item in merged.reserve] == [item_id]


def test_a_task_changed_after_the_item_stays() -> None:
    base, item_id = _scheduled(TUESDAY, at=NOON)
    here = _copy(base)
    here.unschedule_reserve(item_id, now=EVENING)
    here.roll_over_to(TUESDAY)
    there = _stale_device(base, TUESDAY)
    later = datetime(2026, 12, 8, 9, 0, tzinfo=UTC)
    there.rename(there.day.tasks[0].id, "call the dentist before noon", now=later)

    merged = _merged(here, there)

    assert [task.text for task in merged.day.tasks] == ["call the dentist before noon"]
    assert [item.id for item in merged.reserve] == [item_id]


def test_a_task_drawn_by_hand_never_gives_way() -> None:
    there = _session("call the dentist")
    item_id = there.reserve[0].id
    here = _copy(there)
    here.rename_reserve(item_id, "call the dentist on Friday", now=EVENING)
    there.draw_from_reserve(item_id, now=NOON)

    merged = _merged(here, there)

    # The known limit of ADR 0010, unchanged: changed here, drawn there.
    assert [task.text for task in merged.day.tasks] == ["call the dentist"]
    assert [item.text for item in merged.reserve] == ["call the dentist on Friday"]


def test_the_trace_the_task_leaves_settles_an_archive_of_the_day() -> None:
    base, item_id = _scheduled(TUESDAY, at=NOON)
    here = _copy(base)
    here.unschedule_reserve(item_id, now=EVENING)
    here.roll_over_to(TUESDAY)
    there = _stale_device(base, TUESDAY)
    merged = _merged(here, there)
    # Dated by the task itself: it removes this version and the older ones.
    assert merged.day.removed == [
        Trace(id=_task_id(TUESDAY, item_id), list=TraceList.DAY, at=NOON)
    ]

    # The late device archives its Tuesday, task included; the merged
    # Tuesday meets that archive later, without the rule: the trace settles it.
    archived = merge_days(there.day, merged.day)

    assert archived.tasks == []


def test_a_struck_task_outlives_the_trace_another_device_left() -> None:
    # Both devices hold the item in both places. One strikes the task; the
    # other, which has not received the strike, renames the item an hour
    # later and so takes its own copy of the task out.
    first, item_id = _in_both_places()
    second = _copy(first)
    first.strike(first.day.tasks[0].id, now=LATER)
    second.rename_reserve(
        item_id, "call the dentist on Friday", now=LATER + timedelta(hours=1)
    )
    assert second.day.tasks == []

    merged = _merged(first, second)

    assert [task.done for task in merged.day.tasks] == [True]


def test_the_order_of_the_day_is_settled_without_the_task_that_gives_way() -> None:
    # The order of a day never reordered follows the identifiers of the
    # tasks kept (docs/adr/0010). Counted among them, the task that gives
    # way would decide the order once, and the next merge would turn it back.
    base, item_id = _scheduled(TUESDAY, at=NOON)
    here = _copy(base)
    here.unschedule_reserve(item_id, now=EVENING)
    here.roll_over_to(TUESDAY)
    there = _stale_device(base, TUESDAY)
    morning = datetime(2026, 12, 8, 8, 0, tzinfo=UTC)
    # Identifiers chosen to sort after any uuid: "x" before "y".
    there.day.tasks.append(
        Task(id="y", num=2, text="buy bread", origin=Origin.DAY, modified=morning)
    )
    there.day.counter = 3
    here.day.tasks.append(
        Task(id="x", num=1, text="sort the mail", origin=Origin.DAY, modified=morning)
    )
    here.day.counter = 2

    merged = _merged(here, there)

    assert [task.id for task in merged.day.tasks] == ["x", "y"]


def test_a_task_deleted_on_its_date_does_not_come_back_from_a_late_device() -> None:
    base, _item_id = _scheduled(TUESDAY)
    here = _copy(base)
    here.roll_over_to(TUESDAY)
    here.delete(here.day.tasks[0].id, now=datetime(2026, 12, 8, 10, 0, tzinfo=UTC))
    here.roll_over_to(WEDNESDAY)
    there = _stale_device(base, WEDNESDAY)

    merged = _merged(here, there)

    assert merged.day.tasks == []
    assert merged.reserve == []


def test_a_task_sent_back_on_its_date_is_in_the_reserve_only() -> None:
    base, item_id = _scheduled(TUESDAY)
    here = _copy(base)
    here.roll_over_to(TUESDAY)
    here.send_to_reserve(
        here.day.tasks[0].id,
        today=TUESDAY,
        now=datetime(2026, 12, 8, 10, 0, tzinfo=UTC),
    )
    there = _stale_device(base, TUESDAY)

    merged = _merged(here, there)

    assert merged.day.tasks == []
    assert [(item.id, item.scheduled) for item in merged.reserve] == [(item_id, None)]


def test_a_day_task_with_the_text_of_a_scheduled_item_waits_for_its_date() -> None:
    # The known limit of ADR 0012: the duplicate check of the rollover
    # (§2.7.8) also sees scheduled items.
    session, item_id = _scheduled(THURSDAY)
    session.add("Call the dentist", now=EVENING)

    session.roll_over_to(TUESDAY)

    assert session.day.tasks == []
    assert [(item.id, item.scheduled) for item in session.reserve] == [
        (item_id, THURSDAY)
    ]


# App: the reference date comes from its clock, the interface computes none.

PARIS = timezone(timedelta(hours=1))


def _app(data_dir: Path, moment: datetime) -> tuple[App, list[datetime]]:
    now = [moment]
    return App.open(data_dir, clock=lambda: now[0]), now


def test_the_first_day_an_item_can_be_scheduled_for_follows_the_04_00_boundary(
    data_dir: Path,
) -> None:
    app, now = _app(data_dir, datetime(2026, 12, 8, 3, 0, tzinfo=PARIS))
    # 03:00 on Tuesday still belongs to Monday.
    assert app.first_schedulable_day() == TUESDAY
    now[0] = datetime(2026, 12, 8, 5, 0, tzinfo=PARIS)
    assert app.first_schedulable_day() == WEDNESDAY


def test_scheduling_through_app_writes_the_date(data_dir: Path) -> None:
    app, _ = _app(data_dir, datetime(2026, 12, 7, 10, 0, tzinfo=PARIS))
    item = app.add_to_reserve("call the dentist")

    app.schedule_reserve(item.id, app.first_schedulable_day())

    assert load(data_dir=data_dir).reserve[0].scheduled == TUESDAY
    app.unschedule_reserve(item.id)
    assert load(data_dir=data_dir).reserve[0].scheduled is None


def test_app_refuses_the_reference_date_itself(data_dir: Path) -> None:
    app, _ = _app(data_dir, datetime(2026, 12, 7, 10, 0, tzinfo=PARIS))
    item = app.add_to_reserve("call the dentist")
    with pytest.raises(ValueError, match="a later day"):
        app.schedule_reserve(item.id, MONDAY)


def test_the_row_shows_a_short_date_and_nothing_without_one(data_dir: Path) -> None:
    app, _ = _app(data_dir, datetime(2026, 12, 7, 10, 0, tzinfo=PARIS))
    item = app.add_to_reserve("call the dentist")
    assert app.scheduled_text(item) is None

    app.schedule_reserve(item.id, date(2026, 12, 23))
    assert app.scheduled_text(app.session.reserve[0]) == date(2026, 12, 23).strftime(
        "%b %-d"
    )
    app.schedule_reserve(item.id, date(2027, 1, 5))
    assert app.scheduled_text(app.session.reserve[0]) == date(2027, 1, 5).strftime(
        "%b %-d, %Y"
    )


def test_app_lists_what_tomorrows_rollover_would_bring_in(data_dir: Path) -> None:
    app, now = _app(data_dir, datetime(2026, 12, 7, 10, 0, tzinfo=PARIS))
    soon = app.add_to_reserve("call the dentist")
    later = app.add_to_reserve("book the train")
    app.schedule_reserve(soon.id, TUESDAY)
    app.schedule_reserve(later.id, WEDNESDAY)

    assert [item.text for item in app.scheduled_for_tomorrow()] == ["call the dentist"]

    now[0] = datetime(2026, 12, 8, 10, 0, tzinfo=PARIS)
    app.ensure_day()
    assert [task.text for task in app.session.day.tasks] == ["call the dentist"]
    assert [item.text for item in app.scheduled_for_tomorrow()] == ["book the train"]


# A device whose clock is behind, and an item that is in two places after
# a merge: what a gesture does must never be undone by the next merge.


def _unchanged_by_a_merge(session: Session) -> None:
    state = Store.from_session(session)
    assert merge(state, state).store.to_dict() == state.to_dict()


def _entered(at: datetime = EVENING) -> tuple[Session, str]:
    """Tuesday, opened on an item scheduled at ``at``: its task is in the day."""
    session, item_id = _scheduled(TUESDAY, at=at)
    session.roll_over_to(TUESDAY)
    return session, item_id


@pytest.mark.parametrize("gesture", ["rename", "priority", "strike and unstrike"])
def test_a_gesture_with_a_slow_clock_never_dates_the_task_before_its_item(
    gesture: str,
) -> None:
    # The item was scheduled on a device whose clock is ahead of this one.
    session, _item_id = _entered(at=EVENING)
    task = session.day.tasks[0]

    if gesture == "rename":
        session.rename(task.id, "call the dentist at nine", now=MORNING)
    elif gesture == "priority":
        session.set_priority(task.id, priority=True, now=MORNING)
    else:
        session.strike(task.id, now=MORNING)
        session.unstrike(task.id, now=MORNING)

    assert task.modified > EVENING
    assert session.day.tasks == [task]
    _unchanged_by_a_merge(session)


def test_any_other_task_is_dated_by_the_clock_as_before() -> None:
    session = _session("call the dentist")
    drawn = session.draw_from_reserve(session.reserve[0].id, now=EVENING)

    session.rename(drawn.id, "call the dentist at nine", now=MORNING)

    assert drawn.modified == MORNING


def test_a_deletion_undone_with_a_slow_clock_brings_the_task_back_for_good() -> None:
    session, _item_id = _entered(at=EVENING)
    task_id = session.day.tasks[0].id
    session.delete(task_id, now=MORNING)

    restored = session.undo_deletion(task_id, now=MORNING)

    assert restored.modified > EVENING
    _unchanged_by_a_merge(session)


def test_a_task_back_from_tomorrow_with_a_slow_clock_stays_in_the_day() -> None:
    session, _item_id = _entered(at=EVENING)
    task_id = session.day.tasks[0].id
    session.move_to_tomorrow(task_id, now=MORNING)

    back = session.move_to_today(task_id, now=MORNING)

    assert back.modified > EVENING
    _unchanged_by_a_merge(session)


def _in_both_places() -> tuple[Session, str]:
    """After a merge: the item in the reserve, its task in the day, renamed since."""
    base, item_id = _scheduled(TUESDAY, at=NOON)
    here = _copy(base)
    here.unschedule_reserve(item_id, now=EVENING)
    here.roll_over_to(TUESDAY)
    there = _stale_device(base, TUESDAY)
    renamed = datetime(2026, 12, 8, 9, 0, tzinfo=UTC)
    there.rename(there.day.tasks[0].id, "call the dentist at nine", now=renamed)
    session = _merged(here, there).into_session()
    assert len(session.day.tasks) == len(session.reserve) == 1
    return session, item_id


LATER = datetime(2026, 12, 8, 15, 0, tzinfo=UTC)


MINUTE = timedelta(minutes=1)


@pytest.mark.parametrize("gesture", ["rename", "priority", "schedule", "draw", "move"])
def test_a_gesture_on_the_item_takes_its_older_task_out_at_once(gesture: str) -> None:
    session, item_id = _in_both_places()
    task = session.day.tasks[0]
    version = task.modified

    if gesture == "rename":
        session.rename_reserve(item_id, "call the dentist on Friday", now=LATER)
    elif gesture == "priority":
        session.set_reserve_priority(item_id, priority=True, now=LATER)
    elif gesture == "schedule":
        session.schedule_reserve(item_id, THURSDAY, today=TUESDAY, now=LATER)
    elif gesture == "draw":
        session.draw_from_reserve(item_id, now=LATER)
    else:
        session.move_reserve_to_tomorrow(item_id, now=LATER)

    # As the merge would: otherwise it would take the task out later,
    # under the user's hands. The trace is dated by the task: it never
    # removes a strike made elsewhere since.
    assert task.id not in [each.id for each in session.day.tasks]
    assert Trace(id=task.id, list=TraceList.DAY, at=version) in session.day.removed
    _unchanged_by_a_merge(session)


def test_taking_the_date_off_takes_the_older_task_out_too() -> None:
    base, item_id = _scheduled(TUESDAY, at=NOON)
    here = _copy(base)
    here.schedule_reserve(item_id, THURSDAY, today=MONDAY, now=EVENING)
    here.roll_over_to(TUESDAY)
    there = _stale_device(base, TUESDAY)
    renamed = datetime(2026, 12, 8, 9, 0, tzinfo=UTC)
    there.rename(there.day.tasks[0].id, "call the dentist at nine", now=renamed)
    session = _merged(here, there).into_session()
    assert len(session.day.tasks) == len(session.reserve) == 1
    assert session.reserve[0].scheduled == THURSDAY

    session.unschedule_reserve(item_id, now=LATER)

    assert session.day.tasks == []
    _unchanged_by_a_merge(session)


def test_deleting_the_copy_in_the_reserve_leaves_the_task_in_the_day() -> None:
    # Deleting what looks like a duplicate must not take the other copy
    # along: nothing would be left of the item, and nothing to undo.
    session, item_id = _in_both_places()
    task = session.day.tasks[0]

    session.delete_from_reserve(item_id, now=LATER)

    assert session.reserve == []
    assert session.day.tasks == [task]
    assert task.text == "call the dentist at nine"
    assert task.modified > LATER
    _unchanged_by_a_merge(session)


def test_deleting_an_item_leaves_a_struck_task_as_it_is() -> None:
    session, item_id = _in_both_places()
    task = session.day.tasks[0]
    session.strike(task.id, now=LATER)

    session.delete_from_reserve(item_id, now=LATER + MINUTE)

    assert task.modified == LATER
    _unchanged_by_a_merge(session)


def test_a_gesture_on_the_item_dated_before_the_task_leaves_the_task() -> None:
    session, item_id = _in_both_places()
    task = session.day.tasks[0]

    # This device's clock is behind: the gesture is dated before the task.
    session.rename_reserve(item_id, "call the dentist on Friday", now=MORNING)

    assert session.day.tasks == [task]
    assert session.day.removed == []
    _unchanged_by_a_merge(session)


def test_a_struck_task_stays_when_its_item_changes_later() -> None:
    session, item_id = _in_both_places()
    task = session.day.tasks[0]
    session.strike(task.id, now=LATER)

    session.rename_reserve(item_id, "call the dentist on Friday", now=LATER + MINUTE)

    assert session.day.tasks == [task]
    _unchanged_by_a_merge(session)


def test_unstriking_dates_the_task_after_the_item_it_is_also_in() -> None:
    session, item_id = _in_both_places()
    task = session.day.tasks[0]
    session.strike(task.id, now=LATER)
    session.rename_reserve(item_id, "call the dentist on Friday", now=LATER + MINUTE)

    # This device's clock went back: the task is the latest gesture all the same.
    session.unstrike(task.id, now=MORNING)

    assert task.modified > session.reserve[0].modified
    assert session.day.tasks == [task]
    _unchanged_by_a_merge(session)


def test_a_task_sent_back_with_a_slow_clock_keeps_its_text_over_the_copy() -> None:
    session, item_id = _in_both_places()
    task = session.day.tasks[0]

    # Both copies are one item again: the task's later rename is kept,
    # as the rollover would keep it.
    back = session.send_to_reserve(task.id, today=TUESDAY, now=MORNING)

    assert [item.id for item in session.reserve] == [item_id]
    assert session.reserve[0].text == "call the dentist at nine"
    assert back.modified > task.modified
    _unchanged_by_a_merge(session)


def test_another_task_of_the_item_sent_back_takes_the_scheduled_one_out() -> None:
    # The item was moved to Tomorrow on one device and entered the day
    # there; on the other its date brought it in. Two tasks for one item.
    base, item_id = _scheduled(TUESDAY, at=NOON)
    here = _stale_device(base, TUESDAY)
    there = _copy(base)
    prepared = there.move_reserve_to_tomorrow(item_id, now=MORNING)
    there.roll_over_to(TUESDAY)
    session = _merged(here, there).into_session()
    assert len(session.day.tasks) == 2

    session.send_to_reserve(prepared.id, today=TUESDAY, now=LATER)

    assert session.day.tasks == []
    assert [item.id for item in session.reserve] == [item_id]
    _unchanged_by_a_merge(session)
