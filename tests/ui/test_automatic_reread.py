# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The automatic re-read of docs/adr/0010 (CADRAGE-FUSION.md R10).

The tests call the timer's handler: waiting 5 seconds of real time for it
would only slow them down.
"""

from datetime import datetime, timedelta
from typing import Any

import pytest
from gi.repository import GLib, Gtk
from ui_helpers import FakeAlertDialog, process_events, type_into

from rature.core.app import App
from rature.ui import list_helpers
from rature.ui.task_row import TaskRow
from rature.ui.window import RatureWindow


def _add(window: RatureWindow, *texts: str) -> None:
    for text in texts:
        type_into(window.day_view.entry, text)


def _rows(window: RatureWindow) -> list[Any]:
    return list(list_helpers.rows(window.day_view.active_list))


def _texts(window: RatureWindow) -> list[str]:
    return [row.text_label.get_label() for row in _rows(window)]


def _other_device_adds(app: App) -> None:
    App.open(app.data_dir, clock=app.clock).add("from the other device")


def _tick(window: RatureWindow) -> None:
    window._on_reread_tick()
    process_events()


@pytest.fixture
def alerts(monkeypatch: pytest.MonkeyPatch) -> list[FakeAlertDialog]:
    FakeAlertDialog._real_class = Gtk.AlertDialog
    FakeAlertDialog.shown = []
    monkeypatch.setattr(Gtk, "AlertDialog", FakeAlertDialog)
    return FakeAlertDialog.shown


def test_a_tick_shows_what_the_other_device_wrote(
    window: RatureWindow, app: App
) -> None:
    _add(window, "buy bread")
    _other_device_adds(app)

    _tick(window)

    assert _texts(window) == ["buy bread", "from the other device"]


def test_a_tick_waits_for_an_open_menu_to_close(window: RatureWindow, app: App) -> None:
    _add(window, "buy bread")
    row = _rows(window)[0]
    row.row_popover.popup()
    process_events()
    session = app.session
    _other_device_adds(app)

    _tick(window)

    assert _rows(window)[0] is row
    assert app.session is session
    row.row_popover.popdown()
    process_events()
    assert _texts(window) == ["buy bread", "from the other device"]


def test_a_tick_waits_for_a_drag_to_end(
    window: RatureWindow, app: App, monkeypatch: pytest.MonkeyPatch
) -> None:
    _add(window, "buy bread")
    row = _rows(window)[0]
    session = app.session
    _other_device_adds(app)
    monkeypatch.setattr(TaskRow, "_dragged", row)

    _tick(window)

    assert _rows(window)[0] is row
    assert app.session is session
    monkeypatch.setattr(TaskRow, "_dragged", None)
    _tick(window)
    assert _texts(window) == ["buy bread", "from the other device"]


def test_a_file_still_arriving_is_given_thirty_seconds(
    window: RatureWindow,
    app: App,
    now: list[datetime],
    alerts: list[FakeAlertDialog],
) -> None:
    _add(window, "buy bread")
    (app.data_dir / "data.json").write_text("half delivered")

    _tick(window)
    now[0] += timedelta(seconds=29)
    _tick(window)
    assert alerts == []

    now[0] += timedelta(seconds=1)
    _tick(window)

    assert alerts[-1].get_message() == "The data file cannot be read."
    # The application outlives the test: leave it with no message open, as
    # test_focus_return.py does.
    window.get_application()._failing_window = None


def test_a_closed_window_leaves_its_folder_alone(
    window: RatureWindow, app: App, monkeypatch: pytest.MonkeyPatch
) -> None:
    # §3.17: choosing another folder closes the window and the process
    # lives on. The window's timers must not read the folder left behind.
    reads: list[str] = []
    monkeypatch.setattr(app, "poll", lambda: reads.append("poll"))
    monkeypatch.setattr(app, "ensure_day", lambda: reads.append("ensure_day"))
    window.close()
    process_events()

    assert window._on_reread_tick() == GLib.SOURCE_REMOVE
    assert window._on_ensure_day_tick() == GLib.SOURCE_REMOVE
    assert reads == []
