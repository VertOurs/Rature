# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs

"""The preferences: the detailed log of a session. SPECIFICATION.md §3.18."""

import logging

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gio, GLib, Gtk  # noqa: E402

from rature import logging_setup  # noqa: E402
from rature.ui import APP_ID  # noqa: E402

_logger = logging.getLogger(__name__)


@Gtk.Template(resource_path="/io/github/vertours/Rature/ui/preferences_dialog.ui")
class PreferencesDialog(Adw.PreferencesDialog):
    """One switch, bound to GSettings, and the way to the log folder.

    The switch only writes the "detailed-log" key: RatureApplication
    follows the key and starts or stops the log, so the preference takes
    effect at once and whoever changes the key.
    """

    __gtype_name__ = "RaturePreferencesDialog"

    detailed_log_row: Adw.SwitchRow = Gtk.Template.Child()
    open_log_folder_row: Adw.ActionRow = Gtk.Template.Child()

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self._settings = Gio.Settings.new(APP_ID)
        self._settings.bind(
            "detailed-log",
            self.detailed_log_row,
            "active",
            Gio.SettingsBindFlags.DEFAULT,
        )
        self.open_log_folder_row.connect("activated", self._on_open_log_folder)

    def _on_open_log_folder(self, _row: Adw.ActionRow) -> None:
        # Created if needed: with the log never switched on, there would be
        # nothing to open. Through the portal under Flatpak, like the data
        # folder (§3.17).
        try:
            folder = logging_setup.ensure_session_log_dir()
        except OSError:
            _logger.warning("could not create the log folder", exc_info=True)
            return
        launcher = Gtk.FileLauncher.new(Gio.File.new_for_path(str(folder)))
        launcher.launch(self.get_root(), None, self._on_log_folder_opened)

    def _on_log_folder_opened(
        self, launcher: Gtk.FileLauncher, result: Gio.AsyncResult
    ) -> None:
        try:
            launcher.launch_finish(result)
        except GLib.Error:
            _logger.warning("could not open the log folder", exc_info=True)
