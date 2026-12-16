# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs

"""Pick the date a reserve item enters the day. SPECIFICATION.md §3.3."""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, GLib, Gtk  # noqa: E402

if TYPE_CHECKING:
    from collections.abc import Callable


@Gtk.Template(resource_path="/io/github/vertours/Rature/ui/schedule_dialog.ui")
class ScheduleDialog(Adw.Dialog):
    """A calendar, Cancel and Schedule.

    One dialog for a first date and for a change of date. It computes no
    date of its own: the first day that can be chosen comes from core, and
    Schedule is insensitive on any earlier day, so core's refusal never
    shows as an error (SPECIFICATION.md §3.3). ``first_day`` is asked
    again at each check: the day may roll over while the dialog is open.

    ``schedule`` runs the gesture and says whether it was written. A
    failed write keeps the dialog open, like the recurring form; the date
    is then set in memory all the same (App never undoes a change it could
    not write), and Cancel does not take it back. An item gone meanwhile
    is a refused command, logged by the window: the dialog stays open.
    """

    __gtype_name__ = "RatureScheduleDialog"

    calendar: Gtk.Calendar = Gtk.Template.Child()
    cancel_button: Gtk.Button = Gtk.Template.Child()
    schedule_button: Gtk.Button = Gtk.Template.Child()

    def __init__(
        self,
        *,
        first_day: Callable[[], date],
        selected: date | None,
        schedule: Callable[[date], bool],
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self._first_day = first_day
        self._schedule = schedule

        # A date already reached cannot be kept (an item that came through
        # a merge after its date, §2.5): open on the first day instead.
        earliest = first_day()
        shown = selected if selected is not None and selected >= earliest else earliest
        moment = GLib.DateTime.new_local(shown.year, shown.month, shown.day, 0, 0, 0)
        # set_date since GTK 4.20, which deprecates select_day.
        (getattr(self.calendar, "set_date", None) or self.calendar.select_day)(moment)

        # day-selected alone misses a change of month or year, which moves
        # the selection without it.
        for signal in (
            "day-selected",
            "next-month",
            "prev-month",
            "next-year",
            "prev-year",
        ):
            self.calendar.connect(signal, lambda _calendar: self._validate())
        self.cancel_button.connect("clicked", lambda _button: self.close())
        self.schedule_button.connect("clicked", self._on_schedule_clicked)
        self._validate()

    def selected_day(self) -> date:
        moment = self.calendar.get_date()
        return date(moment.get_year(), moment.get_month(), moment.get_day_of_month())

    def _validate(self) -> bool:
        valid = self.selected_day() >= self._first_day()
        self.schedule_button.set_sensitive(valid)
        return valid

    def _on_schedule_clicked(self, _button: Gtk.Button) -> None:
        # Checked again: the day rolled over since the last selection.
        if self._validate() and self._schedule(self.selected_day()):
            self.close()
