# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs

"""The main window. Its layout lives in data/ui/window.ui."""

import logging
from datetime import date
from gettext import gettext as _

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gdk, Gio, GLib, GObject, Gtk  # noqa: E402

from rature.core.app import (  # noqa: E402
    App,
    DataFileMissingError,
    DataFileNotReadyError,
    DataFileUnreadableError,
    DataFolderUnreachableError,
    FolderChangedError,
    FolderPreview,
    GestureRefusedError,
    LockedError,
)
from rature.core.migrations import FutureVersionError  # noqa: E402
from rature.ui import APP_ID  # noqa: E402
from rature.ui.archives_window import ArchivesWindow  # noqa: E402
from rature.ui.data_folder import FolderJoiner, alert  # noqa: E402
from rature.ui.day_view import DayView  # noqa: E402
from rature.ui.prepared_row import PreparedRow  # noqa: E402
from rature.ui.recurring_view import RecurringView  # noqa: E402
from rature.ui.reserve_row import ReserveRow  # noqa: E402
from rature.ui.reserve_view import ReserveView  # noqa: E402
from rature.ui.statistics_window import StatisticsWindow  # noqa: E402
from rature.ui.task_row import TaskRow  # noqa: E402
from rature.ui.tomorrow_view import TomorrowView  # noqa: E402

_logger = logging.getLogger(__name__)

# SPECIFICATION.md §3.1: the day may roll over while the app stays open.
_ENSURE_DAY_INTERVAL_SECONDS = 60

# docs/adr/0010, "Automatic re-read": what another device wrote shows within
# seconds, focused or not, with no file watching (ADR 0009).
_REREAD_INTERVAL_SECONDS = 5


