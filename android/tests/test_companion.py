# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The companion opens the data, and no failure stays silent.

SPECIFICATION.md §2.10 and §3.18: either the views have data to show or a
message says why not, and a gesture that fails shows the banner, a brief
message or the blocking message (§3.6).
"""

import json
import logging
from pathlib import Path

import pytest

from rature.core import storage
from rature.core.app import App
from rature.core.migrations import CURRENT_VERSION
from rature_android.companion import Companion, device_clock
from support import MONDAY, on


def _texts(companion: Companion) -> list[str]:
    return [task.text for task in companion.app.session.view()]


def _other_device(data_dir: Path, tmp_path: Path) -> App:
    return App.open(data_dir, state_dir=tmp_path / "other-device", clock=on(MONDAY, 11))


def _refuse(*_args: object, **_kwargs: object) -> str:
    raise PermissionError("access removed")


# Opening the data.


def test_the_first_slice_opens_its_private_folder_on_an_empty_day(
    companion: Companion,
) -> None:
    assert companion.blocked is None
    assert companion.app.session.day.date == MONDAY
    assert _texts(companion) == []
    assert not companion.write_failed
    assert companion.take_notice() is None


def test_no_data_is_open_before_the_companion_loads(
    data_dir: Path, state_dir: Path
) -> None:
    companion = Companion(data_dir=data_dir, state_dir=state_dir)

    assert not companion.write_failed
    with pytest.raises(RuntimeError, match="no data is open"):
        _ = companion.app


def test_the_day_follows_the_clock_of_the_phone(
    data_dir: Path, state_dir: Path
) -> None:
    companion = Companion(data_dir=data_dir, state_dir=state_dir)
    companion.load()

    assert companion.app.clock is device_clock
    assert device_clock().utcoffset() is not None


def test_what_was_written_is_read_again_at_the_next_launch(
    companion: Companion, data_dir: Path, state_dir: Path
) -> None:
    companion.perform(lambda app: app.add("call the plumber"))

    reopened = Companion(data_dir=data_dir, state_dir=state_dir, clock=on(MONDAY, 12))
    reopened.load()

    assert _texts(reopened) == ["call the plumber"]


def test_the_private_copy_stays_in_the_private_storage(
    companion: Companion, data_dir: Path, state_dir: Path, no_real_home: Path
) -> None:
    companion.perform(lambda app: app.add("call the plumber"))

    assert storage.read_private_copy(state_dir=state_dir).data_dir == data_dir
    assert not (no_real_home / "state").exists()


# A read that fails takes the place of the views.


def test_a_file_that_does_not_load_blocks_with_its_path(
    data_dir: Path, state_dir: Path
) -> None:
    data_dir.mkdir(parents=True)
    (data_dir / "data.json").write_text("{ half written")
    companion = Companion(data_dir=data_dir, state_dir=state_dir, clock=on(MONDAY))

    companion.load()

    assert companion.blocked is not None
    assert companion.blocked.title == "The data file cannot be read."
    assert companion.blocked.detail == (
        f"It may still be syncing, or it may be damaged: {data_dir / 'data.json'}"
    )
    assert (data_dir / "data.json").read_text() == "{ half written"


def test_a_file_from_a_newer_version_blocks_and_is_left_alone(
    data_dir: Path, state_dir: Path
) -> None:
    data_dir.mkdir(parents=True)
    newer = json.dumps({"version": CURRENT_VERSION + 1})
    (data_dir / "data.json").write_text(newer)
    companion = Companion(data_dir=data_dir, state_dir=state_dir, clock=on(MONDAY))

    companion.load()

    assert companion.blocked is not None
    assert companion.blocked.title == (
        "This file was saved by a newer version of Rature."
    )
    assert companion.blocked.detail.endswith(str(data_dir / "data.json"))
    assert (data_dir / "data.json").read_text() == newer


def test_a_folder_without_its_file_blocks_and_nothing_is_written(
    data_dir: Path, state_dir: Path
) -> None:
    data_dir.mkdir(parents=True)
    companion = Companion(data_dir=data_dir, state_dir=state_dir, clock=on(MONDAY))

    companion.load()

    assert companion.blocked is not None
    assert companion.blocked.title == "The data file is missing."
    assert companion.blocked.detail == (
        f"No data file was found in this folder: {data_dir}"
    )
    assert list(data_dir.iterdir()) == []


def test_a_folder_that_cannot_be_used_blocks(
    data_dir: Path, state_dir: Path, caplog: pytest.LogCaptureFixture
) -> None:
    data_dir.parent.mkdir(parents=True)
    data_dir.write_text("a file where the folder should be")
    companion = Companion(data_dir=data_dir, state_dir=state_dir, clock=on(MONDAY))

    with caplog.at_level(logging.ERROR, logger="rature_android.companion"):
        companion.load()

    assert companion.blocked is not None
    assert companion.blocked.title == "Rature could not use its data folder."
    assert companion.blocked.detail.endswith(f"the disk is not full: {data_dir}")
    assert "cannot use the data folder" in caplog.text


def test_try_again_opens_the_data_once_it_loads(
    data_dir: Path, state_dir: Path, tmp_path: Path
) -> None:
    data_dir.mkdir(parents=True)
    (data_dir / "data.json").write_text("{ half written")
    companion = Companion(data_dir=data_dir, state_dir=state_dir, clock=on(MONDAY))
    companion.load()
    (data_dir / "data.json").unlink()
    data_dir.rmdir()
    _other_device(data_dir, tmp_path).add("from the desktop")

    companion.load()

    assert companion.blocked is None
    assert _texts(companion) == ["from the desktop"]


# A gesture, and what it has to show.


def test_a_gesture_that_is_written_shows_nothing(
    companion: Companion, data_dir: Path
) -> None:
    assert companion.perform(lambda app: app.add("call the plumber"))

    assert not companion.write_failed
    assert companion.take_notice() is None
    assert companion.blocked is None
    assert [task.text for task in storage.load(data_dir=data_dir).day.tasks] == [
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
    data_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    monkeypatch.setattr(storage, "save", _refuse)

    with caplog.at_level(logging.WARNING, logger="rature_android.companion"):
        companion.perform(lambda app: app.add("call the plumber"))

    assert f"could not write to the data folder {data_dir}" in caplog.text


def test_a_gesture_on_a_task_gone_elsewhere_leaves_a_brief_message(
    companion: Companion, data_dir: Path, tmp_path: Path
) -> None:
    companion.perform(lambda app: app.add("call the plumber"))
    (task,) = companion.app.session.view()
    _other_device(data_dir, tmp_path).delete(task.id)

    assert not companion.perform(lambda app: app.strike(task.id))

    assert companion.take_notice() == "This task changed on another device."
    assert companion.take_notice() is None
    assert _texts(companion) == []
    assert not companion.write_failed


def test_a_file_that_stops_loading_blocks_until_try_again_reads_it(
    companion: Companion, data_dir: Path
) -> None:
    companion.perform(lambda app: app.add("call the plumber"))
    written = (data_dir / "data.json").read_bytes()
    (data_dir / "data.json").write_text("{ half written")

    assert not companion.perform(lambda app: app.add("buy bread"))

    assert companion.blocked is not None
    assert companion.blocked.title == "The data file cannot be read."
    assert (data_dir / "data.json").read_text() == "{ half written"

    companion.load()

    assert companion.blocked is not None, "still half written"

    (data_dir / "data.json").write_bytes(written)
    companion.load()

    assert companion.blocked is None
    assert _texts(companion) == ["call the plumber"]


def test_a_folder_that_refuses_access_blocks_as_out_of_reach(
    companion: Companion, data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    companion.perform(lambda app: app.add("call the plumber"))
    monkeypatch.setattr(storage, "read_main", _refuse)

    assert not companion.perform(lambda app: app.add("buy bread"))

    assert companion.blocked is not None
    assert companion.blocked.title == "Rature cannot reach its data folder."
    assert companion.blocked.detail == (
        f"It may have been moved or deleted, or access to it removed: {data_dir}"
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
