# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The automatic re-read's side in core (docs/adr/0010, CADRAGE-FUSION.md R10).

The timer lives in ui/; App.poll holds what it does: one more read, and 30
seconds of patience with a file still being delivered. The same 30 seconds
hold before a gesture, on Try Again and at startup (Opening).
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from rature.core import storage
from rature.core.app import (
    App,
    DataFileMissingError,
    DataFileNotReadyError,
    DataFileUnreadableError,
    DataFolderUnreachableError,
    Opening,
    StartupOutcome,
)
from rature.core.migrations import FutureVersionError
from rature.core.storage import load

PARIS = timezone(timedelta(hours=2))
START = datetime(2026, 8, 24, 10, 0, tzinfo=PARIS)


class Clock:
    """A clock the test moves by hand."""

    def __init__(self) -> None:
        self.now = START

    def __call__(self) -> datetime:
        return self.now

    def wait(self, seconds: int) -> None:
        self.now += timedelta(seconds=seconds)


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def laptop(data_dir: Path, clock: Clock) -> App:
    app = App.open(data_dir, clock=clock)
    app.add("from the laptop")
    return app


def _texts(app: App) -> list[str]:
    return sorted(task.text for task in app.session.day.tasks)


def test_a_poll_takes_what_the_other_device_wrote(
    laptop: App, data_dir: Path, clock: Clock
) -> None:
    App.open(data_dir, clock=clock).add("from the desktop")

    laptop.poll()

    assert _texts(laptop) == ["from the desktop", "from the laptop"]
    assert laptop.take_reloaded()


def test_a_poll_writes_a_merge_that_differs(
    laptop: App, data_dir: Path, clock: Clock
) -> None:
    before = (data_dir / "data.json").read_bytes()
    clock.wait(60)
    laptop.add("overwritten on the way")
    (data_dir / "data.json").write_bytes(before)

    laptop.poll()

    assert sorted(task.text for task in load(data_dir=data_dir).day.tasks) == [
        "from the laptop",
        "overwritten on the way",
    ]


def _unreadable(data_dir: Path) -> None:
    (data_dir / "data.json").write_text("half delivered")


def _missing(data_dir: Path) -> None:
    (data_dir / "data.json").unlink()


@pytest.mark.parametrize(
    ("spoil", "error"),
    [(_unreadable, DataFileUnreadableError), (_missing, DataFileMissingError)],
)
def test_a_file_being_delivered_is_ignored_for_thirty_seconds(
    laptop: App, data_dir: Path, clock: Clock, spoil, error: type[Exception]
) -> None:
    spoil(data_dir)

    laptop.poll()
    clock.wait(29)
    laptop.poll()
    clock.wait(1)

    with pytest.raises(error):
        laptop.poll()
    clock.wait(5)
    with pytest.raises(error):
        laptop.poll()


def test_a_file_delivered_in_time_starts_the_wait_again(
    laptop: App, data_dir: Path, clock: Clock
) -> None:
    good = (data_dir / "data.json").read_bytes()
    _unreadable(data_dir)
    laptop.poll()
    clock.wait(25)
    (data_dir / "data.json").write_bytes(good)
    laptop.poll()
    _unreadable(data_dir)

    laptop.poll()
    clock.wait(29)
    laptop.poll()

    clock.wait(1)
    with pytest.raises(DataFileUnreadableError):
        laptop.poll()


def test_any_read_that_succeeds_starts_the_wait_again(
    laptop: App, data_dir: Path, clock: Clock
) -> None:
    # Here the return of focus; a gesture and Try Again read the same way.
    good = (data_dir / "data.json").read_bytes()
    _unreadable(data_dir)
    laptop.poll()
    clock.wait(20)
    (data_dir / "data.json").write_bytes(good)
    laptop.catch_up()
    _unreadable(data_dir)
    clock.wait(20)

    laptop.poll()
    clock.wait(29)
    laptop.poll()

    clock.wait(1)
    with pytest.raises(DataFileUnreadableError):
        laptop.poll()


def test_a_folder_out_of_reach_is_not_waited_for(tmp_path: Path, clock: Clock) -> None:
    folder = tmp_path / "Sync"
    folder.mkdir()
    app = App.start_empty(folder, chosen=True, clock=clock)
    folder.rename(tmp_path / "moved")

    with pytest.raises(DataFolderUnreachableError):
        app.poll()


