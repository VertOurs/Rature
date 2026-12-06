# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs

"""Every gesture dates what it changes, and every removal leaves a trace.

docs/adr/0010-merge-across-devices.md, R1 and R2 of
docs/internal/CADRAGE-FUSION.md: the merge needs a modification time per
item, a trace per removal, and a time per reordered list. Nothing here
merges yet; the visible behaviour of each gesture is tested elsewhere.
"""

from __future__ import annotations

import json
from datetime import UTC, date, datetime, timedelta, timezone

import pytest

from rature.core import storage
from rature.core.models import EPOCH, Trace, TraceList
from rature.core.session import Day, Session
from rature.core.storage import Store

PARIS = timezone(timedelta(hours=1))
TODAY = date(2026, 12, 3)
BEFORE = datetime(2026, 12, 3, 9, 0, tzinfo=PARIS)
NOW = datetime(2026, 12, 3, 10, 30, 15, 250000, tzinfo=PARIS)
NOW_UTC = datetime(2026, 12, 3, 9, 30, 15, 250000, tzinfo=UTC)
ONE_MICROSECOND = timedelta(microseconds=1)


def _session() -> Session:
    return Session(Day(date=TODAY))


def _trace(item_id: str, scope: TraceList) -> Trace:
    return Trace(id=item_id, list=scope, at=NOW_UTC)


# Day tasks.


def test_add_dates_the_new_task_in_utc() -> None:
    session = _session()
    task = session.add("buy bread", now=NOW)
    assert task.modified == NOW_UTC
    assert task.modified.tzinfo is UTC


def test_add_struck_dates_the_new_task() -> None:
    assert _session().add_struck("buy bread", now=NOW).modified == NOW_UTC


@pytest.mark.parametrize(
    "gesture",
    [
        lambda session, task: session.strike(task.id, now=NOW),
        lambda session, task: session.rename(task.id, "buy rye bread", now=NOW),
        lambda session, task: session.set_priority(task.id, priority=True, now=NOW),
    ],
    ids=["strike", "rename", "priority"],
)
def test_a_change_dates_the_task(gesture) -> None:
    session = _session()
    task = session.add("buy bread", now=BEFORE)
    gesture(session, task)
    assert task.modified == NOW_UTC
    assert session.day.removed == []


def test_unstrike_dates_the_task() -> None:
    session = _session()
    task = session.add_struck("buy bread", now=BEFORE)
    session.unstrike(task.id, now=NOW)
    assert task.modified == NOW_UTC


def test_delete_is_traced_by_the_journal_alone() -> None:
    session = _session()
    task = session.add("buy bread", now=BEFORE)
    session.delete(task.id, now=NOW)
    assert session.day.deletions[0].deleted_at == NOW
    assert session.day.removed == []


def test_undo_dates_the_restored_task_after_its_deletion() -> None:
    session = _session()
    task = session.add("buy bread", now=BEFORE)
    session.delete(task.id, now=NOW)
    restored = session.undo_deletion(task.id, now=BEFORE)
    # A clock set back must not leave the task older than its deletion.
    assert restored.modified == NOW_UTC + ONE_MICROSECOND


def test_undo_dates_the_restored_task_now() -> None:
    session = _session()
    task = session.add("buy bread", now=BEFORE)
    session.delete(task.id, now=BEFORE)
    assert session.undo_deletion(task.id, now=NOW).modified == NOW_UTC


def test_reordering_the_day_dates_its_order_not_its_tasks() -> None:
    session = _session()
    first = session.add("first", now=BEFORE)
    second = session.add("second", now=BEFORE)
    session.move_before(second.id, first.id, now=NOW)
    assert session.day.order_modified == NOW_UTC
    assert first.modified == second.modified == BEFORE.astimezone(UTC)


def test_reorder_dates_the_order() -> None:
    session = _session()
    first = session.add("first", now=BEFORE)
    second = session.add("second", now=BEFORE)
    session.reorder([second.id, first.id], now=NOW)
    assert session.day.order_modified == NOW_UTC


def test_a_move_that_changes_nothing_keeps_the_order_time() -> None:
    session = _session()
    first = session.add("first", now=BEFORE)
    session.move_before(first.id, first.id, now=NOW)
    session.move_before(first.id, None, now=NOW)
    session.reorder([first.id], now=NOW)
    assert session.day.order_modified == EPOCH


