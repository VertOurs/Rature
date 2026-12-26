# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The private copy (docs/adr/0010, CADRAGE-FUSION.md R8, T10).

Each device keeps what it last wrote outside the synced folder; at startup,
it merges that copy with the data file. The tests share one state folder
(conftest.state_dir); _elsewhere gives the other device its own.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, date, datetime, timedelta, timezone
from pathlib import Path

import pytest

from rature.core import storage
from rature.core.app import App, DataFileMissingError, StartupOutcome
from rature.core.migrations import CURRENT_VERSION
from rature.core.storage import load, load_archive

PARIS = timezone(timedelta(hours=2))
MONDAY = date(2026, 8, 24)
FORMATS = Path(__file__).parents[1] / "data" / "formats"


def _on(day: date, hour: int = 10):
    return lambda: datetime(day.year, day.month, day.day, hour, 0, tzinfo=PARIS)


def _device(data_dir: Path, day: date = MONDAY, hour: int = 10) -> App:
    return App.open(data_dir, clock=_on(day, hour))


def _texts(tasks: list) -> list[str]:
    return sorted(task.text for task in tasks)


def _main_bytes(data_dir: Path) -> bytes:
    return (data_dir / "data.json").read_bytes()


@contextmanager
def _elsewhere(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[None]:
    """Run as the other device, with a state folder of its own."""
    with monkeypatch.context() as patch:
        patch.setenv("XDG_STATE_HOME", str(tmp_path / "other-device-state"))
        yield


def _overwritten_while_closed(data_dir: Path) -> None:
    """A laptop's last gesture, overwritten by an older file once it closed."""
    laptop = _device(data_dir)
    laptop.add("from the laptop")
    before = _main_bytes(data_dir)
    laptop.clock = _on(MONDAY, 11)
    laptop.add("overwritten while closed")
    (data_dir / "data.json").write_bytes(before)


def _disk_full(*_args: object, **_kwargs: object) -> str:
    raise OSError("disk full")


# Keeping the copy.


def test_a_write_keeps_a_private_copy_of_what_it_wrote(
    data_dir: Path, state_dir: Path
) -> None:
    _device(data_dir).add("from the laptop")

    copy = storage.read_private_copy()

    assert copy.data_dir == data_dir
    assert copy.written_at == datetime(2026, 8, 24, 8, 0, tzinfo=UTC)
    assert copy.store == load(data_dir=data_dir)
    assert (state_dir / "private-copy.json").stat().st_mode & 0o777 == 0o600
    assert state_dir.stat().st_mode & 0o777 == 0o700


def test_the_copy_lives_in_the_local_state_folder_by_default(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("XDG_STATE_HOME")
    monkeypatch.setenv("HOME", str(tmp_path))

    assert storage.private_copy_path() == (
        tmp_path / ".local" / "state" / "rature" / "private-copy.json"
    )


def test_a_copy_that_cannot_be_kept_leaves_the_gesture_written(
    data_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    monkeypatch.setattr(storage, "keep_private_copy", _disk_full)
    laptop = _device(data_dir)

    with caplog.at_level(logging.WARNING, logger="rature.core.app"):
        laptop.add("from the laptop")

    assert not laptop.write_failed
    assert _texts(load(data_dir=data_dir).day.tasks) == ["from the laptop"]
    assert "could not keep the private copy" in caplog.text


# Merging it at startup (T10).


def test_a_change_overwritten_while_closed_comes_back(data_dir: Path) -> None:
    _overwritten_while_closed(data_dir)

    reopened = _device(data_dir, hour=12)

    expected = ["from the laptop", "overwritten while closed"]
    assert _texts(reopened.session.day.tasks) == expected
    assert _texts(load(data_dir=data_dir).day.tasks) == expected


def test_a_copy_equal_to_the_file_writes_nothing(
    data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _device(data_dir).add("from the laptop")
    before = _main_bytes(data_dir)
    monkeypatch.setattr(storage, "save", _disk_full)

    reopened = _device(data_dir, hour=12)

    assert not reopened.write_failed
    assert _main_bytes(data_dir) == before


def test_a_startup_merge_that_cannot_be_written_still_opens(
    data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A6: the merge stays in memory, behind the write-failure banner.
    _overwritten_while_closed(data_dir)
    monkeypatch.setattr(storage, "save", _disk_full)

    reopened = _device(data_dir, hour=12)

    assert reopened.write_failed
    assert len(reopened.session.day.tasks) == 2
    assert len(load(data_dir=data_dir).day.tasks) == 1


def test_the_copy_of_another_folder_is_ignored(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    first, second = tmp_path / "first", tmp_path / "second"
    _device(second).add("in the second folder")
    _device(first).add("in the first folder")

    with caplog.at_level(logging.INFO, logger="rature.core.app"):
        reopened = _device(second)

    assert _texts(reopened.session.day.tasks) == ["in the second folder"]
    assert "ignored the private copy of another data folder" in caplog.text


@pytest.mark.parametrize(("days", "taken"), [(30, True), (31, False)])
def test_a_copy_older_than_the_traces_is_ignored(
    data_dir: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    *,
    days: int,
    taken: bool,
) -> None:
    # Measured from the date of the file's day, as the purge of the traces
    # it would otherwise outlive.
    _overwritten_while_closed(data_dir)
    later = MONDAY + timedelta(days=days)
    with _elsewhere(monkeypatch, tmp_path):
        _device(data_dir, later).add("much later")

    with caplog.at_level(logging.INFO, logger="rature.core.app"):
        _device(data_dir, later, hour=12)

    assert ("ignored a private copy older than 30 days" in caplog.text) is not taken
    archived = _texts(load_archive(MONDAY, data_dir=data_dir).tasks)
    assert ("overwritten while closed" in archived) is taken


@pytest.mark.parametrize(
    "content",
    ["{ half written", json.dumps({"data_dir": "x", "written_at": "y"})],
)
def test_a_copy_that_does_not_load_is_ignored(
    data_dir: Path, state_dir: Path, caplog: pytest.LogCaptureFixture, content: str
) -> None:
    _device(data_dir).add("from the laptop")
    (state_dir / "private-copy.json").write_text(content)

    with caplog.at_level(logging.WARNING, logger="rature.core.app"):
        reopened = _device(data_dir)

    assert _texts(reopened.session.day.tasks) == ["from the laptop"]
    assert "ignored a private copy that does not load" in caplog.text


def _write_copy(state_dir: Path, data_dir: Path, data: dict) -> None:
    copy = {
        "data_dir": str(data_dir),
        "written_at": "2026-08-27T08:00:00+00:00",
        "data": data,
    }
    (state_dir / "private-copy.json").write_text(json.dumps(copy))


def test_a_copy_from_a_newer_version_is_ignored(
    data_dir: Path, state_dir: Path, caplog: pytest.LogCaptureFixture
) -> None:
    _device(data_dir).add("from the laptop")
    _write_copy(state_dir, data_dir, {"version": CURRENT_VERSION + 1})

    with caplog.at_level(logging.WARNING, logger="rature.core.app"):
        reopened = _device(data_dir)

    assert _texts(reopened.session.day.tasks) == ["from the laptop"]
    assert "ignored a private copy that does not load" in caplog.text


def test_a_copy_in_an_older_format_is_migrated_then_merged(
    data_dir: Path, state_dir: Path
) -> None:
    thursday = date(2026, 8, 27)
    _device(data_dir, thursday).add("from the laptop")
    older = json.loads((FORMATS / "v2.1.1" / "data.json").read_text())
    _write_copy(state_dir, data_dir, older)

    reopened = _device(data_dir, thursday, hour=12)

    texts = _texts(reopened.session.day.tasks)
    assert "from the laptop" in texts
    assert "prepare the slides 2" in texts


# The ways out of a missing or unreadable file (SPECIFICATION.md §3.6).


def _file_lost_while_closed(data_dir: Path) -> None:
    """A laptop's gestures, then a folder left without its data file."""
    laptop = _device(data_dir)
    laptop.add("only on the laptop")
    laptop.add_to_reserve("in the laptop's reserve")
    (data_dir / "data.json").unlink()


def test_start_empty_merges_the_copy_into_the_file_it_writes(data_dir: Path) -> None:
    _file_lost_while_closed(data_dir)
    with pytest.raises(DataFileMissingError):
        _device(data_dir, hour=11)

    restarted = App.start_empty(data_dir, clock=_on(MONDAY, 11))

    assert restarted.startup is StartupOutcome.STARTED_EMPTY
    assert not restarted.write_failed
    assert _texts(restarted.session.day.tasks) == ["only on the laptop"]
    written = load(data_dir=data_dir)
    assert _texts(written.day.tasks) == ["only on the laptop"]
    assert _texts(written.reserve) == ["in the laptop's reserve"]
    assert storage.read_private_copy().store == written


def test_start_empty_merges_the_copy_after_setting_a_file_aside(
    data_dir: Path,
) -> None:
    _file_lost_while_closed(data_dir)
    (data_dir / "data.json").write_text("{ half written")

    restarted = App.start_empty(data_dir, clock=_on(MONDAY, 11))

    assert _texts(load(data_dir=data_dir).day.tasks) == ["only on the laptop"]
    assert _texts(restarted.session.reserve) == ["in the laptop's reserve"]
    assert len(list(data_dir.glob("data.json.*.bak"))) == 1


def test_start_empty_with_a_copy_from_an_earlier_day_archives_that_day(
    data_dir: Path,
) -> None:
    _file_lost_while_closed(data_dir)
    tuesday = MONDAY + timedelta(days=1)

    restarted = App.start_empty(data_dir, clock=_on(tuesday))

    assert restarted.session.day.date == tuesday
    assert _texts(load_archive(MONDAY, data_dir=data_dir).tasks) == [
        "only on the laptop"
    ]
    assert _texts(load(data_dir=data_dir).reserve) == [
        "in the laptop's reserve",
        "only on the laptop",
    ]


def test_what_start_empty_brought_back_merges_with_the_file_that_returns(
    data_dir: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    laptop = _device(data_dir)
    laptop.add("seen by the other device")
    delivered = _main_bytes(data_dir)
    laptop.clock = _on(MONDAY, 11)
    laptop.add("never synced")
    (data_dir / "data.json").unlink()
    restarted = App.start_empty(data_dir, clock=_on(MONDAY, 12))

    (data_dir / "data.json").write_bytes(delivered)
    restarted.poll()

    expected = ["never synced", "seen by the other device"]
    assert _texts(restarted.session.day.tasks) == expected
    assert _texts(load(data_dir=data_dir).day.tasks) == expected


def test_start_empty_ignores_the_copy_of_another_folder(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    first, second = tmp_path / "first", tmp_path / "second"
    _device(first).add("in the first folder")
    second.mkdir()

    with caplog.at_level(logging.INFO, logger="rature.core.app"):
        started = App.start_empty(second, clock=_on(MONDAY, 11))

    assert started.session.day.tasks == []
    assert load(data_dir=second).day.tasks == []
    assert "ignored the private copy of another data folder" in caplog.text


def test_start_empty_ignores_a_copy_older_than_the_traces(
    data_dir: Path, caplog: pytest.LogCaptureFixture
) -> None:
    _file_lost_while_closed(data_dir)
    later = MONDAY + timedelta(days=31)

    with caplog.at_level(logging.INFO, logger="rature.core.app"):
        started = App.start_empty(data_dir, clock=_on(later))

    assert started.session.day.tasks == []
    assert load(data_dir=data_dir).reserve == []
    assert "ignored a private copy older than 30 days" in caplog.text


def test_a_copy_start_empty_cannot_write_stays_in_memory_and_on_disk(
    data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _file_lost_while_closed(data_dir)
    kept = storage.read_private_copy()
    save = storage.save
    monkeypatch.setattr(storage, "save", _disk_full)

    restarted = App.start_empty(data_dir, clock=_on(MONDAY, 11))

    assert restarted.write_failed  # §3.6 situation 3, the banner
    assert _texts(restarted.session.day.tasks) == ["only on the laptop"]
    assert not (data_dir / "data.json").exists()
    assert storage.read_private_copy() == kept
    monkeypatch.setattr(storage, "save", save)
    restarted.add("first gesture")
    assert not restarted.write_failed
    assert _texts(load(data_dir=data_dir).day.tasks) == [
        "first gesture",
        "only on the laptop",
    ]


def test_save_device_data_loses_nothing_the_copy_holds(data_dir: Path) -> None:
    # Memory already holds it: the copy is what memory last wrote, and a
    # copy older than memory was merged into it at startup.
    _overwritten_while_closed(data_dir)
    laptop = _device(data_dir, hour=12)
    (data_dir / "data.json").unlink()

    laptop.save_device_data()

    expected = ["from the laptop", "overwritten while closed"]
    assert _texts(load(data_dir=data_dir).day.tasks) == expected
    assert storage.read_private_copy().store == load(data_dir=data_dir)


# Joining a folder.


def test_joining_a_folder_starts_the_copy_again(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    local, chosen = tmp_path / "local", tmp_path / "Sync" / "rature"
    chosen.mkdir(parents=True)
    with _elsewhere(monkeypatch, tmp_path):
        App.start_empty(chosen, chosen=True, clock=_on(MONDAY)).add("other device")
    laptop = _device(local)
    laptop.add("local task")

    laptop.join(laptop.examine(chosen))

    assert not storage.private_copy_path().exists()
    laptop.add("after joining")
    assert storage.read_private_copy().data_dir == chosen


def test_a_copy_that_cannot_be_removed_does_not_stop_the_join(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    local, chosen = tmp_path / "local", tmp_path / "Sync" / "rature"
    chosen.mkdir(parents=True)
    laptop = _device(local)
    laptop.add("local task")
    monkeypatch.setattr(storage, "forget_private_copy", _disk_full)

    with caplog.at_level(logging.WARNING, logger="rature.core.app"):
        laptop.join(laptop.examine(chosen))

    assert laptop.data_dir == chosen
    assert "could not remove the private copy" in caplog.text