def test_a_folder_that_refuses_access_is_not_waited_for(
    laptop: App, monkeypatch: pytest.MonkeyPatch
) -> None:
    def refuse(**_kwargs: object) -> bytes:
        raise PermissionError("no access")

    monkeypatch.setattr(storage, "read_main", refuse)

    with pytest.raises(PermissionError):
        laptop.poll()


def test_a_file_from_a_newer_version_is_not_waited_for(
    laptop: App, data_dir: Path
) -> None:
    path = data_dir / "data.json"
    raw = json.loads(path.read_text())
    raw["version"] += 1
    path.write_text(json.dumps(raw))

    with pytest.raises(FutureVersionError):
        laptop.poll()


def test_a_due_rollover_comes_with_the_poll(laptop: App, clock: Clock) -> None:
    clock.wait(24 * 3600)

    laptop.poll()

    assert laptop.session.day.date == START.date() + timedelta(days=1)


# The same patience before a gesture and on Try Again.


@pytest.mark.parametrize(
    ("spoil", "error"),
    [(_unreadable, DataFileUnreadableError), (_missing, DataFileMissingError)],
)
def test_a_gesture_waits_thirty_seconds_for_a_file_being_delivered(
    laptop: App, data_dir: Path, clock: Clock, spoil, error: type[Exception]
) -> None:
    spoil(data_dir)
    left_alone = sorted(path.name for path in data_dir.iterdir())

    with pytest.raises(DataFileNotReadyError) as waiting:
        laptop.add("never written")
    clock.wait(29)
    with pytest.raises(DataFileNotReadyError):
        laptop.add("never written")
    clock.wait(1)

    with pytest.raises(error):
        laptop.add("never written")
    assert isinstance(waiting.value.__cause__, error)
    assert _texts(laptop) == ["from the laptop"]
    assert sorted(path.name for path in data_dir.iterdir()) == left_alone
    assert not laptop.write_failed


def test_a_gesture_and_the_poll_count_the_same_thirty_seconds(
    laptop: App, data_dir: Path, clock: Clock
) -> None:
    _missing(data_dir)
    laptop.poll()
    clock.wait(29)

    with pytest.raises(DataFileNotReadyError):
        laptop.add("never written")
    clock.wait(1)

    with pytest.raises(DataFileMissingError):
        laptop.add("never written")
    with pytest.raises(DataFileMissingError):
        laptop.poll()


def test_a_gesture_made_once_the_file_is_back_is_written(
    laptop: App, data_dir: Path, clock: Clock
) -> None:
    good = (data_dir / "data.json").read_bytes()
    _missing(data_dir)
    with pytest.raises(DataFileNotReadyError):
        laptop.add("too early")
    clock.wait(25)
    (data_dir / "data.json").write_bytes(good)

    laptop.add("once it is back")

    assert sorted(task.text for task in load(data_dir=data_dir).day.tasks) == [
        "from the laptop",
        "once it is back",
    ]
    _missing(data_dir)
    clock.wait(25)
    with pytest.raises(DataFileNotReadyError):
        laptop.add("the wait started again")


def test_try_again_starts_the_wait_again(
    laptop: App, data_dir: Path, clock: Clock
) -> None:
    _unreadable(data_dir)
    laptop.poll()
    clock.wait(30)
    with pytest.raises(DataFileUnreadableError):
        laptop.poll()

    with pytest.raises(DataFileNotReadyError):
        laptop.try_again()
    clock.wait(29)
    laptop.poll()

    clock.wait(1)
    with pytest.raises(DataFileUnreadableError):
        laptop.poll()


def test_try_again_finds_a_file_delivered_meanwhile(
    laptop: App, data_dir: Path, clock: Clock
) -> None:
    good = (data_dir / "data.json").read_bytes()
    _unreadable(data_dir)
    laptop.poll()
    clock.wait(30)
    (data_dir / "data.json").write_bytes(good)
    App.open(data_dir, clock=clock).add("from the desktop")

    assert laptop.try_again()

    assert _texts(laptop) == ["from the desktop", "from the laptop"]


def test_saving_this_devices_data_does_not_wait(
    laptop: App, data_dir: Path, clock: Clock
) -> None:
    # The user decided (SPECIFICATION.md §3.6): written at once.
    _missing(data_dir)
    with pytest.raises(DataFileNotReadyError):
        laptop.add("never written")

    laptop.save_device_data()

    assert [task.text for task in load(data_dir=data_dir).day.tasks] == [
        "from the laptop"
    ]
    laptop.add("written again")
    assert not laptop.write_failed


