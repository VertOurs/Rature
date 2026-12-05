# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The Reserve view without its widgets (SPECIFICATION.md §3.18)."""

from pathlib import Path

import pytest

from rature.core import storage
from rature_android.companion import Companion
from rature_android.reserve import ReservePresenter, ReserveRow
from support import other_device


@pytest.fixture
def reserve(companion: Companion) -> ReservePresenter:
    return ReservePresenter(companion)


def _written(folder: Path) -> list[tuple[str, bool]]:
    items = storage.load(data_dir=folder).reserve
    return [(item.text, item.priority) for item in items]


def test_an_empty_reserve_has_no_rows(reserve: ReservePresenter) -> None:
    assert reserve.rows == []
    assert reserve.can_send


def test_adding_writes_the_item_at_the_end_and_empties_the_entry(
    reserve: ReservePresenter, folder: Path
) -> None:
    assert reserve.add("sort the photos")
    assert reserve.add("  repaint the fence \n")

    first, second = reserve.rows
    assert reserve.rows == [
        ReserveRow(item_id=first.item_id, text="sort the photos", priority=False),
        ReserveRow(item_id=second.item_id, text="repaint the fence", priority=False),
    ]
    assert _written(folder) == [
        ("sort the photos", False),
        ("repaint the fence", False),
    ]


@pytest.mark.parametrize("text", ["", "   ", "\n\t"])
def test_an_empty_text_adds_nothing_and_stays_in_the_entry(
    reserve: ReservePresenter, folder: Path, text: str
) -> None:
    before = (folder / "data.json").read_bytes()

    assert not reserve.add(text)

    assert reserve.rows == []
    assert (folder / "data.json").read_bytes() == before, "nothing was written"


def test_an_add_that_could_not_be_written_is_in_the_list_and_empties_the_entry(
    reserve: ReservePresenter, companion: Companion, monkeypatch: pytest.MonkeyPatch
) -> None:
    def refuse(*_args: object, **_kwargs: object) -> str:
        raise OSError("disk full")

    monkeypatch.setattr(storage, "save", refuse)

    assert reserve.add("sort the photos")

    assert companion.write_failed
    assert [row.text for row in reserve.rows] == ["sort the photos"]


def test_sending_to_the_day_writes_it_and_moves_the_item_with_its_priority(
    reserve: ReservePresenter, companion: Companion, folder: Path
) -> None:
    companion.app.add("call the plumber")
    reserve.add("sort the photos")
    reserve.add("repaint the fence")
    reserve.set_priority(reserve.rows[0].item_id, priority=True)

    reserve.send_to_day(reserve.rows[0].item_id)

    assert [row.text for row in reserve.rows] == ["repaint the fence"]
    written = storage.load(data_dir=folder)
    assert [(task.num, task.text, task.priority) for task in written.day.tasks] == [
        (1, "call the plumber", False),
        (2, "sort the photos", True),
    ]
    assert _written(folder) == [("repaint the fence", False)]


def test_a_frozen_list_takes_nothing_from_the_reserve_which_still_grows(
    reserve: ReservePresenter, companion: Companion
) -> None:
    companion.app.lock()

    assert not reserve.can_send
    assert reserve.add("sort the photos")
    assert [row.text for row in reserve.rows] == ["sort the photos"]


def test_sending_to_a_list_frozen_meanwhile_on_the_desktop_is_refused_and_said(
    reserve: ReservePresenter, companion: Companion, folder: Path, tmp_path: Path
) -> None:
    reserve.add("sort the photos")
    other_device(folder, tmp_path).lock()
    assert reserve.can_send, "the freeze has not been read yet"

    reserve.send_to_day(reserve.rows[0].item_id)

    assert companion.take_notice() == "This task changed on another device."
    assert not reserve.can_send
    assert [row.text for row in reserve.rows] == ["sort the photos"]
    written = storage.load(data_dir=folder)
    assert written.day.tasks == []
    assert [item.text for item in written.reserve] == ["sort the photos"]


def test_marking_as_priority_writes_it_and_moves_nothing(
    reserve: ReservePresenter, folder: Path
) -> None:
    reserve.add("sort the photos")
    reserve.add("repaint the fence")

    reserve.set_priority(reserve.rows[1].item_id, priority=True)

    assert [(row.text, row.priority) for row in reserve.rows] == [
        ("sort the photos", False),
        ("repaint the fence", True),
    ]
    assert _written(folder) == [("sort the photos", False), ("repaint the fence", True)]


def test_removing_the_priority_writes_it(
    reserve: ReservePresenter, folder: Path
) -> None:
    reserve.add("sort the photos")
    reserve.set_priority(reserve.rows[0].item_id, priority=True)

    reserve.set_priority(reserve.rows[0].item_id, priority=False)

    assert not reserve.rows[0].priority
    assert _written(folder) == [("sort the photos", False)]


def test_a_task_sent_back_from_the_day_arrives_at_the_end_of_the_reserve(
    reserve: ReservePresenter, companion: Companion
) -> None:
    reserve.add("sort the photos")
    task = companion.app.add("call the plumber")

    companion.perform(lambda app: app.send_to_reserve(task.id))

    assert [row.text for row in reserve.rows] == ["sort the photos", "call the plumber"]
