# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The messages of SPECIFICATION.md §3.6 while running, on the main window.

A file that is missing or does not load gets 30 seconds first (docs/adr/0010,
"Automatic re-read"): the tests move the clock and play the timer's tick.
"""

import json
from collections.abc import Iterator
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from gi.repository import Gio, Gtk
from ui_helpers import (
    FakeAdwAlertDialog,
    FakeAlertDialog,
    FakeFileDialog,
    fake_folder_dialogs,
    process_events,
    type_into,
)

from rature.core import storage
from rature.core.app import App
from rature.core.storage import load
from rature.ui import APP_ID, list_helpers
from rature.ui.application import RatureApplication
from rature.ui.window import RatureWindow


class _Running:
    def __init__(self, window: RatureWindow, app: App, now: list[datetime]) -> None:
        self.window = window
        self.app = app
        self.now = now
        self.quits = 0
        self.toasts: list[str] = []
        self.path: Path = app.data_dir / "data.json"

    @property
    def dialog(self) -> FakeAlertDialog:
        return FakeAlertDialog.shown[-1]

    def gesture(self, text: str = "never written") -> None:
        type_into(self.window.day_view.entry, text)

    def tick(self, *, after: int) -> None:
        """The re-read timer fires, ``after`` seconds later by the clock."""
        self.now[0] += timedelta(seconds=after)
        self.window._on_reread_tick()
        process_events()

    def gesture_past_the_wait(self) -> None:
        """A gesture the file does not let through, then its 30 seconds."""
        self.gesture()
        self.tick(after=30)

    def shown(self) -> list[str]:
        rows = list_helpers.rows(self.window.day_view.active_list)
        return [row.text_label.get_label() for row in rows]

    def first_row(self) -> Any:
        return next(iter(list_helpers.rows(self.window.day_view.active_list)))


@pytest.fixture
def running(
    application: RatureApplication,
    window: RatureWindow,
    app: App,
    now: list[datetime],
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[_Running]:
    FakeAlertDialog._real_class = Gtk.AlertDialog
    FakeAlertDialog.shown = []
    monkeypatch.setattr(Gtk, "AlertDialog", FakeAlertDialog)
    state = _Running(window, app, now)

    def count() -> None:
        state.quits += 1

    monkeypatch.setattr(application, "quit", count)
    monkeypatch.setattr(
        window.toast_overlay,
        "add_toast",
        lambda toast: state.toasts.append(toast.get_title()),
    )
    state.gesture("buy bread")
    yield state
    application._failing_window = None


def _refuse(*_args: Any, **_kwargs: Any) -> None:
    raise PermissionError("no access")


def test_a_future_version_alerts_on_the_window_then_quits(running: _Running) -> None:
    raw = json.loads(running.path.read_text())
    raw["version"] += 1
    running.path.write_text(json.dumps(raw))
    before = running.path.read_bytes()

    running.gesture()

    assert running.dialog.get_message() == (
        "This file was saved by a newer version of Rature."
    )
    assert running.dialog.parent is running.window
    assert list(running.dialog.get_buttons()) == ["Quit"]
    running.dialog.press("Quit")
    assert running.quits == 1
    assert running.path.read_bytes() == before


def test_an_unreadable_file_offers_this_devices_data(running: _Running) -> None:
    running.path.write_text("half delivered")

    running.gesture_past_the_wait()

    assert running.dialog.get_message() == "The data file cannot be read."
    assert running.dialog.parent is running.window
    assert list(running.dialog.get_buttons()) == [
        "Try Again",
        "Set Aside and Save This Device's Data",
        "Quit",
    ]
    running.dialog.press("Set Aside and Save This Device's Data")
    assert running.dialog.get_message() == "Save this device's data?"
    assert running.path.read_text() == "half delivered"

    running.dialog.press("Save This Device's Data")

    assert [task.text for task in load(data_dir=running.app.data_dir).day.tasks] == [
        "buy bread"
    ]
    (aside,) = running.app.data_dir.glob("data.json.*.bak")
    assert aside.read_text() == "half delivered"
    assert running.shown() == ["buy bread"]
    assert running.quits == 0


def test_a_missing_file_offers_this_devices_data(running: _Running) -> None:
    running.path.unlink()

    running.gesture_past_the_wait()

    assert running.dialog.get_message() == "The data file is missing."
    assert str(running.app.data_dir) in running.dialog.get_detail()
    running.dialog.press("Save This Device's Data")
    assert not running.path.exists()
    running.dialog.press("Save This Device's Data")

    assert [task.text for task in load(data_dir=running.app.data_dir).day.tasks] == [
        "buy bread"
    ]


def test_cancelling_the_confirmation_returns_to_the_message(running: _Running) -> None:
    running.path.unlink()
    running.gesture_past_the_wait()
    running.dialog.press("Save This Device's Data")

    running.dialog.press("Cancel")

    assert running.dialog.get_message() == "The data file is missing."
    assert not running.path.exists()


def test_quitting_the_message_writes_nothing(running: _Running) -> None:
    running.path.unlink()
    running.gesture_past_the_wait()

    running.dialog.press("Quit")

    assert running.quits == 1
    assert not running.path.exists()


def test_a_gesture_on_a_file_still_arriving_shows_a_toast_not_the_message(
    running: _Running,
) -> None:
    content = running.path.read_bytes()
    running.path.unlink()

    running.gesture("too early")
    running.tick(after=29)

    assert FakeAlertDialog.shown == []
    assert running.toasts == ["The data file is not ready yet. Try again in a moment."]
    assert running.window.day_view.entry.get_text() == "too early"
    assert running.shown() == ["buy bread"]
    assert not running.path.exists()
    assert not running.window.day_view.banner.get_revealed()

    running.path.write_bytes(content)
    running.gesture("too early")

    assert running.shown() == ["buy bread", "too early"]
    assert running.window.day_view.entry.get_text() == ""
    assert FakeAlertDialog.shown == []


def test_a_rename_on_a_file_still_arriving_leaves_the_row_as_it_was(
    running: _Running,
) -> None:
    row = running.first_row()
    row.rename_button.emit("clicked")
    process_events()
    running.path.unlink()

    type_into(row.rename_entry, "renamed")

    assert FakeAlertDialog.shown == []
    assert len(running.toasts) == 1
    assert running.shown() == ["buy bread"]


def test_escape_on_the_message_tries_again_rather_than_quits(
    running: _Running,
) -> None:
    running.path.unlink()
    running.gesture_past_the_wait()
    first = running.dialog

    first.dismiss()

    # Try Again waits for the file once more: no message for 30 seconds.
    assert running.quits == 0
    assert running.dialog is first
    assert not running.window.get_application().read_failure_shown
    running.tick(after=29)
    assert running.dialog is first

    running.tick(after=1)

    assert running.dialog is not first
    assert running.dialog.get_message() == "The data file is missing."
    assert not running.path.exists()


def test_try_again_shows_a_delivered_file_without_replaying_the_gesture(
    running: _Running,
) -> None:
    content = running.path.read_bytes()
    running.path.write_text("half delivered")
    running.gesture_past_the_wait()
    running.path.write_bytes(content)
    App.open(running.app.data_dir, clock=running.app.clock).add("delivered")

    running.dialog.press("Try Again")
    process_events()

    assert running.shown() == ["buy bread", "delivered"]
    assert len(FakeAlertDialog.shown) == 1

    running.gesture("second")
    assert running.shown() == ["buy bread", "delivered", "second"]


def test_a_refused_set_aside_alerts_then_returns_to_the_message(
    running: _Running, monkeypatch: pytest.MonkeyPatch
) -> None:
    running.path.write_text("half delivered")
    monkeypatch.setattr(storage, "set_aside", _refuse)
    running.gesture_past_the_wait()
    running.dialog.press("Set Aside and Save This Device's Data")
    running.dialog.press("Save This Device's Data")

    assert running.dialog.get_message() == "Rature could not use its data folder."
    assert list(running.dialog.get_buttons()) == ["Close"]
    running.dialog.press("Close")
    # Close tries again, with the 30 seconds of Try Again.
    running.tick(after=30)

    assert running.dialog.get_message() == "The data file cannot be read."
    assert running.quits == 0
    assert running.path.read_text() == "half delivered"


def test_a_failed_write_shows_the_banner_and_the_next_gesture_asks_nothing(
    running: _Running, monkeypatch: pytest.MonkeyPatch
) -> None:
    running.path.unlink()
    running.gesture_past_the_wait()
    running.dialog.press("Save This Device's Data")
    with monkeypatch.context() as patch:
        patch.setattr(storage, "save", _refuse)
        running.dialog.press("Save This Device's Data")
        process_events()
    banner = running.window.day_view.banner
    assert banner.get_revealed()
    assert banner.get_title() == "Changes could not be saved to disk."
    shown_so_far = len(FakeAlertDialog.shown)

    running.gesture("next gesture")

    assert len(FakeAlertDialog.shown) == shown_so_far
    assert not banner.get_revealed()
    assert [task.text for task in load(data_dir=running.app.data_dir).day.tasks] == [
        "buy bread",
        "next gesture",
    ]


def test_an_open_rename_does_not_open_a_second_message(running: _Running) -> None:
    row = running.first_row()
    row.rename_button.emit("clicked")
    process_events()
    running.path.unlink()
    running.app.poll()
    running.now[0] += timedelta(seconds=30)

    type_into(row.rename_entry, "renamed")
    assert len(FakeAlertDialog.shown) == 1

    running.gesture()

    assert len(FakeAlertDialog.shown) == 1


def test_a_rename_never_written_leaves_the_row_once_recovered(
    running: _Running,
) -> None:
    content = running.path.read_bytes()
    row = running.first_row()
    row.rename_button.emit("clicked")
    process_events()
    running.path.unlink()
    running.app.poll()
    running.now[0] += timedelta(seconds=30)
    type_into(row.rename_entry, "renamed")
    running.path.write_bytes(content)

    running.dialog.press("Try Again")
    process_events()

    assert running.shown() == ["buy bread"]


def test_a_read_refused_before_a_gesture_is_out_of_reach_not_a_failed_write(
    running: _Running, monkeypatch: pytest.MonkeyPatch
) -> None:
    # SPECIFICATION.md §3.6 situation 2, even on the default folder.
    before = running.path.read_bytes()
    monkeypatch.setattr(storage, "read_main", _refuse)

    running.gesture()

    assert running.dialog.get_message() == "Rature cannot reach its data folder."
    assert str(running.app.data_dir) in running.dialog.get_detail()
    assert list(running.dialog.get_buttons()) == [
        "Try Again",
        "Choose a Folder…",
        "Quit",
    ]
    assert running.dialog.parent is running.window
    assert not running.window.day_view.banner.get_revealed()
    assert running.path.read_bytes() == before


def test_try_again_on_a_folder_still_refused_comes_back_to_the_message(
    running: _Running, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(storage, "read_main", _refuse)
    running.gesture()
    first = running.dialog

    first.dismiss()  # Escape tries again while running

    assert running.quits == 0
    assert running.dialog is not first
    assert running.dialog.get_message() == "Rature cannot reach its data folder."


def test_try_again_on_a_folder_reachable_again_keeps_the_data(
    running: _Running, monkeypatch: pytest.MonkeyPatch
) -> None:
    real_read = storage.read_main
    monkeypatch.setattr(storage, "read_main", _refuse)
    running.gesture()

    monkeypatch.setattr(storage, "read_main", real_read)
    running.dialog.press("Try Again")
    process_events()

    assert running.shown() == ["buy bread"]
    assert len(FakeAlertDialog.shown) == 1


def test_a_chosen_folder_moved_while_running_is_out_of_reach(
    application: RatureApplication,
    running: _Running,
    tmp_path: Path,
) -> None:
    folder = tmp_path / "Sync"
    folder.mkdir()
    chosen = App.start_empty(folder, chosen=True, clock=running.app.clock)
    window = RatureWindow(application=application, app=chosen)
    window.present()
    process_events()
    try:
        folder.rename(tmp_path / "moved")

        type_into(window.day_view.entry, "never written")

        assert running.dialog.get_message() == "Rature cannot reach its data folder."
        assert running.dialog.parent is window
        assert not folder.exists()
    finally:
        application._failing_window = None
        window.destroy()
        process_events()


class _Lost:
    """A running window whose chosen folder has just disappeared."""

    def __init__(self, application: RatureApplication, tmp_path: Path) -> None:
        self.application = application
        self.settings = Gio.Settings.new(APP_ID)
        self.folder = tmp_path / "Sync"
        self.folder.mkdir()
        self.other = tmp_path / "Other"
        self.other.mkdir()
        self.settings.set_string("data-folder", str(self.folder))
        self.app = App.start_empty(self.folder, chosen=True)
        application._app = self.app
        self.window = RatureWindow(application=application, app=self.app)
        self.window.present()
        process_events()
        type_into(self.window.day_view.entry, "buy bread")

    def choose_other(self) -> FakeAdwAlertDialog:
        """Lose the folder, then pick the other one from the message."""
        self.folder.rename(self.folder.with_name("moved"))
        type_into(self.window.day_view.entry, "never written")
        FakeAlertDialog.shown[-1].press("Choose a Folder…")
        assert FakeFileDialog.shown[-1].parent is self.window
        FakeFileDialog.shown[-1].pick(self.other)
        dialog = FakeAdwAlertDialog.shown[-1]
        assert dialog.parent is self.window
        return dialog

    def shown(self) -> list[str]:
        rows = list_helpers.rows(self.window.day_view.active_list)
        return [row.text_label.get_label() for row in rows]


@pytest.fixture
def lost(
    application: RatureApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[_Lost]:
    FakeAlertDialog._real_class = Gtk.AlertDialog
    FakeAlertDialog.shown = []
    monkeypatch.setattr(Gtk, "AlertDialog", FakeAlertDialog)
    fake_folder_dialogs(monkeypatch)
    state = _Lost(application, tmp_path)
    yield state
    for window in application.get_windows():
        window.destroy()
    process_events()
    application._app = None
    application._failing_window = None
    state.settings.reset("data-folder")


def test_choosing_an_empty_folder_while_running_keeps_the_data(lost: _Lost) -> None:
    dialog = lost.choose_other()

    assert dialog.get_heading() == "Copy your data to this folder?"
    assert f"Archives stay in the previous folder: {lost.folder}" in dialog.get_body()
    dialog.press("Copy Data Here")
    process_events()

    assert lost.application.get_windows() == [lost.window]
    assert not lost.application.read_failure_shown
    assert lost.app.data_dir == lost.other
    assert lost.shown() == ["buy bread"]
    assert lost.settings.get_string("data-folder") == str(lost.other)
    # What was being typed is still there, to be sent again.
    assert lost.window.day_view.entry.get_text() == "never written"
    lost.window.day_view.entry.emit("activate")
    assert [task.text for task in load(data_dir=lost.other).day.tasks] == [
        "buy bread",
        "never written",
    ]


def test_choosing_a_folder_with_data_while_running_keeps_this_devices_data_beside(
    lost: _Lost,
) -> None:
    App.start_empty(lost.other, chosen=True).add("other device")
    lost.application.activate_action("statistics")
    process_events()

    dialog = lost.choose_other()

    assert dialog.get_heading() == "Use the data in this folder?"
    dialog.press("Use This Folder")
    process_events()

    assert lost.application.get_windows() == [lost.window]
    assert lost.shown() == ["other device"]
    (kept,) = lost.other.glob("data.json.*.bak")
    assert (
        f"This device's data will be kept as {kept.name}, in this folder."
        in dialog.get_body()
    )
    assert "buy bread" in kept.read_text(encoding="utf-8")


def test_a_folder_that_refuses_the_write_leads_back_to_the_message(
    lost: _Lost, monkeypatch: pytest.MonkeyPatch
) -> None:
    dialog = lost.choose_other()
    with monkeypatch.context() as patch:
        patch.setattr(storage, "create", _refuse)
        dialog.press("Copy Data Here")

    failure = FakeAlertDialog.shown[-1]
    assert failure.get_message() == "Rature could not use its data folder."
    assert str(lost.other) in failure.get_detail()
    failure.press("Close")

    message = FakeAlertDialog.shown[-1]
    assert message.get_message() == "Rature cannot reach its data folder."
    assert str(lost.folder) in message.get_detail()
    assert lost.settings.get_string("data-folder") == str(lost.folder)
    assert lost.shown() == ["buy bread"]