@pytest.mark.parametrize("read", ["gesture", "try again"])
def test_a_folder_that_refuses_access_is_out_of_reach_at_once(
    laptop: App, monkeypatch: pytest.MonkeyPatch, read: str
) -> None:
    def refuse(**_kwargs: object) -> bytes:
        raise PermissionError("no access")

    monkeypatch.setattr(storage, "read_main", refuse)

    with pytest.raises(DataFolderUnreachableError):
        if read == "gesture":
            laptop.add("never written")
        else:
            laptop.try_again()


# The same patience at startup.


def test_an_opening_returns_the_app_of_a_file_that_loads(
    laptop: App, data_dir: Path, clock: Clock
) -> None:
    opened = Opening(data_dir, clock=clock).attempt()

    assert opened.startup is StartupOutcome.LOADED
    assert _texts(opened) == ["from the laptop"]


def test_an_opening_does_not_wait_on_a_first_launch(
    data_dir: Path, clock: Clock
) -> None:
    opened = Opening(data_dir, clock=clock).attempt()

    assert opened.startup is StartupOutcome.FIRST_LAUNCH
    assert not data_dir.exists()


@pytest.mark.parametrize(
    ("spoil", "error"),
    [(_unreadable, DataFileUnreadableError), (_missing, DataFileMissingError)],
)
def test_an_opening_waits_thirty_seconds_for_a_file_being_delivered(
    laptop: App, data_dir: Path, clock: Clock, spoil, error: type[Exception]
) -> None:
    spoil(data_dir)
    left_alone = sorted(path.name for path in data_dir.iterdir())
    opening = Opening(data_dir, clock=clock)

    with pytest.raises(DataFileNotReadyError) as waiting:
        opening.attempt()
    clock.wait(29)
    with pytest.raises(DataFileNotReadyError):
        opening.attempt()
    clock.wait(1)

    with pytest.raises(error):
        opening.attempt()
    clock.wait(5)
    with pytest.raises(error):
        opening.attempt()
    assert isinstance(waiting.value.__cause__, error)
    assert sorted(path.name for path in data_dir.iterdir()) == left_alone


def test_an_opening_takes_a_file_delivered_while_it_waits(
    laptop: App, data_dir: Path, clock: Clock
) -> None:
    good = (data_dir / "data.json").read_bytes()
    _missing(data_dir)
    opening = Opening(data_dir, clock=clock)
    with pytest.raises(DataFileNotReadyError):
        opening.attempt()
    clock.wait(3)
    (data_dir / "data.json").write_bytes(good)

    opened = opening.attempt()

    assert opened.startup is StartupOutcome.LOADED
    assert _texts(opened) == ["from the laptop"]


def test_a_new_opening_waits_thirty_seconds_again(
    laptop: App, data_dir: Path, clock: Clock
) -> None:
    # Try Again at startup (SPECIFICATION.md §3.6).
    _missing(data_dir)
    first = Opening(data_dir, clock=clock)
    with pytest.raises(DataFileNotReadyError):
        first.attempt()
    clock.wait(30)
    with pytest.raises(DataFileMissingError):
        first.attempt()

    again = Opening(data_dir, clock=clock)

    with pytest.raises(DataFileNotReadyError):
        again.attempt()
    clock.wait(30)
    with pytest.raises(DataFileMissingError):
        again.attempt()


def test_an_opening_does_not_wait_for_a_chosen_folder_out_of_reach(
    tmp_path: Path, clock: Clock
) -> None:
    opening = Opening(tmp_path / "gone", chosen=True, clock=clock)

    with pytest.raises(DataFolderUnreachableError):
        opening.attempt()


def test_an_opening_does_not_wait_for_a_file_from_a_newer_version(
    laptop: App, data_dir: Path, clock: Clock
) -> None:
    path = data_dir / "data.json"
    raw = json.loads(path.read_text())
    raw["version"] += 1
    path.write_text(json.dumps(raw))

    with pytest.raises(FutureVersionError):
        Opening(data_dir, clock=clock).attempt()


def test_start_empty_does_not_wait(laptop: App, data_dir: Path, clock: Clock) -> None:
    # The user decided (SPECIFICATION.md §3.6): written at once.
    _missing(data_dir)
    with pytest.raises(DataFileNotReadyError):
        Opening(data_dir, clock=clock).attempt()

    started = App.start_empty(data_dir, clock=clock)

    assert started.startup is StartupOutcome.STARTED_EMPTY
    assert (data_dir / "data.json").exists()
