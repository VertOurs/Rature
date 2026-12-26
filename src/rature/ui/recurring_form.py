# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs

"""Create or edit one recurring template. SPECIFICATION.md §3.4."""

from __future__ import annotations

from typing import TYPE_CHECKING

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gtk  # noqa: E402

from rature.core.app import Cadence  # noqa: E402
from rature.ui import weekdays  # noqa: E402

if TYPE_CHECKING:
    from collections.abc import Callable

    from rature.core.app import App
    from rature.core.models import RecurringItem


@Gtk.Template(resource_path="/io/github/vertours/Rature/ui/recurring_form.ui")
class RecurringForm(Adw.Dialog):
    """A text field and a cadence: weekdays, or a day of the month.

    Weekly: seven weekday toggles (Monday first) and "every two weeks".
    Monthly: the day, 1 to 31. A template is one or the other
    (SPECIFICATION.md §3.4).

    One dialog for both create and edit. It keeps the template id, not
    the object: the 60-second timer may rebuild the session between the
    dialog opening and Save, so the write goes back by id. An id that no
    longer exists raises KeyError, which SPECIFICATION.md §3.6 swallows.
    """

    __gtype_name__ = "RatureRecurringForm"

    text_entry: Gtk.Entry = Gtk.Template.Child()
    weekly_toggle: Gtk.ToggleButton = Gtk.Template.Child()
    monthly_toggle: Gtk.ToggleButton = Gtk.Template.Child()
    month_day_spin: Gtk.SpinButton = Gtk.Template.Child()
    paused_switch: Gtk.Switch = Gtk.Template.Child()
    days_box: Gtk.Box = Gtk.Template.Child()
    every_other_week_check: Gtk.CheckButton = Gtk.Template.Child()
    this_week_toggle: Gtk.ToggleButton = Gtk.Template.Child()
    next_week_toggle: Gtk.ToggleButton = Gtk.Template.Child()
    cancel_button: Gtk.Button = Gtk.Template.Child()
    save_button: Gtk.Button = Gtk.Template.Child()

    def __init__(
        self,
        *,
        app: App,
        run_action: Callable[[Callable[[], None]], bool],
        item: RecurringItem | None = None,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self.app = app
        self.run_action = run_action
        self._item_id = item.id if item is not None else None

        self._day_toggles: list[Gtk.ToggleButton] = []
        toggle = self.days_box.get_first_child()
        weekday = 0
        while toggle is not None:
            # Labels are set here, never in the .ui: they are locale
            # abbreviations (Mon/lun.), with the full name as a tooltip.
            toggle.set_label(weekdays.abbrev(weekday))
            toggle.set_tooltip_text(weekdays.full(weekday))
            toggle.connect("toggled", lambda _t: self._validate())
            self._day_toggles.append(toggle)
            toggle = toggle.get_next_sibling()
            weekday += 1

        # The loop above maps day box children to weekday indices 0..6 by
        # position; a changed .ui must not slide that mapping silently.
        # Not an assert: python -O would strip it.
        if len(self._day_toggles) != 7:
            raise RuntimeError(
                "recurring_form.ui: days_box must hold exactly seven toggles"
            )

        if item is not None:
            self.text_entry.set_text(item.text)
            # SPECIFICATION.md §3.4: the template's own state, so that
            # renaming a paused template does not resume it.
            self.paused_switch.set_active(item.paused)
            for day in item.weekdays:
                self._day_toggles[day].set_active(True)
            # SPECIFICATION.md §3.4: core says which cadence the template
            # has and which week is active for the reference date; saving
            # untouched sends that cadence back, and core keeps the stored
            # Monday for it.
            cadence = self.app.cadence(item)
            if cadence is Cadence.MONTHLY:
                self.monthly_toggle.set_active(True)
                self.month_day_spin.set_value(item.month_day)
            elif cadence is not Cadence.WEEKLY:
                self.every_other_week_check.set_active(True)
            if cadence is Cadence.EVERY_OTHER_FROM_NEXT_WEEK:
                self.next_week_toggle.set_active(True)

        self.text_entry.connect("changed", lambda _e: self._validate())
        self.monthly_toggle.connect("toggled", lambda _t: self._validate())
        self.cancel_button.connect("clicked", lambda _b: self.close())
        self.save_button.connect("clicked", self._on_save_clicked)
        self._validate()

    def _selected_cadence(self) -> Cadence:
        if self.monthly_toggle.get_active():
            return Cadence.MONTHLY
        if not self.every_other_week_check.get_active():
            return Cadence.WEEKLY
        if self.next_week_toggle.get_active():
            return Cadence.EVERY_OTHER_FROM_NEXT_WEEK
        return Cadence.EVERY_OTHER_FROM_THIS_WEEK

    def _selected_weekdays(self) -> list[int]:
        return [i for i, toggle in enumerate(self._day_toggles) if toggle.get_active()]

    def _validate(self) -> None:
        # SPECIFICATION.md §2.7.2: Save stays insensitive until there is
        # text and, for a weekly template, at least one day. core refuses
        # an empty weekday list too, the two barriers are deliberate. The
        # day of the month always holds a valid value.
        has_text = bool(self.text_entry.get_text().strip())
        has_day = self.monthly_toggle.get_active() or bool(self._selected_weekdays())
        self.save_button.set_sensitive(has_text and has_day)

    def _on_save_clicked(self, _button: Gtk.Button) -> None:
        text = self.text_entry.get_text().strip()
        cadence = self._selected_cadence()
        # Both parts are sent as the form holds them: core keeps the one
        # the cadence asks for and drops the other (SPECIFICATION.md §3.4).
        weekdays_selected = self._selected_weekdays()
        # A day typed and not yet validated by a change of focus.
        self.month_day_spin.update()
        month_day = self.month_day_spin.get_value_as_int()
        paused = self.paused_switch.get_active()
        if self._item_id is None:
            saved = self.run_action(
                lambda: self.app.add_recurring(
                    text, weekdays_selected, cadence, month_day=month_day, paused=paused
                )
            )
        else:
            saved = self.run_action(
                lambda: self.app.edit_recurring(
                    self._item_id,
                    text=text,
                    weekdays=weekdays_selected,
                    cadence=cadence,
                    month_day=month_day,
                    paused=paused,
                )
            )
        # SPECIFICATION.md §3.6: on a write failure the mutation is not
        # rolled back but nothing is persisted; keep the dialog open so
        # the typed text is not lost while the banner says so, same rule
        # as the entry bars that only clear on success.
        if saved:
            self.close()
