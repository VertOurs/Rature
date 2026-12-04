# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The automatic re-read of docs/adr/0010 (CADRAGE-FUSION.md R10).

The tests call the timer's handler: waiting 5 seconds of real time for it
would only slow them down.
"""

import logging
from datetime import datetime, timedelta
from typing import Any

import pytest
from gi.repository import GLib, Gtk
from ui_helpers import FakeAlertDialog, process_events, type_into

from rature.core import storage
from rature.core.app import App
from rature.ui import list_helpers
from rature.ui.editable_row import EditableRow
from rature.ui.prepared_row import PreparedRow
from rature.ui.reserve_row import ReserveRow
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


def test_a_tick_on_an_unchanged_file_rebuilds_nothing(
    window: RatureWindow, app: App
) -> None:
    # The tick that runs every 5 seconds, most often on an unchanged file.
    _add(window, "buy bread")
    row = _rows(window)[0]
    session = app.session

    _tick(window)

    assert _rows(window)[0] is row
    assert app.session is session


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
    _tick(window)
    assert _texts(window) == ["buy bread", "from the other device"]


def test_a_tick_under_an_open_menu_leaves_the_read_to_the_next_tick(
    window: RatureWindow, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Not to the menu's closing: that catch-up would not have the 30
    # seconds of App.poll (docs/adr/0010). No main loop runs in between.
    monkeypatch.setattr(window, "_row_editor_open", lambda: True)
    window._catch_up_waiting = False

    assert window._on_reread_tick() == GLib.SOURCE_CONTINUE
    assert not window._catch_up_waiting


@pytest.mark.parametrize("row_class", [TaskRow, ReserveRow, PreparedRow])
def test_a_tick_waits_for_a_drag_to_end(
    window: RatureWindow,
    app: App,
    monkeypatch: pytest.MonkeyPatch,
    row_class: type[EditableRow],
) -> None:
    _add(window, "buy bread")
    row = _rows(window)[0]
    session = app.session
    _other_device_adds(app)
    # Any row will do: the tick only asks whether one of the class is dragged.
    monkeypatch.setattr(row_class, "_dragged", row)

    _tick(window)

    assert _rows(window)[0] is row
    assert app.session is session
    monkeypatch.setattr(row_class, "_dragged", None)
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


def test_a_tick_waits_for_a_read_failure_message_to_close(
    window: RatureWindow,
    app: App,
    now: list[datetime],
    alerts: list[FakeAlertDialog],
) -> None:
    # SPECIFICATION.md §3.6: as before the automatic re-read, nothing reads
    # behind the message, which reads again on its own terms.
    _add(window, "buy bread")
    path = app.data_dir / "data.json"
    _other_device_adds(app)
    delivered = path.read_bytes()
    path.write_text("half delivered")
    _tick(window)
    now[0] += timedelta(seconds=30)
    _tick(window)
    path.write_bytes(delivered)

    _tick(window)

    assert len(alerts) == 1
    assert _texts(window) == ["buy bread"]


def test_a_folder_that_refuses_access_is_logged_once_without_a_banner(
    window: RatureWindow,
    app: App,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    # As on return of focus: no gesture was lost, so no banner.
    _add(window, "buy bread")
    poll = app.poll

    def refuse() -> None:
        raise PermissionError("no access")

    monkeypatch.setattr(app, "poll", refuse)
    with caplog.at_level(logging.WARNING):
        _tick(window)
        _tick(window)
        monkeypatch.setattr(app, "poll", poll)
        _tick(window)
        monkeypatch.setattr(app, "poll", refuse)
        _tick(window)

    lines = [
        record
        for record in caplog.records
        if record.getMessage() == "could not read the data file again"
    ]
    assert len(lines) == 2
    assert not window.day_view.banner.get_revealed()


def test_a_merge_that_cannot_be_written_shows_the_write_failure(
    window: RatureWindow, app: App, monkeypatch: pytest.MonkeyPatch
) -> None:
    # docs/adr/0010, "When the merge writes": as on return of focus
    # (test_focus_return.py).
    _add(window, "buy bread")
    before = (app.data_dir / "data.json").read_bytes()
    _add(window, "call the plumber")
    (app.data_dir / "data.json").write_bytes(before)

    def disk_full(*_args: object, **_kwargs: object) -> str:
        raise OSError("disk full")

    monkeypatch.setattr(storage, "save", disk_full)
    _tick(window)

    banner = window.day_view.banner
    assert banner.get_revealed()
    assert banner.get_title() == "Changes could not be saved to disk."
    assert _texts(window) == ["buy bread", "call the plumber"]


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
