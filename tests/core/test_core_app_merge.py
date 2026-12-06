# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The merge wired into App (docs/adr/0010, CADRAGE-FUSION.md R7 to R9, R11).

Two devices share a temporary folder, standing in for the sync tool, each
an App with its own clock. T4, T10 and T11 of the scoping sheet, and the
archives that merge instead of being overwritten.
"""

from __future__ import annotations

import json
import logging
import shutil
from datetime import UTC, date, datetime, timedelta, timezone
from pathlib import Path

import pytest

from rature.core import storage
from rature.core.app import App
from rature.core.migrations import FutureVersionError
from rature.core.models import Origin, Task, Trace, TraceList
from rature.core.session import Day
from rature.core.storage import load, load_archive

PARIS = timezone(timedelta(hours=2))
MONDAY = date(2026, 8, 24)
TUESDAY = date(2026, 8, 25)
FORMATS = Path(__file__).parents[1] / "data" / "formats"


def _on(day: date, hour: int = 10, minute: int = 0):
    return lambda: datetime(day.year, day.month, day.day, hour, minute, tzinfo=PARIS)


def _device(data_dir: Path, day: date = MONDAY) -> App:
    return App.open(data_dir, clock=_on(day))


def _texts(day: Day) -> list[str]:
    return sorted(task.text for task in day.tasks)


def _main_bytes(data_dir: Path) -> bytes:
    return (data_dir / "data.json").read_bytes()


def _count_writes(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    writes: list[int] = []
    real_save = storage.save

    def counting(*args: object, **kwargs: object) -> str:
        writes.append(1)
        return real_save(*args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(storage, "save", counting)
    return writes


def _overwritten(data_dir: Path) -> App:
    """A laptop whose last gesture the sync tool overwrote with the desktop's.

    The desktop wrote from what it read before that gesture: the file holds
    "from the desktop", the laptop's memory "overwritten on the way".
    """
    laptop = _device(data_dir)
    laptop.add("from the laptop")
    desktop = _device(data_dir)
    before = _main_bytes(data_dir)
    laptop.clock = _on(MONDAY, 11)
    laptop.add("overwritten on the way")
    (data_dir / "data.json").write_bytes(before)
    desktop.clock = _on(MONDAY, 12)
    desktop.add("from the desktop")
    laptop.clock = _on(MONDAY, 13)
    return laptop


# Reading merges (docs/adr/0010, "When the merge writes", R9).


def test_a_strike_the_sync_tool_overwrote_comes_back(data_dir: Path) -> None:
    # T4, the scenario of 1 December: a task struck on one device, the file
    # overwritten by the other's; after the merge, the task is struck.
    laptop = _device(data_dir)
    plumber = laptop.add("call the plumber")
    desktop = _device(data_dir)
    before = _main_bytes(data_dir)
    laptop.clock = _on(MONDAY, 11)
    laptop.strike(plumber.id)
    (data_dir / "data.json").write_bytes(before)
    desktop.clock = _on(MONDAY, 12)
    desktop.add("buy stamps")
    laptop.clock = _on(MONDAY, 13)

    laptop.catch_up()

    expected = [("call the plumber", True), ("buy stamps", False)]
    stored = load(data_dir=data_dir).day.tasks
    assert [(task.text, task.done) for task in stored] == expected
    assert [(task.text, task.done) for task in laptop.session.day.tasks] == expected
    assert laptop.take_reloaded()


def test_a_merge_written_at_once_keeps_every_task(data_dir: Path) -> None:
    laptop = _overwritten(data_dir)

    laptop.catch_up()

    assert _texts(load(data_dir=data_dir).day) == [
        "from the desktop",
        "from the laptop",
        "overwritten on the way",
    ]
    assert sorted(task.num for task in laptop.session.day.tasks) == [1, 2, 3]


def test_a_merge_equal_to_the_file_writes_nothing(
    data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # T11: the laptop holds nothing the desktop's file lacks.
    laptop = _device(data_dir)
    laptop.add("from the laptop")
    _device(data_dir).add("from the desktop")
    writes = _count_writes(monkeypatch)

    laptop.catch_up()

    assert writes == []
    assert _texts(laptop.session.day) == ["from the desktop", "from the laptop"]


def test_two_open_devices_settle_after_one_exchange(
    data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # T11: no back and forth between two devices left open.
    laptop = _device(data_dir)
    laptop.add("from the laptop")
    desktop = _device(data_dir)
    before = _main_bytes(data_dir)
    laptop.add("overwritten on the way")
    (data_dir / "data.json").write_bytes(before)
    desktop.add("from the desktop")
    laptop.catch_up()
    writes = _count_writes(monkeypatch)

    desktop.catch_up()
    laptop.catch_up()
    desktop.catch_up()

    assert writes == []
    assert laptop.session.day.tasks == desktop.session.day.tasks


def test_a_merge_that_cannot_be_written_stays_and_is_tried_again(
    data_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    # A6: as a gesture's failed write, and the next read tries again.
    laptop = _overwritten(data_dir)

    def disk_full(*_args: object, **_kwargs: object) -> str:
        raise OSError("disk full")

    with monkeypatch.context() as patch, caplog.at_level(logging.WARNING):
        patch.setattr(storage, "save", disk_full)
        laptop.catch_up()
        assert laptop.write_failed
        laptop.catch_up()
    assert caplog.text.count("could not write the merged data") == 1
    assert len(laptop.session.day.tasks) == 3
    assert len(load(data_dir=data_dir).day.tasks) == 2

    laptop.catch_up()

    assert not laptop.write_failed
    assert len(load(data_dir=data_dir).day.tasks) == 3


def test_a_merge_is_logged_with_counts_and_no_text(
    data_dir: Path, caplog: pytest.LogCaptureFixture
) -> None:
    # R11: one INFO line per merge that changes something.
    laptop = _overwritten(data_dir)

    with caplog.at_level(logging.INFO, logger="rature.core.app"):
        laptop.catch_up()

    assert (
        "merged the data file: 1 added, 0 removed, 0 replaced, 0 renumbered"
        in caplog.text
    )
    assert "from the" not in caplog.text


def test_a_merge_that_only_reorders_is_logged_too(
    data_dir: Path, caplog: pytest.LogCaptureFixture
) -> None:
    laptop = _device(data_dir)
    first = laptop.add("first")
    second = laptop.add("second")
    desktop = App.open(data_dir, clock=_on(MONDAY, 11))
    desktop.move_before(second.id, first.id)
    laptop.clock = _on(MONDAY, 12)

    with caplog.at_level(logging.INFO, logger="rature.core.app"):
        laptop.catch_up()

    assert [task.text for task in laptop.session.day.tasks] == ["second", "first"]
    assert (
        "merged the data file: 0 added, 0 removed, 0 replaced, 0 renumbered"
        in caplog.text
    )


def test_a_merge_that_changes_nothing_logs_nothing(
    data_dir: Path, caplog: pytest.LogCaptureFixture
) -> None:
    laptop = _device(data_dir)
    laptop.add("from the laptop")
    before = _main_bytes(data_dir)
    (data_dir / "data.json").write_bytes(before + b"\n")

    with caplog.at_level(logging.INFO, logger="rature.core.app"):
        assert laptop.reread()

    assert "merged the data file" not in caplog.text


@pytest.mark.parametrize(("minute", "noted"), [(4, False), (5, False), (6, True)])
def test_a_time_from_the_future_is_noted(
    data_dir: Path, caplog: pytest.LogCaptureFixture, *, minute: int, noted: bool
) -> None:
    # docs/adr/0010: more than 5 minutes ahead, the sign of a clock set wrong.
    laptop = _device(data_dir)
    laptop.add("from the laptop")
    App.open(data_dir, clock=_on(MONDAY, 10, minute)).add("from ahead")

    with caplog.at_level(logging.WARNING, logger="rature.core.app"):
        laptop.catch_up()

    assert ("time in the future" in caplog.text) is noted


@pytest.mark.parametrize(("days", "kept"), [(30, True), (31, False)])
def test_a_trace_leaves_the_file_thirty_days_after_its_date(
    data_dir: Path, *, days: int, kept: bool
) -> None:
    # A9: the file-level traces are purged at every write, from the date of
    # the day written.
    laptop = _device(data_dir)
    laptop.add("from the laptop")
    old = Trace(id="old", list=TraceList.RESERVE, at=datetime(2026, 8, 24, tzinfo=UTC))
    laptop.session.removed.append(old)
    laptop.clock = _on(MONDAY + timedelta(days=days))
    laptop.ensure_day()

    laptop.add("a month later")

    assert (old in load(data_dir=data_dir).removed) is kept


def test_a_deletion_the_other_device_overrode_leaves_the_undo_stack(
    data_dir: Path,
) -> None:
    # SPECIFICATION.md §3.2: only entries still in the journal can be undone.
    laptop = _device(data_dir)
    plumber = laptop.add("call the plumber")
    desktop = _device(data_dir)
    before = _main_bytes(data_dir)
    laptop.clock = _on(MONDAY, 11)
    laptop.delete(plumber.id)
    assert laptop.can_undo
    (data_dir / "data.json").write_bytes(before)
    desktop.clock = _on(MONDAY, 12)
    desktop.strike(plumber.id)

    laptop.catch_up()

    assert [task.text for task in laptop.session.day.tasks] == ["call the plumber"]
    assert not laptop.can_undo


def test_a_task_back_from_tomorrow_leaves_the_undo_stack(data_dir: Path) -> None:
    laptop = _device(data_dir)
    plumber = laptop.add("call the plumber")
    desktop = _device(data_dir)
    before = _main_bytes(data_dir)
    laptop.clock = _on(MONDAY, 11)
    laptop.delete(plumber.id)
    (data_dir / "data.json").write_bytes(before)
    desktop.clock = _on(MONDAY, 12)
    desktop.move_to_tomorrow(plumber.id)
    laptop.clock = _on(MONDAY, 13)
    laptop.catch_up()
    assert laptop.can_undo

    laptop.move_to_today(plumber.id)

    assert not laptop.can_undo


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


def test_a_day_ended_by_a_merge_joins_the_pending_archive_of_its_date(
    data_dir: Path,
) -> None:
    # Monday waits in the laptop's memory, with a task the sync tool
    # overwrote in the file; the file, still Monday's, ends that day again
    # at the merge. One archive, holding what each version of Monday held.
    laptop = _overwritten(data_dir)
    laptop.clock = _on(TUESDAY)
    laptop.ensure_day()

    laptop.catch_up()

    assert _texts(load_archive(MONDAY, data_dir=data_dir)) == [
        "from the desktop",
        "from the laptop",
        "overwritten on the way",
    ]
    assert storage.list_archives(data_dir=data_dir) == [MONDAY]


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


def test_an_archive_holding_another_day_is_set_aside(data_dir: Path) -> None:
    # Renamed by hand, say: it cannot be merged with Monday.
    laptop = _device(data_dir)
    laptop.add("from the laptop")
    storage.archive(Day(date=TUESDAY), data_dir=data_dir)
    archive_dir = data_dir / "archive"
    (archive_dir / "2026-08-25.json").rename(archive_dir / "2026-08-24.json")
    laptop.clock = _on(TUESDAY)
    laptop.ensure_day()

    laptop.add("first gesture of tuesday")

    assert (archive_dir / "2026-08-24.json.unreadable.bak").exists()
    assert _texts(load_archive(MONDAY, data_dir=data_dir)) == ["from the laptop"]


def test_an_archive_from_a_newer_version_stops_the_write(data_dir: Path) -> None:
    # SPECIFICATION.md §2.9, "Two versions": never written over, like the
    # main file.
    laptop = _device(data_dir)
    laptop.add("from the laptop")
    _archive_written_elsewhere(data_dir, "from the desktop")
    path = data_dir / "archive" / "2026-08-24.json"
    raw = json.loads(path.read_text())
    raw["version"] += 1
    path.write_text(json.dumps(raw))
    archive_before, main_before = path.read_bytes(), _main_bytes(data_dir)
    laptop.clock = _on(TUESDAY)
    laptop.ensure_day()

    with pytest.raises(FutureVersionError):
        laptop.add("never written")

    assert path.read_bytes() == archive_before
    assert _main_bytes(data_dir) == main_before
    assert not list((data_dir / "archive").glob("*.bak"))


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


def test_a_failed_change_the_file_already_holds_lifts_the_failure(
    data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The other device made the same change later: nothing lives only in
    # memory any more, and nothing is written.
    laptop = _device(data_dir)
    plumber = laptop.add("call the plumber")
    desktop = _device(data_dir)
    laptop.clock = _on(MONDAY, 11)

    def disk_full(*_args: object, **_kwargs: object) -> str:
        raise OSError("disk full")

    with monkeypatch.context() as patch:
        patch.setattr(storage, "save", disk_full)
        with pytest.raises(OSError, match="disk full"):
            laptop.strike(plumber.id)
    assert laptop.write_failed
    desktop.clock = _on(MONDAY, 12)
    desktop.strike(plumber.id)
    writes = _count_writes(monkeypatch)

    laptop.catch_up()

    assert not laptop.write_failed
    assert writes == []
    assert laptop.session.day.tasks[0].done


def test_a_day_the_merge_ends_joins_the_archives_waiting(data_dir: Path) -> None:
    # docs/adr/0010, "Two versions at different dates": the laptop's
    # Tuesday ends with the desktop's Wednesday, behind its own Monday.
    wednesday = TUESDAY + timedelta(days=1)
    laptop = _device(data_dir)
    laptop.add("monday on the laptop")
    desktop = _device(data_dir, wednesday)
    laptop.clock = _on(TUESDAY)
    laptop.ensure_day()
    desktop.add("wednesday on the desktop")
    laptop.clock = _on(wednesday)
    laptop.catch_up()

    laptop.add("wednesday on the laptop")

    assert laptop.take_written_archives() == [MONDAY, TUESDAY]
    assert _texts(load(data_dir=data_dir).day) == [
        "wednesday on the desktop",
        "wednesday on the laptop",
    ]


def test_a_failed_write_with_an_archive_waiting_stays_failed(
    data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The file holds all the day, but Monday's archive lives only in memory.
    laptop = _device(data_dir)
    laptop.add("from the laptop")
    laptop.clock = _on(TUESDAY)
    laptop.ensure_day()

    def disk_full(*_args: object, **_kwargs: object) -> None:
        raise OSError("disk full")

    with monkeypatch.context() as patch:
        patch.setattr(storage, "archive", disk_full)
        with pytest.raises(OSError, match="disk full"):
            laptop.lock()
    desktop = App.open(data_dir, clock=_on(TUESDAY, 11))
    desktop.lock()
    laptop.clock = _on(TUESDAY, 12)

    laptop.catch_up()

    assert laptop.write_failed
    laptop.add_to_reserve("next gesture")
    assert not laptop.write_failed
    assert laptop.take_written_archives() == [MONDAY]


def test_a_merge_the_other_device_wrote_first_ends_the_failure(
    data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The desktop wrote the very merge the laptop could not: nothing to write.
    laptop = _device(data_dir)
    laptop.add("first")
    desktop = _device(data_dir)
    old = _main_bytes(data_dir)
    laptop.clock = _on(MONDAY, 11)
    laptop.add("second")
    desktop.catch_up()
    (data_dir / "data.json").write_bytes(old)

    def disk_full(*_args: object, **_kwargs: object) -> str:
        raise OSError("disk full")

    with monkeypatch.context() as patch:
        patch.setattr(storage, "save", disk_full)
        laptop.catch_up()
    assert laptop.write_failed
    desktop.catch_up()
    writes = _count_writes(monkeypatch)

    laptop.catch_up()
    laptop.catch_up()

    assert writes == []
    assert not laptop.write_failed


def test_a_changed_file_at_a_past_date_rolls_over_before_the_gesture(
    data_dir: Path,
) -> None:
    # SPECIFICATION.md §2.9: data read again at a past date rolls over first.
    laptop = _device(data_dir)
    laptop.add("from the laptop")
    _device(data_dir).add("from the desktop")
    laptop.clock = _on(TUESDAY)

    laptop.add("first gesture of tuesday")

    stored = load(data_dir=data_dir)
    assert stored.day.date == TUESDAY
    assert "first gesture of tuesday" in _texts(stored.day)
    assert _texts(load_archive(MONDAY, data_dir=data_dir)) == [
        "from the desktop",
        "from the laptop",
    ]


def test_a_day_the_merge_ends_merges_with_the_one_waiting(data_dir: Path) -> None:
    # Both devices ended Monday: one archive to write, holding both.
    laptop = _device(data_dir)
    laptop.add("from the laptop")
    desktop = _device(data_dir)
    laptop.clock = _on(TUESDAY)
    laptop.ensure_day()
    desktop.clock = _on(MONDAY, 11)
    desktop.add("evening, on the desktop")

    laptop.catch_up()

    assert laptop.take_written_archives() == [MONDAY]
    assert _texts(load_archive(MONDAY, data_dir=data_dir)) == [
        "evening, on the desktop",
        "from the laptop",
    ]


def test_the_archives_waiting_are_written_oldest_first(data_dir: Path) -> None:
    # The sync tool delivers Monday's file again after Tuesday's: the day it
    # ends is older than the one already waiting.
    laptop = _device(data_dir)
    laptop.add("monday")
    monday_file = _main_bytes(data_dir)
    laptop.clock = _on(TUESDAY)
    laptop.ensure_day()
    laptop.add("tuesday")
    laptop.clock = _on(TUESDAY + timedelta(days=1))
    laptop.ensure_day()
    assert laptop.take_written_archives() == [MONDAY]
    (data_dir / "data.json").write_bytes(monday_file)

    laptop.catch_up()

    assert laptop.take_written_archives() == [MONDAY, TUESDAY]


def test_joining_a_folder_drops_a_merge_left_unwritten(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    local, chosen = tmp_path / "local", tmp_path / "Sync" / "rature"
    laptop = _overwritten(local)
    chosen.mkdir(parents=True)
    storage.save(load(data_dir=local), data_dir=chosen)

    def disk_full(*_args: object, **_kwargs: object) -> str:
        raise OSError("disk full")

    with monkeypatch.context() as patch:
        patch.setattr(storage, "save", disk_full)
        laptop.catch_up()
        laptop.join(laptop.examine(chosen))
    writes = _count_writes(monkeypatch)

    laptop.catch_up()

    assert writes == []
    assert not laptop.write_failed
