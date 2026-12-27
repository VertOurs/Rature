# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""Joining a folder once the previous one is lost (SPECIFICATION.md §3.17).

A deleted or unmounted data folder leaves memory, or the private copy after
a restart, as this device's only version of its data. Choosing another
folder brings it there, without ever reading the lost one.
"""

import json
import shutil
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest

from rature.core import storage
from rature.core.app import (
    App,
    FolderChangedError,
    JoinOutcome,
    JoinRefusal,
    JoinRefusedError,
)
from rature.core.migrations import CURRENT_VERSION
from rature.core.session import Day
from rature.core.storage import Store, load, load_archive

PARIS = timezone(timedelta(hours=2))
MONDAY = date(2026, 8, 24)
TUESDAY = date(2026, 8, 25)
MONDAY_AT_TEN = datetime(2026, 8, 24, 10, 0, tzinfo=PARIS)


class _Clock:
    def __init__(self) -> None:
        self.now = MONDAY_AT_TEN

    def __call__(self) -> datetime:
        return self.now


@pytest.fixture
def clock() -> _Clock:
    return _Clock()


@pytest.fixture
def lost(tmp_path: Path) -> Path:
    """The chosen data folder, reachable until _lose."""
    folder = tmp_path / "lost" / "rature"
    folder.mkdir(parents=True)
    return folder


@pytest.fixture
def running(lost: Path, clock: _Clock) -> App:
    app = App.start_empty(lost, chosen=True, clock=clock)
    app.add("this device")
    app.add_to_reserve("for later")
    return app


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    """The folder joined instead, empty."""
    chosen = tmp_path / "Sync"
    chosen.mkdir()
    return chosen


def _lose(lost: Path) -> None:
    shutil.rmtree(lost.parent)


def _join(app: App, folder: Path) -> JoinOutcome:
    return app.join_from_memory(app.examine_from_memory(folder))


def _texts(store: Store) -> list[str]:
    return [task.text for task in store.day.tasks]


def _reserve(store: Store) -> list[str]:
    return [item.text for item in store.reserve]


def _with_data(folder: Path, clock: _Clock) -> None:
    other = App.start_empty(folder, chosen=True, clock=clock)
    other.add("other device")


# The folder has no data.json: this device's data goes there.


def test_memory_is_written_into_a_folder_without_data(
    running: App, lost: Path, folder: Path
) -> None:
    _lose(lost)

    shown = running.examine_from_memory(folder)
    outcome = running.join_from_memory(shown)

    assert not shown.has_data
    assert shown.set_aside_as is None
    assert outcome.set_aside is None
    assert _texts(load(data_dir=folder)) == ["this device"]
    assert _reserve(load(data_dir=folder)) == ["for later"]
    assert running.data_dir == folder
    assert not lost.exists()


def test_the_next_gesture_is_written_into_the_joined_folder(
    running: App, lost: Path, folder: Path
) -> None:
    _lose(lost)
    _join(running, folder)

    running.add("next")

    assert _texts(load(data_dir=folder)) == ["this device", "next"]
    assert storage.read_private_copy().data_dir == folder


def test_a_first_sync_over_the_copied_data_does_not_lose_it(
    running: App, lost: Path, folder: Path, clock: _Clock, tmp_path: Path
) -> None:
    # Closed without a gesture, then the other device's file arrives.
    private = storage.private_copy_path()
    _lose(lost)
    _join(running, folder)
    copy = private.read_bytes()
    other = tmp_path / "other device"
    other.mkdir()
    _with_data(other, clock)
    shutil.copyfile(other / "data.json", folder / "data.json")
    private.write_bytes(copy)

    app = App.open(folder, chosen=True, clock=clock)

    assert set(_texts(Store.from_session(app.session))) == {
        "this device",
        "other device",
    }


def test_a_change_that_could_not_be_written_goes_along(
    running: App, lost: Path, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    with monkeypatch.context() as patch:
        patch.setattr(storage, "save", _refuse)
        with pytest.raises(OSError, match="disk full"):
            running.add("never written")
    _lose(lost)

    _join(running, folder)

    assert _texts(load(data_dir=folder)) == ["this device", "never written"]
    assert not running.write_failed


def test_the_lost_archives_are_always_reported(
    running: App, lost: Path, folder: Path
) -> None:
    # The lost folder cannot be read: whether it holds any is unknown.
    _lose(lost)

    assert running.examine_from_memory(folder).archives_stay_in == lost


# The folder has one: taken as is, this device's data kept beside it.


def test_the_data_of_the_folder_is_taken_and_memory_kept_beside(
    running: App, lost: Path, folder: Path, clock: _Clock
) -> None:
    _with_data(folder, clock)
    before = (folder / "data.json").read_bytes()
    _lose(lost)

    shown = running.examine_from_memory(folder)
    outcome = running.join_from_memory(shown)

    assert (folder / "data.json").read_bytes() == before
    assert [task.text for task in running.session.day.tasks] == ["other device"]
    assert shown.set_aside_as == folder / "data.json.20260824-100000.bak"
    assert outcome.set_aside == shown.set_aside_as
    kept = storage.parse_main(outcome.set_aside.read_bytes(), data_dir=folder)
    assert _texts(kept) == ["this device"]
    assert _reserve(kept) == ["for later"]


# Days rolled over in memory have no other place than the new folder.


@pytest.mark.parametrize("has_data", [False, True])
def test_a_day_not_archived_yet_is_archived_in_the_joined_folder(
    running: App, lost: Path, folder: Path, clock: _Clock, *, has_data: bool
) -> None:
    if has_data:
        _with_data(folder, clock)
    clock.now += timedelta(days=1)
    running.ensure_day()
    _lose(lost)

    _join(running, folder)

    assert [task.text for task in load_archive(MONDAY, data_dir=folder).tasks] == [
        "this device"
    ]
    assert running.session.day.date == TUESDAY


def test_a_day_already_archived_there_is_merged(
    running: App, lost: Path, folder: Path, clock: _Clock
) -> None:
    _with_data(folder, clock)
    clock.now += timedelta(days=1)
    App.open(folder, chosen=True, clock=clock).add("next day")
    running.ensure_day()
    _lose(lost)

    _join(running, folder)

    archived = load_archive(MONDAY, data_dir=folder)
    assert {task.text for task in archived.tasks} == {"this device", "other device"}


def test_an_archive_there_that_does_not_load_is_kept_aside(
    running: App, lost: Path, folder: Path, clock: _Clock
) -> None:
    clock.now += timedelta(days=1)
    running.ensure_day()
    (folder / "archive").mkdir()
    (folder / "archive" / "2026-08-24.json").write_text("{damaged")
    _lose(lost)

    _join(running, folder)

    assert load_archive(MONDAY, data_dir=folder).date == MONDAY
    (aside,) = (folder / "archive").glob("*.unreadable.bak")
    assert aside.read_text() == "{damaged"


def test_a_file_half_delivered_after_the_join_is_waited_for(
    running: App, lost: Path, folder: Path, clock: _Clock
) -> None:
    (lost / "data.json").unlink()
    running.poll()  # the lost file starts the 30 seconds
    _lose(lost)
    clock.now += timedelta(minutes=5)
    _join(running, folder)

    (folder / "data.json").write_text("{half delivered")

    running.poll()


# Refused, changed or failed: memory stays whole, for another folder.


def test_a_folder_that_cannot_be_joined_is_refused(
    running: App, lost: Path, folder: Path
) -> None:
    (folder / "data.json").write_text("{half delivered")
    _lose(lost)

    with pytest.raises(JoinRefusedError) as refused:
        running.examine_from_memory(folder)

    assert refused.value.reason is JoinRefusal.UNREADABLE


def test_data_delivered_since_the_dialog_changes_the_preview(
    running: App, lost: Path, folder: Path, clock: _Clock
) -> None:
    _lose(lost)
    shown = running.examine_from_memory(folder)
    _with_data(folder, clock)

    with pytest.raises(FolderChangedError) as changed:
        running.join_from_memory(shown)

    assert changed.value.preview is not None
    assert changed.value.preview.has_data
    assert _texts(load(data_dir=folder)) == ["other device"]
    assert running.data_dir == lost


@pytest.mark.parametrize("readable", [True, False])
def test_data_delivered_during_the_join_is_not_replaced(
    running: App,
    lost: Path,
    folder: Path,
    clock: _Clock,
    monkeypatch: pytest.MonkeyPatch,
    *,
    readable: bool,
) -> None:
    clock.now += timedelta(days=1)
    running.ensure_day()
    _lose(lost)
    write_archive = storage.archive

    def deliver_meanwhile(*args: Any, **kwargs: Any) -> Path:
        path = write_archive(*args, **kwargs)
        if readable:
            _with_data(folder, clock)
        else:
            (folder / "data.json").write_text("{half delivered")
        return path

    monkeypatch.setattr(storage, "archive", deliver_meanwhile)
    with pytest.raises(FolderChangedError) as changed:
        _join(running, folder)

    if readable:
        assert changed.value.preview is not None
        assert changed.value.preview.has_data
        assert _texts(load(data_dir=folder)) == ["other device"]
    else:
        assert changed.value.refusal is JoinRefusal.UNREADABLE
    assert running.data_dir == lost


def test_a_folder_that_broke_since_the_dialog_is_refused(
    running: App, lost: Path, folder: Path
) -> None:
    _lose(lost)
    shown = running.examine_from_memory(folder)
    (folder / "data.json").write_text("{half delivered")

    with pytest.raises(FolderChangedError) as changed:
        running.join_from_memory(shown)

    assert changed.value.refusal is JoinRefusal.UNREADABLE


def _refuse(*_args: object, **_kwargs: object) -> None:
    raise OSError("disk full")


@pytest.mark.parametrize(
    ("has_data", "failing"), [(False, "create"), (True, "keep_aside")]
)
def test_a_failed_write_leaves_memory_ready_for_another_folder(
    running: App,
    lost: Path,
    folder: Path,
    clock: _Clock,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    *,
    has_data: bool,
    failing: str,
) -> None:
    if has_data:
        _with_data(folder, clock)
    clock.now += timedelta(days=1)
    running.ensure_day()
    _lose(lost)
    with monkeypatch.context() as patch:
        patch.setattr(storage, failing, _refuse)
        with pytest.raises(OSError, match="disk full"):
            _join(running, folder)
    assert running.data_dir == lost
    another = tmp_path / "Another"
    another.mkdir()

    _join(running, another)

    assert _reserve(load(data_dir=another)) == ["for later", "this device"]
    assert load_archive(MONDAY, data_dir=another).date == MONDAY


def test_an_archive_from_a_newer_version_refuses_the_folder(
    running: App, lost: Path, folder: Path, clock: _Clock
) -> None:
    for _ in range(2):
        clock.now += timedelta(days=1)
        running.ensure_day()
    path = storage.archive(Day(date=TUESDAY), data_dir=folder)
    raw = json.loads(path.read_text())
    raw["version"] = CURRENT_VERSION + 1
    path.write_text(json.dumps(raw))
    before = path.read_bytes()
    _lose(lost)

    with pytest.raises(FolderChangedError) as changed:
        _join(running, folder)

    assert changed.value.refusal is JoinRefusal.NEWER_VERSION
    assert path.read_bytes() == before
    # Found before writing the day that comes first.
    assert list((folder / "archive").iterdir()) == [path]
    assert running.data_dir == lost


# At startup, memory is gone too: the private copy stands in for it.


def test_after_a_restart_the_private_copy_is_joined(
    running: App, lost: Path, folder: Path, clock: _Clock
) -> None:
    _lose(lost)
    clock.now += timedelta(days=30)

    app = App.from_private_copy(lost, clock=clock)
    assert app is not None
    _join(app, folder)

    assert _reserve(load(data_dir=folder)) == ["for later", "this device"]
    assert load_archive(MONDAY, data_dir=folder).date == MONDAY


def test_a_copy_older_than_thirty_days_is_not_used(
    running: App, lost: Path, clock: _Clock
) -> None:
    clock.now += timedelta(days=31)

    assert App.from_private_copy(lost, clock=clock) is None


def test_the_copy_of_another_folder_is_not_used(
    running: App, tmp_path: Path, clock: _Clock
) -> None:
    assert App.from_private_copy(tmp_path / "elsewhere", clock=clock) is None


@pytest.mark.parametrize("content", [None, "{damaged"])
def test_without_a_copy_that_loads_there_is_nothing_to_join(
    lost: Path, clock: _Clock, content: str | None
) -> None:
    if content is not None:
        path = storage.private_copy_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)

    assert App.from_private_copy(lost, clock=clock) is None
