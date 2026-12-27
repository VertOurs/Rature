# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The message about a data file dated in the future (SPECIFICATION.md §3.6)."""

import shutil
from collections.abc import Callable, Iterator
from datetime import datetime, timedelta
from functools import partial
from pathlib import Path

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

from rature.core.app import App, Opening
from rature.core.storage import load
from rature.ui import APP_ID, list_helpers
from rature.ui.application import RatureApplication
from rature.ui.window import RatureWindow

AHEAD = timedelta(days=40)


class _Quits:
    count = 0


@pytest.fixture(autouse=True)
def quits(application: RatureApplication, monkeypatch: pytest.MonkeyPatch) -> _Quits:
    FakeAlertDialog._real_class = Gtk.AlertDialog
    FakeAlertDialog.shown = []
    monkeypatch.setattr(Gtk, "AlertDialog", FakeAlertDialog)
    fake_folder_dialogs(monkeypatch)
    quits = _Quits()

    def count() -> None:
        quits.count += 1

    monkeypatch.setattr(application, "quit", count)
    return quits


@pytest.fixture
def deliver(
    app: App,
    now: list[datetime],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Callable[[], bytes]:
    """A device whose clock is 40 days ahead changes the file."""

    def run() -> bytes:
        other = tmp_path / "ahead"
        other.mkdir()
        shutil.copyfile(app.data_dir / "data.json", other / "data.json")
        with monkeypatch.context() as patch:
            patch.setenv("XDG_STATE_HOME", str(tmp_path / "ahead state"))
            App.open(other, clock=lambda: now[0] + AHEAD).add("from the future")
        shutil.copyfile(other / "data.json", app.data_dir / "data.json")
        return (app.data_dir / "data.json").read_bytes()

    return run


def _dialog() -> FakeAdwAlertDialog:
    return FakeAdwAlertDialog.shown[-1]


def _shown(window: RatureWindow) -> list[str]:
    rows = list_helpers.rows(window.day_view.active_list)
    return [row.text_label.get_label() for row in rows]


def test_the_message_names_both_dates(
    window: RatureWindow, app: App, deliver: Callable[[], bytes], quits: _Quits
) -> None:
    type_into(window.day_view.entry, "buy bread")
    delivered = deliver()

    window._on_reread_tick()
    window._on_reread_tick()  # behind the message, nothing reads

    (dialog,) = FakeAdwAlertDialog.shown
    assert dialog.parent is window
    assert dialog.get_heading() == "The data file is dated in the future."
    assert dialog.get_body().split("\n\n") == [
        "It is dated 3 October 2026, but this device says 24 August 2026. "
        "The clock of one of your devices may be wrong: set it, then try again.",
        f"Nothing was taken from this file: {app.data_dir / 'data.json'}",
    ]
    assert dialog.labels() == ["Quit", "Use Anyway", "Set Aside", "Try Again"]
    assert dialog.get_default_response() == "try-again"
    dialog.dismiss()  # Escape never quits while running

    assert quits.count == 0
    assert len(FakeAdwAlertDialog.shown) == 2
    assert (app.data_dir / "data.json").read_bytes() == delivered
    assert _shown(window) == ["buy bread"]
    _dialog().press("Quit")
    assert quits.count == 1


def test_trying_again_once_the_clock_is_right_merges(
    window: RatureWindow, now: list[datetime], deliver: Callable[[], bytes]
) -> None:
    type_into(window.day_view.entry, "buy bread")
    deliver()
    window._on_reread_tick()

    now[0] += AHEAD
    _dialog().press("Try Again")

    assert "from the future" in _shown(window)
    assert not window.get_application().read_failure_shown


def test_setting_aside_keeps_this_devices_data(
    window: RatureWindow, app: App, deliver: Callable[[], bytes]
) -> None:
    type_into(window.day_view.entry, "buy bread")
    delivered = deliver()
    window._on_reread_tick()

    _dialog().press("Set Aside")
    FakeAlertDialog.shown[-1].press("Cancel")
    assert len(FakeAdwAlertDialog.shown) == 2
    _dialog().press("Set Aside")
    FakeAlertDialog.shown[-1].press("Save This Device's Data")

    assert [task.text for task in load(data_dir=app.data_dir).day.tasks] == [
        "buy bread"
    ]
    (aside,) = app.data_dir.glob("data.json.*.bak")
    assert aside.read_bytes() == delivered
    assert _shown(window) == ["buy bread"]


def test_setting_aside_with_nothing_else_says_it_starts_empty(
    window: RatureWindow, app: App, now: list[datetime]
) -> None:
    # This device's own clock was ahead, and has just been set right.
    right = now[0]
    now[0] += AHEAD
    app.ensure_day()
    type_into(window.day_view.entry, "dated ahead")
    now[0] = right
    window._on_reread_tick()

    _dialog().press("Set Aside")
    confirmation = FakeAlertDialog.shown[-1]

    assert confirmation.get_message() == "Start from an empty day?"
    assert confirmation.get_detail() == (
        "This device holds no other data. The day, the reserve and the "
        "recurring tasks will be empty. The file set aside keeps them."
    )
    confirmation.press("Start Empty")
    process_events()
    assert _shown(window) == []
    assert app.session.day.date == right.date()


def test_using_the_file_anyway_asks_first(
    window: RatureWindow, app: App, now: list[datetime], deliver: Callable[[], bytes]
) -> None:
    type_into(window.day_view.entry, "buy bread")
    deliver()
    window._on_reread_tick()

    _dialog().press("Use Anyway")
    confirmation = FakeAlertDialog.shown[-1]
    assert confirmation.get_message() == "Use this file anyway?"
    assert confirmation.get_detail() == (
        "The current day may end now, and Rature will ask again "
        "at each start until 3 October 2026."
    )
    confirmation.press("Cancel")
    assert app.session.day.date == now[0].date()
    assert len(FakeAdwAlertDialog.shown) == 2

    _dialog().press("Use Anyway")
    FakeAlertDialog.shown[-1].press("Use Anyway")
    process_events()

    assert app.session.day.date == (now[0] + AHEAD).date()
    assert "from the future" in _shown(window)
    window._on_reread_tick()
    assert len(FakeAdwAlertDialog.shown) == 2


@pytest.fixture
def startup(
    application: RatureApplication,
    app: App,
    now: list[datetime],
    deliver: Callable[[], bytes],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[RatureApplication]:
    """Rature starts on a file from the future."""
    app.add("buy bread")
    deliver()
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    monkeypatch.setattr(
        "rature.ui.application.Opening", partial(Opening, clock=lambda: now[0])
    )
    monkeypatch.setattr(
        App, "start_empty", partial(App.start_empty, clock=lambda: now[0])
    )
    monkeypatch.setattr(application, "hold", lambda: None)
    monkeypatch.setattr(application, "release", lambda: None)
    application._app = None
    application._held_for_dialogs = False
    application.do_activate()
    yield application
    for window in application.get_windows():
        window.destroy()
    process_events()
    application._app = None
    application._held_for_dialogs = False


def test_at_startup_escape_quits(startup: RatureApplication, quits: _Quits) -> None:
    assert _dialog().parent is None
    assert _dialog().labels() == ["Quit", "Use Anyway", "Set Aside", "Try Again"]

    _dialog().dismiss()

    assert quits.count == 1
    assert startup.get_windows() == []


def test_at_startup_setting_aside_brings_back_what_was_saved(
    startup: RatureApplication,
) -> None:
    _dialog().press("Set Aside")
    FakeAlertDialog.shown[-1].press("Start Empty")

    (window,) = startup.get_windows()
    assert _shown(window) == ["buy bread"]


def test_at_startup_the_file_can_be_used_anyway(
    startup: RatureApplication, now: list[datetime]
) -> None:
    _dialog().press("Use Anyway")
    FakeAlertDialog.shown[-1].press("Use Anyway")

    (window,) = startup.get_windows()
    assert window.app.session.day.date == (now[0] + AHEAD).date()
    assert "from the future" in _shown(window)


def test_a_folder_dated_in_the_future_is_refused(
    window: RatureWindow, now: list[datetime], tmp_path: Path
) -> None:
    folder = tmp_path / "Sync"
    folder.mkdir()
    App.start_empty(folder, chosen=True, clock=lambda: now[0] + AHEAD)

    window.activate_action("win.data-folder", None)
    _dialog().press("Choose a Folder…")
    FakeFileDialog.shown[-1].pick(folder)

    assert _dialog().get_heading() == "This folder cannot be used."
    assert _dialog().get_body() == (
        f"Its data file is dated in the future, 3 October 2026: {folder / 'data.json'}"
    )
    assert Gio.Settings.new(APP_ID).get_string("data-folder") == ""
