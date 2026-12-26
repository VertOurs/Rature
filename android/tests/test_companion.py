# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The companion opens the folder the user chose, and no failure stays silent.

SPECIFICATION.md §2.10 and §3.19: no default folder, nothing written to a
folder that does not open, never an empty day born on the phone. Either
the views have data to show or a screen says why not, and a gesture that
fails shows the banner, a brief message or the blocking message (§3.6).
"""

import json
import logging
from datetime import timedelta
from pathlib import Path

import pytest

from rature.core import storage
from rature.core.migrations import CURRENT_VERSION
from rature_android import settings
from rature_android.companion import Companion, Screen, device_clock
from support import MONDAY, Clock, on, other_device, sync_brings


def _texts(companion: Companion) -> list[str]:
    return [task.text for task in companion.app.session.view()]


def _names(folder: Path) -> list[str]:
    return sorted(entry.name for entry in folder.iterdir())


def _refuse(*_args: object, **_kwargs: object) -> str:
    raise PermissionError("access removed")


def _launched(private: Path, hour: int = 10) -> Companion:
    """A companion at launch, once Android has said the access is granted."""
    companion = Companion(private=private, clock=on(MONDAY, hour))
    companion.set_access(granted=True)
    return companion


# The access to the files comes first.


def test_without_access_the_companion_shows_the_permission_screen_and_opens_nothing(
    private: Path, folder: Path
) -> None:
    settings.write_folder(private, folder)
    before = (folder / "data.json").read_bytes()
    companion = Companion(private=private, clock=on(MONDAY))

    assert companion.screen is Screen.PERMISSION

    companion.set_access(granted=False)

    assert companion.screen is Screen.PERMISSION
    assert companion.folder == folder
    with pytest.raises(RuntimeError, match="no data is open"):
        _ = companion.app
    assert _names(private) == ["settings.json"]
    assert (folder / "data.json").read_bytes() == before


def test_access_once_granted_opens_the_chosen_folder_without_another_gesture(
    private: Path, folder: Path, tmp_path: Path
) -> None:
    other_device(folder, tmp_path).add("from the desktop")
    settings.write_folder(private, folder)
    companion = Companion(private=private, clock=on(MONDAY))
    companion.set_access(granted=False)

    companion.set_access(granted=True)

    assert companion.screen is Screen.VIEWS
    assert _texts(companion) == ["from the desktop"]


def test_access_taken_back_shows_the_permission_screen_and_keeps_the_open_data(
    companion: Companion,
) -> None:
    opened = companion.app

    companion.set_access(granted=False)

    assert companion.screen is Screen.PERMISSION

    companion.set_access(granted=True)

    assert companion.screen is Screen.VIEWS
    assert companion.app is opened


# Choosing the folder.


def test_a_device_that_never_chose_shows_the_folder_screen_and_touches_nothing(
    private: Path,
) -> None:
    companion = _launched(private)

    assert companion.screen is Screen.FOLDER
    assert companion.folder is None
    assert not companion.write_failed
    assert not private.exists()
    with pytest.raises(RuntimeError, match="no data is open"):
        _ = companion.app
    with pytest.raises(RuntimeError, match="no folder is chosen"):
        companion.load()


def test_using_a_folder_opens_the_data_the_desktop_wrote(
    private: Path, folder: Path, tmp_path: Path
) -> None:
    other_device(folder, tmp_path).add("from the desktop")
    companion = _launched(private)

    assert companion.use_folder(str(folder))

    assert companion.screen is Screen.VIEWS
    assert companion.folder == folder
    assert companion.app.session.day.date == MONDAY
    assert _texts(companion) == ["from the desktop"]
    assert not companion.write_failed
    assert companion.take_notice() is None


def test_the_path_is_taken_without_the_spaces_around_it(
    private: Path, folder: Path
) -> None:
    companion = _launched(private)

    assert companion.use_folder(f"  {folder}\n")

    assert companion.folder == folder
    assert companion.screen is Screen.VIEWS


def test_an_empty_path_chooses_nothing(private: Path) -> None:
    companion = _launched(private)

    assert not companion.use_folder("   ")

    assert companion.screen is Screen.FOLDER
    assert companion.folder is None
    assert not private.exists()


def test_the_choice_is_kept_in_the_private_storage_for_the_next_launch(
    private: Path, folder: Path
) -> None:
    _launched(private).use_folder(str(folder))

    relaunched = _launched(private, hour=12)

    assert settings.read_folder(private) == folder
    assert relaunched.screen is Screen.VIEWS
    assert relaunched.folder == folder


def test_choosing_a_folder_writes_nothing_in_it(private: Path, folder: Path) -> None:
    before = (folder / "data.json").read_bytes()
    companion = _launched(private)

    companion.use_folder(str(folder))

    assert _names(folder) == ["data.json"]
    assert (folder / "data.json").read_bytes() == before
    assert _names(private) == ["settings.json"]


def test_a_choice_that_cannot_be_remembered_is_used_all_the_same(
    private: Path,
    folder: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    monkeypatch.setattr(settings, "write_folder", _refuse)
    companion = _launched(private)

    with caplog.at_level(logging.WARNING, logger="rature_android.companion"):
        assert companion.use_folder(str(folder))

    assert companion.screen is Screen.VIEWS
    assert f"could not remember the data folder {folder}" in caplog.text


def test_the_folder_screen_on_request_keeps_the_open_data(
    companion: Companion, folder: Path
) -> None:
    opened = companion.app

    companion.choose_folder()

    assert companion.screen is Screen.FOLDER
    assert companion.folder == folder

    assert companion.use_folder(str(folder))

    assert companion.screen is Screen.VIEWS
    assert companion.app is opened


def test_another_folder_takes_the_place_of_the_open_one(
    companion: Companion, private: Path, tmp_path: Path
) -> None:
    companion.perform(lambda app: app.add("in the first folder"))
    elsewhere = tmp_path / "Elsewhere"
    other_device(elsewhere, tmp_path).add("in the second folder")
    companion.choose_folder()

    companion.use_folder(str(elsewhere))

    assert companion.screen is Screen.VIEWS
    assert _texts(companion) == ["in the second folder"]
    assert settings.read_folder(private) == elsewhere


# The data is born on the desktop: the phone waits for it.


def test_a_folder_without_its_file_blocks_and_nothing_is_written(
    private: Path, tmp_path: Path
) -> None:
    empty = tmp_path / "Sync" / "Rature"
    empty.mkdir(parents=True)
    companion = _launched(private)

    companion.use_folder(str(empty))

    assert companion.screen is Screen.BLOCKED
    assert companion.blocked is not None
    assert companion.blocked.title == "The data file is missing."
    assert companion.blocked.detail == (
        f"No data file was found in this folder: {empty}"
    )
    assert _names(empty) == []
    assert settings.read_folder(private) == empty


def test_try_again_opens_the_data_once_the_sync_tool_brought_it(
    private: Path, tmp_path: Path
) -> None:
    empty = tmp_path / "Sync" / "Rature"
    empty.mkdir(parents=True)
    companion = _launched(private)
    companion.use_folder(str(empty))
    sync_brings(empty, tmp_path, "from the desktop")

    companion.load()

    assert companion.screen is Screen.VIEWS
    assert _texts(companion) == ["from the desktop"]


# A path with no folder behind it is refused on the folder screen (§3.19):
# a typo, or what the system's picker gave instead of a path.

NO_FOLDER = "There is no folder at this path."


def test_a_folder_that_does_not_exist_is_refused_and_never_created(
    private: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    # What the picker of a phone gave: an identifier, not a path.
    missing = tmp_path / "d27819108288"
    companion = _launched(private)

    assert companion.use_folder(str(missing))

    assert companion.screen is Screen.FOLDER
    assert companion.folder_error == NO_FOLDER
    assert companion.blocked is None, "no blocking message on a folder that never was"
    assert companion.folder is None
    assert settings.read_folder(private) is None, "nothing is kept of it"
    assert not missing.exists()
    assert f"refused a data folder that does not exist: {missing}" in caplog.text


def test_a_path_that_starts_nowhere_is_refused(
    private: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "Sync").mkdir()
    companion = _launched(private)

    companion.use_folder("Sync")

    assert companion.screen is Screen.FOLDER
    assert companion.folder_error == NO_FOLDER
    assert companion.folder is None


def test_a_file_where_the_folder_should_be_is_refused(
    private: Path, tmp_path: Path
) -> None:
    not_a_folder = tmp_path / "Rature"
    not_a_folder.write_text("a file where the folder should be")
    companion = _launched(private)

    companion.use_folder(str(not_a_folder))

    assert companion.screen is Screen.FOLDER
    assert companion.folder_error == NO_FOLDER
    assert not_a_folder.read_text() == "a file where the folder should be"


def test_a_refused_path_keeps_the_open_data_and_the_earlier_choice(
    companion: Companion, private: Path, folder: Path, tmp_path: Path
) -> None:
    companion.perform(lambda app: app.add("call the plumber"))
    companion.choose_folder()

    companion.use_folder(str(tmp_path / "nowhere"))

    assert companion.screen is Screen.FOLDER
    assert companion.folder_error == NO_FOLDER
    assert companion.folder == folder
    assert settings.read_folder(private) == folder
    assert _texts(companion) == ["call the plumber"]

    companion.use_folder(str(folder))

    assert companion.screen is Screen.VIEWS
    assert companion.folder_error is None


def test_the_refusal_leaves_with_a_folder_that_exists(
    private: Path, folder: Path, tmp_path: Path
) -> None:
    companion = _launched(private)
    companion.use_folder(str(tmp_path / "nowhere"))

    companion.use_folder(str(folder))

    assert companion.screen is Screen.VIEWS
    assert companion.folder_error is None
    assert settings.read_folder(private) == folder


def test_the_refusal_does_not_outlive_a_loss_of_the_access(
    private: Path, tmp_path: Path
) -> None:
    # Back from the permission screen, the folder screen starts afresh:
    # its field is reset, and a refusal under it would be about nothing.
    companion = _launched(private)
    companion.use_folder(str(tmp_path / "nowhere"))

    companion.set_access(granted=False)
    companion.set_access(granted=True)

    assert companion.screen is Screen.FOLDER
    assert companion.folder_error is None


def test_an_emptied_field_takes_the_refusal_away(private: Path, tmp_path: Path) -> None:
    companion = _launched(private)
    companion.use_folder(str(tmp_path / "nowhere"))

    assert not companion.use_folder("   ")

    assert companion.folder_error is None


def test_a_path_the_system_cannot_look_up_is_refused(private: Path) -> None:
    # A name longer than any file system takes: an error, not an absence,
    # which must not escape the gesture.
    endless = "/storage/emulated/0/" + "a" * 300
    companion = _launched(private)

    companion.use_folder(endless)

    assert companion.screen is Screen.FOLDER
    assert companion.folder_error == NO_FOLDER

    companion.picked(endless)

    assert companion.folder_error == (
        "The system did not give the path of the folder. Type it by hand."
    )


# A folder chosen at an earlier launch and gone since is another matter:
# the blocking message, with Try Again, as when the sync tool is late.


def test_a_chosen_folder_gone_before_the_launch_blocks_and_is_never_created(
    private: Path, tmp_path: Path
) -> None:
    gone = tmp_path / "Sync" / "Rature"
    settings.write_folder(private, gone)

    companion = _launched(private)

    assert companion.screen is Screen.BLOCKED
    assert companion.blocked is not None
    assert companion.blocked.title == "Rature cannot reach its data folder."
    assert companion.blocked.detail == (
        f"It may have been moved or deleted, or access to it removed: {gone}"
    )
    assert not (tmp_path / "Sync").exists()


def test_the_chosen_folder_still_gone_is_try_again_not_a_refusal(
    private: Path, tmp_path: Path
) -> None:
    # The folder screen carries the path already chosen: Use This Folder
    # on it must lead back to the blocking message, never to a dead end.
    gone = tmp_path / "Sync" / "Rature"
    settings.write_folder(private, gone)
    companion = _launched(private)
    companion.choose_folder()

    companion.use_folder(str(gone))

    assert companion.screen is Screen.BLOCKED
    assert companion.folder_error is None
    assert not (tmp_path / "Sync").exists()

    other_device(gone, tmp_path).add("from the desktop")
    companion.choose_folder()
    companion.use_folder(str(gone))

    assert companion.screen is Screen.VIEWS
    assert _texts(companion) == ["from the desktop"]


# What the system's picker gives goes to the field, and is checked at once.


def test_a_folder_the_picker_gives_is_taken_without_a_word(
    private: Path, folder: Path
) -> None:
    companion = _launched(private)

    companion.picked(str(folder))

    assert companion.folder_error is None
    assert companion.folder is None, "nothing is chosen before Use This Folder"


def test_what_the_picker_gives_instead_of_a_path_is_said_at_once(
    private: Path, caplog: pytest.LogCaptureFixture
) -> None:
    companion = _launched(private)

    companion.picked("/storage/emulated/0/d27819108288")

    assert companion.folder_error == (
        "The system did not give the path of the folder. Type it by hand."
    )
    assert companion.screen is Screen.FOLDER
    assert "the picker gave no folder path" in caplog.text


def test_a_folder_picked_after_a_refusal_clears_it(
    private: Path, folder: Path, tmp_path: Path
) -> None:
    companion = _launched(private)
    companion.use_folder(str(tmp_path / "nowhere"))

    companion.picked(str(folder))

    assert companion.folder_error is None


def test_the_same_folder_is_opened_again_after_a_blocking_message(
    private: Path, tmp_path: Path
) -> None:
    empty = tmp_path / "Sync" / "Rature"
    empty.mkdir(parents=True)
    companion = _launched(private)
    companion.use_folder(str(empty))
    sync_brings(empty, tmp_path, "from the desktop")
    companion.choose_folder()

    companion.use_folder(str(empty))

    assert companion.screen is Screen.VIEWS
    assert _texts(companion) == ["from the desktop"]


def test_the_same_folder_behind_a_blocking_message_keeps_an_unwritten_change(
    companion: Companion, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    written = (folder / "data.json").read_bytes()
    with monkeypatch.context() as patch:
        patch.setattr(storage, "save", _refuse)
        companion.perform(lambda app: app.add("call the plumber"))
    (folder / "data.json").write_text("{ half written")
    companion.resume()
    assert companion.screen is Screen.BLOCKED
    (folder / "data.json").write_bytes(written)
    companion.choose_folder()

    companion.use_folder(str(folder))

    assert companion.screen is Screen.VIEWS
    assert _texts(companion) == ["call the plumber"]


def test_the_same_folder_still_unreadable_blocks_again_after_30_seconds(
    private: Path, folder: Path
) -> None:
    clock = Clock()
    companion = _started(private, folder, clock)
    (folder / "data.json").write_text("{ half written")
    companion.resume()
    companion.choose_folder()

    companion.use_folder(str(folder))

    assert companion.screen is Screen.VIEWS, "Try Again waits for the file"
    clock.wait(seconds=31)
    companion.poll()

    assert companion.screen is Screen.BLOCKED
    assert companion.blocked is not None
    assert companion.blocked.title == "The data file cannot be read."


def test_the_same_folder_by_another_path_keeps_an_unwritten_change(
    companion: Companion,
    folder: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Android reaches the shared storage by more than one path."""
    other_path = tmp_path / "sdcard"
    other_path.symlink_to(folder, target_is_directory=True)
    with monkeypatch.context() as patch:
        patch.setattr(storage, "save", _refuse)
        companion.perform(lambda app: app.add("call the plumber"))
    companion.choose_folder()

    companion.use_folder(str(other_path))

    assert companion.screen is Screen.VIEWS
    assert _texts(companion) == ["call the plumber"]
    assert companion.take_notice() is None, "nothing was refused"
    assert companion.folder == folder