@pytest.mark.parametrize("gesture", ["lock", "unlock"])
def test_freezing_dates_the_lock_only_when_it_changes(gesture: str) -> None:
    session = _session()
    session.day.locked = gesture == "unlock"
    getattr(session, gesture)(now=NOW)
    assert session.day.locked_modified == NOW_UTC
    getattr(session, gesture)(now=NOW + timedelta(hours=1))
    assert session.day.locked_modified == NOW_UTC


# Reserve.


def test_reserve_gestures_date_the_item() -> None:
    session = _session()
    item = session.add_to_reserve("fix the bike", today=TODAY, now=BEFORE)
    assert item.modified == BEFORE.astimezone(UTC)
    session.rename_reserve(item.id, "fix the old bike", now=NOW)
    assert item.modified == NOW_UTC
    later = NOW + timedelta(minutes=1)
    session.set_reserve_priority(item.id, priority=True, now=later)
    assert item.modified == later.astimezone(UTC)


def test_deleting_from_the_reserve_leaves_a_trace() -> None:
    session = _session()
    item = session.add_to_reserve("fix the bike", today=TODAY, now=BEFORE)
    session.delete_from_reserve(item.id, now=NOW)
    assert session.removed == [_trace(item.id, TraceList.RESERVE)]


def test_reordering_the_reserve_dates_its_order() -> None:
    session = _session()
    first = session.add_to_reserve("first", today=TODAY, now=BEFORE)
    second = session.add_to_reserve("second", today=TODAY, now=BEFORE)
    session.move_reserve_before(first.id, first.id, now=BEFORE)
    assert session.reserve_order_modified == EPOCH
    session.move_reserve_before(second.id, first.id, now=NOW)
    assert session.reserve_order_modified == NOW_UTC
    assert first.modified == BEFORE.astimezone(UTC)


def test_a_draw_traces_the_item_and_dates_the_task() -> None:
    session = _session()
    item = session.add_to_reserve("fix the bike", today=TODAY, now=BEFORE)
    task = session.draw_from_reserve(item.id, now=NOW)
    assert task.modified == NOW_UTC
    assert session.removed == [_trace(item.id, TraceList.RESERVE)]


def test_a_task_sent_back_returns_after_its_draw_trace() -> None:
    session = _session()
    item = session.add_to_reserve("fix the bike", today=TODAY, now=BEFORE)
    task = session.draw_from_reserve(item.id, now=NOW)
    # Same moment as the draw: the item must still outlive its own trace.
    returned = session.send_to_reserve(task.id, today=TODAY, now=NOW)
    assert returned.id == item.id
    assert returned.modified == NOW_UTC + ONE_MICROSECOND
    assert session.removed == []
    assert session.day.removed == [_trace(task.id, TraceList.DAY)]


def test_a_day_task_sent_back_becomes_a_dated_new_item() -> None:
    session = _session()
    task = session.add("call the bank", now=BEFORE)
    item = session.send_to_reserve(task.id, today=TODAY, now=NOW)
    assert item.modified == NOW_UTC
    assert session.day.removed == [_trace(task.id, TraceList.DAY)]


# The rollover gives a drawn item back with the same return rule
# (CADRAGE-FUSION.md, A10): otherwise its draw trace would remove it at
# the next merge, even between two identical copies.

NEXT_MORNING = datetime(2026, 12, 4, 8, 0, tzinfo=PARIS)


def test_the_rollover_returns_a_drawn_item_after_its_draw_trace() -> None:
    session = _session()
    item = session.add_to_reserve("fix the bike", today=TODAY, now=BEFORE)
    session.draw_from_reserve(item.id, now=NOW)
    session.roll_over(NEXT_MORNING)
    [returned] = session.reserve
    assert returned.id == item.id
    assert returned.modified == NOW_UTC + ONE_MICROSECOND
    assert session.removed == []


def test_the_rollover_returns_a_drawn_item_dated_by_its_task() -> None:
    session = _session()
    item = session.add_to_reserve("fix the bike", today=TODAY, now=BEFORE)
    task = session.draw_from_reserve(item.id, now=BEFORE)
    session.rename(task.id, "fix the bike brakes", now=NOW)
    session.roll_over(NEXT_MORNING)
    [returned] = session.reserve
    assert returned.modified == NOW_UTC
    assert session.removed == []


# Tomorrow.


