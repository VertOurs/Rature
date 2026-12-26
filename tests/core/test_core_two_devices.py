# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""Read before write (SPECIFICATION.md §2.9): two devices, one synced folder.

Each device is an App with its own clock. Sharing a temporary folder stands
in for the sync tool having delivered the file.
"""

import json
import logging
import os
from datetime import UTC, date, datetime, timedelta, timezone
from pathlib import Path

import pytest

from rature.core import storage
from rature.core.app import (
    App,
    Cadence,
    DataFileMissingError,
    DataFileNotReadyError,
    DataFileUnreadableError,
    GestureRefusedError,
)
from rature.core.migrations import FutureVersionError
from rature.core.session import Session
from rature.core.storage import Store, load, load_archive

# Any moment will do: these tests do not look at modification times.
_GESTURE_TIME = datetime(2026, 8, 24, 12, 0, tzinfo=UTC)

PARIS = timezone(timedelta(hours=2))
MONDAY = date(2026, 8, 24)
TUESDAY = date(2026, 8, 25)


def _on(day: date):
    return lambda: datetime(day.year, day.month, day.day, 10, 0, tzinfo=PARIS)


def _device(data_dir: Path, day: date = MONDAY) -> App:
    return App.open(data_dir, clock=_on(day))


def _as_dict(session: Session) -> dict:
    return Store.from_session(session).to_dict()


def _wake_on_tuesday(app: App) -> None:
    app.clock = _on(TUESDAY)
    assert app.ensure_day() is not None


def _main_bytes(data_dir: Path) -> bytes:
    return (data_dir / "data.json").read_bytes()


def test_a_gesture_applies_to_what_the_other_device_wrote(data_dir: Path) -> None:
    laptop = _device(data_dir)
    laptop.add("from the laptop")
    desktop = _device(data_dir)
    desktop.add("from the desktop")

    laptop.add("second from the laptop")

    assert [task.text for task in load(data_dir=data_dir).day.tasks] == [
        "from the laptop",
        "from the desktop",
        "second from the laptop",
    ]


def test_waking_up_before_the_delivery_loses_nothing(data_dir: Path) -> None:
    laptop = _device(data_dir)
    laptop.add("from the laptop")
    desktop = _device(data_dir)
    _wake_on_tuesday(laptop)
    desktop.add("evening, on the desktop")

    laptop.add("first gesture of tuesday")

    archived = load_archive(MONDAY, data_dir=data_dir)
    assert [task.text for task in archived.tasks] == [
        "from the laptop",
        "evening, on the desktop",
    ]
    stored = load(data_dir=data_dir)
    assert stored.day.date == TUESDAY
    assert [task.text for task in stored.day.tasks] == ["first gesture of tuesday"]


def test_a_gesture_on_a_task_redrawn_by_the_second_rollover_applies(
    data_dir: Path,
) -> None:
    # docs/adr/0010, "A deterministic day rollover": the second rollover
    # gives the recurring task the same identifier, so the gesture finds it.
    laptop = _device(data_dir)
    laptop.add_recurring("water the plants", [TUESDAY.weekday()])
    desktop = _device(data_dir)
    _wake_on_tuesday(laptop)
    drawn_first = laptop.session.day.tasks[0]
    assert drawn_first.text == "water the plants"
    desktop.add("evening, on the desktop")

    laptop.strike(drawn_first.id)

    assert laptop.session.day.date == TUESDAY
    redrawn = laptop.session.day.tasks[0]
    assert redrawn.id == drawn_first.id
    assert redrawn.done
    stored = load(data_dir=data_dir)
    assert stored.day.tasks[0].id == drawn_first.id
    assert stored.day.tasks[0].done
    archived = load_archive(MONDAY, data_dir=data_dir)
    assert [task.text for task in archived.tasks] == ["evening, on the desktop"]


def test_undo_is_refused_once_the_other_device_wrote_the_rollover(
    data_dir: Path,
) -> None:
    laptop = _device(data_dir)
    laptop.add("from the laptop")
    laptop.delete(laptop.session.day.tasks[0].id)
    assert laptop.can_undo
    desktop = _device(data_dir, TUESDAY)
    desktop.add("from the desktop")
    before = _main_bytes(data_dir)

    with pytest.raises(GestureRefusedError):
        laptop.undo_last_deletion()

    assert _main_bytes(data_dir) == before
    assert not laptop.can_undo
    assert laptop.session.day.date == TUESDAY


def test_a_file_from_a_future_version_stops_the_gesture_unwritten(
    data_dir: Path,
) -> None:
    laptop = _device(data_dir)
    laptop.add("from the laptop")
    in_memory = _as_dict(laptop.session)
    path = data_dir / "data.json"
    raw = json.loads(path.read_text())
    raw["version"] += 1
    path.write_text(json.dumps(raw))
    before = path.read_bytes()

    with pytest.raises(FutureVersionError):
        laptop.add("never written")

    assert path.read_bytes() == before
    assert _as_dict(laptop.session) == in_memory
    assert storage.list_archives(data_dir=data_dir) == []


def test_a_refused_gesture_leaves_memory_as_the_file_reads(data_dir: Path) -> None:
    laptop = _device(data_dir)
    laptop.add("from the laptop")
    target = laptop.session.day.tasks[0].id
    desktop = _device(data_dir)
    desktop.delete(target)
    desktop.add("from the desktop")

    with pytest.raises(GestureRefusedError):
        laptop.rename(target, "too late")

    assert _as_dict(laptop.session) == load(data_dir=data_dir).to_dict()


def test_a_refused_gesture_that_changed_memory_first_is_taken_back(
    data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    laptop = _device(data_dir)
    laptop.add("from the laptop")
    _device(data_dir).add("from the desktop")
    real_rename = Session.rename

    def rename_then_fail(
        session: Session, task_id: str, text: str, *, now: datetime
    ) -> None:
        real_rename(session, task_id, text, now=now)
        raise ValueError("refused halfway")

    monkeypatch.setattr(Session, "rename", rename_then_fail)
    target = laptop.session.day.tasks[0].id

    with pytest.raises(GestureRefusedError):
        laptop.rename(target, "half done")

    assert _as_dict(laptop.session) == load(data_dir=data_dir).to_dict()


def test_a_refusal_on_unchanged_data_stays_the_error_it_is(data_dir: Path) -> None:
    laptop = _device(data_dir)
    laptop.add("from the laptop")
    session = laptop.session

    with pytest.raises(KeyError):
        laptop.strike("no such task")

    assert laptop.session is session
    assert not laptop.take_reloaded()


def test_undo_never_moves_to_an_older_deletion(data_dir: Path) -> None:
    laptop = _device(data_dir)
    laptop.add("older")
    laptop.add("newer")
    older, newer = (task.id for task in laptop.session.day.tasks)
    laptop.delete(older)
    laptop.delete(newer)
    desktop = _device(data_dir)
    desktop.session.undo_deletion(newer, now=_GESTURE_TIME)
    storage.save(Store.from_session(desktop.session), data_dir=data_dir)

    with pytest.raises(GestureRefusedError):
        laptop.undo_last_deletion()
    assert [task.id for task in laptop.session.day.tasks] == [newer]
    assert laptop.can_undo

    assert laptop.undo_last_deletion().id == older


def test_undo_empties_the_stack_only_after_succeeding(data_dir: Path) -> None:
    laptop = _device(data_dir)
    laptop.add("from the laptop")
    laptop.delete(laptop.session.day.tasks[0].id)
    _device(data_dir).add("from the desktop")

    assert laptop.undo_last_deletion().text == "from the laptop"

    assert not laptop.can_undo
    assert [task.text for task in load(data_dir=data_dir).day.tasks] == [
        "from the laptop",
        "from the desktop",
    ]


def test_undo_with_nothing_on_the_stack_reads_nothing(
    data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    laptop = _device(data_dir)

    def never(**_kwargs: object) -> bytes:
        raise AssertionError("no read expected")

    monkeypatch.setattr(storage, "read_main", never)
    with pytest.raises(ValueError, match="no deletion"):
        laptop.undo_last_deletion()


def test_a_due_rollover_waits_on_an_unchanged_file(data_dir: Path) -> None:
    laptop = _device(data_dir)
    laptop.add("from the laptop")
    laptop.clock = _on(TUESDAY)

    laptop.add("still monday")

    assert laptop.session.day.date == MONDAY
    assert load(data_dir=data_dir).day.date == MONDAY


def test_a_new_modification_time_alone_changes_nothing(data_dir: Path) -> None:
    laptop = _device(data_dir)
    laptop.add("from the laptop")
    session = laptop.session
    os.utime(data_dir / "data.json", (0, 0))

    laptop.add("second")

    assert laptop.session is session
    assert not laptop.take_reloaded()


def test_this_devices_own_writes_are_not_reloads(data_dir: Path) -> None:
    laptop = _device(data_dir)
    laptop.add("first")
    session = laptop.session

    laptop.add("second")

    assert laptop.session is session
    assert not laptop.take_reloaded()


def test_a_fresh_file_is_reported_once(data_dir: Path) -> None:
    laptop = _device(data_dir)
    laptop.add("from the laptop")
    _device(data_dir).add("from the desktop")

    laptop.add("second from the laptop")

    assert laptop.take_reloaded()
    assert not laptop.take_reloaded()


def test_a_file_that_arrives_after_a_first_launch_is_taken(data_dir: Path) -> None:
    laptop = _device(data_dir)
    _device(data_dir).add("from the desktop")

    laptop.add("from the laptop")

    assert [task.text for task in load(data_dir=data_dir).day.tasks] == [
        "from the desktop",
        "from the laptop",
    ]


def test_a_file_that_vanished_stops_the_gesture_unwritten(data_dir: Path) -> None:
    laptop = _device(data_dir)
    laptop.add("from the laptop")
    (data_dir / "data.json").unlink()

    with pytest.raises(DataFileNotReadyError) as stopped:
        laptop.add("never written")

    assert isinstance(stopped.value.__cause__, DataFileMissingError)
    assert not (data_dir / "data.json").exists()


def test_a_file_that_no_longer_loads_stops_the_gesture_unwritten(
    data_dir: Path,
) -> None:
    laptop = _device(data_dir)
    laptop.add("from the laptop")
    (data_dir / "data.json").write_text("not json")

    with pytest.raises(DataFileNotReadyError) as stopped:
        laptop.add("never written")

    assert isinstance(stopped.value.__cause__, DataFileUnreadableError)
    assert (data_dir / "data.json").read_text() == "not json"


def _newer_version(path: Path) -> None:
    raw = json.loads(path.read_text())
    raw["version"] += 1
    path.write_text(json.dumps(raw))


def test_an_unreadable_file_stops_every_read_until_set_aside(data_dir: Path) -> None:
    # SPECIFICATION.md §3.6: a file that does not load is never taken as
    # read, however many times it is read again.
    laptop = _device(data_dir)
    laptop.add("from the laptop")
    path = data_dir / "data.json"
    path.write_text("half delivered")

    for _ in range(2):
        with pytest.raises(DataFileNotReadyError):
            laptop.add("never written")
    with pytest.raises(DataFileNotReadyError):
        laptop.try_again()
    with pytest.raises(DataFileUnreadableError):
        laptop.catch_up()
    assert path.read_text() == "half delivered"

    laptop.save_device_data()

    (aside,) = data_dir.glob("data.json.*.bak")
    assert aside.read_text() == "half delivered"
    assert [task.text for task in load(data_dir=data_dir).day.tasks] == [
        "from the laptop"
    ]


def test_a_newer_file_stops_every_read_and_every_write(data_dir: Path) -> None:
    laptop = _device(data_dir)
    laptop.add("from the laptop")
    path = data_dir / "data.json"
    _newer_version(path)
    before = path.read_bytes()

    for _ in range(2):
        with pytest.raises(FutureVersionError):
            laptop.add("never written")
    with pytest.raises(FutureVersionError):
        laptop.try_again()
    with pytest.raises(FutureVersionError):
        laptop.save_device_data()

    assert path.read_bytes() == before


def _fail_next_save(app: App, monkeypatch: pytest.MonkeyPatch, text: str) -> None:
    def disk_full(*_args: object, **_kwargs: object) -> str:
        raise OSError("disk full")

    with monkeypatch.context() as patch:
        patch.setattr(storage, "save", disk_full)
        with pytest.raises(OSError, match="disk full"):
            app.add(text)


def test_an_unsaved_gesture_is_merged_with_fresh_data(
    data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # docs/adr/0010: fresh data is merged with memory, never put in its
    # place, so a gesture whose write failed reaches the file with the next.
    laptop = _device(data_dir)
    laptop.add("from the laptop")
    _fail_next_save(laptop, monkeypatch, "kept in memory")
    _device(data_dir).add("from the desktop")

    laptop.add("second from the laptop")

    tasks = load(data_dir=data_dir).day.tasks
    assert sorted(task.text for task in tasks) == [
        "from the desktop",
        "from the laptop",
        "kept in memory",
        "second from the laptop",
    ]
    assert len({task.num for task in tasks}) == len(tasks)
    assert not laptop.write_failed


def test_an_unsaved_gesture_survives_on_an_unchanged_file(
    data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    laptop = _device(data_dir)
    laptop.add("from the laptop")
    _fail_next_save(laptop, monkeypatch, "kept in memory")

    laptop.add("written with it")

    assert not laptop.write_failed
    assert [task.text for task in load(data_dir=data_dir).day.tasks] == [
        "from the laptop",
        "kept in memory",
        "written with it",
    ]


def test_a_pending_archive_already_written_elsewhere_stays_one_archive(
    data_dir: Path,
) -> None:
    laptop = _device(data_dir)
    laptop.add("from the laptop")
    desktop = _device(data_dir, TUESDAY)
    _wake_on_tuesday(laptop)
    desktop.add("from the desktop")

    laptop.add("second gesture of tuesday")

    assert storage.list_archives(data_dir=data_dir) == [MONDAY]
    assert [task.text for task in load_archive(MONDAY, data_dir=data_dir).tasks] == [
        "from the laptop"
    ]
    assert [task.text for task in load(data_dir=data_dir).day.tasks] == [
        "from the desktop",
        "second gesture of tuesday",
    ]


def _full_device(data_dir: Path) -> App:
    laptop = _device(data_dir)
    laptop.add("from the laptop")
    laptop.add_to_reserve("in the reserve")
    return laptop


def test_save_device_data_writes_memory_over_a_missing_file(data_dir: Path) -> None:
    laptop = _full_device(data_dir)
    in_memory = _as_dict(laptop.session)
    (data_dir / "data.json").unlink()

    laptop.save_device_data()

    assert load(data_dir=data_dir).to_dict() == in_memory
    assert laptop.can_undo is False
    assert not laptop.write_failed


def test_save_device_data_sets_an_unreadable_file_aside_first(data_dir: Path) -> None:
    laptop = _full_device(data_dir)
    in_memory = _as_dict(laptop.session)
    (data_dir / "data.json").write_text("half delivered")

    laptop.save_device_data()

    assert load(data_dir=data_dir).to_dict() == in_memory
    (aside,) = data_dir.glob("data.json.*.bak")
    assert aside.read_text() == "half delivered"


def test_save_device_data_keeps_the_undo_stack(data_dir: Path) -> None:
    laptop = _full_device(data_dir)
    laptop.delete(laptop.session.day.tasks[0].id)
    (data_dir / "data.json").unlink()

    laptop.save_device_data()

    assert laptop.undo_last_deletion().text == "from the laptop"


def test_save_device_data_writes_the_pending_archives_too(data_dir: Path) -> None:
    laptop = _full_device(data_dir)
    _wake_on_tuesday(laptop)
    (data_dir / "data.json").unlink()

    laptop.save_device_data()

    assert storage.list_archives(data_dir=data_dir) == [MONDAY]
    assert load(data_dir=data_dir).day.date == TUESDAY


def test_save_device_data_loads_a_file_delivered_meanwhile(data_dir: Path) -> None:
    laptop = _full_device(data_dir)
    _device(data_dir).add("from the desktop")

    laptop.save_device_data()

    texts = [task.text for task in laptop.session.day.tasks]
    assert texts == ["from the laptop", "from the desktop"]
    assert laptop.take_reloaded()


def test_save_device_data_never_replaces_a_future_version(data_dir: Path) -> None:
    laptop = _full_device(data_dir)
    path = data_dir / "data.json"
    raw = json.loads(path.read_text())
    raw["version"] += 1
    path.write_text(json.dumps(raw))
    before = path.read_bytes()

    with pytest.raises(FutureVersionError):
        laptop.save_device_data()

    assert path.read_bytes() == before


def test_a_refused_set_aside_leaves_the_file_and_memory(
    data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    laptop = _full_device(data_dir)
    in_memory = _as_dict(laptop.session)
    path = data_dir / "data.json"
    path.write_text("half delivered")

    def refuse(*_args: object, **_kwargs: object) -> None:
        raise PermissionError("no access")

    monkeypatch.setattr(storage, "set_aside", refuse)
    with pytest.raises(PermissionError):
        laptop.save_device_data()

    assert path.read_text() == "half delivered"
    assert _as_dict(laptop.session) == in_memory


@pytest.mark.parametrize("unreadable", [False, True])
def test_after_a_failed_save_the_next_gesture_writes_without_asking(
    data_dir: Path, monkeypatch: pytest.MonkeyPatch, *, unreadable: bool
) -> None:
    # The user has already chosen to write (§3.6): neither a missing file nor
    # a set-aside one may raise DataFileMissingError on the next gesture.
    laptop = _full_device(data_dir)
    path = data_dir / "data.json"
    if unreadable:
        path.write_text("half delivered")
    else:
        path.unlink()

    def disk_full(*_args: object, **_kwargs: object) -> str:
        raise OSError("disk full")

    with monkeypatch.context() as patch:
        patch.setattr(storage, "save", disk_full)
        laptop.save_device_data()
    assert laptop.write_failed
    assert not path.exists()

    laptop.add("next gesture")

    assert not laptop.write_failed
    assert [task.text for task in load(data_dir=data_dir).day.tasks] == [
        "from the laptop",
        "next gesture",
    ]


def test_catch_up_on_an_unchanged_file_touches_nothing(data_dir: Path) -> None:
    laptop = _device(data_dir)
    laptop.add("from the laptop")
    session = laptop.session
    before = _main_bytes(data_dir)

    laptop.catch_up()

    assert laptop.session is session
    assert not laptop.take_reloaded()
    assert _main_bytes(data_dir) == before


def test_catch_up_takes_what_changed_and_writes_nothing(data_dir: Path) -> None:
    laptop = _device(data_dir)
    laptop.add("from the laptop")
    laptop.delete(laptop.session.day.tasks[0].id)
    _device(data_dir).add("from the desktop")
    before = _main_bytes(data_dir)

    laptop.catch_up()

    assert [task.text for task in laptop.session.day.tasks] == ["from the desktop"]
    assert laptop.take_reloaded()
    assert laptop.can_undo  # §3.2: the stack only loses what left the journal
    assert _main_bytes(data_dir) == before


def test_catch_up_rolls_a_due_day_over_in_memory(data_dir: Path) -> None:
    laptop = _device(data_dir)
    laptop.add("from the laptop")
    before = _main_bytes(data_dir)
    laptop.clock = _on(TUESDAY)

    laptop.catch_up()

    assert laptop.session.day.date == TUESDAY
    assert _main_bytes(data_dir) == before
    assert storage.list_archives(data_dir=data_dir) == []


def test_catch_up_lets_a_read_failure_through_unwritten(data_dir: Path) -> None:
    laptop = _device(data_dir)
    laptop.add("from the laptop")
    (data_dir / "data.json").write_text("half delivered")

    with pytest.raises(DataFileUnreadableError):
        laptop.catch_up()

    assert (data_dir / "data.json").read_text() == "half delivered"


# Conflict copies, SPECIFICATION.md §3.17.

_COPY = "data.sync-conflict-20260824-100000-ABCDEFG.json"


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    return tmp_path / "rature"


def _app_with_a_day(folder: Path) -> App:
    app = App.open(folder, clock=lambda: datetime(2026, 8, 24, 10, 0, tzinfo=PARIS))
    app.add("buy bread")
    return app


def test_no_conflict_copy_in_a_folder_that_does_not_exist(folder: Path) -> None:
    assert not App.open(folder / "not-yet").has_conflict_copies


def test_a_conflict_copy_is_seen_at_startup(folder: Path) -> None:
    _app_with_a_day(folder)
    (folder / _COPY).write_text("{}")

    assert App.open(folder).has_conflict_copies


def test_a_conflict_copy_in_the_archives_is_seen(folder: Path) -> None:
    _app_with_a_day(folder)
    (folder / "archive").mkdir()
    (folder / "archive" / "2026-08-24.sync-conflict-x-y.json").write_text("{}")

    assert App.open(folder).has_conflict_copies


@pytest.mark.parametrize("name", ["data.json.conflicted", "data [conflicted].json"])
def test_a_pcloud_conflict_copy_is_seen(folder: Path, name: str) -> None:
    _app_with_a_day(folder)
    (folder / name).write_text("{}")

    assert App.open(folder).has_conflict_copies


def test_other_names_are_not_conflict_copies(folder: Path) -> None:
    _app_with_a_day(folder)
    (folder / "data.json.20260824-100000.bak").write_text("{}")
    (folder / ".syncthing.data.json.tmp").write_text("{}")

    assert not App.open(folder).has_conflict_copies


def test_catching_up_sees_a_copy_come_and_go_on_an_unchanged_file(
    folder: Path,
) -> None:
    app = _app_with_a_day(folder)
    copy = folder / _COPY

    copy.write_text("{}")
    app.catch_up()
    assert app.has_conflict_copies
    assert not app.take_reloaded()

    copy.unlink()
    app.catch_up()
    assert not app.has_conflict_copies


def test_a_gesture_sees_a_copy_that_appeared(folder: Path) -> None:
    app = _app_with_a_day(folder)
    (folder / _COPY).write_text("{}")

    app.add("buy milk")

    assert app.has_conflict_copies


def test_a_copy_delivered_during_the_write_is_seen_after_it(
    folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Only the check after the write can find it: the read one saw nothing."""
    app = _app_with_a_day(folder)
    real_save = storage.save

    def save_then_deliver(*args: object, **kwargs: object) -> str:
        digest = real_save(*args, **kwargs)
        (folder / _COPY).write_text("{}")
        return digest

    monkeypatch.setattr(storage, "save", save_then_deliver)

    app.add("buy milk")

    assert app.has_conflict_copies


