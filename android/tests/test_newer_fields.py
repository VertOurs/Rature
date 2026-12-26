# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""What the desktop sets and the companion does not show is never lost.

docs/adr/0012-schedule-and-recurring-options.md: the date of a reserve
item, the day of the month, the skipped dates and the pause of a recurring
task. The companion has no gesture for them (SPECIFICATION.md §2.10), but
it rewrites the whole file at each of its own.
"""

import json
import shutil
from collections.abc import Callable
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import pytest

from rature.core import storage
from rature.core.app import App
from rature.core.recurrence import Cadence
from rature_android import settings
from rature_android.companion import Companion
from rature_android.day import DayPresenter
from rature_android.reserve import ReservePresenter
from support import MONDAY, Clock, on, other_device

TUESDAY = MONDAY + timedelta(days=1)
FRIDAY = MONDAY + timedelta(days=4)
EVERY_DAY = list(range(7))


@pytest.fixture
def planned(folder: Path, tmp_path: Path) -> Path:
    """The synced folder once the desktop has used every newer field."""
    desktop = other_device(folder, tmp_path, hour=9)
    desktop.add("call the plumber")
    desktop.add_to_reserve("sort the photos")
    for text, day in (("renew the passport", TUESDAY), ("book the train", FRIDAY)):
        desktop.schedule_reserve(desktop.add_to_reserve(text).id, day)
    desktop.add_recurring("pay the rent", [], Cadence.MONTHLY, month_day=TUESDAY.day)
    desktop.add_recurring("water the plants", EVERY_DAY, paused=True)
    skipped = desktop.add_recurring("take out the bins", EVERY_DAY)
    desktop.skip_tomorrow(skipped.id)
    return folder


def _phone(private: Path, folder: Path, clock: Callable[[], Any]) -> Companion:
    settings.write_folder(private, folder)
    companion = Companion(private=private, clock=clock)
    companion.set_access(granted=True)
    return companion


def _planned_on_disk(folder: Path) -> list[dict[str, Any]]:
    """The dated reserve items and the recurring tasks, every key of them."""
    data = json.loads((folder / "data.json").read_text(encoding="utf-8"))
    dated = [item for item in data["reserve"] if item["scheduled"]]
    return [*dated, *data["recurring"]]


def _day_gestures(day: DayPresenter) -> None:
    task_id = day.rows[0].task_id
    day.strike(task_id)
    day.unstrike(task_id)
    day.set_priority(task_id, priority=True)
    day.delete(task_id)
    day.undo_delete()
    day.send_back(task_id)


def _reserve_gestures(reserve: ReservePresenter) -> None:
    item_id = reserve.rows[0].item_id
    reserve.set_priority(item_id, priority=True)
    reserve.send_to_day(item_id)


@pytest.mark.parametrize(
    "gestures",
    [
        lambda companion: DayPresenter(companion).add("buy bread"),
        lambda companion: ReservePresenter(companion).add("repaint the fence"),
        lambda companion: _day_gestures(DayPresenter(companion)),
        lambda companion: _reserve_gestures(ReservePresenter(companion)),
    ],
    ids=["add to the day", "add to the reserve", "the day", "the reserve"],
)
def test_the_gestures_of_the_phone_keep_what_the_desktop_planned(
    planned: Path, private: Path, gestures: Callable[[Companion], object]
) -> None:
    before = _planned_on_disk(planned)
    written = (planned / "data.json").read_bytes()
    assert [item.get("scheduled") for item in before[:2]] == [
        TUESDAY.isoformat(),
        FRIDAY.isoformat(),
    ]
    assert [
        (item["month_day"], item["paused"], item["skipped"]) for item in before[2:]
    ] == [
        (TUESDAY.day, False, []),
        (None, True, []),
        (None, False, [TUESDAY.isoformat()]),
    ]

    gestures(_phone(private, planned, on(MONDAY)))

    assert (planned / "data.json").read_bytes() != written, "the phone wrote"
    assert _planned_on_disk(planned) == before


def test_marking_a_dated_item_as_priority_keeps_its_date(
    planned: Path, private: Path
) -> None:
    reserve = ReservePresenter(_phone(private, planned, on(MONDAY)))
    dated = next(row for row in reserve.rows if row.text == "book the train")

    reserve.set_priority(dated.item_id, priority=True)

    items = storage.load(data_dir=planned).reserve
    (item,) = [item for item in items if item.id == dated.item_id]
    assert (item.priority, item.scheduled) == (True, FRIDAY)


def test_a_day_that_starts_on_the_phone_follows_what_the_desktop_planned(
    planned: Path, private: Path
) -> None:
    clock = Clock()
    companion = _phone(private, planned, clock)
    clock.wait(days=1)

    companion.poll()

    day = DayPresenter(companion)
    # Neither the paused task nor the skipped one; the unfinished task of
    # Monday is back in the reserve.
    assert [row.text for row in day.rows] == ["pay the rent", "renew the passport"]
    reserve = {item.text: item.scheduled for item in companion.app.session.reserve}
    assert reserve == {
        "sort the photos": None,
        "book the train": FRIDAY,
        "call the plumber": None,
    }


def _dates(app: App) -> dict[str, date | None]:
    return {item.text: item.scheduled for item in app.session.reserve}


def test_a_date_set_on_the_desktop_survives_a_merge_with_the_phone(
    folder: Path, private: Path, tmp_path: Path
) -> None:
    # The sync tool brings the desktop's file over the phone's: each side
    # holds a change the other has not read.
    elsewhere = tmp_path / "desktop-folder"
    shutil.copytree(folder, elsewhere)
    desktop = other_device(elsewhere, tmp_path)
    desktop.schedule_reserve(desktop.add_to_reserve("book the train").id, FRIDAY)
    companion = _phone(private, folder, on(MONDAY, 12))
    ReservePresenter(companion).add("repaint the fence")
    shutil.copy(elsewhere / "data.json", folder / "data.json")

    companion.resume()

    expected = {"book the train": FRIDAY, "repaint the fence": None}
    assert _dates(companion.app) == expected
    written = storage.load(data_dir=folder).reserve
    assert {item.text: item.scheduled for item in written} == expected