def test_tomorrow_gestures_date_the_task() -> None:
    session = _session()
    task = session.add_to_tomorrow("water the plants", now=BEFORE)
    assert task.modified == BEFORE.astimezone(UTC)
    session.rename_tomorrow(task.id, "water the herbs", now=NOW)
    assert task.modified == NOW_UTC
    later = NOW + timedelta(minutes=1)
    session.set_tomorrow_priority(task.id, priority=True, now=later)
    assert task.modified == later.astimezone(UTC)


def test_deleting_from_tomorrow_leaves_a_trace() -> None:
    session = _session()
    task = session.add_to_tomorrow("water the plants", now=BEFORE)
    session.delete_from_tomorrow(task.id, now=NOW)
    assert session.removed == [_trace(task.id, TraceList.TOMORROW)]


def test_reordering_tomorrow_dates_its_order() -> None:
    session = _session()
    first = session.add_to_tomorrow("first", now=BEFORE)
    second = session.add_to_tomorrow("second", now=BEFORE)
    session.move_tomorrow_before(second.id, first.id, now=NOW)
    assert session.tomorrow_order_modified == NOW_UTC


def test_moving_a_task_to_tomorrow_and_back() -> None:
    session = _session()
    task = session.add("call the bank", now=BEFORE)
    prepared = session.move_to_tomorrow(task.id, now=NOW)
    assert prepared.modified == NOW_UTC
    assert session.day.removed == [_trace(task.id, TraceList.DAY)]
    back = session.move_to_today(prepared.id, now=NOW)
    # Back in the day where it left a trace at the same moment.
    assert back.modified == NOW_UTC + ONE_MICROSECOND
    assert session.day.removed == []
    assert session.removed == [_trace(task.id, TraceList.TOMORROW)]


def test_a_task_back_in_tomorrow_returns_after_its_tomorrow_trace() -> None:
    session = _session()
    task = session.add("call the bank", now=BEFORE)
    prepared = session.move_to_tomorrow(task.id, now=NOW)
    session.move_to_today(prepared.id, now=NOW)
    again = session.move_to_tomorrow(task.id, now=NOW)
    # Its trace in Tomorrow is as recent as the clock: it must still win.
    assert again.modified == NOW_UTC + ONE_MICROSECOND
    assert session.removed == []


def test_moving_a_reserve_item_to_tomorrow() -> None:
    session = _session()
    item = session.add_to_reserve("fix the bike", today=TODAY, now=BEFORE)
    prepared = session.move_reserve_to_tomorrow(item.id, now=NOW)
    assert prepared.modified == NOW_UTC
    assert session.removed == [_trace(item.id, TraceList.RESERVE)]


def test_sending_a_prepared_task_to_the_reserve() -> None:
    session = _session()
    item = session.add_to_reserve("fix the bike", today=TODAY, now=BEFORE)
    prepared = session.move_reserve_to_tomorrow(item.id, now=BEFORE)
    returned = session.send_tomorrow_to_reserve(prepared.id, today=TODAY, now=NOW)
    assert returned.id == item.id
    assert returned.modified == NOW_UTC
    assert session.removed == [_trace(prepared.id, TraceList.TOMORROW)]


# Recurring templates.


def test_recurring_gestures_date_the_template() -> None:
    session = _session()
    item = session.add_recurring("water the plants", [0], now=BEFORE)
    assert item.modified == BEFORE.astimezone(UTC)
    edited = session.edit_recurring(item.id, text="water the herbs", now=NOW)
    assert edited.modified == NOW_UTC


def test_deleting_a_template_leaves_a_trace() -> None:
    session = _session()
    item = session.add_recurring("water the plants", [0], now=BEFORE)
    session.delete_recurring(item.id, now=NOW)
    assert session.removed == [_trace(item.id, TraceList.RECURRING)]


# The data: validation and the round trip through the main file.


def test_a_naive_modification_time_is_refused() -> None:
    with pytest.raises(ValueError, match="UTC offset"):
        _session().add("buy bread", now=datetime(2026, 12, 3, 10, 0))


def test_a_day_refuses_a_trace_of_another_list() -> None:
    with pytest.raises(ValueError, match="own list"):
        Day(date=TODAY, removed=[_trace("x", TraceList.RESERVE)])


