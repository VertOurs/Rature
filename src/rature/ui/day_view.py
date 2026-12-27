# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs

"""The Day view: SPECIFICATION.md §3.2."""

from __future__ import annotations

from gettext import gettext as _
from typing import TYPE_CHECKING

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gdk, Gtk  # noqa: E402

from rature.core.dates import long_date  # noqa: E402
from rature.ui import list_helpers  # noqa: E402
from rature.ui.task_row import TaskRow  # noqa: E402

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable

    from rature.core.app import App
    from rature.core.models import Task


@Gtk.Template(resource_path="/io/github/vertours/Rature/ui/day_view.ui")
class DayView(Adw.Bin):
    """Struck block on top, active block below; order is Session.view()'s.

    Wraps an AdwToolbarView rather than subclassing it: AdwToolbarView is
    a final GObject class, it cannot be a @Gtk.Template base.
    """

    __gtype_name__ = "RatureDayView"

    header: Adw.HeaderBar = Gtk.Template.Child()
    title: Adw.WindowTitle = Gtk.Template.Child()
    copy_button: Gtk.Button = Gtk.Template.Child()
    lock_button: Gtk.Button = Gtk.Template.Child()
    entry: Gtk.Entry = Gtk.Template.Child()
    scrolled_window: Gtk.ScrolledWindow = Gtk.Template.Child()
    stack: Gtk.Stack = Gtk.Template.Child()
    struck_list: Gtk.ListBox = Gtk.Template.Child()
    active_list: Gtk.ListBox = Gtk.Template.Child()
    banner: Adw.Banner = Gtk.Template.Child()

    def __init__(
        self,
        *,
        app: App,
        run_action: Callable[[Callable[[], None]], bool],
        perform: Callable[[Callable[[], None]], bool],
        send_to_reserve: Callable[[str], None],
        move_to_tomorrow: Callable[[str], None],
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self.app = app
        # run_action refreshes after; perform does not (see task_row.py's
        # rename, which updates its own label and never needs a rebuild).
        self.run_action = run_action
        self.perform = perform
        self.send_to_reserve = send_to_reserve
        self.move_to_tomorrow = move_to_tomorrow
        self.entry.connect("activate", self._on_entry_activate)
        # SPECIFICATION.md §3.2: Shift+Enter adds the task already struck.
        # A capture-phase controller sees Return before the entry turns it
        # into "activate", so the two paths never both fire.
        key_controller = Gtk.EventControllerKey()
        key_controller.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        key_controller.connect("key-pressed", self._on_entry_key_pressed)
        self.entry.add_controller(key_controller)
        self.copy_button.connect("clicked", self._on_copy_clicked)
        self.lock_button.connect("clicked", self._on_lock_clicked)
        self.refresh()

    def refresh(self) -> None:
        # SPECIFICATION.md §3.2's "losing focus commits" applied to another
        # trigger: rebuilding the rows would otherwise discard whatever the
        # user was mid-typing, timer tick or not.
        self.commit_pending_renames()
        session = self.app.session
        # SPECIFICATION.md §2.5: the reference date, never the calendar
        # date; between midnight and 04:00 they disagree. The widget lives
        # in the .ui; refresh only rewrites its text.
        self.title.set_title(long_date(session.day.date))
        with list_helpers.keeping_place(
            self.scrolled_window, self.struck_list, self.active_list
        ):
            self._fill(self.struck_list, session.struck)
            self._fill(self.active_list, session.active)
            self.struck_list.set_visible(bool(session.struck))
            self.active_list.set_visible(bool(session.active))
        self.stack.set_visible_child_name("tasks" if session.day.tasks else "empty")

        # SPECIFICATION.md §3.2: recomputed from session state every time,
        # never a widget's own toggled state. roll_over unlocks the list
        # (SPECIFICATION.md §2.5 point 5) without this widget knowing, and
        # a GtkToggleButton would need its "toggled" signal blocked during
        # every programmatic update to avoid fighting that.
        if session.day.locked:
            self.lock_button.set_icon_name("changes-allow-symbolic")
            lock_text = _("Unfreeze the list")
        else:
            self.lock_button.set_icon_name("changes-prevent-symbolic")
            lock_text = _("Freeze the list")
        # SPECIFICATION.md §3.8: the accessible name follows the tooltip.
        self.lock_button.set_tooltip_text(lock_text)
        self.lock_button.update_property([Gtk.AccessibleProperty.LABEL], [lock_text])
        self.entry.set_sensitive(not session.day.locked)

    def _on_entry_activate(self, _entry: Gtk.Entry) -> None:
        self._submit(struck=False)

    def _on_entry_key_pressed(
        self, _controller: Gtk.EventControllerKey, keyval: int, _keycode: int, state
    ) -> bool:
        enter = keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter, Gdk.KEY_ISO_Enter)
        # SPECIFICATION.md §3.2: Shift+Enter, and only that. Mask against
        # the accelerator modifiers so a chord that also holds Ctrl, Alt or
        # Super does not slip through and silently add a struck task.
        accel_mods = Gtk.accelerator_get_default_mod_mask()
        bare_shift = state & accel_mods == Gdk.ModifierType.SHIFT_MASK
        if enter and bare_shift:
            self._submit(struck=True)
            return True
        return False

    def _submit(self, *, struck: bool) -> None:
        text = self.entry.get_text().strip()
        if not text:
            return
        add = self.app.add_struck if struck else self.app.add
        if self.run_action(lambda: add(text)):
            self.entry.set_text("")
            self.entry.grab_focus()
            if struck:
                # SPECIFICATION.md §3.2: the new task is last in the struck
                # block, at the top of the list, so scroll up to it.
                list_helpers.scroll_into_view(
                    self.scrolled_window, self.struck_list.get_last_child()
                )
            else:
                list_helpers.scroll_to_bottom(self.scrolled_window)

    def _on_copy_clicked(self, _button: Gtk.Button) -> None:
        # SPECIFICATION.md §3.12: the shown day to the clipboard, plain
        # text, no feedback.
        self.get_clipboard().set_content(
            Gdk.ContentProvider.new_for_value(self.app.day_text())
        )

    def _on_lock_clicked(self, _button: Gtk.Button) -> None:
        if self.app.session.day.locked:
            self.run_action(self.app.unlock)
        else:
            self.run_action(self.app.lock)

    def has_open_row_editor(self) -> bool:
        return list_helpers.editor_open(self.struck_list, self.active_list)

    def commit_pending_renames(self) -> None:
        """Commit the names being typed, before their rows go."""
        for list_box in (self.struck_list, self.active_list):
            for row in list_helpers.rows(list_box):
                row.commit_pending_rename()

    def _fill(self, list_box: Gtk.ListBox, tasks: Iterable[Task]) -> None:
        list_helpers.clear(list_box)
        for task in tasks:
            list_box.append(
                TaskRow(
                    task,
                    app=self.app,
                    run_action=self.run_action,
                    perform=self.perform,
                    send_to_reserve=self.send_to_reserve,
                    move_to_tomorrow=self.move_to_tomorrow,
                )
            )
