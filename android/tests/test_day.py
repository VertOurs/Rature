# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The Day view without its widgets, gesture by gesture (SPECIFICATION.md §3.18)."""

from datetime import timedelta
from pathlib import Path

import pytest

from rature.core import storage
from rature_android import settings
from rature_android.companion import Companion
from rature_android.day import DayPresenter, Row
from support import MONDAY, on, other_device


@pytest.fixture
def day(companion: Companion) -> DayPresenter:
    return DayPresenter(companion)


def _written(folder: Path) -> list[tuple[str, bool]]:
    tasks = storage.load(data_dir=folder).day.tasks
    return [(task.text, task.done) for task in tasks]


def test_the_title_is_the_long_date_of_the_day(day: DayPresenter) -> None:
    assert day.title == "Monday 24 August"


def test_a_day_without_tasks_has_no_rows(day: DayPresenter) -> None:
    assert day.rows == []
    assert day.can_add
    assert day.entry_hint == "Add a task…"


def test_adding_writes_the_task_and_empties_the_entry(
    day: DayPresenter, folder: Path
) -> None:
    assert day.add("call the plumber")

    (row,) = day.rows
    assert (row.num, row.text, row.struck) == (1, "call the plumber", False)
    assert _written(folder) == [("call the plumber", False)]


def test_adding_trims_the_text(day: DayPresenter) -> None:
    day.add("  call the plumber \n")

    assert [row.text for row in day.rows] == ["call the plumber"]


@pytest.mark.parametrize("text", ["", "   ", "\n\t"])
def test_an_empty_text_adds_nothing_and_stays_in_the_entry(
    day: DayPresenter, folder: Path, text: str
) -> None:
    before = (folder / "data.json").read_bytes()

    assert not day.add(text)

    assert day.rows == []
    assert (folder / "data.json").read_bytes() == before, "nothing was written"


def test_striking_writes_it_and_lifts_the_task_into_the_struck_block(
    day: DayPresenter, folder: Path
) -> None:
    day.add("call the plumber")
    day.add("buy bread")
    day.add("water the plants")
    bread = day.rows[1]

    day.strike(bread.task_id)

    assert day.rows == [
        Row(
            task_id=bread.task_id,
            num=2,
            text="buy bread",
            struck=True,
            priority=False,
            can_go_back=False,
        ),
        Row(
            task_id=day.rows[1].task_id,
            num=1,
            text="call the plumber",
            struck=False,
            priority=False,
            can_go_back=True,
        ),
        Row(
            task_id=day.rows[2].task_id,
            num=3,
            text="water the plants",
            struck=False,
            priority=False,
            can_go_back=True,
        ),
    ]
    assert _written(folder) == [
        ("call the plumber", False),
        ("buy bread", True),
        ("water the plants", False),
    ]


def test_undoing_a_strike_writes_it_and_puts_the_task_back_among_the_active_ones(
    day: DayPresenter, folder: Path
) -> None:
    day.add("call the plumber")
    day.add("buy bread")
    bread = day.rows[1]
    day.strike(bread.task_id)

    day.unstrike(bread.task_id)

    assert [(row.num, row.text, row.struck) for row in day.rows] == [
        (1, "call the plumber", False),
        (2, "buy bread", False),
    ]
    assert _written(folder) == [("call the plumber", False), ("buy bread", False)]


def _priorities(folder: Path) -> list[tuple[str, bool]]:
    tasks = storage.load(data_dir=folder).day.tasks
    return [(task.text, task.priority) for task in tasks]


def test_marking_as_priority_writes_it_and_moves_nothing(
    day: DayPresenter, folder: Path
) -> None:
    day.add("call the plumber")
    day.add("buy bread")

    day.set_priority(day.rows[1].task_id, priority=True)

    assert [(row.num, row.text, row.priority) for row in day.rows] == [
        (1, "call the plumber", False),
        (2, "buy bread", True),
    ]
    assert _priorities(folder) == [("call the plumber", False), ("buy bread", True)]


def test_removing_the_priority_writes_it(day: DayPresenter, folder: Path) -> None:
    day.add("call the plumber")
    day.set_priority(day.rows[0].task_id, priority=True)

    day.set_priority(day.rows[0].task_id, priority=False)

    assert not day.rows[0].priority
    assert _priorities(folder) == [("call the plumber", False)]


def test_a_struck_task_keeps_its_priority_and_can_change_it(
    day: DayPresenter,
) -> None:
    day.add("call the plumber")
    day.set_priority(day.rows[0].task_id, priority=True)
    day.strike(day.rows[0].task_id)
    assert day.rows[0].priority

    day.set_priority(day.rows[0].task_id, priority=False)

    assert (day.rows[0].struck, day.rows[0].priority) == (True, False)