def test_a_session_refuses_a_day_trace_at_file_level() -> None:
    with pytest.raises(ValueError, match="belong to the day"):
        Session(Day(date=TODAY), removed=[_trace("x", TraceList.DAY)])


def test_traces_and_times_survive_the_main_file(tmp_path) -> None:
    session = _session()
    task = session.add("call the bank", now=BEFORE)
    session.add_to_reserve("fix the bike", today=TODAY, now=BEFORE)
    session.move_to_tomorrow(task.id, now=NOW)
    session.delete_from_tomorrow(task.id, now=NOW)
    session.lock(now=NOW)
    storage.save(Store.from_session(session), data_dir=tmp_path)

    raw = json.loads((tmp_path / "data.json").read_text(encoding="utf-8"))
    # One "removed" list in the main file, each trace naming its list.
    assert [trace["list"] for trace in raw["removed"]] == ["day", "tomorrow"]
    loaded = storage.load(data_dir=tmp_path).into_session()
    assert loaded.day.removed == session.day.removed
    assert loaded.removed == session.removed
    assert loaded.day.locked_modified == NOW_UTC
    assert loaded.reserve[0].modified == BEFORE.astimezone(UTC)


def test_traces_are_written_by_time_whatever_their_order_in_memory() -> None:
    # docs/adr/0010, "When the merge writes": two versions holding the same
    # traces are the same data, whatever gestures put them there.
    later = Trace(id="a", list=TraceList.DAY, at=NOW_UTC)
    earlier = Trace(id="b", list=TraceList.DAY, at=NOW_UTC - ONE_MICROSECOND)
    reserve = Trace(id="c", list=TraceList.RESERVE, at=NOW_UTC - ONE_MICROSECOND)
    same_time = Trace(id="d", list=TraceList.DAY, at=NOW_UTC)
    session = Session(
        Day(date=TODAY, removed=[same_time, later, earlier]), removed=[reserve]
    )
    written = Store.from_session(session).to_dict()["removed"]
    # By time, then list ("day" before "reserve"), then identifier.
    assert [trace["id"] for trace in written] == ["b", "c", "a", "d"]
    assert [trace["id"] for trace in session.day.to_dict()["removed"]] == [
        "b",
        "a",
        "d",
    ]


def test_the_deletion_journal_is_written_by_time_then_identifier() -> None:
    session = _session()
    for text in ("one", "two", "three"):
        session.add(text, now=BEFORE)
    first, second, third = session.day.tasks
    session.delete(third.id, now=NOW)
    session.delete(first.id, now=BEFORE)
    session.delete(second.id, now=NOW)
    written = [entry["id"] for entry in session.day.to_dict()["deletions"]]
    assert written == [first.id, *sorted([second.id, third.id])]


def test_an_archive_keeps_the_days_traces(tmp_path) -> None:
    session = _session()
    task = session.add("call the bank", now=BEFORE)
    session.move_to_tomorrow(task.id, now=NOW)
    storage.archive(session.day, data_dir=tmp_path)
    assert storage.load_archive(TODAY, data_dir=tmp_path) == session.day


def test_a_tomorrow_move_that_changes_nothing_keeps_the_order_time() -> None:
    session = _session()
    task = session.add_to_tomorrow("water the plants", now=BEFORE)
    session.move_tomorrow_before(task.id, None, now=NOW)
    assert session.tomorrow_order_modified == EPOCH


def test_a_non_object_entry_of_a_current_file_is_refused() -> None:
    data = Store(day=Day(date=TODAY)).to_dict()
    data["tasks"] = ["a task"]
    with pytest.raises(TypeError, match="expected an object"):
        Store.from_dict(data)


@pytest.mark.parametrize("key", ["reserve_order_modified", "tomorrow_order_modified"])
def test_a_naive_list_order_time_is_refused_on_reading(key: str) -> None:
    data = Store(day=Day(date=TODAY)).to_dict()
    data[key] = "2026-12-03T10:00:00"
    with pytest.raises(ValueError, match="UTC offset"):
        Store.from_dict(data)


def test_the_two_list_order_times_keep_their_own_values() -> None:
    store = Store(
        day=Day(date=TODAY), reserve_order_modified=BEFORE, tomorrow_order_modified=NOW
    )
    loaded = Store.from_dict(store.to_dict())
    assert loaded.reserve_order_modified == BEFORE.astimezone(UTC)
    assert loaded.tomorrow_order_modified == NOW_UTC
