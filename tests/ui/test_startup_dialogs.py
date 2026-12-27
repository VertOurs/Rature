# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The startup messages of SPECIFICATION.md §3.6, before any window exists.

Gtk.AlertDialog stays real for everything it is told, only its answer is
played here: choose() opens a window on the display that a test cannot click
through broadway. The 30 seconds a missing or unreadable file is waited
for (docs/adr/0010) are played too: the clock is the test's, and so is the
moment the retry timer fires.
"""

import logging
from collections.abc import Callable, Iterator
from datetime import datetime, timedelta
from functools import partial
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
)

from rature.core import storage
from rature.core.app import App, Opening
from rature.ui import APP_ID
from rature.ui.application import RatureApplication


class _Startup:
    def __init__(self, application: RatureApplication, folder: Path) -> None:
        self.application = application
        self.folder = folder
        self.holds = 0
        self.releases = 0
        self.quits = 0
        self.now = datetime.now().astimezone()
        # What the retry timer would run, at most one at a time.
        self.retries: list[Callable[[], object]] = []

    @property
    def dialog(self) -> FakeAlertDialog:
        return FakeAlertDialog.shown[-1]

    def retry(self, *, after: int) -> None:
        """The retry timer fires, ``after`` seconds later by the clock."""
        self.now += timedelta(seconds=after)
        (attempt,) = self.retries
        self.retries.clear()
        self.application._settle(attempt)

    def launch(self) -> None:
        """Activate on a file that does not load, and wait the 30 seconds."""
        self.application.do_activate()
        self.retry(after=30)

    def try_again(self) -> None:
        """Try Again on a file that still does not load, 30 seconds again."""
        self.dialog.press("Try Again")
        self.retry(after=30)

    def message(self) -> str:
        return self.dialog.get_message()

    def windows(self) -> list[Gtk.Window]:
        return list(self.application.get_windows())


@pytest.fixture
def startup(
    application: RatureApplication,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[_Startup]:
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    FakeAlertDialog._real_class = Gtk.AlertDialog
    FakeAlertDialog.shown = []
    monkeypatch.setattr(Gtk, "AlertDialog", FakeAlertDialog)
    state = _Startup(application, tmp_path / "rature")

    def count(name: str) -> Callable[[], None]:
        def counted() -> None:
            setattr(state, name, getattr(state, name) + 1)

        return counted

    monkeypatch.setattr(application, "hold", count("holds"))
    monkeypatch.setattr(application, "release", count("releases"))
    monkeypatch.setattr(application, "quit", count("quits"))
    monkeypatch.setattr(application, "_settle_later", state.retries.append)
    monkeypatch.setattr(
        "rature.ui.application.Opening", partial(Opening, clock=lambda: state.now)
    )
    application._app = None
    application._held_for_dialogs = False
    yield state
    for window in state.windows():
        window.destroy()
    process_events()
    application._app = None
    application._held_for_dialogs = False


def _unreadable(startup: _Startup) -> Path:
    startup.folder.mkdir()
    path = startup.folder / "data.json"
    path.write_text("half delivered", encoding="utf-8")
    return path


def test_a_first_launch_opens_the_window_and_creates_nothing(startup: _Startup) -> None:
    startup.application.do_activate()

    assert FakeAlertDialog.shown == []
    assert len(startup.windows()) == 1
    assert not startup.folder.exists()
    assert (startup.holds, startup.quits) == (0, 0)


def test_the_unreadable_file_path_through_every_button(startup: _Startup) -> None:
    path = _unreadable(startup)

    startup.launch()
    assert startup.message() == "The data file cannot be read."
    assert str(path) in startup.dialog.get_detail()

    startup.try_again()
    startup.try_again()
    assert startup.message() == "The data file cannot be read."

    startup.dialog.press("Set Aside and Start Empty")
    assert startup.message() == "Start from an empty day?"
    startup.dialog.press("Cancel")
    assert startup.message() == "The data file cannot be read."

    # Nothing written so far, and no window.
    assert [p.name for p in startup.folder.iterdir()] == ["data.json"]
    assert path.read_text(encoding="utf-8") == "half delivered"
    assert startup.windows() == []
    assert (startup.holds, startup.releases) == (1, 0)

    startup.dialog.press("Set Aside and Start Empty")
    startup.dialog.press("Start Empty")

    assert len(startup.windows()) == 1
    assert (startup.holds, startup.releases, startup.quits) == (1, 1, 0)
    names = sorted(p.name for p in startup.folder.iterdir())
    assert names[0] == "data.json"
    assert names[1].startswith("data.json.") and names[1].endswith(".bak")
    assert (startup.folder / names[1]).read_text(encoding="utf-8") == "half delivered"
    assert storage.load(data_dir=startup.folder).day.tasks == []


def test_the_missing_file_path_through_every_button(startup: _Startup) -> None:
    startup.folder.mkdir()

    startup.launch()
    assert startup.message() == "The data file is missing."
    assert str(startup.folder) in startup.dialog.get_detail()

    startup.try_again()
    startup.try_again()
    startup.dialog.press("Start Empty")
    assert startup.message() == "Start from an empty day?"
    startup.dialog.press("Cancel")
    assert startup.message() == "The data file is missing."
    assert list(startup.folder.iterdir()) == []

    startup.dialog.press("Start Empty")
    startup.dialog.press("Start Empty")

    assert len(startup.windows()) == 1
    assert (startup.holds, startup.releases) == (1, 1)
    assert [p.name for p in startup.folder.iterdir()] == ["data.json"]


def test_start_empty_brings_back_what_this_device_last_saved(
    startup: _Startup,
) -> None:
    # docs/adr/0010, "Private copy": merged into the day Start Empty writes.
    App.open(startup.folder).add("never synced")
    (startup.folder / "data.json").unlink()

    startup.launch()
    startup.dialog.press("Start Empty")
    assert startup.dialog.get_detail() == (
        "Rature brings back what this device last saved, "
        "if it still holds a copy.\n\n"
        "Changes made on your other synced devices "
        "will come back at their next sync."
    )
    startup.dialog.press("Start Empty")

    assert len(startup.windows()) == 1
    written = storage.load(data_dir=startup.folder)
    assert [task.text for task in written.day.tasks] == ["never synced"]


def test_try_again_finds_a_file_delivered_in_the_meantime(startup: _Startup) -> None:
    path = _unreadable(startup)
    startup.launch()

    App.open(startup.folder.parent / "elsewhere").add("delivered")
    delivered = (startup.folder.parent / "elsewhere" / "data.json").read_bytes()
    path.write_bytes(delivered)
    startup.dialog.press("Try Again")

    assert len(startup.windows()) == 1
    assert (startup.holds, startup.releases) == (1, 1)
    assert path.read_bytes() == delivered


@pytest.mark.parametrize("missing", [True, False])
def test_a_file_that_does_not_load_is_given_thirty_seconds(
    startup: _Startup, *, missing: bool
) -> None:
    # docs/adr/0010, "Automatic re-read": the same wait as while running.
    if missing:
        startup.folder.mkdir()
    else:
        _unreadable(startup)

    startup.application.do_activate()
    startup.retry(after=29)

    assert FakeAlertDialog.shown == []
    assert startup.windows() == []
    assert (startup.holds, startup.releases, startup.quits) == (1, 0, 0)

    startup.retry(after=1)

    assert startup.message() == (
        "The data file is missing." if missing else "The data file cannot be read."
    )
    assert startup.retries == []
    assert startup.holds == 1


def test_a_file_delivered_while_startup_waits_opens_the_window(
    startup: _Startup,
) -> None:
    path = _unreadable(startup)
    startup.application.do_activate()
    App.open(startup.folder.parent / "elsewhere").add("delivered")
    delivered = (startup.folder.parent / "elsewhere" / "data.json").read_bytes()
    path.write_bytes(delivered)

    startup.retry(after=1)

    assert FakeAlertDialog.shown == []
    assert len(startup.windows()) == 1
    assert (startup.holds, startup.releases) == (1, 1)
    assert startup.retries == []
    assert path.read_bytes() == delivered


def test_try_again_waits_thirty_seconds_again(startup: _Startup) -> None:
    startup.folder.mkdir()
    startup.launch()
    first = startup.dialog

    startup.dialog.press("Try Again")
    startup.retry(after=29)
    assert startup.dialog is first

    startup.retry(after=1)

    assert startup.dialog is not first
    assert startup.message() == "The data file is missing."
    assert list(startup.folder.iterdir()) == []


@pytest.mark.parametrize("leave", ["press", "dismiss"])
def test_leaving_the_message_quits_without_writing(
    startup: _Startup, leave: str
) -> None:
    path = _unreadable(startup)
    startup.launch()

    if leave == "press":
        startup.dialog.press("Quit")
    else:
        startup.dialog.dismiss()

    assert startup.windows() == []
    assert (startup.holds, startup.releases, startup.quits) == (1, 1, 1)
    assert path.read_text(encoding="utf-8") == "half delivered"


def test_dismissing_the_confirmation_is_a_cancel(startup: _Startup) -> None:
    _unreadable(startup)
    startup.launch()
    startup.dialog.press("Set Aside and Start Empty")

    startup.dialog.dismiss()

    assert startup.message() == "The data file cannot be read."
    assert startup.quits == 0


def test_a_second_activation_does_not_start_a_second_loop(startup: _Startup) -> None:
    _unreadable(startup)
    startup.application.do_activate()
    startup.application.do_activate()

    # While the file is waited for, then while the message is up.
    assert len(startup.retries) == 1
    startup.retry(after=30)
    startup.application.do_activate()

    assert len(FakeAlertDialog.shown) == 1
    assert startup.retries == []
    assert startup.holds == 1


def test_a_refused_set_aside_alerts_then_quits(
    startup: _Startup, monkeypatch: pytest.MonkeyPatch
) -> None:
    # §3.6 situation 4, under the same single hold.
    path = _unreadable(startup)

    def refuse(*_args: Any, **_kwargs: Any) -> None:
        raise PermissionError("no access")

    monkeypatch.setattr(storage, "set_aside", refuse)
    startup.launch()
    startup.dialog.press("Set Aside and Start Empty")
    startup.dialog.press("Start Empty")

    assert startup.message() == "Rature could not use its data folder."
    assert startup.holds == 1
    startup.dialog.press("Quit")
    assert (startup.releases, startup.quits) == (1, 1)
    assert path.exists()


def test_a_failed_write_of_the_empty_day_opens_the_window_with_the_banner(
    startup: _Startup, monkeypatch: pytest.MonkeyPatch
) -> None:
    # §3.6 situation 3: the application stays usable.
    startup.folder.mkdir()

    def refuse(*_args: Any, **_kwargs: Any) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(storage, "save", refuse)
    startup.launch()
    startup.dialog.press("Start Empty")
    startup.dialog.press("Start Empty")
    process_events()

    (window,) = startup.windows()
    assert window.day_view.banner.get_revealed()
    assert startup.quits == 0


@pytest.fixture
def chosen_folder(tmp_path: Path) -> Iterator[Path]:
    """The data-folder key set to a folder that does not exist yet (§3.17)."""
    folder = tmp_path / "Sync" / "rature"
    settings = Gio.Settings.new(APP_ID)
    settings.set_string("data-folder", str(folder))
    yield folder
    settings.reset("data-folder")


def test_a_chosen_folder_that_is_gone_is_out_of_reach(
    startup: _Startup, chosen_folder: Path
) -> None:
    startup.application.do_activate()

    assert startup.message() == "Rature cannot reach its data folder."
    assert str(chosen_folder) in startup.dialog.get_detail()
    assert list(startup.dialog.get_buttons()) == [
        "Try Again",
        "Choose a Folder…",
        "Quit",
    ]
    assert startup.windows() == []

    # The sync tool brings the folder back, data included.
    chosen_folder.mkdir(parents=True)
    App.start_empty(chosen_folder, chosen=True)
    startup.dialog.press("Try Again")

    assert len(startup.windows()) == 1
    assert startup.application._app.data_dir == chosen_folder
    assert not startup.folder.exists()


@pytest.mark.parametrize("leave", ["press", "dismiss"])
def test_leaving_the_out_of_reach_message_quits(
    startup: _Startup, chosen_folder: Path, leave: str
) -> None:
    startup.application.do_activate()

    if leave == "press":
        startup.dialog.press("Quit")
    else:
        startup.dialog.dismiss()

    assert startup.quits == 1
    assert not chosen_folder.exists()


def test_an_empty_chosen_folder_is_a_missing_file(
    startup: _Startup, chosen_folder: Path
) -> None:
    chosen_folder.mkdir(parents=True)

    startup.launch()

    assert startup.message() == "The data file is missing."
    assert str(chosen_folder) in startup.dialog.get_detail()


@pytest.fixture
def other_folder(tmp_path: Path) -> Path:
    """A folder to choose from the out-of-reach message, empty."""
    folder = tmp_path / "Other"
    folder.mkdir()
    return folder


def _choose_from_the_message(
    startup: _Startup, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> FakeAdwAlertDialog:
    fake_folder_dialogs(monkeypatch)
    startup.application.do_activate()
    startup.dialog.press("Choose a Folder…")
    picker = FakeFileDialog.shown[-1]
    assert picker.parent is None
    picker.pick(folder)
    return FakeAdwAlertDialog.shown[-1]


def test_a_folder_with_data_is_taken_from_the_out_of_reach_message(
    startup: _Startup,
    chosen_folder: Path,
    other_folder: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    App.start_empty(other_folder, chosen=True).add("other device")

    dialog = _choose_from_the_message(startup, other_folder, monkeypatch)

    # Nothing local to set aside (§3.17).
    assert dialog.get_heading() == "Use the data in this folder?"
    assert dialog.get_body() == ""
    assert dialog.parent is None
    dialog.press("Use This Folder")

    (window,) = startup.windows()
    assert window.app.data_dir == other_folder
    assert Gio.Settings.new(APP_ID).get_string("data-folder") == str(other_folder)
    assert startup.holds == startup.releases == 1
    assert not chosen_folder.exists()


def test_a_folder_without_data_starts_empty_from_the_out_of_reach_message(
    startup: _Startup,
    chosen_folder: Path,
    other_folder: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    dialog = _choose_from_the_message(startup, other_folder, monkeypatch)

    assert dialog.get_heading() == "Start from an empty day?"
    dialog.press("Start Empty")

    (window,) = startup.windows()
    assert window.app.data_dir == other_folder
    assert (other_folder / "data.json").exists()


def _saved_in_the_lost_folder(chosen_folder: Path) -> None:
    """This device wrote to the chosen folder, which then disappeared."""
    chosen_folder.mkdir(parents=True)
    App.start_empty(chosen_folder, chosen=True).add("this device")
    chosen_folder.rename(chosen_folder.with_name("moved"))


def test_a_folder_without_data_receives_what_this_device_last_saved(
    startup: _Startup,
    chosen_folder: Path,
    other_folder: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _saved_in_the_lost_folder(chosen_folder)

    dialog = _choose_from_the_message(startup, other_folder, monkeypatch)

    assert dialog.get_heading() == "Copy your data to this folder?"
    dialog.press("Copy Data Here")

    (window,) = startup.windows()
    assert [task.text for task in window.app.session.day.tasks] == ["this device"]
    assert "this device" in (other_folder / "data.json").read_text(encoding="utf-8")
    assert Gio.Settings.new(APP_ID).get_string("data-folder") == str(other_folder)
    assert startup.holds == startup.releases == 1


def test_a_folder_with_data_keeps_what_this_device_last_saved_beside(
    startup: _Startup,
    chosen_folder: Path,
    other_folder: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _saved_in_the_lost_folder(chosen_folder)
    App.start_empty(other_folder, chosen=True).add("other device")
    # The other device's own private copy is not this device's.
    storage.keep_private_copy(
        storage.load(data_dir=chosen_folder.with_name("moved")),
        data_dir=chosen_folder,
        written_at=startup.now,
    )

    _choose_from_the_message(startup, other_folder, monkeypatch).press(
        "Use This Folder"
    )

    (window,) = startup.windows()
    assert [task.text for task in window.app.session.day.tasks] == ["other device"]
    (kept,) = other_folder.glob("data.json.*.bak")
    assert "this device" in kept.read_text(encoding="utf-8")


def test_a_join_refused_by_the_disk_leads_back_to_the_startup_message(
    startup: _Startup,
    chosen_folder: Path,
    other_folder: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _saved_in_the_lost_folder(chosen_folder)
    dialog = _choose_from_the_message(startup, other_folder, monkeypatch)

    def refuse(*_args: Any, **_kwargs: Any) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(storage, "create", refuse)
    dialog.press("Copy Data Here")
    assert startup.message() == "Rature could not use its data folder."
    startup.dialog.press("Close")

    assert startup.message() == "Rature cannot reach its data folder."
    assert startup.quits == 0


@pytest.mark.parametrize("leave", ["Close", "Cancel"])
def test_leaving_the_join_leads_back_to_the_out_of_reach_message(
    startup: _Startup,
    chosen_folder: Path,
    other_folder: Path,
    monkeypatch: pytest.MonkeyPatch,
    leave: str,
) -> None:
    if leave == "Close":
        (other_folder / "data.json").write_text("{half delivered")

    _choose_from_the_message(startup, other_folder, monkeypatch).press(leave)

    assert startup.message() == "Rature cannot reach its data folder."
    assert len(FakeAlertDialog.shown) == 2
    assert startup.windows() == []
    assert Gio.Settings.new(APP_ID).get_string("data-folder") == str(chosen_folder)


def test_a_dismissed_picker_leads_back_to_the_out_of_reach_message(
    startup: _Startup, chosen_folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake_folder_dialogs(monkeypatch)
    startup.application.do_activate()
    startup.dialog.press("Choose a Folder…")

    FakeFileDialog.shown[-1].dismiss()

    assert len(FakeAlertDialog.shown) == 2
    assert startup.message() == "Rature cannot reach its data folder."


def test_each_answer_to_a_message_goes_to_the_detailed_log(
    startup: _Startup, caplog: pytest.LogCaptureFixture
) -> None:
    # SPECIFICATION.md §3.18: in English whatever the interface language.
    caplog.set_level(logging.DEBUG, logger="rature.ui.application")
    startup.folder.mkdir()
    startup.launch()

    startup.try_again()
    assert _answers(caplog) == ["answer to the read failure message: try again"]

    startup.dialog.press("Start Empty")
    startup.dialog.press("Cancel")
    assert _answers(caplog)[1:] == [
        "answer to the read failure message: way out",
        "answer to the confirmation: cancelled",
    ]

    startup.dialog.press("Start Empty")
    startup.dialog.press("Start Empty")
    assert _answers(caplog)[3:] == [
        "answer to the read failure message: way out",
        "answer to the confirmation: confirmed",
    ]


def test_quitting_from_a_message_goes_to_the_detailed_log(
    startup: _Startup, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG, logger="rature.ui.application")
    startup.folder.mkdir()
    startup.launch()

    startup.dialog.press("Quit")

    assert _answers(caplog) == ["answer to the read failure message: quit"]


def test_a_file_from_a_newer_version_is_noted_in_the_log(
    startup: _Startup, caplog: pytest.LogCaptureFixture
) -> None:
    startup.folder.mkdir()
    (startup.folder / "data.json").write_text('{"version": 999}', encoding="utf-8")

    with caplog.at_level(logging.WARNING, logger="rature.ui.application"):
        startup.application.do_activate()

    assert startup.message() == "This file was saved by a newer version of Rature."
    assert f"the data in {startup.folder} is from a newer version" in caplog.text


def _answers(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [
        record.getMessage()
        for record in caplog.records
        if record.getMessage().startswith("answer to ")
    ]