def test_sending_back_writes_it_and_moves_the_task_to_the_end_of_the_reserve(
    day: DayPresenter, companion: Companion, folder: Path
) -> None:
    companion.app.add_to_reserve("sort the photos")
    day.add("call the plumber")
    day.add("buy bread")

    day.send_back(day.rows[0].task_id)

    assert [(row.num, row.text) for row in day.rows] == [(2, "buy bread")]
    written = storage.load(data_dir=folder)
    assert [task.text for task in written.day.tasks] == ["buy bread"]
    assert [item.text for item in written.reserve] == [
        "sort the photos",
        "call the plumber",
    ]


def test_a_struck_task_is_not_offered_to_go_back_to_the_reserve(
    day: DayPresenter,
) -> None:
    day.add("call the plumber")
    assert day.rows[0].can_go_back

    day.strike(day.rows[0].task_id)

    assert not day.rows[0].can_go_back


def test_a_recurring_task_is_not_offered_to_go_back_to_the_reserve(
    private: Path, folder: Path, tmp_path: Path
) -> None:
    other_device(folder, tmp_path).add_recurring("water the plants", list(range(7)))
    settings.write_folder(private, folder)
    tuesday = Companion(private=private, clock=on(MONDAY + timedelta(days=1)))
    tuesday.set_access(granted=True)

    (row,) = DayPresenter(tuesday).rows

    assert (row.text, row.can_go_back) == ("water the plants", False)


def test_deleting_writes_it_and_removes_the_row(
    day: DayPresenter, folder: Path
) -> None:
    day.add("call the plumber")
    day.add("buy bread")

    day.delete(day.rows[0].task_id)

    assert [(row.num, row.text) for row in day.rows] == [(2, "buy bread")]
    assert _written(folder) == [("buy bread", False)]


def test_nothing_can_be_undone_before_a_deletion_on_this_device(
    day: DayPresenter, companion: Companion, folder: Path, tmp_path: Path
) -> None:
    day.add("call the plumber")
    assert not day.can_undo

    desktop = other_device(folder, tmp_path)
    desktop.delete(desktop.session.day.tasks[0].id)
    companion.poll()

    assert day.rows == []
    assert not day.can_undo, "deleted on the desktop: its own undo"


def test_undoing_a_deletion_brings_the_task_back_at_its_place_with_its_number(
    day: DayPresenter, folder: Path
) -> None:
    day.add("call the plumber")
    day.add("buy bread")
    day.add("water the plants")
    day.strike(day.rows[1].task_id)
    day.delete(day.rows[0].task_id)
    assert day.can_undo

    day.undo_delete()

    assert [(row.num, row.text, row.struck) for row in day.rows] == [
        (2, "buy bread", True),
        (1, "call the plumber", False),
        (3, "water the plants", False),
    ]
    assert not day.can_undo
    assert _written(folder) == [
        ("call the plumber", False),
        ("buy bread", True),
        ("water the plants", False),
    ]


def test_deletions_are_undone_one_at_a_time_the_last_one_first(
    day: DayPresenter,
) -> None:
    day.add("call the plumber")
    day.add("buy bread")
    day.delete(day.rows[0].task_id)
    day.delete(day.rows[0].task_id)

    day.undo_delete()

    assert [row.text for row in day.rows] == ["buy bread"]
    assert day.can_undo

    day.undo_delete()

    assert [row.text for row in day.rows] == ["call the plumber", "buy bread"]
    assert not day.can_undo


def test_numbers_are_the_tasks_own_and_never_recounted(day: DayPresenter) -> None:
    day.add("call the plumber")
    day.add("buy bread")
    day.strike(day.rows[0].task_id)

    assert [(row.num, row.struck) for row in day.rows] == [(1, True), (2, False)]


def test_a_list_frozen_on_the_desktop_cannot_be_added_to(
    day: DayPresenter, companion: Companion
) -> None:
    companion.app.lock()

    assert not day.can_add
    assert day.entry_hint == "The list is frozen."


def test_an_add_that_could_not_be_written_is_in_the_list_and_empties_the_entry(
    day: DayPresenter, companion: Companion, monkeypatch: pytest.MonkeyPatch
) -> None:
    def refuse(*_args: object, **_kwargs: object) -> str:
        raise OSError("disk full")

    monkeypatch.setattr(storage, "save", refuse)

    assert day.add("call the plumber")

    assert companion.write_failed
    assert [row.text for row in day.rows] == ["call the plumber"]
