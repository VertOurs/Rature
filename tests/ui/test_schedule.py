# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""Scheduling a reserve item, through its real widgets (SPECIFICATION.md §3.3).

The row's date and menu, the calendar dialog, and the read-only rows of
the Tomorrow view (§3.16). The clock of the tests is 24 August 2026.
"""

from datetime import date, datetime, timedelta

import pytest
from gi.repository import GLib
from ui_helpers import process_events, type_into

from rature.core import storage
from rature.core.app import App
from rature.ui import list_helpers
from rature.ui.reserve_row import ReserveRow
from rature.ui.schedule_dialog import ScheduleDialog
from rature.ui.tomorrow_recurring_row import TomorrowRecurringRow
from rature.ui.window import RatureWindow

TODAY = date(2026, 8, 24)
TOMORROW = date(2026, 8, 25)
LATER = date(2026, 9, 3)


def _rows(window: RatureWindow) -> list[ReserveRow]:
    return list(list_helpers.rows(window.reserve_view.item_list))


def _add(window: RatureWindow, *texts: str) -> None:
    window.activate_action("win.view-reserve")
    for text in texts:
        type_into(window.reserve_view.entry, text)


def _open_dialog(window: RatureWindow, row: ReserveRow) -> ScheduleDialog:
    row.schedule_button.emit("clicked")
    process_events()
    dialog = window.get_visible_dialog()
    assert isinstance(dialog, ScheduleDialog)
    return dialog


def _pick(dialog: ScheduleDialog, day: date) -> None:
    moment = GLib.DateTime.new_local(day.year, day.month, day.day, 0, 0, 0)
    (getattr(dialog.calendar, "set_date", None) or dialog.calendar.select_day)(moment)
    process_events()


def _closes(dialog: ScheduleDialog, monkeypatch: pytest.MonkeyPatch) -> list[bool]:
    """Spy on close: broadway has no frame clock to finish the animation."""
    closed: list[bool] = []
    monkeypatch.setattr(dialog, "close", lambda: closed.append(True))
    return closed


def _tomorrow_texts(window: RatureWindow) -> list[str]:
    rows = list_helpers.rows(window.tomorrow_view.recurring_list)
    return [row.text_label.get_label() for row in rows]


def test_an_item_without_a_date_shows_none_and_offers_to_schedule(
    window: RatureWindow,
) -> None:
    _add(window, "call the dentist")
    row = _rows(window)[0]

    assert row.date_label.get_label() == ""
    assert row.schedule_button.get_label() == "Schedule…"
    assert not row.remove_date_button.get_visible()


def test_the_dialog_opens_on_the_day_after_the_reference_date(
    window: RatureWindow,
) -> None:
    _add(window, "call the dentist")

    dialog = _open_dialog(window, _rows(window)[0])

    assert dialog.selected_day() == TOMORROW
    assert dialog.schedule_button.get_sensitive()


def test_schedule_is_insensitive_on_the_reference_date_and_before(
    window: RatureWindow, app: App
) -> None:
    _add(window, "call the dentist")
    dialog = _open_dialog(window, _rows(window)[0])

    _pick(dialog, TODAY)
    assert not dialog.schedule_button.get_sensitive()
    _pick(dialog, date(2026, 8, 1))
    assert not dialog.schedule_button.get_sensitive()
    _pick(dialog, LATER)
    assert dialog.schedule_button.get_sensitive()
    assert app.session.reserve[0].scheduled is None


@pytest.mark.parametrize(
    "signal", ["next-month", "prev-month", "next-year", "prev-year"]
)
def test_a_month_or_year_changed_from_the_header_is_checked_too(
    window: RatureWindow, monkeypatch: pytest.MonkeyPatch, signal: str
) -> None:
    _add(window, "call the dentist")
    dialog = _open_dialog(window, _rows(window)[0])
    assert dialog.schedule_button.get_sensitive()

    # The calendar's own arrows move the selection without "day-selected":
    # here the selection lands in the past, and only their signal says so.
    monkeypatch.setattr(dialog, "selected_day", lambda: date(2026, 7, 25))
    dialog.calendar.emit(signal)

    assert not dialog.schedule_button.get_sensitive()


def test_scheduling_dates_the_item_and_shows_the_date_on_its_row(
    window: RatureWindow, app: App, monkeypatch: pytest.MonkeyPatch
) -> None:
    _add(window, "sort the photos", "call the dentist")
    dialog = _open_dialog(window, _rows(window)[1])
    closed = _closes(dialog, monkeypatch)
    _pick(dialog, LATER)

    dialog.schedule_button.emit("clicked")
    process_events()

    assert closed == [True]
    assert app.session.reserve[1].scheduled == LATER
    # The reserve keeps its order: a date sorts nothing.
    assert [row.item.text for row in _rows(window)] == [
        "sort the photos",
        "call the dentist",
    ]
    row = _rows(window)[1]
    assert row.date_label.get_label() == "· " + LATER.strftime("%b %-d")
    assert row.text_label.get_label() == "call the dentist"
    assert _rows(window)[0].date_label.get_label() == ""


def test_cancel_closes_and_changes_nothing(
    window: RatureWindow, app: App, monkeypatch: pytest.MonkeyPatch
) -> None:
    _add(window, "call the dentist")
    dialog = _open_dialog(window, _rows(window)[0])
    closed = _closes(dialog, monkeypatch)
    _pick(dialog, LATER)

    dialog.cancel_button.emit("clicked")
    process_events()

    assert closed == [True]
    assert app.session.reserve[0].scheduled is None
    assert _rows(window)[0].date_label.get_label() == ""


def test_a_dated_item_offers_to_change_or_remove_its_date(
    window: RatureWindow, app: App
) -> None:
    _add(window, "call the dentist")
    app.schedule_reserve(app.session.reserve[0].id, LATER)
    window.reserve_view.refresh()
    row = _rows(window)[0]

    assert row.schedule_button.get_label() == "Change date…"
    assert row.remove_date_button.get_visible()

    dialog = _open_dialog(window, row)
    assert dialog.selected_day() == LATER
    _pick(dialog, date(2026, 9, 10))
    dialog.schedule_button.emit("clicked")
    process_events()

    assert app.session.reserve[0].scheduled == date(2026, 9, 10)
    assert _rows(window)[0].date_label.get_label() == "· Sep 10"


def test_remove_date_takes_the_date_off_without_asking(
    window: RatureWindow, app: App
) -> None:
    _add(window, "call the dentist")
    app.schedule_reserve(app.session.reserve[0].id, LATER)
    window.reserve_view.refresh()

    _rows(window)[0].remove_date_button.emit("clicked")
    process_events()

    assert app.session.reserve[0].scheduled is None
    row = _rows(window)[0]
    assert row.date_label.get_label() == ""
    assert row.schedule_button.get_label() == "Schedule…"


def test_a_failed_write_keeps_the_dialog_open_behind_the_banner(
    window: RatureWindow, monkeypatch: pytest.MonkeyPatch
) -> None:
    _add(window, "call the dentist")
    dialog = _open_dialog(window, _rows(window)[0])
    closed = _closes(dialog, monkeypatch)
    _pick(dialog, LATER)

    def refuse(*_args: object, **_kwargs: object) -> str:
        raise OSError("disk full")

    monkeypatch.setattr(storage, "save", refuse)
    dialog.schedule_button.emit("clicked")
    process_events()

    assert closed == []
    assert window.day_view.banner.get_revealed()
    assert window.day_view.banner.get_title() == "Changes could not be saved to disk."


def test_a_date_already_reached_opens_the_dialog_on_the_first_day(
    window: RatureWindow, app: App
) -> None:
    # An item that came through a merge after its date (§2.5): set here
    # straight on the model, since no gesture can date an item in the past.
    _add(window, "call the dentist")
    app.session.reserve[0].scheduled = TODAY
    window.reserve_view.refresh()
    row = _rows(window)[0]
    assert row.schedule_button.get_label() == "Change date…"

    dialog = _open_dialog(window, row)

    assert dialog.selected_day() == TOMORROW
    assert dialog.schedule_button.get_sensitive()


def test_a_day_that_rolled_over_under_the_dialog_is_checked_at_the_click(
    window: RatureWindow,
    app: App,
    now: list[datetime],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _add(window, "call the dentist")
    dialog = _open_dialog(window, _rows(window)[0])
    closed = _closes(dialog, monkeypatch)
    assert dialog.selected_day() == TOMORROW

    # The next day starts while the dialog is open: its selection is now
    # the reference date, which core refuses.
    now[0] += timedelta(days=1)
    dialog.schedule_button.emit("clicked")
    process_events()

    assert closed == []
    assert not dialog.schedule_button.get_sensitive()
    assert app.session.reserve[0].scheduled is None


def test_scheduling_is_allowed_on_a_frozen_day(window: RatureWindow, app: App) -> None:
    _add(window, "call the dentist")
    app.lock()
    window.reserve_view.refresh()
    dialog = _open_dialog(window, _rows(window)[0])

    dialog.schedule_button.emit("clicked")
    process_events()

    assert app.session.reserve[0].scheduled == TOMORROW
    _rows(window)[0].remove_date_button.emit("clicked")
    process_events()
    assert app.session.reserve[0].scheduled is None


def test_renaming_a_dated_item_hides_the_date_with_the_text(
    window: RatureWindow, app: App
) -> None:
    _add(window, "call the dentist")
    app.schedule_reserve(app.session.reserve[0].id, LATER)
    window.reserve_view.refresh()
    row = _rows(window)[0]
    assert row.date_label.get_visible()

    row.rename_button.emit("clicked")
    process_events()

    # The entry takes the whole width, as on a row without a date.
    assert not row.text_label.get_visible()
    assert not row.date_label.get_visible()
    type_into(row.rename_entry, "call the dentist at nine")
    assert app.session.reserve[0].text == "call the dentist at nine"
    assert app.session.reserve[0].scheduled == LATER


def test_a_date_in_another_year_shows_its_year(window: RatureWindow, app: App) -> None:
    _add(window, "renew the passport")
    app.schedule_reserve(app.session.reserve[0].id, date(2027, 1, 5))
    window.reserve_view.refresh()

    assert _rows(window)[0].date_label.get_label() == "· Jan 5, 2027"


def test_a_dated_item_can_still_be_sent_to_the_day(
    window: RatureWindow, app: App
) -> None:
    _add(window, "call the dentist")
    app.schedule_reserve(app.session.reserve[0].id, LATER)
    window.reserve_view.refresh()

    _rows(window)[0].send_button.emit("clicked")
    process_events()

    assert [task.text for task in app.session.day.tasks] == ["call the dentist"]
    assert app.session.reserve == []


def test_tomorrow_lists_the_items_scheduled_for_tomorrow_read_only(
    window: RatureWindow, app: App
) -> None:
    _add(window, "sort the photos", "call the dentist", "book the train", "x")
    reserve = app.session.reserve
    # Scheduled in another order than the reserve's.
    app.schedule_reserve(reserve[3].id, TOMORROW)
    app.schedule_reserve(reserve[1].id, TOMORROW)
    app.schedule_reserve(reserve[2].id, LATER)
    app.add_recurring("water the plants", [TOMORROW.weekday()])
    window.tomorrow_view.refresh()

    # After the recurring tasks, in reserve order; the later date is absent.
    assert _tomorrow_texts(window) == ["water the plants", "call the dentist", "x"]
    assert window.tomorrow_view.stack.get_visible_child_name() == "tasks"
    row = list(list_helpers.rows(window.tomorrow_view.recurring_list))[1]
    assert isinstance(row, TomorrowRecurringRow)
    assert not row.get_activatable()
    # Still in the reserve, with its date: Tomorrow only announces it.
    assert reserve[1].scheduled == TOMORROW


def test_a_scheduled_item_alone_keeps_tomorrow_from_reading_as_empty(
    window: RatureWindow, app: App
) -> None:
    _add(window, "call the dentist")
    assert window.tomorrow_view.stack.get_visible_child_name() == "empty"

    app.schedule_reserve(app.session.reserve[0].id, TOMORROW)
    window.tomorrow_view.refresh()

    assert window.tomorrow_view.stack.get_visible_child_name() == "tasks"
    assert window.tomorrow_view.recurring_list.get_visible()
    assert not window.tomorrow_view.prepared_list.get_visible()