def test_rature_never_touches_a_conflict_copy(folder: Path) -> None:
    app = _app_with_a_day(folder)
    copy = folder / _COPY
    copy.write_text("kept as is")

    app.add("buy milk")
    App.open(folder)

    assert copy.read_text() == "kept as is"


def test_a_folder_that_cannot_be_listed_keeps_the_last_answer(
    folder: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    app = _app_with_a_day(folder)
    (folder / _COPY).write_text("{}")
    app.catch_up()

    def refuse(*_args: object, **_kwargs: object) -> bool:
        raise PermissionError

    monkeypatch.setattr(storage, "has_conflict_copies", refuse)
    with caplog.at_level(logging.WARNING, logger="rature.core.app"):
        app.catch_up()

    assert app.has_conflict_copies
    assert "could not look for conflict copies" in caplog.text


# Format 6 (docs/adr/0012): a date on a reserve item, and the skipped and
# paused templates. Here the times matter: one clock for both devices,
# a second later at each reading, so that every gesture has its own time.


class _Ticking:
    def __init__(self) -> None:
        self.now = datetime(MONDAY.year, MONDAY.month, MONDAY.day, 10, 0, tzinfo=PARIS)

    def __call__(self) -> datetime:
        self.now += timedelta(seconds=1)
        return self.now

    def morning_of(self, day: date) -> None:
        self.now = datetime(day.year, day.month, day.day, 5, 0, tzinfo=PARIS)


WEDNESDAY = date(2026, 8, 26)


def _wake(app: App) -> None:
    """The device passes the day on what it holds, before any delivery."""
    assert app.ensure_day() is not None


def _texts(app: App) -> list[str]:
    return [task.text for task in app.session.day.tasks]


def _agree(first: App, second: App) -> None:
    """Both devices read the folder again, and hold the same data."""
    for _ in range(2):
        first.catch_up()
        second.catch_up()
    assert _as_dict(first.session) == _as_dict(second.session)
    stored = load(data_dir=first.data_dir)
    # A rollover alone is never written (§2.5): the file can be a day behind.
    if stored.day.date == first.session.day.date:
        assert _as_dict(first.session) == stored.to_dict()


def test_a_scheduled_item_enters_the_same_day_on_both_devices(data_dir: Path) -> None:
    clock = _Ticking()
    laptop = App.open(data_dir, clock=clock)
    item = laptop.add_to_reserve("call the dentist")
    laptop.schedule_reserve(item.id, TUESDAY)
    laptop.add_recurring("water the plants", [TUESDAY.weekday()])
    desktop = App.open(data_dir, clock=clock)

    clock.morning_of(TUESDAY)
    _wake(laptop)
    _wake(desktop)

    # Each rolled over on its own: the same tasks, identifiers included.
    assert _as_dict(laptop.session) == _as_dict(desktop.session)
    assert _texts(laptop) == ["water the plants", "call the dentist"]
    _agree(laptop, desktop)
    assert _texts(desktop) == ["water the plants", "call the dentist"]


def test_a_date_taken_off_reaches_the_other_device_before_its_rollover(
    data_dir: Path,
) -> None:
    clock = _Ticking()
    laptop = App.open(data_dir, clock=clock)
    item = laptop.add_to_reserve("call the dentist")
    laptop.schedule_reserve(item.id, TUESDAY)
    desktop = App.open(data_dir, clock=clock)

    laptop.unschedule_reserve(item.id)
    desktop.catch_up()
    clock.morning_of(TUESDAY)
    _wake(laptop)
    _wake(desktop)

    assert _texts(desktop) == []
    assert [entry.scheduled for entry in desktop.session.reserve] == [None]
    _agree(laptop, desktop)


def test_a_date_taken_off_reaches_a_device_that_woke_before_the_delivery(
    data_dir: Path,
) -> None:
    clock = _Ticking()
    laptop = App.open(data_dir, clock=clock)
    item = laptop.add_to_reserve("call the dentist")
    laptop.schedule_reserve(item.id, TUESDAY)
    desktop = App.open(data_dir, clock=clock)
    laptop.unschedule_reserve(item.id)

    clock.morning_of(TUESDAY)
    _wake(desktop)  # on the version that still holds the date
    assert _texts(desktop) == ["call the dentist"]
    _agree(laptop, desktop)

    # A removal spreads as well as an addition.
    assert _texts(desktop) == []
    assert [(e.id, e.scheduled) for e in desktop.session.reserve] == [(item.id, None)]


def test_an_item_done_on_its_date_does_not_come_back_from_a_late_device(
    data_dir: Path,
) -> None:
    clock = _Ticking()
    laptop = App.open(data_dir, clock=clock)
    item = laptop.add_to_reserve("call the dentist")
    laptop.schedule_reserve(item.id, TUESDAY)
    desktop = App.open(data_dir, clock=clock)  # then off for a day

    clock.morning_of(TUESDAY)
    _wake(laptop)
    laptop.strike(laptop.session.day.tasks[0].id)
    clock.morning_of(WEDNESDAY)
    _wake(laptop)
    laptop.add("wednesday on the laptop")
    # The desktop wakes on Wednesday with Monday's data, before the sync
    # tool has delivered anything.
    _wake(desktop)
    assert _texts(desktop) == ["call the dentist"]

    _agree(laptop, desktop)

    assert _texts(desktop) == ["wednesday on the laptop"]
    assert desktop.session.reserve == []
    struck = load_archive(TUESDAY, data_dir=data_dir).tasks
    assert [(task.text, task.done) for task in struck] == [("call the dentist", True)]


def test_an_item_left_undone_is_in_the_reserve_only_after_a_late_wake(
    data_dir: Path,
) -> None:
    clock = _Ticking()
    laptop = App.open(data_dir, clock=clock)
    item = laptop.add_to_reserve("call the dentist")
    laptop.schedule_reserve(item.id, TUESDAY)
    desktop = App.open(data_dir, clock=clock)

    clock.morning_of(TUESDAY)
    _wake(laptop)
    laptop.add("tuesday on the laptop")
    clock.morning_of(WEDNESDAY)
    _wake(laptop)
    laptop.add("wednesday on the laptop")
    _wake(desktop)

    _agree(laptop, desktop)

    assert _texts(desktop) == ["wednesday on the laptop"]
    assert [entry.text for entry in desktop.session.reserve] == [
        "call the dentist",
        "tuesday on the laptop",
    ]
    assert all(entry.scheduled is None for entry in desktop.session.reserve)


def test_a_skip_reaches_a_device_that_woke_before_the_delivery(data_dir: Path) -> None:
    clock = _Ticking()
    laptop = App.open(data_dir, clock=clock)
    template = laptop.add_recurring("water the plants", [TUESDAY.weekday()])
    desktop = App.open(data_dir, clock=clock)
    laptop.skip_tomorrow(template.id)

    clock.morning_of(TUESDAY)
    _wake(desktop)  # without the skip: the task is there
    assert _texts(desktop) == ["water the plants"]
    _agree(laptop, desktop)

    assert _texts(desktop) == []
    assert _texts(laptop) == []


def test_a_skip_is_refused_once_another_device_opened_the_day(data_dir: Path) -> None:
    # The laptop's clock is late, or the desktop's ahead: the desktop has
    # opened Tuesday, the laptop read it, and its own clock still says
    # Monday. Tuesday is "tomorrow" by that clock, and in the list already.
    late, ahead = _Ticking(), _Ticking()
    laptop = App.open(data_dir, clock=late)
    template = laptop.add_recurring("water the plants", [TUESDAY.weekday()])
    desktop = App.open(data_dir, clock=ahead)
    ahead.morning_of(TUESDAY)
    _wake(desktop)
    desktop.add("tuesday on the desktop")
    laptop.catch_up()
    assert laptop.session.day.date == TUESDAY
    assert laptop.tomorrow() == TUESDAY
    written = (data_dir / "data.json").read_bytes()

    with pytest.raises(ValueError, match="cannot skip that day"):
        laptop.skip_tomorrow(template.id)

    assert (data_dir / "data.json").read_bytes() == written
    assert laptop.session.recurring[0].skipped == []
    assert _texts(laptop) == ["water the plants", "tuesday on the desktop"]


def test_a_restored_skip_reaches_a_device_that_woke_before_the_delivery(
    data_dir: Path,
) -> None:
    clock = _Ticking()
    laptop = App.open(data_dir, clock=clock)
    template = laptop.add_recurring("water the plants", [TUESDAY.weekday()])
    laptop.skip_tomorrow(template.id)
    desktop = App.open(data_dir, clock=clock)
    laptop.restore_tomorrow(template.id)

    clock.morning_of(TUESDAY)
    _wake(desktop)  # still skipping: nothing injected
    assert _texts(desktop) == []
    _agree(laptop, desktop)

    assert _texts(desktop) == ["water the plants"]
    assert desktop.session.recurring[0].skipped == []


def test_a_pause_reaches_a_device_that_woke_before_the_delivery(
    data_dir: Path,
) -> None:
    clock = _Ticking()
    laptop = App.open(data_dir, clock=clock)
    template = laptop.add_recurring("water the plants", list(range(7)))
    desktop = App.open(data_dir, clock=clock)
    laptop.edit_recurring(template.id, paused=True)

    clock.morning_of(TUESDAY)
    _wake(desktop)
    assert _texts(desktop) == ["water the plants"]
    _agree(laptop, desktop)

    assert _texts(desktop) == []
    assert desktop.session.recurring[0].paused


def test_the_end_of_a_pause_reaches_a_device_that_rolled_over_paused(
    data_dir: Path,
) -> None:
    clock = _Ticking()
    laptop = App.open(data_dir, clock=clock)
    template = laptop.add_recurring("water the plants", list(range(7)), paused=True)
    desktop = App.open(data_dir, clock=clock)
    laptop.edit_recurring(template.id, paused=False)

    clock.morning_of(TUESDAY)
    _wake(desktop)  # still paused here
    assert _texts(desktop) == []
    _agree(laptop, desktop)

    assert _texts(desktop) == ["water the plants"]
    assert not desktop.session.recurring[0].paused


def test_a_monthly_template_is_injected_alike_on_both_devices(data_dir: Path) -> None:
    clock = _Ticking()
    laptop = App.open(data_dir, clock=clock)
    laptop.add_recurring("pay the rent", [], Cadence.MONTHLY, month_day=TUESDAY.day)
    desktop = App.open(data_dir, clock=clock)

    clock.morning_of(TUESDAY)
    _wake(laptop)
    _wake(desktop)

    assert _texts(laptop) == ["pay the rent"]
    assert _as_dict(laptop.session) == _as_dict(desktop.session)
    _agree(laptop, desktop)
