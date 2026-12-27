# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs

"""The Adw.Application subclass: process lifecycle, actions, shortcuts."""

import logging
from collections.abc import Callable
from gettext import gettext as _
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gdk, Gio, GLib, Gtk  # noqa: E402

from rature import config, logging_setup  # noqa: E402
from rature.core import storage  # noqa: E402
from rature.core.app import (  # noqa: E402
    App,
    DataFileMissingError,
    DataFileNotReadyError,
    DataFileUnreadableError,
    DataFolderUnreachableError,
    DataFromFutureError,
    FolderChangedError,
    FolderPreview,
    Opening,
    Reach,
    confirm_folder,
    examine_folder,
)
from rature.core.dates import date_with_year  # noqa: E402
from rature.core.migrations import FutureVersionError  # noqa: E402
from rature.ui import APP_ID  # noqa: E402
from rature.ui.archives_window import ArchivesWindow  # noqa: E402
from rature.ui.data_folder import FolderJoiner, alert  # noqa: E402
from rature.ui.preferences_dialog import PreferencesDialog  # noqa: E402
from rature.ui.statistics_window import StatisticsWindow  # noqa: E402
from rature.ui.window import RatureWindow  # noqa: E402

_logger = logging.getLogger(__name__)

# docs/adr/0010, "Automatic re-read": how often startup reads again a data
# file that is missing or does not load, for the 30 seconds of Opening.
_OPEN_AGAIN_INTERVAL_SECONDS = 1


