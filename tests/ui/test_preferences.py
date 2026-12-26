# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The preferences and the detailed log of a session, SPECIFICATION.md §3.18."""

import logging
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from gi.repository import Gio, GLib, Gtk
from ui_helpers import process_events, type_into

from rature import logging_setup
from rature.core.app import App
from rature.ui import APP_ID
from rature.ui.application import RatureApplication
from rature.ui.preferences_dialog import PreferencesDialog
from rature.ui.window import RatureWindow


@pytest.fixture(autouse=True)
def _detailed_log_off() -> Iterator[None]:
    """Leave the key and the logger as the next test expects them."""
    yield
    Gio.Settings.new(APP_ID).reset("detailed-log")
    process_events()
    logger = logging.getLogger(logging_setup.LOGGER_NAME)
    for handler in list(logger.handlers):
        if isinstance(handler, logging_setup._SessionLogHandler):
            logger.removeHandler(handler)
            handler.close()
    logger.setLevel(logging.NOTSET)


@pytest.fixture
def dialog(window: RatureWindow) -> PreferencesDialog:
    preferences = PreferencesDialog()
    preferences.present(window)
    process_events()
    return preferences


def _log_files(state_dir: Path) -> list[Path]:
    return sorted((state_dir / "logs").glob("rature-*.log"))


def test_the_application_action_opens_the_preferences(
    application: RatureApplication, window: RatureWindow
) -> None:
    application.activate_action("preferences", None)
    process_events()

    assert isinstance(window.get_visible_dialog(), PreferencesDialog)
    assert application.get_accels_for_action("app.preferences") == ["<Control>comma"]


def test_asking_twice_opens_the_preferences_once(
    application: RatureApplication, window: RatureWindow
) -> None:
    application.activate_action("preferences", None)
    process_events()
    first = window.get_visible_dialog()

    application.activate_action("preferences", None)
    process_events()

    assert window.get_visible_dialog() is first


def test_the_switch_is_off_by_default_and_nothing_is_logged(
    window: RatureWindow, dialog: PreferencesDialog, state_dir: Path
) -> None:
    assert not dialog.detailed_log_row.get_active()

    type_into(window.day_view.entry, "buy bread")

    assert not (state_dir / "logs").exists()


def test_the_switch_starts_the_log_at_once(
    window: RatureWindow, dialog: PreferencesDialog, state_dir: Path
) -> None:
    dialog.detailed_log_row.set_active(True)
    process_events()
    type_into(window.day_view.entry, "buy bread")

    assert Gio.Settings.new(APP_ID).get_boolean("detailed-log")
    (log,) = _log_files(state_dir)
    content = log.read_text()
    assert "gesture add applied: task " in content
    assert "GTK " in content
    assert "buy bread" not in content


def test_the_switch_stops_the_log_at_once(
    window: RatureWindow, dialog: PreferencesDialog, state_dir: Path
) -> None:
    dialog.detailed_log_row.set_active(True)
    process_events()
    dialog.detailed_log_row.set_active(False)
    process_events()
    type_into(window.day_view.entry, "buy bread")

    assert not Gio.Settings.new(APP_ID).get_boolean("detailed-log")
    (log,) = _log_files(state_dir)
    assert "detailed log stopped" in log.read_text()
    assert "gesture add" not in log.read_text()


def test_the_switch_shows_a_key_changed_elsewhere(
    window: RatureWindow, state_dir: Path
) -> None:
    Gio.Settings.new(APP_ID).set_boolean("detailed-log", True)  # noqa: FBT003
    process_events()

    preferences = PreferencesDialog()
    preferences.present(window)
    process_events()

    assert preferences.detailed_log_row.get_active()
    # The application follows the key, whoever changes it.
    assert len(_log_files(state_dir)) == 1


def test_switched_on_while_running_the_log_says_what_it_starts_from(
    application: RatureApplication,
    app: App,
    dialog: PreferencesDialog,
    state_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(application, "_app", app)

    dialog.detailed_log_row.set_active(True)
    process_events()

    (log,) = _log_files(state_dir)
    assert f"data folder: {app.data_dir} (default)" in log.read_text()
    assert "in memory: day 2026-08-24, 0 tasks" in log.read_text()


class _FakeLauncher:
    launched: list[Any] = []  # noqa: RUF012

    @staticmethod
    def new(file: Gio.File) -> "_FakeLauncher":
        _FakeLauncher.launched.append(file.get_path())
        return _FakeLauncher()

    def launch(self, parent: Any, _cancellable: Any, _callback: Any) -> None:
        _FakeLauncher.launched.append(parent)


def test_the_row_opens_the_log_folder_and_creates_it_first(
    window: RatureWindow,
    dialog: PreferencesDialog,
    state_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _FakeLauncher.launched = []
    monkeypatch.setattr(Gtk, "FileLauncher", _FakeLauncher)

    dialog.open_log_folder_row.emit("activated")

    assert (state_dir / "logs").is_dir()
    assert _FakeLauncher.launched == [str(state_dir / "logs"), window]


def test_a_log_folder_that_cannot_be_created_only_goes_to_the_log(
    dialog: PreferencesDialog,
    state_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    _FakeLauncher.launched = []
    monkeypatch.setattr(Gtk, "FileLauncher", _FakeLauncher)
    state_dir.parent.mkdir(parents=True, exist_ok=True)
    state_dir.write_text("a file where the state folder should be")

    dialog.open_log_folder_row.emit("activated")

    assert "could not create the log folder" in caplog.text
    assert _FakeLauncher.launched == []


def test_a_failed_launch_only_goes_to_the_log(
    dialog: PreferencesDialog, caplog: pytest.LogCaptureFixture
) -> None:
    class RefusingLauncher:
        def launch_finish(self, _result: Any) -> None:
            raise GLib.Error("no file manager")

    dialog._on_log_folder_opened(RefusingLauncher(), None)

    assert "could not open the log folder" in caplog.text
