# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The merge wired into App (docs/adr/0010, CADRAGE-FUSION.md R7 to R9, R11).

Two devices share a temporary folder, standing in for the sync tool, each
an App with its own clock. T4, T10 and T11 of the scoping sheet, and the
archives that merge instead of being overwritten.
"""

from __future__ import annotations

import shutil
from datetime import UTC, date, datetime, timedelta, timezone
from pathlib import Path

from rature.core import storage
from rature.core.app import App
from rature.core.models import Origin, Task
from rature.core.session import Day
from rature.core.storage import load_archive

PARIS = timezone(timedelta(hours=2))
MONDAY = date(2026, 8, 24)
TUESDAY = date(2026, 8, 25)
FORMATS = Path(__file__).parent / "data" / "formats"


def _on(day: date, hour: int = 10):
    return lambda: datetime(day.year, day.month, day.day, hour, 0, tzinfo=PARIS)


def _device(data_dir: Path, day: date = MONDAY) -> App:
    return App.open(data_dir, clock=_on(day))


def _texts(day: Day) -> list[str]:
    return sorted(task.text for task in day.tasks)


# Archives (docs/adr/0010, "Two versions at different dates", A5).


def _archive_written_elsewhere(data_dir: Path, text: str) -> None:
    """The other device's archive of Monday, as its own rollover wrote it."""
    other = Day(date=MONDAY, counter=2)
    other.tasks.append(
        Task(
            num=1,
            text=text,
            origin=Origin.DAY,
            modified=datetime(2026, 8, 24, 9, 0, tzinfo=UTC),
        )
    )
    storage.archive(other, data_dir=data_dir)


def test_an_archive_the_other_device_wrote_is_merged(data_dir: Path) -> None:
    laptop = _device(data_dir)
    laptop.add("from the laptop")
    _archive_written_elsewhere(data_dir, "from the desktop")
    laptop.clock = _on(TUESDAY)
    laptop.ensure_day()
    laptop.add("first gesture of tuesday")
    monday = load_archive(MONDAY, data_dir=data_dir)
    assert _texts(monday) == ["from the desktop", "from the laptop"]
    # Two tasks numbered 1: one of them took the next number (D5).
    assert sorted(task.num for task in monday.tasks) == [1, 2]


def test_an_archive_in_an_older_format_is_backed_up_before_the_merge(
    data_dir: Path,
) -> None:
    friday = date(2026, 8, 26)
    device = _device(data_dir, friday)
    device.add("written on the friday")
    # The other device's archive, written by version 2.1.1 (format 4).
    (data_dir / "archive").mkdir()
    original = FORMATS / "v2.1.1" / "archive" / "2026-08-26.json"
    shutil.copy(original, data_dir / "archive" / "2026-08-26.json")
    device.clock = _on(friday + timedelta(days=1))
    device.ensure_day()
    device.add("first gesture of saturday")
    backup = data_dir / "archive" / "2026-08-26.json.v4.bak"
    assert backup.read_bytes() == original.read_bytes()
    merged = load_archive(friday, data_dir=data_dir)
    assert "written on the friday" in _texts(merged)
    assert "call the bank 2" in _texts(merged)
    assert storage.list_archives(data_dir=data_dir) == [friday]


def test_an_archive_that_does_not_load_is_set_aside_not_lost(data_dir: Path) -> None:
    laptop = _device(data_dir)
    laptop.add("from the laptop")
    (data_dir / "archive").mkdir()
    (data_dir / "archive" / "2026-08-24.json").write_text("{ half delivered")
    laptop.clock = _on(TUESDAY)
    laptop.ensure_day()
    laptop.add("first gesture of tuesday")
    aside = data_dir / "archive" / "2026-08-24.json.unreadable.bak"
    assert aside.read_text() == "{ half delivered"
    assert _texts(load_archive(MONDAY, data_dir=data_dir)) == ["from the laptop"]
    assert storage.list_archives(data_dir=data_dir) == [MONDAY]


def test_a_second_archive_set_aside_keeps_the_first(data_dir: Path) -> None:
    archive_dir = data_dir / "archive"
    archive_dir.mkdir(parents=True)
    (archive_dir / "2026-08-24.json.unreadable.bak").write_text("first")
    (archive_dir / "2026-08-24.json").write_text("second")
    aside = storage.set_archive_aside(MONDAY, data_dir=data_dir)
    assert aside.name == "2026-08-24.json.unreadable-2.bak"
    assert (archive_dir / "2026-08-24.json.unreadable.bak").read_text() == "first"
    assert aside.read_text() == "second"


def test_no_archive_on_disk_is_nothing_to_merge(data_dir: Path) -> None:
    assert storage.archived_day(MONDAY, data_dir=data_dir) is None