@Gtk.Template(resource_path="/io/github/vertours/Rature/ui/window.ui")
class RatureWindow(Adw.ApplicationWindow):
    """Owns the App instance and mounts the Day, Tomorrow, Reserve, Recurring views."""

    __gtype_name__ = "RatureWindow"

    toast_overlay: Adw.ToastOverlay = Gtk.Template.Child()
    split_view: Adw.NavigationSplitView = Gtk.Template.Child()
    sidebar_list: Gtk.ListBox = Gtk.Template.Child()
    day_sidebar_row: Gtk.ListBoxRow = Gtk.Template.Child()
    tomorrow_sidebar_row: Gtk.ListBoxRow = Gtk.Template.Child()
    reserve_sidebar_row: Gtk.ListBoxRow = Gtk.Template.Child()
    recurring_sidebar_row: Gtk.ListBoxRow = Gtk.Template.Child()
    day_page: Adw.NavigationPage = Gtk.Template.Child()
    tomorrow_page: Adw.NavigationPage = Gtk.Template.Child()
    reserve_page: Adw.NavigationPage = Gtk.Template.Child()
    recurring_page: Adw.NavigationPage = Gtk.Template.Child()

    def __init__(self, *, app: App, **kwargs) -> None:
        super().__init__(**kwargs)
        self.app = app
        self.day_view = DayView(
            app=app,
            run_action=self._run_app_action,
            perform=self._perform,
            send_to_reserve=self.send_to_reserve,
            move_to_tomorrow=self.move_to_tomorrow,
        )
        self.day_page.set_child(self.day_view)
        self.tomorrow_view = TomorrowView(
            app=app,
            run_action=self._run_app_action,
            perform=self._perform,
            send_to_reserve=self.send_tomorrow_to_reserve,
            move_to_today=self.move_to_today,
        )
        self.tomorrow_page.set_child(self.tomorrow_view)
        self.reserve_view = ReserveView(
            app=app,
            run_action=self._run_app_action,
            perform=self._perform,
            send_to_day=self.send_to_day,
            move_to_tomorrow=self.move_reserve_to_tomorrow,
        )
        self.reserve_page.set_child(self.reserve_view)
        self.recurring_view = RecurringView(app=app, run_action=self._run_app_action)
        self.recurring_page.set_child(self.recurring_view)

        # Each sidebar row carries the content page it selects, so
        # _on_row_selected never depends on the row order in window.ui.
        self.day_sidebar_row.page = self.day_page
        self.tomorrow_sidebar_row.page = self.tomorrow_page
        self.reserve_sidebar_row.page = self.reserve_page
        self.recurring_sidebar_row.page = self.recurring_page

        # SPECIFICATION.md §3.7: collapsed AdwNavigationSplitView shows the
        # sidebar page unless show-content is set, so a narrow window would
        # otherwise open on the sidebar list instead of the Day view.
        self.split_view.set_show_content(True)

        # SPECIFICATION.md §3.3: a reserve row dragged onto the Day sidebar
        # entry draws it into the day. COPY, not MOVE: the source row
        # leaves the reserve as a business consequence of draw_from_reserve,
        # refreshed away by _refresh_all, never by a widget removal here.
        # SPECIFICATION.md §3.16: a Tomorrow row dropped there moves to
        # today. One target for both payloads, told apart in drop: MOVE is
        # the action that row's drag source offers, as for TaskRow.
        drop_target = Gtk.DropTarget(actions=Gdk.DragAction.COPY | Gdk.DragAction.MOVE)
        drop_target.set_gtypes([GObject.TYPE_STRING, PreparedRow.__gtype__])
        drop_target.connect("accept", self._on_sidebar_drop_accept)
        drop_target.connect("drop", self._on_sidebar_drop)
        self.day_sidebar_row.add_controller(drop_target)

        # SPECIFICATION.md §3.2: a day task row dragged onto the Reserve
        # sidebar entry sends it back. MOVE, the action the row's drag
        # source already offers for a reorder; the row leaves the day by
        # _refresh_all, never by a widget removal here, as above. §3.16:
        # a Tomorrow row goes back the same way, through the same target.
        send_back_target = Gtk.DropTarget(actions=Gdk.DragAction.MOVE)
        send_back_target.set_gtypes([TaskRow.__gtype__, PreparedRow.__gtype__])
        send_back_target.connect("accept", self._on_send_back_drop_accept)
        send_back_target.connect("drop", self._on_send_back_drop)
        self.reserve_sidebar_row.add_controller(send_back_target)

        # SPECIFICATION.md §3.2 and §3.3: a day task row (MOVE, its reorder
        # action) or a reserve row (COPY, its item id) dropped on the
        # Tomorrow sidebar entry moves there, as its menu entry does.
        tomorrow_target = Gtk.DropTarget(
            actions=Gdk.DragAction.COPY | Gdk.DragAction.MOVE
        )
        tomorrow_target.set_gtypes([GObject.TYPE_STRING, TaskRow.__gtype__])
        tomorrow_target.connect("accept", self._on_tomorrow_drop_accept)
        tomorrow_target.connect("drop", self._on_tomorrow_drop)
        self.tomorrow_sidebar_row.add_controller(tomorrow_target)

        self._settings = Gio.Settings.new(APP_ID)
        self._restore_geometry()
        self.connect("close-request", self._on_close_request)
        self.connect("destroy", self._on_destroy)
        self.sidebar_list.connect("row-selected", self._on_row_selected)
        self.sidebar_list.connect("row-activated", self._on_row_activated)
        self._install_shortcuts()

        # SPECIFICATION.md §3.6 situation 3: the confirmed empty day could
        # not be written, say so from the start.
        self._write_failure_active = self.app.write_failed
        self._shown_date = self.app.session.day.date
        self._new_day_pending = False
        self._refresh_source_id = 0
        # A catch-up put off because a row's menu or rename is open (§3.1).
        self._catch_up_waiting = False
        self._catch_up_source_id = 0
        self._new_day_dismissed = False
        self.day_view.banner.connect("button-clicked", self._on_banner_button_clicked)
        self._update_banner()

        self.connect("notify::is-active", self._on_is_active_changed)

        self._timer_id = GLib.timeout_add_seconds(
            _ENSURE_DAY_INTERVAL_SECONDS, self._on_ensure_day_tick
        )
        # A permission error on every tick is logged once, not every 5 s.
        self._reread_failing = False
        self._reread_id = GLib.timeout_add_seconds(
            _REREAD_INTERVAL_SECONDS, self._on_reread_tick
        )

    def _install_shortcuts(self) -> None:
        # SPECIFICATION.md §3.11. AdwShortcutsDialog, not GtkShortcutsWindow
        # (deprecated): built here rather than via set_help_overlay, so the
        # win.show-help-overlay action and its accelerators are set by hand.
        builder = Gtk.Builder.new_from_resource(
            "/io/github/vertours/Rature/ui/shortcuts.ui"
        )
        self._help_overlay = builder.get_object("help_overlay")

        rows = {
            "view-day": self.day_sidebar_row,
            "view-tomorrow": self.tomorrow_sidebar_row,
            "view-reserve": self.reserve_sidebar_row,
            "view-recurring": self.recurring_sidebar_row,
        }
        for name, row in rows.items():
            action = Gio.SimpleAction.new(name, None)
            action.connect("activate", lambda _a, _p, r=row: self._show_view(r))
            self.add_action(action)

        undo = Gio.SimpleAction.new("undo-delete", None)
        undo.connect(
            "activate",
            lambda _a, _p: self._run_app_action(self.app.undo_last_deletion),
        )
        undo.set_enabled(self.app.can_undo)
        self.add_action(undo)
        self._undo_delete_action = undo

        editor_closed = Gio.SimpleAction.new("row-editor-closed", None)
        editor_closed.connect("activate", self._on_row_editor_closed)
        self.add_action(editor_closed)

        data_folder = Gio.SimpleAction.new("data-folder", None)
        data_folder.connect("activate", lambda _a, _p: self._show_data_folder())
        self.add_action(data_folder)

        help_action = Gio.SimpleAction.new("show-help-overlay", None)
        help_action.connect("activate", lambda _a, _p: self._help_overlay.present(self))
        self.add_action(help_action)

        app = self.get_application()
        # SPECIFICATION.md §3.11: the digits follow the sidebar order.
        app.set_accels_for_action("win.view-day", ["<Control>1"])
        app.set_accels_for_action("win.view-tomorrow", ["<Control>2"])
        app.set_accels_for_action("win.view-reserve", ["<Control>3"])
        app.set_accels_for_action("win.view-recurring", ["<Control>4"])
        app.set_accels_for_action("win.undo-delete", ["<Control>z"])
        app.set_accels_for_action("win.show-help-overlay", ["<Control>question", "F1"])

    def _show_view(self, row: Gtk.ListBoxRow) -> None:
        self.sidebar_list.select_row(row)
        # SPECIFICATION.md §3.7: reveal the content page in the collapsed
        # layout too, where selecting a row alone would keep the sidebar up.
        self.split_view.set_show_content(True)

    def _on_destroy(self, _window: Gtk.Window) -> None:
        if self._timer_id:
            GLib.source_remove(self._timer_id)
        if self._reread_id:
            GLib.source_remove(self._reread_id)
        if self._refresh_source_id:
            GLib.source_remove(self._refresh_source_id)
        if self._catch_up_source_id:
            GLib.source_remove(self._catch_up_source_id)

    def _row_editor_open(self) -> bool:
        return any(
            view.has_open_row_editor()
            for view in (
                self.day_view,
                self.tomorrow_view,
                self.reserve_view,
                self.recurring_view,
            )
        )

    def commit_pending_renames(self) -> None:
        """Commit the names being typed, as losing the focus does (§3.2)."""
        for view in (self.day_view, self.tomorrow_view, self.reserve_view):
            view.commit_pending_renames()

    def _on_is_active_changed(self, _window: Gtk.Window, _param: object) -> None:
        if self.is_active():
            self._catch_up_when_free()

    def _catch_up_when_free(self) -> None:
        # SPECIFICATION.md §3.1, and the lesson of ADR 0007's withdrawal:
        # never rebuild a row under an open menu or rename.
        if self._row_editor_open():
            self._catch_up_waiting = True
            return
        if self.get_application().quit_question_shown:
            return
        self._catch_up_waiting = False
        self._perform(self._catch_up, clear_banner_on_success=False)

    def _catch_up(self) -> None:
        # docs/adr/0010, "Automatic re-read": the timer's read, with the
        # same 30 seconds for a file still arriving.
        try:
            self.app.poll()
        except OSError:
            # No gesture was lost, so the write-failure banner would be wrong.
            # The next gesture meets the same error and shows it.
            _logger.warning("could not read the data file again", exc_info=True)

    def _on_row_editor_closed(self, _action: Gio.SimpleAction, _param: object) -> None:
        # Not right here: Rename closes the menu before it opens the entry,
        # and a rebuild now would destroy the row in between.
        if not self._catch_up_waiting or self._catch_up_source_id:
            return

        def catch_up_once() -> bool:
            self._catch_up_source_id = 0
            self._catch_up_when_free()
            return GLib.SOURCE_REMOVE

        self._catch_up_source_id = GLib.idle_add(catch_up_once)

    def _left_application(self) -> bool:
        # gtk_window_destroy lets go of the application, but not of the
        # window: the timers' callbacks hold it, so "destroy" never comes.
        # A window closed for another folder (§3.17) must leave the folder
        # it showed alone: each timer ends at its next tick.
        return self.get_application() is None

    def _on_ensure_day_tick(self) -> bool:
        if self._left_application():
            self._timer_id = 0
            return GLib.SOURCE_REMOVE
        if self._row_editor_open():
            self._catch_up_waiting = True
            return GLib.SOURCE_CONTINUE
        # SPECIFICATION.md §3.1: the tick never writes, and §3.6 only lifts
        # the write-failure banner on a write that reached disk.
        # A rollover rebuilds through _perform. Otherwise nothing shown depends
        # on the minute, and a rebuild would destroy a row mid-drag.
        self._perform(self.app.ensure_day, clear_banner_on_success=False)
        return GLib.SOURCE_CONTINUE

    def _on_reread_tick(self) -> bool:
        # docs/adr/0010, "Automatic re-read": as on return of focus, but
        # never under an open menu or rename, nor during a drag, which a
        # rebuild would cut short, nor behind a message of §3.6, which
        # reads again on its own terms, nor behind the question asked before
        # quitting, which a message would hide. The next tick reads.
        if self._left_application():
            self._reread_id = 0
            return GLib.SOURCE_REMOVE
        dragging = any(
            row_class.dragged() is not None
            for row_class in (TaskRow, ReserveRow, PreparedRow)
        )
        if (
            self._row_editor_open()
            or dragging
            or self.get_application().read_failure_shown
            or self.get_application().quit_question_shown
        ):
            return GLib.SOURCE_CONTINUE
        self._perform(self._poll, clear_banner_on_success=False)
        return GLib.SOURCE_CONTINUE

    def _poll(self) -> None:
        try:
            self.app.poll()
        except OSError:
            # As on return of focus: no gesture was lost, no banner.
            if not self._reread_failing:
                _logger.warning("could not read the data file again", exc_info=True)
            self._reread_failing = True
        else:
            self._reread_failing = False

    def _refresh_archive_windows(self, archived_date: date) -> None:
        # SPECIFICATION.md §3.5 and §3.14: a day was just archived, the only
        # event that changes what an open Archives or Statistics window
        # shows. Every open one is updated; none is raised.
        for window in self.get_application().get_windows():
            if isinstance(window, ArchivesWindow):
                window.refresh(archived_date)
            elif isinstance(window, StatisticsWindow):
                window.refresh()

    def _refresh_soon(self) -> None:
        # Fresh data replaced the rows' models, also on the path of a refused
        # gesture. Not right here: a rename reaches _perform from inside a
        # view's refresh, which flushes pending edits before rebuilding.
        if self._refresh_source_id:
            return

        def refresh_once() -> bool:
            self._refresh_source_id = 0
            self._refresh_all()
            return GLib.SOURCE_REMOVE

        self._refresh_source_id = GLib.idle_add(refresh_once)

    def _refresh_all(self) -> None:
        self.day_view.refresh()
        self.tomorrow_view.refresh()
        self.reserve_view.refresh()
        self.recurring_view.refresh()
        # SPECIFICATION.md §3.2: the undo control, header button and
        # Ctrl+Z alike, follows this device's own deletions.
        self._undo_delete_action.set_enabled(self.app.can_undo)

    def send_to_day(self, item_id: str) -> None:
        # SPECIFICATION.md §3.3: the Reserve view's send button and the
        # sidebar entry's drop target call this one method, never two
        # parallel paths. Goes through _run_app_action like every mutation:
        # the item may have vanished between drag start and drop (a day
        # rollover on the timer, say), so an unknown id raises KeyError,
        # which §3.6 already swallows and logs.
        self._run_app_action(lambda: self.app.draw_from_reserve(item_id))

    def _on_sidebar_drop_accept(self, _target: Gtk.DropTarget, _drop: Gdk.Drop) -> bool:
        # SPECIFICATION.md §3.3: a frozen day list refuses the drop and its
        # row never highlights, so the refusal happens here in accept, not
        # in drop. The lock is read live every attempt: the list can be
        # frozen while the app runs. GdkDrop has not read the payload yet
        # at this point, so this may only look at the lock and the type
        # (the type is already filtered by the DropTarget's gtype). The
        # same lock refuses Move to today (§3.16), so one test covers both.
        return not self.app.session.day.locked

    def _on_sidebar_drop(
        self, _target: Gtk.DropTarget, value: str | PreparedRow, _x: float, _y: float
    ) -> bool:
        if isinstance(value, PreparedRow):
            self.move_to_today(value.task.id)
        else:
            self.send_to_day(value)
        return True

    def send_to_reserve(self, task_id: str) -> None:
        # SPECIFICATION.md §3.2: the send-back button and the Reserve
        # sidebar entry's drop target call this one method, the mirror of
        # send_to_day. Same KeyError swallowing for a task gone mid-drag.
        self._run_app_action(lambda: self.app.send_to_reserve(task_id))

    def _on_send_back_drop_accept(
        self, _target: Gtk.DropTarget, _drop: Gdk.Drop
    ) -> bool:
        # SPECIFICATION.md §3.2: refused, and never highlighted, wherever
        # the button is hidden (struck or recurring task). The payload is
        # not read yet in accept, hence the shared dragged row. A frozen
        # list still accepts, like the button. A Tomorrow row is always
        # accepted (§3.16): its ← button is on every row.
        if PreparedRow.dragged() is not None:
            return True
        row = TaskRow.dragged()
        return row is not None and row.task.can_go_back_to_reserve

    def _on_send_back_drop(
        self,
        _target: Gtk.DropTarget,
        value: TaskRow | PreparedRow,
        _x: float,
        _y: float,
    ) -> bool:
        if isinstance(value, PreparedRow):
            self.send_tomorrow_to_reserve(value.task.id)
        else:
            self.send_to_reserve(value.task.id)
        return True

    def move_to_tomorrow(self, task_id: str) -> None:
        # SPECIFICATION.md §3.2: a day row's menu entry; the Tomorrow
        # sidebar entry's drop calls it too.
        self._run_app_action(lambda: self.app.move_to_tomorrow(task_id))

    def move_reserve_to_tomorrow(self, item_id: str) -> None:
        # SPECIFICATION.md §3.3: a reserve row's menu entry; the Tomorrow
        # sidebar entry's drop calls it too.
        self._run_app_action(lambda: self.app.move_reserve_to_tomorrow(item_id))

    def _on_tomorrow_drop_accept(
        self, _target: Gtk.DropTarget, _drop: Gdk.Drop
    ) -> bool:
        # Refused, and never highlighted, where the menu entry is absent
        # (struck or recurring task). Accepted on a frozen day: Tomorrow
        # has no lock. The payload is not read yet, hence the dragged rows.
        row = TaskRow.dragged()
        if row is not None:
            return row.task.can_go_back_to_reserve
        return ReserveRow.dragged() is not None

    def _on_tomorrow_drop(
        self, _target: Gtk.DropTarget, value: str | TaskRow, _x: float, _y: float
    ) -> bool:
        if isinstance(value, TaskRow):
            self.move_to_tomorrow(value.task.id)
        else:
            self.move_reserve_to_tomorrow(value)
        return True

    def move_to_today(self, task_id: str) -> None:
        # SPECIFICATION.md §3.16: the row menu entry; the Day sidebar
        # entry's drop calls it too. Same KeyError swallowing as above.
        self._run_app_action(lambda: self.app.move_to_today(task_id))

    def send_tomorrow_to_reserve(self, task_id: str) -> None:
        # SPECIFICATION.md §3.16: a prepared row's ← button; the Reserve
        # sidebar entry's drop calls it too.
        self._run_app_action(lambda: self.app.send_tomorrow_to_reserve(task_id))

    def _perform(self, action, *, clear_banner_on_success: bool = True) -> bool:
        # SPECIFICATION.md §3.6 point 3: the one place that catches OSError,
        # for every action. LockedError/KeyError/ValueError are refused
        # business commands the interface should have made impossible by
        # disabling the control; per §3.6's "Refus métier" they are a bug,
        # logged and swallowed, never shown.
        #
        # clear_banner_on_success=False is for the timer tick and the return
        # of focus, which write no gesture: §3.6 only lifts the banner on a
        # gesture's write that reached disk.
        try:
            action()
        except OSError:
            self._write_failure_active = True
            success = False
        except (
            DataFileMissingError,
            DataFileUnreadableError,
            DataFolderUnreachableError,
            FutureVersionError,
        ) as error:
            # SPECIFICATION.md §3.6: the gesture stays unwritten.
            self.get_application().report_read_failure(self, error)
            success = False
        except DataFileNotReadyError:
            # docs/adr/0010, "Automatic re-read": the file may still be
            # arriving, so no message for 30 seconds. The gesture stays
            # unwritten, and a row may show a rename that was never made.
            self.toast_overlay.add_toast(
                Adw.Toast.new(
                    _("The data file is not ready yet. Try again in a moment.")
                )
            )
            self._refresh_soon()
            success = False
        except GestureRefusedError:
            # SPECIFICATION.md §3.17: expected, so caught before the bugs.
            self.toast_overlay.add_toast(
                Adw.Toast.new(_("This task changed on another device."))
            )
            success = False
        except (LockedError, KeyError, ValueError):
            _logger.exception("refused business command")
            success = False
        else:
            if clear_banner_on_success:
                self._write_failure_active = False
            success = True
        if self.app.write_failed:
            # docs/adr/0010, "When the merge writes": a merge written
            # outside the gesture itself, on return of focus or before a
            # refused gesture, failed as a gesture's write would have.
            self._write_failure_active = True
        # SPECIFICATION.md §3.5: the gesture that writes the rollover, even
        # if the main file then failed: the archive is on disk.
        for archived_date in self.app.take_written_archives():
            self._refresh_archive_windows(archived_date)
        # SPECIFICATION.md §3.1: the day on screen moved on, by the timer or
        # through fresh data.
        previous_date = self._shown_date
        self._shown_date = self.app.session.day.date
        day_moved_on = self._shown_date > previous_date
        if day_moved_on:
            self._new_day_pending = True
            self._new_day_dismissed = False
        reloaded = self.app.take_reloaded()
        if reloaded or day_moved_on:
            self._refresh_soon()
        # SPECIFICATION.md §3.5 and §3.14: the other device passed the day and
        # wrote the archive. The timer's rollover, in memory, archives nothing.
        if reloaded and day_moved_on:
            self._refresh_archive_windows(previous_date)
        self._update_banner()
        return success

    def read_failure_closed(self) -> None:
        """The read failure's message closed, with nothing left to ask.

        On readable or rewritten data, or on Try Again while the file is
        waited for again (docs/adr/0010). Rebuilds even on an unchanged
        file: a row may still show a rename that was never written.
        """
        self._write_failure_active = self.app.write_failed
        self._perform(lambda: None, clear_banner_on_success=False)
        self._refresh_all()

    def _run_app_action(self, action) -> bool:
        # App does not roll back an in-memory mutation on a save failure
        # (documented on the class), so the view refreshes unconditionally:
        # skipping it would leave the screen contradicting the session
        # until the next gesture. For a business error nothing changed,
        # and the redraw is a no-op.
        #
        # _refresh_all rebuilds the list rows, and this often runs from
        # inside a row's own "clicked" or "drop" handler (strike, delete,
        # reorder). Removing that row mid-emission is safe: GTK holds a
        # reference for the length of the signal, and the bound handler
        # keeps its own until it returns.
        success = self._perform(action)
        self._refresh_all()
        return success

    def _update_banner(self) -> None:
        # SPECIFICATION.md §3.6: one AdwBanner, one message at a time,
        # picked fresh on every call: write failure, then conflict copies,
        # then new day. A dismissed message is skipped even if still
        # "active". The conflict message cannot be dismissed (§3.17).
        banner = self.day_view.banner
        if self._write_failure_active:
            banner.set_title(_("Changes could not be saved to disk."))
            banner.set_button_label("")
            banner.set_revealed(True)
        elif self.app.has_conflict_copies:
            banner.set_title(
                _(
                    "Two devices changed the data at the same time. "
                    "Both versions were kept."
                )
            )
            banner.set_button_label(_("Open Folder"))
            banner.set_revealed(True)
        elif self._new_day_pending and not self._new_day_dismissed:
            banner.set_title(_("A new day has started."))
            banner.set_button_label(_("Dismiss"))
            banner.set_revealed(True)
        else:
            banner.set_revealed(False)

    def _on_banner_button_clicked(self, _banner: Adw.Banner) -> None:
        # The write failure has no button, so the conflict message is on the
        # banner whenever a copy exists.
        if self.app.has_conflict_copies:
            self._open_data_folder()
            return
        self._new_day_dismissed = True
        self._update_banner()

    def _open_data_folder(self) -> None:
        # SPECIFICATION.md §3.17. Through the portal under Flatpak, so the
        # manifest gains no file system permission.
        folder = Gio.File.new_for_path(str(self.app.data_dir))
        Gtk.FileLauncher.new(folder).launch(self, None, self._on_data_folder_opened)

    def _show_data_folder(self) -> None:
        # SPECIFICATION.md §3.17: the Data Folder… entry of the main menu.
        def on_response(response: str) -> None:
            if response == "open":
                self._open_data_folder()
            elif response == "choose":
                FolderJoiner(
                    parent=self,
                    examine=self.app.examine,
                    join=self.join_folder,
                    has_local_data=self.app.has_local_data,
                    back=lambda: None,
                ).choose()

        alert(
            self,
            _("Data Folder"),
            [_("Rature keeps its data in: %s") % self.app.data_dir],
            [
                ("close", _("Close")),
                ("open", _("Open Folder")),
                ("choose", _("Choose a Folder…")),
            ],
            on_response,
            close_response="close",
        )

    def join_folder(self, preview: FolderPreview) -> FolderChangedError | None:
        """Join the folder the dialog showed, as a gesture is run (§3.17).

        Returns the change of a folder that changed since, with nothing
        written. A failed read or write goes where a gesture's goes (§3.6).
        """
        changed: FolderChangedError | None = None
        joined = False

        def attempt() -> None:
            nonlocal changed, joined
            try:
                self.app.join(preview)
            except FolderChangedError as error:
                changed = error
            else:
                joined = True

        self._run_app_action(attempt)
        if joined:
            # Kept on this device, never in the data folder (§2.9).
            self._settings.set_string("data-folder", str(preview.folder))
            # They showed the previous folder's archives (§3.17).
            for window in self.get_application().get_windows():
                if isinstance(window, (ArchivesWindow, StatisticsWindow)):
                    window.close()
        return changed

    def _on_data_folder_opened(
        self, launcher: Gtk.FileLauncher, result: Gio.AsyncResult
    ) -> None:
        try:
            launcher.launch_finish(result)
        except GLib.Error:
            _logger.warning("could not open the data folder", exc_info=True)

    def _on_row_selected(
        self, _list_box: Gtk.ListBox, row: Gtk.ListBoxRow | None
    ) -> None:
        if row is None:
            return
        self.split_view.set_content(row.page)

    def _on_row_activated(self, _list_box: Gtk.ListBox, _row: Gtk.ListBoxRow) -> None:
        # SPECIFICATION.md §3.7: a click always navigates to the content
        # page while collapsed, even when the row was already selected
        # (returning to Day after the back button), a case "row-selected"
        # does not fire for since the selection itself did not change.
        self.split_view.set_show_content(True)

    def _restore_geometry(self) -> None:
        self.set_default_size(
            self._settings.get_int("window-width"),
            self._settings.get_int("window-height"),
        )
        if self._settings.get_boolean("window-maximized"):
            self.maximize()

    def _on_close_request(self, _window: Gtk.Window) -> bool:
        # The close button leaves as Ctrl+Q does, and may ask first (§3.1).
        self.get_application().leave(self, self.destroy)
        return Gdk.EVENT_STOP

    def save_geometry(self) -> None:
        """Keep the size of the window for the next launch."""
        # SPECIFICATION.md §3.1: no Gio.Settings.bind on width/height, they
        # would otherwise capture the maximized window's dimensions as if
        # they were the user's chosen size.
        maximized = self.is_maximized()
        self._settings.set_boolean("window-maximized", maximized)
        if not maximized:
            width, height = self.get_default_size()
            self._settings.set_int("window-width", width)
            self._settings.set_int("window-height", height)
