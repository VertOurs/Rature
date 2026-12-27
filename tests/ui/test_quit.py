# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The one way out of the main window (SPECIFICATION.md §3.1, §3.6).

The close button and Ctrl+Q keep the size of the window and try once more
to write what is only in memory. The question comes only if that fails.
"""

from collections.abc import Callable
from typing import Any

import pytest
from gi.repository import Gio, Gtk
from ui_helpers import (
    FakeAdwAlertDialog,
    FakeAlertDialog,
    fake_folder_dialogs,
    process_events,
    type_into,
)

from rature.core import storage
from rature.core.storage import load
from rature.ui import APP_ID, list_helpers
from rature.ui.application import RatureApplication
from rature.ui.window import RatureWindow


def _refuse(*_args: Any, **_kwargs: Any) -> None:
    raise OSError("disk full")


class _Leaving:
    def __init__(self, application: RatureApplication, window: RatureWindow) -> None:
        self.application = application
        self.window = window
        self.quits = 0

    def by(self, way: str) -> None:
        if way == "close":
            self.window.close()
        else:
            self.application.activate_action("quit", None)
        process_events()

    @property
    def left(self) -> bool:
        return self.quits == 1 or self.window not in self.application.get_windows()

    def saved(self) -> list[str]:
        return [task.text for task in load(data_dir=self.window.app.data_dir).day.tasks]


@pytest.fixture
def leaving(
    application: RatureApplication,
    window: RatureWindow,
    monkeypatch: pytest.MonkeyPatch,
) -> _Leaving:
    fake_folder_dialogs(monkeypatch)
    FakeAlertDialog._real_class = Gtk.AlertDialog
    FakeAlertDialog.shown = []
    monkeypatch.setattr(Gtk, "AlertDialog", FakeAlertDialog)
    state = _Leaving(application, window)

    def count() -> None:
        state.quits += 1

    monkeypatch.setattr(application, "quit", count)
    monkeypatch.setattr(application, "_asked_to_quit", None)
    type_into(window.day_view.entry, "saved")
    return state


@pytest.fixture
def full_disk(leaving: _Leaving, monkeypatch: pytest.MonkeyPatch) -> Callable[[], None]:
    """A gesture just failed on a full disk. Call it to make room again."""
    save = storage.save
    monkeypatch.setattr(storage, "save", _refuse)
    type_into(leaving.window.day_view.entry, "unsaved")
    return lambda: monkeypatch.setattr(storage, "save", save)


@pytest.mark.parametrize("way", ["close", "quit"])
def test_leaving_keeps_the_size_of_the_window(leaving: _Leaving, way: str) -> None:
    settings = Gio.Settings.new(APP_ID)
    leaving.window.set_default_size(911, 677)

    leaving.by(way)

    assert leaving.left
    assert FakeAdwAlertDialog.shown == []
    assert settings.get_int("window-width") == 911
    assert settings.get_int("window-height") == 677
    settings.reset("window-width")
    settings.reset("window-height")


@pytest.mark.parametrize("way", ["close", "quit"])
def test_leaving_writes_what_was_only_in_memory(
    leaving: _Leaving, full_disk: Callable[[], None], way: str
) -> None:
    full_disk()

    leaving.by(way)

    assert leaving.left
    assert FakeAdwAlertDialog.shown == []
    assert leaving.saved() == ["saved", "unsaved"]


@pytest.mark.parametrize("way", ["close", "quit"])
def test_a_disk_still_full_asks_before_losing_the_change(
    leaving: _Leaving, full_disk: Callable[[], None], way: str
) -> None:
    leaving.by(way)

    assert not leaving.left
    (question,) = FakeAdwAlertDialog.shown
    assert question.parent is leaving.window
    assert question.get_heading() == "Quit without saving?"
    assert str(leaving.window.app.data_dir) in question.get_body()
    assert question.get_close_response() == "cancel"
    # A second try while the question is open does not ask again.
    leaving.by(way)
    assert len(FakeAdwAlertDialog.shown) == 1

    question.press("Cancel")
    assert not leaving.left
    leaving.by(way)
    FakeAdwAlertDialog.shown[-1].press("Quit Without Saving")
    process_events()

    assert leaving.left
    assert leaving.saved() == ["saved"]


def test_quitting_a_message_asks_when_a_change_is_only_in_memory(
    leaving: _Leaving, full_disk: Callable[[], None], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(storage, "read_main", _refuse)
    type_into(leaving.window.day_view.entry, "never written")
    message = FakeAlertDialog.shown[-1]
    assert message.get_message() == "Rature cannot reach its data folder."

    message.press("Quit")
    FakeAdwAlertDialog.shown[-1].press("Cancel")

    assert not leaving.left
    assert FakeAlertDialog.shown[-1] is not message
    FakeAlertDialog.shown[-1].press("Quit")
    FakeAdwAlertDialog.shown[-1].press("Quit Without Saving")
    assert leaving.quits == 1


def _start_rename(leaving: _Leaving, name: str) -> None:
    row = next(iter(list_helpers.rows(leaving.window.day_view.active_list)))
    row.rename_button.emit("clicked")
    process_events()
    row.rename_entry.set_text(name)


@pytest.mark.parametrize("way", ["close", "quit"])
def test_a_name_being_typed_is_kept(leaving: _Leaving, way: str) -> None:
    _start_rename(leaving, "renamed")

    leaving.by(way)

    assert leaving.left
    assert leaving.saved() == ["renamed"]


@pytest.mark.parametrize("way", ["close", "quit"])
def test_a_name_that_cannot_be_written_asks_first(
    leaving: _Leaving, monkeypatch: pytest.MonkeyPatch, way: str
) -> None:
    _start_rename(leaving, "renamed")
    monkeypatch.setattr(storage, "save", _refuse)

    leaving.by(way)

    assert not leaving.left
    assert len(FakeAdwAlertDialog.shown) == 1


def test_a_name_refused_by_a_failed_read_leaves_its_message(
    leaving: _Leaving, monkeypatch: pytest.MonkeyPatch
) -> None:
    _start_rename(leaving, "renamed")
    monkeypatch.setattr(storage, "read_main", _refuse)

    leaving.by("quit")

    assert not leaving.left
    assert FakeAdwAlertDialog.shown == []
    assert FakeAlertDialog.shown[-1].get_message() == (
        "Rature cannot reach its data folder."
    )


def test_nothing_reads_behind_the_question(
    leaving: _Leaving, full_disk: Callable[[], None]
) -> None:
    leaving.by("close")
    (leaving.window.app.data_dir / "data.json").write_text("{half delivered")

    leaving.window._on_reread_tick()
    leaving.window._catch_up_when_free()

    assert FakeAlertDialog.shown == []
    assert leaving.window.app.session.day.tasks


def test_the_close_button_does_not_ask_behind_a_message(
    leaving: _Leaving, full_disk: Callable[[], None], monkeypatch: pytest.MonkeyPatch
) -> None:
    with monkeypatch.context() as patch:
        patch.setattr(storage, "read_main", _refuse)
        type_into(leaving.window.day_view.entry, "never written")
    assert len(FakeAlertDialog.shown) == 1

    leaving.by("close")

    assert not leaving.left
    assert FakeAdwAlertDialog.shown == []


def test_quitting_without_a_main_window_leaves_at_once(leaving: _Leaving) -> None:
    leaving.window.destroy()
    process_events()

    leaving.by("quit")

    assert leaving.quits == 1
