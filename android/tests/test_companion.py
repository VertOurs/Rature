# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The companion opens the folder the user chose, and no failure stays silent.

SPECIFICATION.md §2.10 and §3.18: no default folder, nothing written to a
folder that does not open, never an empty day born on the phone. Either
the views have data to show or a screen says why not, and a gesture that
fails shows the banner, a brief message or the blocking message (§3.6).
"""

import json
import logging
from pathlib import Path

import pytest

from rature.core import storage
from rature.core.migrations import CURRENT_VERSION
from rature_android import settings
from rature_android.companion import Companion, Screen, device_clock
from support import MONDAY, on, other_device, sync_brings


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


def test_a_folder_that_does_not_exist_is_never_created(
    private: Path, tmp_path: Path
) -> None:
    missing = tmp_path / "Sync" / "Rature"
    companion = _launched(private)

    companion.use_folder(str(missing))

    assert companion.screen is Screen.BLOCKED
    assert companion.blocked is not None
    assert companion.blocked.title == "Rature cannot reach its data folder."
    assert companion.blocked.detail == (
        f"It may have been moved or deleted, or access to it removed: {missing}"
    )
    assert not (tmp_path / "Sync").exists()


def test_a_path_that_starts_nowhere_is_out_of_reach(
    private: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "Sync").mkdir()
    companion = _launched(private)

    companion.use_folder("Sync")

    assert companion.blocked is not None
    assert companion.blocked.title == "Rature cannot reach its data folder."
    assert companion.blocked.detail.endswith(": Sync")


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
    not_a_folder = tmp_path / "Rature"
    not_a_folder.write_text("a file where the folder should be")
    companion = _launched(private)

    with caplog.at_level(logging.ERROR, logger="rature_android.companion"):
        companion.use_folder(str(not_a_folder))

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
        assert not companion.perform(lambda app: app.add("call the plumber"))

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


def test_a_file_that_stops_loading_blocks_until_try_again_reads_it(
    companion: Companion, folder: Path
) -> None:
    companion.perform(lambda app: app.add("call the plumber"))
    written = (folder / "data.json").read_bytes()
    (folder / "data.json").write_text("{ half written")

    assert not companion.perform(lambda app: app.add("buy bread"))

    assert companion.screen is Screen.BLOCKED
    assert companion.blocked is not None
    assert companion.blocked.title == "The data file cannot be read."
    assert (folder / "data.json").read_text() == "{ half written"

    companion.load()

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