def _with_an_unwritten_change(
    companion: Companion, monkeypatch: pytest.MonkeyPatch
) -> None:
    with monkeypatch.context() as patch:
        patch.setattr(storage, "save", _refuse)
        companion.perform(lambda app: app.add("never written"))
    assert companion.write_failed
    companion.choose_folder()


def test_another_folder_is_refused_while_a_change_is_not_written(
    companion: Companion,
    private: Path,
    folder: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    elsewhere = tmp_path / "Elsewhere"
    other_device(elsewhere, tmp_path).add("in the second folder")
    _with_an_unwritten_change(companion, monkeypatch)

    assert companion.use_folder(str(elsewhere))

    assert companion.screen is Screen.VIEWS
    assert _texts(companion) == ["never written"]
    assert companion.write_failed, "the banner still says so"
    assert companion.take_notice() == (
        "Rature stays on this folder until the changes are saved."
    )
    assert companion.folder == folder
    assert settings.read_folder(private) == folder
    assert "a change is not written yet" in caplog.text


def test_a_path_typed_wrong_does_not_lose_an_unwritten_change(
    companion: Companion, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _with_an_unwritten_change(companion, monkeypatch)

    companion.use_folder(str(folder) + "x")

    assert companion.screen is Screen.FOLDER, "no blocking message on a typo"
    assert companion.folder_error == NO_FOLDER
    assert _texts(companion) == ["never written"]
    assert companion.write_failed
    assert companion.folder == folder


def test_another_folder_opens_once_the_change_is_written(
    companion: Companion,
    folder: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    elsewhere = tmp_path / "Elsewhere"
    other_device(elsewhere, tmp_path).add("in the second folder")
    _with_an_unwritten_change(companion, monkeypatch)
    companion.use_folder(str(elsewhere))
    companion.take_notice()
    companion.perform(lambda app: app.add("written with the first"))
    assert not companion.write_failed
    companion.choose_folder()

    companion.use_folder(str(elsewhere))

    assert _texts(companion) == ["in the second folder"]
    assert companion.take_notice() is None
    tasks = storage.load(data_dir=folder).day.tasks
    assert [task.text for task in tasks] == ["never written", "written with the first"]


def test_a_path_no_file_system_can_hold_is_not_the_open_folder(
    companion: Companion,
) -> None:
    companion.choose_folder()

    companion.use_folder("/storage/emulated/0/Rature\0")

    assert companion.screen is Screen.FOLDER
    assert companion.folder_error == NO_FOLDER
    assert companion.blocked is None


def test_a_path_no_file_system_can_hold_is_refused(private: Path) -> None:
    companion = _launched(private)

    companion.use_folder("/storage/emulated/0/Sync\0Rature")

    assert companion.screen is Screen.FOLDER
    assert companion.folder_error == NO_FOLDER
    assert companion.folder is None


def test_such_a_path_kept_from_an_earlier_launch_blocks_at_the_next_one(
    private: Path,
) -> None:
    settings.write_folder(private, Path("/storage/emulated/0/Sync\0Rature"))

    companion = _launched(private)

    assert companion.screen is Screen.BLOCKED
    companion.choose_folder()
    assert companion.screen is Screen.FOLDER


# Opening the data.


def test_the_day_follows_the_clock_of_the_phone(private: Path, folder: Path) -> None:
    companion = Companion(private=private)
    companion.set_access(granted=True)
    companion.use_folder(str(folder))

    assert companion.app.clock is device_clock
    assert device_clock().utcoffset() is not None


def test_what_was_written_is_read_again_at_the_next_launch(
    companion: Companion, private: Path
) -> None:
    companion.perform(lambda app: app.add("call the plumber"))

    relaunched = _launched(private, hour=12)

    assert _texts(relaunched) == ["call the plumber"]


def test_the_private_copy_stays_in_the_private_storage(
    companion: Companion, private: Path, folder: Path, no_real_home: Path
) -> None:
    companion.perform(lambda app: app.add("call the plumber"))

    assert storage.read_private_copy(state_dir=private / "state").data_dir == folder
    assert _names(folder) == ["data.json"]
    assert _names(private) == ["settings.json", "state"]
    assert not (no_real_home / "state").exists()


def test_a_change_the_sync_tool_overwrote_comes_back_at_the_next_launch(
    companion: Companion, private: Path, folder: Path
) -> None:
    before = (folder / "data.json").read_bytes()
    companion.perform(lambda app: app.add("written on the phone"))
    (folder / "data.json").write_bytes(before)

    relaunched = _launched(private, hour=12)

    assert _texts(relaunched) == ["written on the phone"]
    assert [task.text for task in storage.load(data_dir=folder).day.tasks] == [
        "written on the phone"
    ]


# A read that fails takes the place of the views.


def test_a_file_that_does_not_load_blocks_with_its_path(
    private: Path, folder: Path
) -> None:
    (folder / "data.json").write_text("{ half written")
    companion = _launched(private)

    companion.use_folder(str(folder))

    assert companion.screen is Screen.BLOCKED
    assert companion.blocked is not None
    assert companion.blocked.title == "The data file cannot be read."
    assert companion.blocked.detail == (
        f"It may still be syncing, or it may be damaged: {folder / 'data.json'}"
    )
    assert (folder / "data.json").read_text() == "{ half written"


def test_a_file_from_a_newer_version_blocks_and_is_left_alone(
    private: Path, folder: Path
) -> None:
    newer = json.dumps({"version": CURRENT_VERSION + 1})
    (folder / "data.json").write_text(newer)
    companion = _launched(private)

    companion.use_folder(str(folder))

    assert companion.blocked is not None
    assert companion.blocked.title == (
        "This file was saved by a newer version of Rature."
    )
    assert companion.blocked.detail.endswith(str(folder / "data.json"))
    assert (folder / "data.json").read_text() == newer
    assert _names(folder) == ["data.json"]


def test_a_folder_that_cannot_be_used_blocks(
    private: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    # Chosen at an earlier launch, and a file since: the folder screen
    # would refuse it today, a launch has to say why nothing shows.
    not_a_folder = tmp_path / "Rature"
    not_a_folder.write_text("a file where the folder should be")
    settings.write_folder(private, not_a_folder)

    with caplog.at_level(logging.ERROR, logger="rature_android.companion"):
        companion = _launched(private)

    assert companion.blocked is not None
    assert companion.blocked.title == "Rature could not use its data folder."
    assert companion.blocked.detail.endswith(f"the disk is not full: {not_a_folder}")
    assert "cannot use the data folder" in caplog.text


# A gesture, and what it has to show.


def test_a_gesture_that_is_written_shows_nothing(
    companion: Companion, folder: Path
) -> None:
    assert companion.perform(lambda app: app.add("call the plumber"))

    assert not companion.write_failed
    assert companion.take_notice() is None
    assert companion.blocked is None
    assert [task.text for task in storage.load(data_dir=folder).day.tasks] == [
        "call the plumber"
    ]


def test_a_write_that_fails_shows_the_banner_until_one_succeeds(
    companion: Companion, monkeypatch: pytest.MonkeyPatch
) -> None:
    with monkeypatch.context() as patch:
        patch.setattr(storage, "save", _refuse)
        applied = companion.perform(lambda app: app.add("call the plumber"))

    assert applied, "in the list, behind the banner"
    assert companion.write_failed
    assert _texts(companion) == ["call the plumber"]

    assert companion.perform(lambda app: app.add("buy bread"))

    assert not companion.write_failed
    assert _texts(companion) == ["call the plumber", "buy bread"]


def test_a_write_that_fails_is_logged(
    companion: Companion,
    folder: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    monkeypatch.setattr(storage, "save", _refuse)

    with caplog.at_level(logging.WARNING, logger="rature_android.companion"):
        companion.perform(lambda app: app.add("call the plumber"))

    assert f"could not write to the data folder {folder}" in caplog.text


def test_a_gesture_on_a_task_gone_elsewhere_leaves_a_brief_message(
    companion: Companion, folder: Path, tmp_path: Path
) -> None:
    companion.perform(lambda app: app.add("call the plumber"))
    (task,) = companion.app.session.view()
    other_device(folder, tmp_path).delete(task.id)

    assert not companion.perform(lambda app: app.strike(task.id))

    assert companion.take_notice() == "This task changed on another device."
    assert companion.take_notice() is None
    assert _texts(companion) == []
    assert not companion.write_failed


def test_a_gesture_on_a_file_that_may_still_be_arriving_is_said_not_written(
    companion: Companion, folder: Path
) -> None:
    companion.perform(lambda app: app.add("call the plumber"))
    (folder / "data.json").write_text("{ half written")

    assert not companion.perform(lambda app: app.add("buy bread"))

    assert companion.screen is Screen.VIEWS
    assert companion.take_notice() == (
        "The data file is not ready yet. Try again in a moment."
    )
    assert _texts(companion) == ["call the plumber"]
    assert (folder / "data.json").read_text() == "{ half written"


def test_a_file_that_stops_loading_blocks_until_try_again_reads_it(
    private: Path, folder: Path
) -> None:
    clock = Clock()
    companion = _started(private, folder, clock)
    companion.perform(lambda app: app.add("call the plumber"))
    written = (folder / "data.json").read_bytes()
    (folder / "data.json").write_text("{ half written")
    companion.poll()
    clock.wait(seconds=31)

    assert not companion.perform(lambda app: app.add("buy bread"))

    assert companion.screen is Screen.BLOCKED
    assert companion.blocked is not None
    assert companion.blocked.title == "The data file cannot be read."
    assert (folder / "data.json").read_text() == "{ half written"

    companion.load()

    assert companion.screen is Screen.VIEWS, "30 seconds more for the file"
    clock.wait(seconds=31)
    companion.poll()
    assert companion.blocked is not None, "still half written"

    (folder / "data.json").write_bytes(written)
    companion.load()

    assert companion.screen is Screen.VIEWS
    assert _texts(companion) == ["call the plumber"]


def test_a_folder_that_refuses_access_blocks_as_out_of_reach(
    companion: Companion, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    companion.perform(lambda app: app.add("call the plumber"))
    monkeypatch.setattr(storage, "read_main", _refuse)

    assert not companion.perform(lambda app: app.add("buy bread"))

    assert companion.blocked is not None
    assert companion.blocked.title == "Rature cannot reach its data folder."
    assert companion.blocked.detail == (
        f"It may have been moved or deleted, or access to it removed: {folder}"
    )
    assert not companion.write_failed

    companion.load()

    assert companion.blocked is not None
    assert companion.blocked.title == "Rature cannot reach its data folder."


def test_a_command_the_view_should_not_offer_is_logged_and_never_shown(
    companion: Companion, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.ERROR, logger="rature_android.companion"):
        assert not companion.perform(lambda app: app.strike("no such task"))

    assert "refused business command" in caplog.text
    assert companion.take_notice() is None
    assert companion.blocked is None
    assert not companion.write_failed


# Reading again: every 5 seconds in the foreground, and on the way back.


def _started(private: Path, folder: Path, clock: Clock) -> Companion:
    settings.write_folder(private, folder)
    companion = Companion(private=private, clock=clock)
    companion.set_access(granted=True)
    return companion


def test_the_poll_brings_what_another_device_wrote(
    companion: Companion, folder: Path, tmp_path: Path
) -> None:
    other_device(folder, tmp_path).add("from the desktop")

    assert companion.poll()

    assert _texts(companion) == ["from the desktop"]
    assert not companion.poll(), "nothing new the second time"


def test_the_poll_of_an_unchanged_file_changes_nothing(
    companion: Companion, folder: Path
) -> None:
    companion.perform(lambda app: app.add("call the plumber"))
    before = (folder / "data.json").read_bytes()

    assert not companion.poll()

    assert (folder / "data.json").read_bytes() == before


def test_nothing_is_read_behind_another_application(
    companion: Companion, folder: Path, tmp_path: Path
) -> None:
    companion.pause()
    other_device(folder, tmp_path).add("from the desktop")

    assert not companion.poll()
    assert _texts(companion) == []

    companion.resume()

    assert _texts(companion) == ["from the desktop"], "read on the way back"
    assert not companion.poll()


def test_the_poll_reads_again_once_back_in_the_foreground(
    companion: Companion, folder: Path, tmp_path: Path
) -> None:
    companion.pause()
    companion.resume()
    other_device(folder, tmp_path).add("from the desktop")

    assert companion.poll(), "the re-read of every 5 seconds goes on"

    assert _texts(companion) == ["from the desktop"]


@pytest.mark.parametrize("screen", [Screen.PERMISSION, Screen.FOLDER, Screen.BLOCKED])
def test_the_poll_reads_nothing_behind_another_screen(
    companion: Companion,
    folder: Path,
    tmp_path: Path,
    screen: Screen,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    if screen is Screen.PERMISSION:
        companion.set_access(granted=False)
    elif screen is Screen.FOLDER:
        companion.choose_folder()
    else:
        with monkeypatch.context() as patch:
            patch.setattr(storage, "read_main", _refuse)
            companion.perform(lambda app: app.add("call the plumber"))
    assert companion.screen is screen
    other_device(folder, tmp_path).add("from the desktop")

    assert not companion.poll()

    assert companion.screen is screen
    assert _texts(companion) == []


def test_the_poll_gives_the_sync_tool_30_seconds_to_finish_writing(
    private: Path, folder: Path
) -> None:
    clock = Clock()
    companion = _started(private, folder, clock)
    written = (folder / "data.json").read_bytes()
    (folder / "data.json").write_text("{ half written")

    assert not companion.poll()
    clock.wait(seconds=29)
    assert not companion.poll()
    assert companion.screen is Screen.VIEWS

    clock.wait(seconds=2)

    assert companion.poll()
    assert companion.screen is Screen.BLOCKED
    assert companion.blocked is not None
    assert companion.blocked.title == "The data file cannot be read."

    (folder / "data.json").write_bytes(written)
    companion.load()

    assert companion.screen is Screen.VIEWS


def test_the_return_to_the_foreground_does_not_wait_30_seconds(
    companion: Companion, folder: Path
) -> None:
    (folder / "data.json").write_text("{ half written")

    companion.resume()

    assert companion.screen is Screen.BLOCKED


def test_the_return_to_the_foreground_tries_again_behind_a_blocking_message(
    private: Path, tmp_path: Path
) -> None:
    empty = tmp_path / "Sync" / "Rature"
    empty.mkdir(parents=True)
    companion = _launched(private)
    companion.use_folder(str(empty))
    sync_brings(empty, tmp_path, "from the desktop")
    companion.pause()

    companion.resume()

    assert companion.screen is Screen.VIEWS
    assert _texts(companion) == ["from the desktop"]


def test_the_return_to_the_foreground_leaves_the_other_screens_alone(
    companion: Companion, folder: Path, tmp_path: Path
) -> None:
    companion.choose_folder()
    other_device(folder, tmp_path).add("from the desktop")

    companion.resume()

    assert companion.screen is Screen.FOLDER
    assert _texts(companion) == []


def test_a_folder_that_refuses_the_poll_shows_nothing_and_is_logged_once(
    companion: Companion,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.WARNING, logger="rature_android.companion"):
        with monkeypatch.context() as patch:
            patch.setattr(storage, "read_main", _refuse)
            assert not companion.poll()
            assert not companion.poll()
        assert caplog.text.count("could not read the data file again") == 1
        assert companion.screen is Screen.VIEWS
        assert not companion.write_failed

        assert not companion.poll(), "readable again"
        monkeypatch.setattr(storage, "read_main", _refuse)
        assert not companion.poll()

    assert caplog.text.count("could not read the data file again") == 2


def test_a_change_the_sync_tool_overwrote_is_written_back_by_the_poll(
    companion: Companion, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    before = (folder / "data.json").read_bytes()
    companion.perform(lambda app: app.add("written on the phone"))
    (folder / "data.json").write_bytes(before)

    with monkeypatch.context() as patch:
        patch.setattr(storage, "save", _refuse)
        assert companion.poll()
    assert companion.write_failed, "the banner: the merge is only in memory"

    assert companion.poll(), "written this time: the banner goes"

    assert not companion.write_failed
    assert [task.text for task in storage.load(data_dir=folder).day.tasks] == [
        "written on the phone"
    ]


# The day rolls over on the phone as on the desktop.


def test_the_day_rolls_over_at_four_in_memory_and_is_written_with_a_gesture(
    private: Path, folder: Path
) -> None:
    clock = Clock(hour=23)
    companion = _started(private, folder, clock)
    companion.perform(lambda app: app.add("call the plumber"))
    before = (folder / "data.json").read_bytes()
    tuesday = MONDAY + timedelta(days=1)

    clock.wait(hours=4, minutes=59)
    assert not companion.poll(), "03:59, still Monday"
    clock.wait(minutes=2)

    assert companion.take_notice() is None
    assert companion.poll()
    assert companion.app.session.day.date == tuesday
    assert companion.take_notice() == "A new day has started."
    assert _names(folder) == ["data.json"]
    assert (folder / "data.json").read_bytes() == before, "nothing written yet"
    assert not companion.poll()
    assert companion.take_notice() is None, "said once"

    companion.perform(lambda app: app.add("buy bread"))

    assert storage.load(data_dir=folder).day.date == tuesday
    assert _names(folder / "archive") == [f"{MONDAY.isoformat()}.json"]


def test_a_day_passed_on_another_device_arrives_with_the_poll(
    private: Path, folder: Path, tmp_path: Path
) -> None:
    clock = Clock(hour=23)
    companion = _started(private, folder, clock)
    tuesday = MONDAY + timedelta(days=1)
    desktop = other_device(folder, tmp_path, hour=11)
    desktop.clock = on(tuesday, 9)
    desktop.ensure_day()
    desktop.add("written on Tuesday")

    assert companion.poll()

    assert companion.app.session.day.date == tuesday
    assert _texts(companion) == ["written on Tuesday"]
    assert companion.take_notice() == "A new day has started."


def test_a_day_passed_on_another_device_is_said_after_the_gesture_that_meets_it(
    private: Path, folder: Path, tmp_path: Path
) -> None:
    companion = _started(private, folder, Clock(hour=23))
    tuesday = MONDAY + timedelta(days=1)
    desktop = other_device(folder, tmp_path, hour=11)
    desktop.clock = on(tuesday, 9)
    desktop.ensure_day()
    desktop.add("written on Tuesday")

    companion.perform(lambda app: app.add("added on the phone"))

    assert companion.app.session.day.date == tuesday
    assert _texts(companion) == ["written on Tuesday", "added on the phone"]
    assert companion.take_notice() == "A new day has started."
    assert not companion.poll(), "already on screen with the gesture"


def test_another_folder_on_another_day_is_a_start_not_a_new_day(
    companion: Companion, tmp_path: Path
) -> None:
    elsewhere = tmp_path / "Elsewhere"
    desktop = other_device(elsewhere, tmp_path)
    desktop.clock = on(MONDAY + timedelta(days=1), 9)
    desktop.ensure_day()
    desktop.add("in the second folder")
    companion.choose_folder()

    companion.use_folder(str(elsewhere))

    assert _texts(companion) == ["in the second folder"]
    assert companion.take_notice() is None


def test_a_day_that_passed_behind_a_blocking_message_is_said_once_it_reads(
    private: Path, folder: Path
) -> None:
    clock = Clock(hour=23)
    companion = _started(private, folder, clock)
    written = (folder / "data.json").read_bytes()
    (folder / "data.json").write_text("{ half written")
    companion.resume()
    assert companion.screen is Screen.BLOCKED
    clock.wait(hours=6)
    (folder / "data.json").write_bytes(written)

    companion.load()
    assert companion.take_notice() is None, "read again, not yet rolled over"
    assert companion.poll()

    assert companion.take_notice() == "A new day has started."
