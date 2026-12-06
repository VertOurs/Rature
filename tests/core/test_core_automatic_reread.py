# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The automatic re-read's side in core (docs/adr/0010, CADRAGE-FUSION.md R10).

The timer lives in ui/; App.poll holds what it does: the read of the return
of focus, and 30 seconds of patience with a file still being delivered.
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
    DataFileUnreadableError,
    DataFolderUnreachableError,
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
