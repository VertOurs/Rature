# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""What core/ says in the detailed log of a session, SPECIFICATION.md §3.18.

Every read and write with its size, every gesture by its name and the
identifier it aims at, every OSError with its system cause, and never the
text of a task.
"""

import errno
import json
import logging
import os
import traceback
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

from rature.core import storage
from rature.core.app import (
    App,
    Cadence,
    DataFileNotReadyError,
    DataFolderUnreachableError,
    GestureRefusedError,
    LockedError,
)
from rature.core.storage import Store, cause, describe_folder, host_path

PARIS = timezone(timedelta(hours=2))
_NOW = datetime(2026, 8, 24, 10, 0, tzinfo=PARIS)

# Texts no log line may ever hold, one per list.
_TEXTS = (
    "call the dentist",
    "buy bread",
    "sort the photos",
    "book the train",
    "water the plants",
    "renamed for the test",
)


@pytest.fixture
def app(data_dir: Path) -> App:
    return App.open(data_dir, clock=lambda: _NOW)


@pytest.fixture
def detailed(caplog: pytest.LogCaptureFixture) -> pytest.LogCaptureFixture:
    caplog.set_level(logging.DEBUG, logger="rature")
    return caplog


def test_the_cause_names_the_errno_its_number_and_its_text() -> None:
    error = PermissionError(errno.EACCES, "Permission denied")
    assert cause(error) == "EACCES (13): Permission denied"


def test_the_cause_of_an_unknown_errno_still_gives_its_number() -> None:
    assert cause(OSError(99999, "Something new")) == (
        "unknown errno (99999): Something new"
    )


def test_the_cause_of_an_error_without_errno_is_its_kind() -> None:
    assert cause(TimeoutError()) == "TimeoutError"


def test_the_default_and_a_chosen_folder_are_told_apart(tmp_path: Path) -> None:
    assert describe_folder(tmp_path, chosen=False) == "default"
    assert describe_folder(tmp_path, chosen=True) == "chosen"


def test_a_portal_path_gives_the_folder_on_the_host(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    asked: list[tuple[Path, str]] = []

    def attribute_of(path: Path, attribute: str) -> bytes:
        asked.append((path, attribute))
        return b"/home/someone/Sync/rature\0"

    monkeypatch.setattr(os, "getxattr", attribute_of)
    folder = Path("/run/user/1000/doc/1a2b3c4d/rature")

    assert describe_folder(folder, chosen=True) == (
        "chosen, through the document portal, on the host: /home/someone/Sync/rature"
    )
    assert host_path(folder) == "/home/someone/Sync/rature"
    assert set(asked) == {(folder, "user.document-portal.host-path")}


def test_a_path_that_is_not_the_portals_is_shown_as_it_is(
    app: App, data_dir: Path
) -> None:
    assert host_path(data_dir) is None
    assert app.shown_data_dir == str(data_dir)


def test_a_portal_that_does_not_say_is_still_named(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def no_attribute(_path: Path, _attribute: str) -> bytes:
        raise OSError(errno.ENODATA, "No data available")

    monkeypatch.setattr(os, "getxattr", no_attribute)
    folder = Path("/run/user/1000/doc/1a2b3c4d/rature")

    assert describe_folder(folder, chosen=True) == (
        "chosen, through the document portal"
    )


def test_opening_notes_the_folder_and_counts_what_memory_holds(
    app: App, data_dir: Path, detailed: pytest.LogCaptureFixture
) -> None:
    app.add("call the dentist")
    app.add_to_reserve("sort the photos")
    detailed.clear()

    App.open(data_dir, clock=lambda: _NOW)

    assert f"data folder: {data_dir} (default)" in detailed.text
    assert (
        "in memory: day 2026-08-24, 1 tasks, 0 deletions, counter 2, not frozen; "
        "reserve 1, tomorrow 0, recurring 0, traces 0; fingerprint "
    ) in detailed.text
    assert "0 archives to write, write failed: False" in detailed.text


def test_a_frozen_day_and_a_first_launch_read_as_such(
    app: App, detailed: pytest.LogCaptureFixture
) -> None:
    app.log_context()
    assert "fingerprint none" in detailed.text
    app.lock()
    detailed.clear()
    app.log_context()
    assert "counter 1, frozen;" in detailed.text


def test_nothing_is_computed_for_a_log_nobody_reads(
    app: App, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def never(*_args: object, **_kwargs: object) -> str:
        raise AssertionError("the folder was described for nobody")

    monkeypatch.setattr(storage, "describe_folder", never)
    caplog.set_level(logging.INFO, logger="rature")
    app.log_context()
    assert "data folder" not in caplog.text


def test_each_read_gives_the_size_and_the_time_of_the_file(
    app: App, data_dir: Path, detailed: pytest.LogCaptureFixture
) -> None:
    app.add("call the dentist")
    path = data_dir / "data.json"
    os.utime(path, (1_800_000_000, 1_800_000_000))
    detailed.clear()

    app.reread()

    size = path.stat().st_size
    assert (
        f"read {path}: {size} bytes, modified 2027-01-15T08:00:00+00:00"
        in detailed.text
    )


def test_each_write_gives_its_size(
    app: App, data_dir: Path, detailed: pytest.LogCaptureFixture
) -> None:
    app.add("call the dentist")
    path = data_dir / "data.json"
    assert f"wrote {path}: {path.stat().st_size} bytes" in detailed.text
    assert "wrote the data file: day 2026-08-24, fingerprint " in detailed.text


def test_a_gesture_is_named_with_its_target_and_what_it_made(
    app: App, detailed: pytest.LogCaptureFixture
) -> None:
    task = app.add("call the dentist")
    assert "gesture add\n" in detailed.text
    assert f"gesture add applied: task {task.id}, number 1" in detailed.text

    app.strike(task.id)
    assert f"gesture strike on {task.id}" in detailed.text
    assert "gesture strike applied\n" in detailed.text

    item = app.add_to_reserve("sort the photos")
    assert f"gesture add_to_reserve applied: item {item.id}" in detailed.text


def test_scheduling_is_named_with_its_item_and_its_date(
    app: App, detailed: pytest.LogCaptureFixture
) -> None:
    item = app.add_to_reserve("sort the photos")

    app.schedule_reserve(item.id, date(2026, 8, 27))
    assert f"gesture schedule_reserve on {item.id} for 2026-08-27\n" in detailed.text
    assert "gesture schedule_reserve applied\n" in detailed.text

    app.unschedule_reserve(item.id)
    assert f"gesture unschedule_reserve on {item.id}\n" in detailed.text
    assert "gesture unschedule_reserve applied\n" in detailed.text


def test_a_skip_is_named_with_its_template_and_the_day_it_means(
    app: App, detailed: pytest.LogCaptureFixture
) -> None:
    template = app.add_recurring("water the plants", list(range(7)))

    app.skip_tomorrow(template.id)
    assert f"gesture skip_tomorrow on {template.id} for 2026-08-25\n" in detailed.text
    assert "gesture skip_tomorrow applied\n" in detailed.text

    app.restore_tomorrow(template.id)
    assert (
        f"gesture restore_tomorrow on {template.id} for 2026-08-25\n" in detailed.text
    )
    assert "gesture restore_tomorrow applied\n" in detailed.text


def test_a_refused_schedule_and_a_refused_skip_are_noted_without_a_text(
    app: App, detailed: pytest.LogCaptureFixture
) -> None:
    item = app.add_to_reserve("sort the photos")
    template = app.add_recurring("water the plants", list(range(7)))

    with pytest.raises(ValueError):
        app.schedule_reserve(item.id, _NOW.date())
    with pytest.raises(ValueError):
        app.skip_tomorrow(template.id, _NOW.date())

    assert "gesture schedule_reserve refused: ValueError" in detailed.text
    assert "gesture skip_tomorrow refused: ValueError" in detailed.text
    assert "sort the photos" not in detailed.text
    assert "water the plants" not in detailed.text


def test_a_refused_gesture_is_noted_with_the_kind_of_refusal(
    app: App, detailed: pytest.LogCaptureFixture
) -> None:
    app.lock()
    with pytest.raises(LockedError):
        app.add("call the dentist")
    assert "gesture add refused: LockedError" in detailed.text


def test_a_gesture_refused_on_fresh_data_is_named(
    app: App, data_dir: Path, detailed: pytest.LogCaptureFixture
) -> None:
    task = app.add("call the dentist")
    elsewhere = App.open(data_dir, clock=lambda: _NOW + timedelta(minutes=1))
    elsewhere.delete(task.id)

    with pytest.raises(GestureRefusedError):
        app.strike(task.id)

    assert "the gesture strike no longer applies to the fresh data" in detailed.text


def test_a_gesture_on_a_file_not_ready_is_noted(
    app: App, data_dir: Path, detailed: pytest.LogCaptureFixture
) -> None:
    app.add("call the dentist")
    (data_dir / "data.json").unlink()

    with pytest.raises(DataFileNotReadyError):
        app.add("buy bread")

    assert "the data file is not ready yet: nothing is written" in detailed.text


def test_a_merge_says_what_it_compared_and_whether_it_wrote(
    app: App, data_dir: Path, detailed: pytest.LogCaptureFixture
) -> None:
    app.add("call the dentist")
    elsewhere = App.open(data_dir, clock=lambda: _NOW + timedelta(minutes=1))
    elsewhere.add("buy bread")
    detailed.clear()

    app.reread()

    assert "the data file changed: fingerprint " in detailed.text
    assert (
        "merging: this device holds the day 2026-08-24, the file the day "
        "2026-08-24, the result the day 2026-08-24"
    ) in detailed.text
    assert "the merge equals the file: nothing to write" in detailed.text


def test_a_merge_that_differs_from_the_file_says_it_writes(
    app: App, data_dir: Path, detailed: pytest.LogCaptureFixture
) -> None:
    app.add("call the dentist")
    elsewhere = App.open(data_dir, clock=lambda: _NOW + timedelta(minutes=1))
    kept = Store.from_session(app.session)
    elsewhere.add("buy bread")
    # A sync tool that overwrites: the file goes back to what this device
    # wrote, while memory elsewhere holds one task more.
    storage.save(kept, data_dir=data_dir)
    detailed.clear()

    elsewhere.reread()

    assert "the merge differs from the file: writing it" in detailed.text


def test_the_rollover_counts_what_moved(
    data_dir: Path, detailed: pytest.LogCaptureFixture
) -> None:
    now = [_NOW]
    app = App.open(data_dir, clock=lambda: now[0])
    app.add("call the dentist")
    now[0] = _NOW + timedelta(days=1)
    detailed.clear()

    app.ensure_day()

    assert (
        "rollover: 1 tasks in the day that ended, 0 in the day that opens; "
        "reserve 1, tomorrow 0, 1 archives to write"
    ) in detailed.text


def test_a_chosen_folder_out_of_reach_gives_its_system_cause(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    gone = tmp_path / "gone"
    with (
        caplog.at_level(logging.WARNING, logger="rature.core.app"),
        pytest.raises(DataFolderUnreachableError),
    ):
        App.open(gone, chosen=True)
    assert (
        f"cannot reach the data folder {gone}: ENOENT (2): No such file or directory"
    ) in caplog.text


def test_a_folder_refusing_a_gesture_gives_its_system_cause(
    app: App,
    data_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    app.add("call the dentist")

    def refuse(**_kwargs: object) -> bytes:
        raise PermissionError(errno.EACCES, "Permission denied")

    monkeypatch.setattr(storage, "read_main", refuse)
    with (
        caplog.at_level(logging.WARNING, logger="rature.core.app"),
        pytest.raises(DataFolderUnreachableError),
    ):
        app.add("buy bread")
    assert (
        f"cannot reach the data folder {data_dir}: EACCES (13): Permission denied"
    ) in caplog.text


def test_a_failed_write_gives_its_system_cause(
    app: App,
    data_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    def full(*_args: object, **_kwargs: object) -> None:
        raise OSError(errno.ENOSPC, "No space left on device")

    monkeypatch.setattr(os, "replace", full)
    with (
        caplog.at_level(logging.ERROR, logger="rature.core.storage"),
        pytest.raises(OSError, match="No space left"),
    ):
        app.add("call the dentist")
    assert (
        f"failed to write {data_dir / 'data.json'}: "
        "ENOSPC (28): No space left on device"
    ) in caplog.text


def test_no_gesture_ever_puts_a_text_in_the_log(
    data_dir: Path, detailed: pytest.LogCaptureFixture
) -> None:
    now = [_NOW]

    def clock() -> datetime:
        now[0] += timedelta(seconds=1)
        return now[0]

    app = App.open(data_dir, clock=clock)
    first = app.add("call the dentist")
    second = app.add_struck("buy bread")
    app.rename(first.id, "renamed for the test")
    app.set_priority(first.id, priority=True)
    app.move_before(second.id, first.id)
    app.strike(first.id)
    app.unstrike(first.id)
    app.delete(second.id)
    app.undo_last_deletion()
    app.lock()
    app.unlock()
    item = app.add_to_reserve("sort the photos")
    other = app.add_to_reserve("book the train")
    app.rename_reserve(item.id, "renamed for the test")
    app.set_reserve_priority(item.id, priority=True)
    app.move_reserve_before(other.id, item.id)
    drawn = app.draw_from_reserve(item.id)
    app.send_to_reserve(drawn.id)
    app.delete_from_reserve(other.id)
    prepared = app.add_to_tomorrow("book the train")
    moved = app.move_to_tomorrow(first.id)
    app.rename_tomorrow(prepared.id, "renamed for the test")
    app.set_tomorrow_priority(prepared.id, priority=True)
    app.move_tomorrow_before(moved.id, prepared.id)
    app.move_to_today(moved.id)
    app.send_tomorrow_to_reserve(prepared.id)
    app.move_reserve_to_tomorrow(item.id)
    app.delete_from_tomorrow(app.session.tomorrow[0].id)
    scheduled = app.add_to_reserve("sort the photos")
    app.schedule_reserve(scheduled.id, app.tomorrow())
    app.unschedule_reserve(scheduled.id)
    app.schedule_reserve(scheduled.id, app.tomorrow())
    template = app.add_recurring("water the plants", [0, 3])
    app.edit_recurring(
        template.id,
        text="renamed for the test",
        cadence=Cadence.EVERY_OTHER_FROM_THIS_WEEK,
    )
    monthly = app.add_recurring(
        "water the plants", [], Cadence.MONTHLY, month_day=app.tomorrow().day
    )
    app.skip_tomorrow(monthly.id)
    app.restore_tomorrow(monthly.id)
    app.skip_tomorrow(monthly.id)
    app.add_recurring("book the train", list(range(7)), paused=True)
    now[0] += timedelta(days=1)
    app.ensure_day()
    app.add("call the dentist")
    app.delete_recurring(template.id)
    App.open(data_dir, clock=clock)

    assert "gesture delete_recurring applied" in detailed.text
    assert "day rolled over" in detailed.text
    for text in _TEXTS:
        assert text not in detailed.text


def test_a_file_dated_beyond_the_calendar_still_reads(
    app: App,
    data_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
    detailed: pytest.LogCaptureFixture,
) -> None:
    # Some file systems keep any time (tmpfs does, ext4 clamps it): the
    # line of the log must not be what makes the read fail.
    task = app.add("call the dentist")
    real_fstat = os.fstat

    def far_future(descriptor: int) -> os.stat_result:
        fields = list(real_fstat(descriptor))
        fields[8] = 300_000_000_000  # st_mtime, year 11476
        return os.stat_result(fields)

    monkeypatch.setattr(os, "fstat", far_future)
    detailed.clear()

    app.reread()
    app.strike(task.id)

    assert "modified out of range (300000000000 seconds)" in detailed.text
    assert app.session.day.tasks[0].done


def test_a_gesture_whose_write_fails_outside_the_file_gives_the_cause(
    data_dir: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    now = [_NOW]
    app = App.open(data_dir, clock=lambda: now[0])
    app.add("call the dentist")
    now[0] = _NOW + timedelta(days=1)
    app.ensure_day()

    def refuse(*_args: object, **_kwargs: object) -> None:
        raise PermissionError(errno.EACCES, "Permission denied")

    # The archive of the day that ended cannot be written: not a failure
    # of the data file's own write, which storage reports itself.
    monkeypatch.setattr(storage, "archive", refuse)
    with (
        caplog.at_level(logging.WARNING, logger="rature.core.app"),
        pytest.raises(PermissionError),
    ):
        app.add("buy bread")

    assert (
        f"could not write the gesture add in {data_dir}: EACCES (13): Permission denied"
    ) in caplog.text


def test_joining_notes_the_new_folder_and_a_failed_join_its_cause(
    app: App,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    detailed: pytest.LogCaptureFixture,
) -> None:
    app.add("call the dentist")
    target = tmp_path / "shared"
    target.mkdir()

    def refuse(*_args: object, **_kwargs: object) -> str:
        raise OSError(errno.EROFS, "Read-only file system")

    with monkeypatch.context() as patch:
        patch.setattr(storage, "save", refuse)
        with pytest.raises(OSError, match="Read-only"):
            app.join(app.examine(target))
    assert (
        f"could not join the data folder {target}: EROFS (30): Read-only file system"
    ) in detailed.text

    app.join(app.examine(target))
    assert f"data folder: {target} (chosen)" in detailed.text


@pytest.mark.parametrize("field", ["origin", "modified"])
def test_a_set_aside_that_fails_carries_no_text_of_the_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, field: str
) -> None:
    # The interface logs this OSError with its whole chain: the reading
    # error, whose message quotes the file, must not be part of it.
    app = App.open(tmp_path / "rature", clock=lambda: _NOW)
    app.add("call the dentist")
    path = tmp_path / "rature" / "data.json"
    data = json.loads(path.read_text())
    data["tasks"][0][field] = "call the dentist"
    path.write_text(json.dumps(data))

    def refuse(*_args: object, **_kwargs: object) -> Path:
        raise PermissionError(errno.EACCES, "Permission denied")

    monkeypatch.setattr(storage, "set_aside", refuse)
    with pytest.raises(PermissionError) as at_startup:
        App.start_empty(tmp_path / "rature", clock=lambda: _NOW)
    with pytest.raises(PermissionError) as while_running:
        app.save_device_data()

    for caught in (at_startup, while_running):
        assert caught.value.__context__ is None
        report = "".join(traceback.format_exception(caught.value))
        assert "call the dentist" not in report
