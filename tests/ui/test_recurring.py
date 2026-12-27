# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The Recurring view and its form, through their real widgets.

SPECIFICATION.md §3.4: a template is weekly or monthly. The clock of the
tests is Monday 24 August 2026.
"""

import pytest
from gi.repository import Gtk
from ui_helpers import process_events

from rature.core.app import App, Cadence
from rature.ui import list_helpers, weekdays
from rature.ui.recurring_form import RecurringForm
from rature.ui.recurring_row import RecurringRow
from rature.ui.window import RatureWindow


def _rows(window: RatureWindow) -> list[RecurringRow]:
    return list(list_helpers.rows(window.recurring_view.item_list))


def _new_form(window: RatureWindow) -> RecurringForm:
    window.activate_action("win.view-recurring")
    window.recurring_view.add_button.emit("clicked")
    process_events()
    form = window.get_visible_dialog()
    assert isinstance(form, RecurringForm)
    return form


def _shown_rows(window: RatureWindow) -> list[RecurringRow]:
    """The rows once the view is on screen, as a user would reach them.

    A dialog presented from a row that is in no window opens as a window
    of its own, and the window under test never sees it.
    """
    window.activate_action("win.view-recurring")
    window.recurring_view.refresh()
    process_events()
    return _rows(window)


def _edit_form(window: RatureWindow, row: RecurringRow) -> RecurringForm:
    row.edit_button.emit("clicked")
    process_events()
    form = window.get_visible_dialog()
    assert isinstance(form, RecurringForm)
    return form


def _closes(form: RecurringForm, monkeypatch: pytest.MonkeyPatch) -> list[bool]:
    """Spy on close: broadway has no frame clock to finish the animation."""
    closed: list[bool] = []
    monkeypatch.setattr(form, "close", lambda: closed.append(True))
    return closed


def _save(form: RecurringForm) -> None:
    form.save_button.emit("clicked")
    process_events()


def _weekly_part_shown(form: RecurringForm) -> bool:
    return form.days_box.get_parent().get_visible()


def _monthly_part_shown(form: RecurringForm) -> bool:
    return form.month_day_spin.get_parent().get_parent().get_visible()


def test_a_new_form_opens_on_the_days_of_the_week(window: RatureWindow) -> None:
    form = _new_form(window)

    assert form.weekly_toggle.get_active()
    assert not form.monthly_toggle.get_active()
    assert _weekly_part_shown(form)
    assert not _monthly_part_shown(form)
    assert not form.save_button.get_sensitive()


def test_a_weekly_template_still_needs_a_text_and_a_day(
    window: RatureWindow, app: App, monkeypatch: pytest.MonkeyPatch
) -> None:
    form = _new_form(window)
    closed = _closes(form, monkeypatch)

    form.text_entry.set_text("water the plants")
    assert not form.save_button.get_sensitive()
    form._day_toggles[0].set_active(True)
    form._day_toggles[3].set_active(True)
    assert form.save_button.get_sensitive()
    _save(form)

    assert closed == [True]
    (template,) = app.session.recurring
    assert (template.weekdays, template.month_day) == ([0, 3], None)
    assert _rows(window)[0].get_title() == "water the plants"


def test_every_month_replaces_the_days_by_the_day_of_the_month(
    window: RatureWindow,
) -> None:
    form = _new_form(window)
    form.text_entry.set_text("pay the rent")
    assert not form.save_button.get_sensitive()

    form.monthly_toggle.set_active(True)
    process_events()

    assert not _weekly_part_shown(form)
    assert _monthly_part_shown(form)
    assert form.month_day_spin.get_value_as_int() == 1
    assert form.month_day_spin.get_range() == (1, 31)
    # The day always holds a valid value: the text is enough.
    assert form.save_button.get_sensitive()


def test_a_monthly_template_still_needs_a_text(window: RatureWindow) -> None:
    form = _new_form(window)

    form.monthly_toggle.set_active(True)

    assert not form.save_button.get_sensitive()


def test_saving_a_monthly_template_shows_its_day_on_its_row(
    window: RatureWindow, app: App, monkeypatch: pytest.MonkeyPatch
) -> None:
    form = _new_form(window)
    closed = _closes(form, monkeypatch)
    form.text_entry.set_text("pay the rent")
    # Ticked before the switch: one cadence replaces the other.
    form._day_toggles[2].set_active(True)
    form.monthly_toggle.set_active(True)
    form.month_day_spin.set_value(5)

    _save(form)

    assert closed == [True]
    (template,) = app.session.recurring
    assert (template.month_day, template.weekdays) == (5, [])
    assert app.cadence(template) is Cadence.MONTHLY
    row = _rows(window)[0]
    assert row.get_title() == "pay the rent"
    assert row.get_subtitle() == "Every month on day 5"


def test_a_day_typed_and_not_yet_validated_is_the_one_saved(
    window: RatureWindow, app: App
) -> None:
    form = _new_form(window)
    form.text_entry.set_text("pay the rent")
    form.monthly_toggle.set_active(True)

    # Typed in the field, with no change of focus before Save.
    form.month_day_spin.set_text("15")
    _save(form)

    assert app.session.recurring[0].month_day == 15


def test_a_day_typed_beyond_the_month_is_brought_back_to_31(
    window: RatureWindow, app: App
) -> None:
    form = _new_form(window)
    form.text_entry.set_text("pay the rent")
    form.monthly_toggle.set_active(True)

    form.month_day_spin.set_text("45")
    _save(form)

    assert app.session.recurring[0].month_day == 31


def test_editing_a_monthly_template_opens_on_its_cadence_and_its_day(
    window: RatureWindow, app: App
) -> None:
    app.add_recurring("pay the rent", [], Cadence.MONTHLY, month_day=28)

    form = _edit_form(window, _shown_rows(window)[0])

    assert form.monthly_toggle.get_active()
    assert form.month_day_spin.get_value_as_int() == 28
    assert _monthly_part_shown(form)
    assert not _weekly_part_shown(form)
    assert form.save_button.get_sensitive()

    form.text_entry.set_text("pay the landlord")
    _save(form)
    (template,) = app.session.recurring
    assert (template.text, template.month_day) == ("pay the landlord", 28)


def test_a_monthly_template_becomes_weekly_once_a_day_is_ticked(
    window: RatureWindow, app: App
) -> None:
    app.add_recurring("pay the rent", [], Cadence.MONTHLY, month_day=28)
    form = _edit_form(window, _shown_rows(window)[0])

    # Nothing ticked behind the hidden part: the template would otherwise
    # come out every other week.
    assert not form.every_other_week_check.get_active()

    form.weekly_toggle.set_active(True)
    process_events()
    assert _weekly_part_shown(form)
    assert not form.save_button.get_sensitive()
    form._day_toggles[4].set_active(True)
    _save(form)

    (template,) = app.session.recurring
    assert (template.weekdays, template.month_day) == ([4], None)
    assert template.every_other_week_from is None
    assert app.cadence(template) is Cadence.WEEKLY
    assert _rows(window)[0].get_subtitle() == weekdays.subtitle([4])


def test_a_weekly_template_becomes_monthly_and_loses_its_days(
    window: RatureWindow, app: App
) -> None:
    app.add_recurring("swimming", [1, 3], Cadence.EVERY_OTHER_FROM_THIS_WEEK)
    form = _edit_form(window, _shown_rows(window)[0])
    assert form.weekly_toggle.get_active()
    assert form.every_other_week_check.get_active()

    form.monthly_toggle.set_active(True)
    form.month_day_spin.set_value(31)
    _save(form)

    (template,) = app.session.recurring
    assert (template.month_day, template.weekdays) == (31, [])
    assert template.every_other_week_from is None
    assert _rows(window)[0].get_subtitle() == "Every month on day 31"


def test_an_every_other_week_template_keeps_its_week_through_the_form(
    window: RatureWindow, app: App
) -> None:
    app.add_recurring("swimming", [1, 3], Cadence.EVERY_OTHER_FROM_NEXT_WEEK)
    start = app.session.recurring[0].every_other_week_from
    form = _edit_form(window, _shown_rows(window)[0])
    assert form.next_week_toggle.get_active()

    _save(form)

    (template,) = app.session.recurring
    assert (template.weekdays, template.every_other_week_from) == ([1, 3], start)


def _least_width(form: RecurringForm) -> int:
    process_events()
    minimum, _natural, _, _ = form.get_child().measure(Gtk.Orientation.HORIZONTAL, -1)
    return minimum


def test_the_form_fits_a_window_360_wide(window: RatureWindow) -> None:
    # SPECIFICATION.md §3.7. With the French labels: longer than most, and
    # the ones that pushed Save and Sunday out of the window.
    form = _new_form(window)
    form.weekly_toggle.set_label("Jours de la semaine")
    form.monthly_toggle.set_label("Chaque mois")
    form.this_week_toggle.set_label("Cette semaine")
    form.next_week_toggle.set_label("Semaine prochaine")
    form.save_button.set_label("Enregistrer")
    form.cancel_button.set_label("Annuler")
    names = ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."]
    for toggle, name in zip(form._day_toggles, names, strict=True):
        toggle.set_label(name)
    form.every_other_week_check.set_active(True)

    assert _least_width(form) <= 360

    form.monthly_toggle.set_active(True)

    assert _least_width(form) <= 360