class RatureApplication(Adw.Application):
    """Owns the single main window, the App instance, and the app-wide actions."""

    def __init__(self) -> None:
        super().__init__(
            application_id=APP_ID,
            flags=Gio.ApplicationFlags.DEFAULT_FLAGS,
        )
        self._app: App | None = None
        self._held_for_dialogs = False
        # The window a re-read failed on, while its message is open (§3.6).
        self._failing_window: RatureWindow | None = None
        self._add_action("quit", self._on_quit, accels=["<primary>q"])
        self._add_action("about", self._on_about)
        self._add_action("archives", self._on_archives)
        self._add_action("statistics", self._on_statistics)
        self._add_action("preferences", self._on_preferences, accels=["<primary>comma"])

    def do_startup(self) -> None:
        Adw.Application.do_startup(self)
        provider = Gtk.CssProvider()
        provider.load_from_resource("/io/github/vertours/Rature/style.css")
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(),
            provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )
        # SPECIFICATION.md §3.18: the detailed log follows its key, at
        # startup and at once when the preference changes. Before any data
        # is opened, so that the log holds the opening.
        self._settings = Gio.Settings.new(APP_ID)
        self._settings.connect("changed::detailed-log", self._on_detailed_log_changed)
        self._on_detailed_log_changed(self._settings, "detailed-log")

    def _on_detailed_log_changed(self, settings: Gio.Settings, key: str) -> None:
        if settings.get_boolean(key):
            logging_setup.start_session_log(version=config.VERSION)
        else:
            logging_setup.stop_session_log()
        # For a log that runs, the preference's or RATURE_DETAILED_LOG's:
        # what it starts from. Lost on the way to a log that does not.
        _logger.debug(
            "GTK %d.%d.%d, libadwaita %d.%d.%d",
            Gtk.get_major_version(),
            Gtk.get_minor_version(),
            Gtk.get_micro_version(),
            Adw.get_major_version(),
            Adw.get_minor_version(),
            Adw.get_micro_version(),
        )
        if self._app is not None:
            self._app.log_context()

    def _add_action(self, name, callback, accels=None) -> None:
        action = Gio.SimpleAction.new(name, None)
        action.connect("activate", callback)
        self.add_action(action)
        if accels:
            self.set_accels_for_action(f"app.{name}", accels)

    def do_activate(self) -> None:
        # SPECIFICATION.md §3.1: App is built once, before any window, and
        # kept; nothing else opens the data. A second launch while a startup
        # dialog is up, or while startup waits for the file, must not start
        # a second loop of dialogs.
        if self._app is not None:
            self._present_window()
        elif not self._held_for_dialogs:
            self._open_data()

    def _present_window(self) -> None:
        # Only a main window: a dialog shown without a parent (§3.17) has a
        # window of its own, which may still be closing.
        window = next(
            (each for each in self.get_windows() if isinstance(each, RatureWindow)),
            None,
        ) or RatureWindow(application=self, app=self._app)
        window.present()
        self._release_after_dialogs()

    @property
    def read_failure_shown(self) -> bool:
        """Whether a message of §3.6 about a failed read is open."""
        return self._failing_window is not None

    def report_read_failure(self, window: RatureWindow, error: Exception) -> None:
        """A re-read failed while running: the messages of §3.6, on the window.

        One at a time: the modal message takes the focus away from an open
        rename, whose commit fails the same way.
        """
        if self._failing_window is not None:
            return
        self._failing_window = window

        def fail_again() -> None:
            raise error

        self._settle(fail_again)

    def _data_folder(self) -> Path:
        if self._failing_window is not None:
            return self._failing_window.app.data_dir
        return self._setting_folder()[0]

    def _setting_folder(self) -> tuple[Path, bool]:
        # SPECIFICATION.md §3.17: the folder chosen on this device, kept in
        # GSettings, never in the data folder. Empty is the default folder.
        chosen = Gio.Settings.new(APP_ID).get_string("data-folder")
        if chosen:
            return Path(chosen), True
        return storage.xdg_data_dir(), False

    def _open_data(self, *, accepted: Reach | None = None) -> None:
        # A new Opening each time: at startup, on Try Again and after
        # another folder was chosen, its 30 seconds start again.
        folder, chosen = self._setting_folder()
        opening = Opening(folder, chosen=chosen, accepted=accepted)

        def attempt() -> None:
            self._app = opening.attempt()

        self._settle(attempt)

    def _start_empty(self, *, from_future: bool = False) -> None:
        def attempt() -> None:
            folder, chosen = self._setting_folder()
            self._app = App.start_empty(folder, chosen=chosen, from_future=from_future)

        self._settle(attempt)

    def _settle(self, attempt: Callable[[], object]) -> None:
        data_dir = self._data_folder()
        try:
            attempt()
        except DataFileNotReadyError:
            self._wait_for_file(attempt)
        except FutureVersionError:
            # SPECIFICATION.md §3.6 situation 1.
            _logger.warning("the data in %s is from a newer version", data_dir)
            self._show_error_and_quit(
                _("This file was saved by a newer version of Rature."),
                _(
                    "Opening it could overwrite data. "
                    "Update Rature to open this file: %s"
                )
                % storage.main_file_path(data_dir=data_dir),
            )
        except OSError:
            # SPECIFICATION.md §3.6 situation 4: the cause (rights, space,
            # medium) is outside Rature, so nothing is retried or repaired.
            _logger.exception("cannot use the data folder %s", data_dir)
            self._show_folder_error(data_dir)
        except DataFileUnreadableError:
            self._show_unreadable_file_message()
        except DataFileMissingError:
            self._show_missing_file_message()
        except DataFolderUnreachableError:
            self._show_unreachable_folder_message()
        except DataFromFutureError as error:
            self._show_data_from_future_message(error)
        else:
            if self._failing_window is None:
                self._present_window()
            else:
                window, self._failing_window = self._failing_window, None
                window.read_failure_closed()

    def _wait_for_file(self, attempt: Callable[[], object]) -> None:
        # docs/adr/0010, "Automatic re-read": a file missing or unreadable
        # for less than 30 seconds may still be arriving. No message yet.
        window = self._failing_window
        if window is not None:
            # Try Again while running: the message closes, and the window's
            # timer reads again, with the same 30 seconds (App.poll).
            self._failing_window = None
            window.read_failure_closed()
            return
        # At startup nothing reads on its own, and no window keeps the
        # process alive.
        self._hold_without_window()
        self._settle_later(attempt)

    def _settle_later(self, attempt: Callable[[], object]) -> None:
        # A timeout, never a sleep: the main loop stays free (CLAUDE.md §6
        # keeps the 30 seconds themselves in core/, behind its clock).
        def again() -> bool:
            self._settle(attempt)
            return GLib.SOURCE_REMOVE

        GLib.timeout_add_seconds(_OPEN_AGAIN_INTERVAL_SECONDS, again)

    def _try_again(self) -> None:
        if self._failing_window is None:
            self._open_data()
        else:
            self._settle(self._failing_window.app.try_again)

    def _show_unreadable_file_message(self) -> None:
        # SPECIFICATION.md §3.6 situation 2.
        path = storage.main_file_path(data_dir=self._data_folder())
        self._show_blocking_message(
            _("The data file cannot be read."),
            _("It may still be syncing, or it may be damaged: %s") % path,
            _("Set Aside and Start Empty")
            if self._failing_window is None
            else _("Set Aside and Save This Device's Data"),
            lambda: self._confirm_way_out(self._show_unreadable_file_message),
        )

    def _show_missing_file_message(self) -> None:
        # SPECIFICATION.md §3.6 situation 2.
        self._show_blocking_message(
            _("The data file is missing."),
            _("No data file was found in this folder: %s") % self._data_folder(),
            _("Start Empty")
            if self._failing_window is None
            else _("Save This Device's Data"),
            lambda: self._confirm_way_out(self._show_missing_file_message),
        )

    def _show_unreachable_folder_message(self) -> None:
        # SPECIFICATION.md §3.6 situation 2. The way out is another folder,
        # never the default folder in silence.
        self._show_blocking_message(
            _("Rature cannot reach its data folder."),
            _("It may have been moved or deleted, or access to it removed: %s")
            % self._data_folder(),
            _("Choose a Folder…"),
            self._choose_folder,
        )

    def _show_data_from_future_message(self, error: DataFromFutureError) -> None:
        # SPECIFICATION.md §3.6 situation 2. An AdwAlertDialog, unlike the
        # other messages: it stacks four buttons that do not fit on a line.
        window = self._failing_window
        if window is None:
            self._hold_without_window()
        try_again, aside, anyway, leave = "try-again", "aside", "anyway", "quit"

        def show_again() -> None:
            self._show_data_from_future_message(error)

        def on_response(response: str) -> None:
            _logger.debug("answer to the data from the future message: %s", response)
            if response == try_again:
                self._try_again()
            elif response == aside:
                self._confirm_way_out(show_again, future=error)
            elif response == anyway:
                self._confirm_use_anyway(error, show_again)
            else:
                self._release_after_dialogs()
                self.quit()

        alert(
            window,
            _("The data file is dated in the future."),
            [
                _(
                    "It is dated %(file_date)s, but this device says %(today)s. "
                    "The clock of one of your devices may be wrong: "
                    "set it, then try again."
                )
                % {
                    "file_date": date_with_year(error.latest_day),
                    "today": date_with_year(error.today),
                },
                _("Nothing was taken from this file: %s")
                % storage.main_file_path(data_dir=self._data_folder()),
            ],
            # Stacked, the last response comes first.
            [
                (leave, _("Quit")),
                (anyway, _("Use Anyway")),
                (aside, _("Set Aside")),
                (try_again, _("Try Again")),
            ],
            on_response,
            # As _show_blocking_message: never quit on Escape while running.
            close_response=leave if window is None else try_again,
            default=try_again,
        )

    def _confirm_use_anyway(
        self, error: DataFromFutureError, show_again: Callable[[], None]
    ) -> None:
        cancel, confirm = 0, 1
        window = self._failing_window

        def on_choice(choice: int) -> None:
            if choice != confirm:
                show_again()
            elif window is None:
                self._open_data(accepted=error.reach)
            else:
                self._settle(lambda: window.app.use_data_from_future(error.reach))

        self._ask(
            _("Use this file anyway?"),
            _(
                "The current day may end now, and Rature will ask again "
                "at each start until %s."
            )
            % date_with_year(error.latest_day),
            [_("Cancel"), _("Use Anyway")],
            cancel_button=cancel,
            default_button=cancel,
            on_choice=on_choice,
        )

    def _choose_folder(self) -> None:
        # SPECIFICATION.md §3.17, without readable local data: nothing is set
        # aside or copied, and a refused folder leads back to the message.
        current = self._data_folder()
        FolderJoiner(
            parent=self._failing_window,
            examine=lambda folder: examine_folder(folder, current=current),
            join=lambda preview: self._join_without_local_data(preview, current),
            has_local_data=False,
            back=self._show_unreachable_folder_message,
        ).choose()

    def _join_without_local_data(
        self, preview: FolderPreview, current: Path
    ) -> FolderChangedError | None:
        try:
            confirm_folder(preview, current=current)
        except FolderChangedError as changed:
            return changed
        # Kept on this device, never in the data folder (§2.9).
        Gio.Settings.new(APP_ID).set_string("data-folder", str(preview.folder))
        # While running, what this window held is left behind, as Quit would
        # leave it: its folder is out of reach. The windows go, held so the
        # process outlives them, and the chosen folder opens as at startup.
        self._hold_without_window()
        self._failing_window = None
        self._app = None
        for window in list(self.get_windows()):
            window.close()
        # §3.6: a folder without data.json starts from the confirmed empty
        # day, written at once.
        if preview.has_data:
            self._open_data()
        else:
            self._start_empty()
        return None

    def _show_blocking_message(
        self,
        message: str,
        detail: str,
        way_out: str,
        on_way_out: Callable[[], None],
    ) -> None:
        buttons = [_("Try Again"), way_out, _("Quit")]
        try_again, leave = 0, 2

        def on_choice(choice: int) -> None:
            # In English whatever the interface language: the detailed log
            # is read by whoever helps (§3.18).
            _logger.debug(
                "answer to the read failure message: %s",
                {try_again: "try again", leave: "quit"}.get(choice, "way out"),
            )
            if choice == try_again:
                self._try_again()
            elif choice == leave:
                self._release_after_dialogs()
                self.quit()
            else:
                on_way_out()

        self._ask(
            message,
            detail,
            buttons,
            # Quitting while running discards the copy in memory: a deliberate
            # click, never Escape.
            cancel_button=leave if self._failing_window is None else try_again,
            default_button=try_again,
            on_choice=on_choice,
        )

    def _confirm_way_out(
        self,
        show_again: Callable[[], None],
        *,
        future: DataFromFutureError | None = None,
    ) -> None:
        cancel, confirm = 0, 1
        window = self._failing_window

        def on_choice(choice: int) -> None:
            _logger.debug(
                "answer to the confirmation: %s",
                "confirmed" if choice == confirm else "cancelled",
            )
            if choice != confirm:
                show_again()
            elif window is None:
                self._start_empty(from_future=future is not None)
            else:
                self._settle(
                    lambda: window.app.save_device_data(from_future=future is not None)
                )

        if future is not None and not future.has_other_data:
            message = _("Start from an empty day?")
            detail = _(
                "This device holds no other data. The day, the reserve and "
                "the recurring tasks will be empty. "
                "The file set aside keeps them."
            )
            confirm_label = _("Start Empty")
        elif window is None:
            message = _("Start from an empty day?")
            detail = "\n\n".join(
                [
                    # App.start_empty merges this folder's private copy
                    # into the day it writes (docs/adr/0010).
                    _(
                        "Rature brings back what this device last saved, "
                        "if it still holds a copy."
                    ),
                    _(
                        "Changes made on your other synced devices "
                        "will come back at their next sync."
                    ),
                ]
            )
            confirm_label = _("Start Empty")
        else:
            message = _("Save this device's data?")
            detail = _(
                "Changes made on your other synced devices "
                "will come back at their next sync."
            )
            confirm_label = _("Save This Device's Data")
        self._ask(
            message,
            detail,
            [_("Cancel"), confirm_label],
            cancel_button=cancel,
            default_button=cancel,
            on_choice=on_choice,
        )

    def _show_folder_error(self, data_dir: Path) -> None:
        # SPECIFICATION.md §3.6 situation 4.
        message = _("Rature could not use its data folder.")
        detail = (
            _(
                "Check that this folder can be read and written, "
                "and that the disk is not full: %s"
            )
            % data_dir
        )
        if self._failing_window is None:
            self._show_error_and_quit(message, detail)
            return
        # Quitting here would discard the copy in memory without a choice:
        # back to the message of situation 2, or to the data if it recovered.
        self._ask(
            message,
            detail,
            [_("Close")],
            cancel_button=0,
            default_button=0,
            on_choice=lambda _choice: self._try_again(),
        )

    def _show_error_and_quit(self, message: str, detail: str) -> None:
        # SPECIFICATION.md §3.6 situations 1 and 4.
        def on_choice(_choice: int) -> None:
            self._release_after_dialogs()
            self.quit()

        self._ask(
            message,
            detail,
            [_("Quit")],
            cancel_button=0,
            default_button=0,
            on_choice=on_choice,
        )

    def _ask(
        self,
        message: str,
        detail: str,
        buttons: list[str],
        *,
        cancel_button: int,
        default_button: int,
        on_choice: Callable[[int], None],
    ) -> None:
        parent = self._failing_window
        if parent is None:
            self._hold_without_window()
        dialog = Gtk.AlertDialog()
        dialog.set_message(message)
        dialog.set_detail(detail)
        dialog.set_buttons(buttons)
        dialog.set_cancel_button(cancel_button)
        dialog.set_default_button(default_button)

        def on_response(source: Gtk.AlertDialog, result: Gio.AsyncResult) -> None:
            try:
                choice = source.choose_finish(result)
            except GLib.Error:
                choice = cancel_button
            on_choice(choice)

        dialog.choose(parent, None, on_response)

    def _hold_without_window(self) -> None:
        # At startup no window exists yet, so hold() is what keeps the process
        # alive while a dialog shows or the file is waited for: without it
        # GApplication would shut down the moment do_activate returns. One
        # hold for the whole loop, released only once the window is open or
        # on Quit, or the process could end between two dialogs.
        if not self._held_for_dialogs:
            self.hold()
            self._held_for_dialogs = True

    def _release_after_dialogs(self) -> None:
        if self._held_for_dialogs:
            self._held_for_dialogs = False
            self.release()

    def _on_archives(self, _action, _param) -> None:
        window = ArchivesWindow(
            app=self._app,
            application=self,
            transient_for=self.props.active_window,
        )
        window.present()

    def _on_statistics(self, _action, _param) -> None:
        window = StatisticsWindow(
            app=self._app,
            application=self,
            transient_for=self.props.active_window,
        )
        window.present()

    def _on_preferences(self, _action, _param) -> None:
        window = self.props.active_window
        # Ctrl+, with the preferences already open: no second dialog on top.
        if window is not None and isinstance(
            window.get_visible_dialog(), PreferencesDialog
        ):
            return
        PreferencesDialog().present(window)

    def _on_about(self, _action, _param) -> None:
        dialog = Adw.AboutDialog(
            application_name="Rature",
            version=config.VERSION,
            developer_name="VertOurs",
            license_type=Gtk.License.GPL_3_0,
            website="https://github.com/VertOurs/Rature",
            issue_url="https://github.com/VertOurs/Rature/issues",
            application_icon=APP_ID,
        )
        dialog.present(self.props.active_window)

    def _on_quit(self, _action, _param) -> None:
        self.quit()
