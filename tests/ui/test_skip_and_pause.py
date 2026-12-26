# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""Skipping a recurring task from Tomorrow, and pausing one from its form.

SPECIFICATION.md §3.16 and §3.4, through the real widgets. The clock of
the tests is Monday 24 August 2026: tomorrow is a Tuesday.
"""

from datetime import date, datetime, timedelta

import pytest
from gi.repository import Gtk
from ui_helpers import process_events

from rature.core import storage
from rature.core.app import App, Cadence
from rature.ui import list_helpers, weekdays
from rature.ui.recurring_form import RecurringForm
from rature.ui.recurring_row import RecurringRow
from rature.ui.tomorrow_recurring_row import TomorrowRecurringRow
from rature.ui.window import RatureWindow

TOMORROW = date(2026, 8, 25)
EVERY_DAY = list(range(7))


def _tomorrow_rows(window: RatureWindow) -> list[TomorrowRecurringRow]:
    window.tomorrow_view.refresh()
    return list(list_helpers.rows(window.tomorrow_view.recurring_list))


def _recurring_rows(window: RatureWindow) -> list[RecurringRow]:
    window.activate_action("win.view-recurring")
    window.recurring_view.refresh()
    process_events()
    return list(list_helpers.rows(window.recurring_view.item_list))


def _form(window: RatureWindow) -> RecurringForm:
    form = window.get_visible_dialog()
    assert isinstance(form, RecurringForm)
    return form


def _new_form(window: RatureWindow) -> RecurringForm:
    window.activate_action("win.view-recurring")
    window.recurring_view.add_button.emit("clicked")
    process_events()
    return _form(window)


def _edit_form(window: RatureWindow) -> RecurringForm:
    _recurring_rows(window)[0].edit_button.emit("clicked")
    process_events()
    return _form(window)


def _save(form: RecurringForm) -> None:
    form.save_button.emit("clicked")
    process_events()


# U3: skip a recurring task for tomorrow.


def test_a_recurring_task_due_tomorrow_can_be_skipped(
    window: RatureWindow, app: App
) -> None:
    app.add_recurring("water the plants", EVERY_DAY)
    (row,) = _tomorrow_rows(window)
    assert row.skip_button.get_visible()
    assert row.skip_button.get_label() == "Skip Tomorrow"
    assert not row.text_label.has_css_class("dim-label")

    row.skip_button.emit("clicked")
    process_events()

    template = app.session.recurring[0]
    assert template.skipped == [TOMORROW]
    # The row stays in its place, dimmed, with the way back.
    (row,) = list(list_helpers.rows(window.tomorrow_view.recurring_list))
    assert row.text_label.get_label() == "water the plants"
    assert row.text_label.has_css_class("dim-label")
    assert row.skip_button.get_label() == "Restore"


def test_restore_undoes_the_skip(window: RatureWindow, app: App) -> None:
    template = app.add_recurring("water the plants", EVERY_DAY)
    app.skip_tomorrow(template.id)
    (row,) = _tomorrow_rows(window)
    assert row.skip_button.get_label() == "Restore"

    row.skip_button.emit("clicked")
    process_events()

    assert app.session.recurring[0].skipped == []
    (row,) = list(list_helpers.rows(window.tomorrow_view.recurring_list))
    assert row.skip_button.get_label() == "Skip Tomorrow"
    assert not row.text_label.has_css_class("dim-label")


def test_only_the_row_skipped_changes(window: RatureWindow, app: App) -> None:
    app.add_recurring("water the plants", EVERY_DAY)
    app.add_recurring("weekly backup", [TOMORROW.weekday()])
    first, second = _tomorrow_rows(window)

    second.skip_button.emit("clicked")
    process_events()

    first, second = list(list_helpers.rows(window.tomorrow_view.recurring_list))
    assert first.skip_button.get_label() == "Skip Tomorrow"
    assert second.skip_button.get_label() == "Restore"
    assert [t.skipped for t in app.session.recurring] == [[], [TOMORROW]]


def test_a_skipped_task_is_not_in_the_day_that_opens_and_comes_back_after(
    window: RatureWindow, app: App, now: list[datetime]
) -> None:
    app.add_recurring("water the plants", EVERY_DAY)
    _tomorrow_rows(window)[0].skip_button.emit("clicked")
    process_events()

    now[0] += timedelta(days=1)
    app.ensure_day()
    assert app.session.day.tasks == []
    # Nothing changed for the following times: listed again, not skipped.
    (row,) = _tomorrow_rows(window)
    assert row.skip_button.get_label() == "Skip Tomorrow"
    now[0] += timedelta(days=1)
    app.ensure_day()
    assert [task.text for task in app.session.day.tasks] == ["water the plants"]


def test_a_click_after_midnight_skips_the_day_the_row_announced(
    window: RatureWindow, app: App, now: list[datetime]
) -> None:
    app.add_recurring("water the plants", EVERY_DAY)
    (row,) = _tomorrow_rows(window)

    # The day changed, the tick of the rollover has not come yet.
    now[0] += timedelta(days=1)
    row.skip_button.emit("clicked")
    process_events()

    assert app.session.recurring[0].skipped == [TOMORROW]
    app.ensure_day()
    assert app.session.day.date == TOMORROW
    assert app.session.day.tasks == []


def test_a_click_after_midnight_restores_the_day_the_row_announced(
    window: RatureWindow, app: App, now: list[datetime]
) -> None:
    template = app.add_recurring("water the plants", EVERY_DAY)
    app.skip_tomorrow(template.id)
    (row,) = _tomorrow_rows(window)

    now[0] += timedelta(days=1)
    row.skip_button.emit("clicked")
    process_events()

    assert app.session.recurring[0].skipped == []
    app.ensure_day()
    assert [task.text for task in app.session.day.tasks] == ["water the plants"]


def test_a_skip_refused_on_fresh_data_shows_the_toast(
    window: RatureWindow, app: App, monkeypatch: pytest.MonkeyPatch
) -> None:
    toasts = []
    monkeypatch.setattr(
        window.toast_overlay,
        "add_toast",
        lambda toast: toasts.append(toast.get_title()),
    )
    template = app.add_recurring("water the plants", EVERY_DAY)
    (row,) = _tomorrow_rows(window)
    App.open(app.data_dir, clock=app.clock).delete_recurring(template.id)

    row.skip_button.emit("clicked")
    process_events()

    assert len(toasts) == 1
    assert list(list_helpers.rows(window.tomorrow_view.recurring_list)) == []


def test_a_scheduled_item_has_nothing_to_skip(window: RatureWindow, app: App) -> None:
    item = app.add_to_reserve("call the dentist")
    app.schedule_reserve(item.id, TOMORROW)

    (row,) = _tomorrow_rows(window)

    assert row.text_label.get_label() == "call the dentist"
    assert not row.skip_button.get_visible()


def test_a_skip_that_cannot_be_written_shows_the_banner(
    window: RatureWindow, app: App, monkeypatch: pytest.MonkeyPatch
) -> None:
    app.add_recurring("water the plants", EVERY_DAY)
    (row,) = _tomorrow_rows(window)

    def refuse(*_args: object, **_kwargs: object) -> str:
        raise OSError("disk full")

    monkeypatch.setattr(storage, "save", refuse)
    row.skip_button.emit("clicked")
    process_events()

    assert window.day_view.banner.get_revealed()


# U4: pause a recurring task.


def test_a_new_template_is_not_paused(window: RatureWindow, app: App) -> None:
    form = _new_form(window)
    assert not form.paused_switch.get_active()

    form.text_entry.set_text("choir")
    form._day_toggles[2].set_active(True)
    _save(form)

    assert not app.session.recurring[0].paused
    (row,) = _recurring_rows(window)
    assert not row.has_css_class("rature-paused")
    assert row.get_subtitle() == weekdays.subtitle([2])


def test_the_switch_is_named_and_leaves_save_alone(window: RatureWindow) -> None:
    form = _new_form(window)
    # The "Paused" label names the switch for screen readers.
    assert Gtk.test_accessible_has_relation(
        form.paused_switch, Gtk.AccessibleRelation.LABELLED_BY
    )
    assert not form.save_button.get_sensitive()
    form.paused_switch.set_active(True)
    assert not form.save_button.get_sensitive()

    form.text_entry.set_text("choir")
    form._day_toggles[2].set_active(True)
    assert form.save_button.get_sensitive()
    form.paused_switch.set_active(False)
    assert form.save_button.get_sensitive()


def test_a_template_can_be_created_paused(window: RatureWindow, app: App) -> None:
    form = _new_form(window)
    form.text_entry.set_text("choir")
    form._day_toggles[2].set_active(True)
    form.paused_switch.set_active(True)
    _save(form)

    assert app.session.recurring[0].paused


def test_pausing_dims_the_row_and_says_so_in_its_subtitle(
    window: RatureWindow, app: App
) -> None:
    app.add_recurring("choir", [2])
    form = _edit_form(window)
    assert not form.paused_switch.get_active()

    form.paused_switch.set_active(True)
    _save(form)

    assert app.session.recurring[0].paused
    (row,) = _recurring_rows(window)
    assert row.has_css_class("rature-paused")
    assert row.get_subtitle() == weekdays.subtitle([2]) + " · paused"


def test_a_paused_monthly_row_says_both(window: RatureWindow, app: App) -> None:
    app.add_recurring("pay the rent", [], Cadence.MONTHLY, month_day=5, paused=True)

    (row,) = _recurring_rows(window)

    assert row.get_subtitle() == "Every month on day 5 · paused"


def test_a_paused_template_is_not_listed_in_tomorrow(
    window: RatureWindow, app: App
) -> None:
    app.add_recurring("water the plants", EVERY_DAY)
    app.add_recurring("choir", EVERY_DAY, paused=True)

    rows = _tomorrow_rows(window)

    assert [row.text_label.get_label() for row in rows] == ["water the plants"]


def test_renaming_a_paused_template_keeps_it_paused(
    window: RatureWindow, app: App
) -> None:
    app.add_recurring("choir", [2], paused=True)
    form = _edit_form(window)
    assert form.paused_switch.get_active()

    form.text_entry.set_text("choir rehearsal")
    _save(form)

    template = app.session.recurring[0]
    assert (template.text, template.paused) == ("choir rehearsal", True)


def test_resuming_keeps_the_days_and_the_week(window: RatureWindow, app: App) -> None:
    app.add_recurring(
        "swimming", [1, 3], Cadence.EVERY_OTHER_FROM_NEXT_WEEK, paused=True
    )
    start = app.session.recurring[0].every_other_week_from
    form = _edit_form(window)

    form.paused_switch.set_active(False)
    _save(form)

    template = app.session.recurring[0]
    assert not template.paused
    assert (template.weekdays, template.every_other_week_from) == ([1, 3], start)
    (row,) = _recurring_rows(window)
    assert not row.has_css_class("rature-paused")
    assert not row.get_subtitle().endswith("paused")
