# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs

"""Monthly, skipped and paused templates (SPECIFICATION.md §2.5, docs/adr/0012).

A template is weekly or monthly; it can skip one date and be paused. The
rollover stays deterministic, and what a device holds back leaves a trace
for the task another device may have made.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta, timezone
from pathlib import Path
from uuid import UUID, uuid5

import pytest

from rature.core.app import App
from rature.core.merge import merge
from rature.core.models import RecurringItem, Trace, TraceList
from rature.core.recurrence import (
    Cadence,
    announced_for,
    cadence_on,
    due_on,
    follows_cadence,
    held_back_on,
    is_due,
    start_monday,
)
from rature.core.session import Day, Session
from rature.core.storage import Store, load

MONDAY = date(2026, 12, 7)
TUESDAY = date(2026, 12, 8)
WEDNESDAY = date(2026, 12, 9)
THURSDAY = date(2026, 12, 10)
MORNING = datetime(2026, 12, 7, 8, 0, tzinfo=UTC)
NOON = datetime(2026, 12, 7, 11, 0, tzinfo=UTC)
EVENING = datetime(2026, 12, 7, 20, 0, tzinfo=UTC)
EVERY_DAY = list(range(7))

# Copied from session.py on purpose, like the other derived identifiers.
NAMESPACE = UUID("8ada4776-5e56-4a74-a129-17dc8a144a57")


def _task_id(opening: date, template_id: str) -> str:
    return str(uuid5(NAMESPACE, f"{opening.isoformat()}:recurring:{template_id}"))


def _daily(at: datetime = MORNING) -> tuple[Session, str]:
    """A Monday with one template that applies every day."""
    session = Session(Day(date=MONDAY))
    template = session.add_recurring("water the plants", EVERY_DAY, now=at)
    return session, template.id


def _copy(session: Session) -> Session:
    return Store.from_dict(Store.from_session(session).to_dict()).into_session()


def _merged(first: Session, second: Session) -> Store:
    """The merge of two versions, the same whichever comes first, and stable."""
    one = merge(Store.from_session(first), Store.from_session(second)).store
    other = merge(Store.from_session(second), Store.from_session(first)).store
    assert one.to_dict() == other.to_dict()
    for version in (first, second):
        again = merge(one, Store.from_session(version)).store
        assert again.to_dict() == one.to_dict()
    return one


# The model: weekly or monthly, never both.


def test_a_monthly_template_has_a_day_of_the_month_and_no_weekday() -> None:
    rent = RecurringItem(text="pay the rent", weekdays=[], month_day=5)
    assert rent.to_dict()["month_day"] == 5
    assert rent.to_dict()["weekdays"] == []
    assert RecurringItem.from_dict(rent.to_dict()) == rent


@pytest.mark.parametrize(
    ("fields", "message"),
    [
        ({"weekdays": [0], "month_day": 5}, "weekly or monthly, never both"),
        ({"weekdays": [], "month_day": 0}, "month_day must be 1..31"),
        ({"weekdays": [], "month_day": 32}, "month_day must be 1..31"),
        ({"weekdays": []}, "weekdays must not be empty"),
        (
            {"weekdays": [], "month_day": 5, "every_other_week_from": MONDAY},
            "a monthly template has no active week",
        ),
    ],
)
def test_core_refuses_a_template_that_is_neither_or_both(
    fields: dict[str, object], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        RecurringItem(text="x", **fields)  # type: ignore[arg-type]


def test_a_file_cannot_bring_in_a_template_that_is_both() -> None:
    data = RecurringItem(text="x", weekdays=[0]).to_dict()
    with pytest.raises(ValueError, match="never both"):
        RecurringItem.from_dict({**data, "month_day": 5})


def test_the_skipped_dates_are_kept_sorted_and_without_duplicates() -> None:
    template = RecurringItem(
        text="x", weekdays=[0], skipped=[THURSDAY, TUESDAY, THURSDAY]
    )
    assert template.skipped == [TUESDAY, THURSDAY]
    assert template.to_dict()["skipped"] == ["2026-12-08", "2026-12-10"]
    data = {**template.to_dict(), "skipped": ["2026-12-10", "2026-12-08"]}
    assert RecurringItem.from_dict(data) == template


@pytest.mark.parametrize(
    ("key", "value", "error"),
    [
        ("month_day", "5", TypeError),
        ("month_day", True, TypeError),
        ("skipped", "2026-12-08", TypeError),
        ("skipped", [20261208], TypeError),
        ("skipped", ["tomorrow"], ValueError),
        ("paused", 0, TypeError),
    ],
)
def test_a_wrong_type_in_a_new_field_is_refused(
    key: str, value: object, error: type[Exception]
) -> None:
    data = RecurringItem(text="x", weekdays=[0]).to_dict()
    with pytest.raises(error):
        RecurringItem.from_dict({**data, key: value})


# The cadence.


@pytest.mark.parametrize(
    ("month_day", "day", "due"),
    [
        (5, date(2026, 12, 5), True),
        (5, date(2026, 12, 6), False),
        (31, date(2026, 12, 31), True),
        # A shorter month: its last day.
        (31, date(2026, 4, 30), True),
        (31, date(2026, 4, 29), False),
        (30, date(2026, 2, 28), True),
        (29, date(2028, 2, 29), True),  # a leap year
        (29, date(2028, 2, 28), False),
        (28, date(2026, 2, 28), True),
        (1, date(2026, 3, 1), True),
    ],
)
def test_a_monthly_template_is_due_on_its_day_or_the_last_of_a_shorter_month(
    month_day: int, day: date, *, due: bool
) -> None:
    template = RecurringItem(text="x", weekdays=[], month_day=month_day)
    assert follows_cadence(template, day) is due
    assert is_due(template, day) is due


def test_a_paused_template_is_never_due_and_a_skipped_one_not_that_day() -> None:
    paused = RecurringItem(text="x", weekdays=EVERY_DAY, paused=True)
    skipping = RecurringItem(text="y", weekdays=EVERY_DAY, skipped=[TUESDAY])
    plain = RecurringItem(text="z", weekdays=EVERY_DAY)
    templates = [paused, skipping, plain]

    assert due_on(TUESDAY, templates) == [plain]
    assert due_on(WEDNESDAY, templates) == [skipping, plain]
    assert held_back_on(TUESDAY, templates) == [paused, skipping]
    # Tomorrow lists the skipped one, where its skip is undone, never the paused.
    assert announced_for(TUESDAY, templates) == [skipping, plain]


def test_a_template_held_back_on_another_weekday_leaves_nothing() -> None:
    mondays = RecurringItem(text="x", weekdays=[0], paused=True)
    assert held_back_on(TUESDAY, [mondays]) == []


def test_the_interface_reads_a_monthly_cadence() -> None:
    rent = RecurringItem(text="pay the rent", weekdays=[], month_day=5)
    assert cadence_on(rent, MONDAY) is Cadence.MONTHLY
    assert start_monday(Cadence.MONTHLY, MONDAY) is None


# The gestures.


def test_adding_a_monthly_template_takes_its_day_and_no_weekday() -> None:
    session = Session(Day(date=MONDAY))

    rent = session.add_recurring(
        "pay the rent", [0, 3], cadence=Cadence.MONTHLY, month_day=5, now=NOON
    )

    assert (rent.month_day, rent.weekdays, rent.every_other_week_from) == (5, [], None)
    assert rent.modified == NOON


def test_a_monthly_template_needs_its_day() -> None:
    session = Session(Day(date=MONDAY))
    with pytest.raises(ValueError, match="needs its day of the month"):
        session.add_recurring("pay the rent", [], cadence=Cadence.MONTHLY, now=NOON)
    assert session.recurring == []


def test_a_weekly_template_ignores_a_day_of_the_month() -> None:
    session = Session(Day(date=MONDAY))
    template = session.add_recurring("x", [0], month_day=5, now=NOON)
    assert template.month_day is None


def test_a_template_can_be_created_paused() -> None:
    session = Session(Day(date=MONDAY))
    template = session.add_recurring("choir", [2], paused=True, now=NOON)
    assert template.paused


def test_a_weekly_template_becomes_monthly_and_drops_its_weekdays() -> None:
    session = Session(Day(date=MONDAY))
    template = session.add_recurring(
        "swimming",
        [1, 3],
        cadence=Cadence.EVERY_OTHER_FROM_THIS_WEEK,
        today=MONDAY,
        now=MORNING,
    )

    edited = session.edit_recurring(
        template.id, cadence=Cadence.MONTHLY, month_day=15, today=MONDAY, now=NOON
    )

    assert (edited.month_day, edited.weekdays) == (15, [])
    assert edited.every_other_week_from is None


def test_a_monthly_template_becomes_weekly_and_drops_its_day() -> None:
    session = Session(Day(date=MONDAY))
    rent = session.add_recurring(
        "pay the rent", [], cadence=Cadence.MONTHLY, month_day=5, now=MORNING
    )

    edited = session.edit_recurring(
        rent.id, weekdays=[4], cadence=Cadence.WEEKLY, today=MONDAY, now=NOON
    )

    assert (edited.month_day, edited.weekdays) == (None, [4])


def test_a_monthly_template_keeps_its_day_when_only_its_text_changes() -> None:
    session = Session(Day(date=MONDAY))
    rent = session.add_recurring(
        "pay the rent", [], cadence=Cadence.MONTHLY, month_day=5, now=MORNING
    )

    renamed = session.edit_recurring(rent.id, text="pay the landlord", now=NOON)
    same_cadence = session.edit_recurring(
        rent.id, cadence=Cadence.MONTHLY, today=MONDAY, now=NOON
    )

    assert renamed.month_day == 5
    assert same_cadence.month_day == 5


def test_a_weekly_template_cannot_become_monthly_without_a_day() -> None:
    session, template_id = _daily()
    with pytest.raises(ValueError, match="needs its day of the month"):
        session.edit_recurring(
            template_id, cadence=Cadence.MONTHLY, today=MONDAY, now=NOON
        )


def test_pausing_and_resuming_change_nothing_but_the_pause() -> None:
    session = Session(Day(date=MONDAY))
    template = session.add_recurring(
        "swimming",
        [1, 3],
        cadence=Cadence.EVERY_OTHER_FROM_NEXT_WEEK,
        today=MONDAY,
        now=MORNING,
    )
    start = template.every_other_week_from

    paused = session.edit_recurring(template.id, paused=True, now=NOON)
    assert paused.paused
    assert paused.modified == NOON
    # Weeks later, the parity has not moved (§2.7.7).
    resumed = session.edit_recurring(
        template.id, paused=False, now=NOON + timedelta(weeks=5)
    )

    assert not resumed.paused
    assert (resumed.weekdays, resumed.every_other_week_from) == ([1, 3], start)


def test_an_edit_keeps_the_pause_and_the_skipped_dates() -> None:
    session, template_id = _daily()
    session.edit_recurring(template_id, paused=True, now=NOON)
    session.skip_recurring(template_id, TUESDAY, today=MONDAY, now=NOON)

    renamed = session.edit_recurring(template_id, text="water the ferns", now=EVENING)

    assert renamed.paused
    assert renamed.skipped == [TUESDAY]


def test_skipping_adds_the_date_and_restoring_removes_it() -> None:
    session, template_id = _daily()

    session.skip_recurring(template_id, TUESDAY, today=MONDAY, now=NOON)
    template = session.recurring[0]
    assert template.skipped == [TUESDAY]
    assert template.modified == NOON

    session.restore_recurring(template_id, TUESDAY, now=EVENING)
    assert template.skipped == []
    assert template.modified == EVENING


@pytest.mark.parametrize("day", [MONDAY, date(2026, 12, 6)])
def test_only_a_later_day_can_be_skipped(day: date) -> None:
    session, template_id = _daily()
    with pytest.raises(ValueError, match="cannot skip that day"):
        session.skip_recurring(template_id, day, today=MONDAY, now=NOON)


def test_a_day_the_template_does_not_apply_on_cannot_be_skipped() -> None:
    session = Session(Day(date=MONDAY))
    thursdays = session.add_recurring("x", [3], now=MORNING)
    with pytest.raises(ValueError, match="cannot skip that day"):
        session.skip_recurring(thursdays.id, TUESDAY, today=MONDAY, now=NOON)


def test_a_day_is_skipped_once_and_restored_once() -> None:
    session, template_id = _daily()
    session.skip_recurring(template_id, TUESDAY, today=MONDAY, now=NOON)
    with pytest.raises(ValueError, match="cannot skip that day"):
        session.skip_recurring(template_id, TUESDAY, today=MONDAY, now=NOON)
    session.restore_recurring(template_id, TUESDAY, now=NOON)
    with pytest.raises(ValueError, match="does not skip that day"):
        session.restore_recurring(template_id, TUESDAY, now=NOON)


def test_an_unknown_template_cannot_be_skipped() -> None:
    session = Session(Day(date=MONDAY))
    with pytest.raises(KeyError):
        session.skip_recurring("gone", TUESDAY, today=MONDAY, now=NOON)
    with pytest.raises(KeyError):
        session.restore_recurring("gone", TUESDAY, now=NOON)


def test_tomorrow_lists_a_skipped_template_and_never_a_paused_one() -> None:
    session, daily = _daily()
    choir = session.add_recurring("choir", EVERY_DAY, paused=True, now=MORNING)
    session.skip_recurring(daily, TUESDAY, today=MONDAY, now=NOON)

    listed = session.recurring_due_tomorrow(MONDAY)

    assert [template.id for template in listed] == [daily]
    assert choir.id not in [template.id for template in listed]


# The rollover.


def test_a_monthly_template_is_injected_on_its_day_only() -> None:
    session = Session(Day(date=MONDAY))
    session.add_recurring(
        "pay the rent", [], cadence=Cadence.MONTHLY, month_day=9, now=MORNING
    )

    session.roll_over_to(TUESDAY)
    assert session.day.tasks == []
    session.roll_over_to(WEDNESDAY)
    assert [task.text for task in session.day.tasks] == ["pay the rent"]


def test_a_monthly_day_missed_while_rature_was_closed_is_not_caught_up() -> None:
    session = Session(Day(date=MONDAY))
    session.add_recurring(
        "pay the rent", [], cadence=Cadence.MONTHLY, month_day=8, now=MORNING
    )

    session.roll_over_to(THURSDAY)

    # Same rule as any template: only those of the date that opens (§2.5).
    assert session.day.tasks == []


def test_a_skipped_day_is_not_injected_and_the_next_one_is() -> None:
    session, template_id = _daily()
    session.skip_recurring(template_id, TUESDAY, today=MONDAY, now=NOON)

    session.roll_over_to(TUESDAY)
    assert session.day.tasks == []
    session.roll_over_to(WEDNESDAY)
    assert [task.text for task in session.day.tasks] == ["water the plants"]


def test_a_paused_template_is_not_injected_until_it_resumes() -> None:
    session, template_id = _daily()
    session.edit_recurring(template_id, paused=True, now=NOON)

    session.roll_over_to(TUESDAY)
    assert session.day.tasks == []
    session.edit_recurring(template_id, paused=False, now=EVENING)
    # Never a retroactive effect on the current day (§2.7.7).
    assert session.day.tasks == []
    session.roll_over_to(WEDNESDAY)
    assert [task.text for task in session.day.tasks] == ["water the plants"]


def test_the_rollover_drops_the_skips_before_the_day_that_opens() -> None:
    session, _template_id = _daily()
    template = session.recurring[0]
    template.skipped = [TUESDAY, WEDNESDAY, THURSDAY]
    modified = template.modified

    session.roll_over_to(WEDNESDAY)

    # Wednesday's own skip stays, for a device that rolls over later.
    assert template.skipped == [WEDNESDAY, THURSDAY]
    assert template.modified == modified


def test_two_devices_rolling_over_hold_the_same_templates_and_traces() -> None:
    first, template_id = _daily()
    first.skip_recurring(template_id, TUESDAY, today=MONDAY, now=NOON)
    first.add_recurring("choir", EVERY_DAY, paused=True, now=MORNING)
    second = _copy(first)

    first.roll_over_to(TUESDAY)
    second.roll_over_to(TUESDAY)

    assert Store.from_session(first).to_dict() == Store.from_session(second).to_dict()


def test_a_template_held_back_leaves_the_trace_of_the_task_it_did_not_make() -> None:
    session, daily = _daily()
    session.skip_recurring(daily, TUESDAY, today=MONDAY, now=NOON)
    choir = session.add_recurring("choir", EVERY_DAY, paused=True, now=EVENING)
    thursdays = session.add_recurring("x", [3], paused=True, now=EVENING)

    session.roll_over_to(TUESDAY)

    assert sorted(session.day.removed, key=lambda trace: trace.at) == [
        Trace(id=_task_id(TUESDAY, daily), list=TraceList.DAY, at=NOON),
        Trace(id=_task_id(TUESDAY, choir.id), list=TraceList.DAY, at=EVENING),
    ]
    assert _task_id(TUESDAY, thursdays.id) not in {t.id for t in session.day.removed}


def test_those_traces_become_no_trace_of_the_reserve_the_next_day() -> None:
    session, daily = _daily()
    session.edit_recurring(daily, paused=True, now=NOON)
    session.roll_over_to(TUESDAY)
    assert session.day.removed

    session.roll_over_to(WEDNESDAY)

    assert [trace for trace in session.removed if trace.list == "reserve"] == []


# Two devices: what one holds back reaches the other, both ways.


def test_a_pause_reaches_a_device_that_rolled_over_without_it() -> None:
    there, template_id = _daily()
    here = _copy(there)
    here.edit_recurring(template_id, paused=True, now=EVENING)
    here.roll_over_to(TUESDAY)
    there.roll_over_to(TUESDAY)  # injects from the older version
    assert len(there.day.tasks) == 1

    merged = _merged(here, there)

    assert merged.day.tasks == []
    assert merged.recurring[0].paused


def test_a_skip_reaches_a_device_that_rolled_over_without_it() -> None:
    there, template_id = _daily()
    here = _copy(there)
    here.skip_recurring(template_id, TUESDAY, today=MONDAY, now=EVENING)
    here.roll_over_to(TUESDAY)
    there.roll_over_to(TUESDAY)

    merged = _merged(here, there)

    assert merged.day.tasks == []
    assert merged.recurring[0].skipped == [TUESDAY]


def test_a_restored_skip_reaches_a_device_that_rolled_over_with_it() -> None:
    there, template_id = _daily()
    there.skip_recurring(template_id, TUESDAY, today=MONDAY, now=NOON)
    here = _copy(there)
    here.restore_recurring(template_id, TUESDAY, now=EVENING)
    here.roll_over_to(TUESDAY)  # injects: the skip is gone here
    there.roll_over_to(TUESDAY)  # holds back, and leaves its trace
    assert there.day.tasks == []

    merged = _merged(here, there)

    # A removal spreads as well as an addition: the task is there.
    assert [task.text for task in merged.day.tasks] == ["water the plants"]
    assert merged.recurring[0].skipped == []
    assert merged.day.removed == []


def test_the_end_of_a_pause_reaches_a_device_that_rolled_over_paused() -> None:
    there, template_id = _daily()
    there.edit_recurring(template_id, paused=True, now=NOON)
    here = _copy(there)
    here.edit_recurring(template_id, paused=False, now=EVENING)
    here.roll_over_to(TUESDAY)
    there.roll_over_to(TUESDAY)

    merged = _merged(here, there)

    assert [task.text for task in merged.day.tasks] == ["water the plants"]
    assert not merged.recurring[0].paused


def test_a_task_struck_after_the_pause_was_set_elsewhere_stays() -> None:
    there, template_id = _daily()
    here = _copy(there)
    here.edit_recurring(template_id, paused=True, now=EVENING)
    here.roll_over_to(TUESDAY)
    there.roll_over_to(TUESDAY)
    done_at = datetime(2026, 12, 8, 9, 0, tzinfo=UTC)
    there.strike(there.day.tasks[0].id, now=done_at)

    merged = _merged(here, there)

    assert [task.done for task in merged.day.tasks] == [True]


def test_the_skip_lists_of_two_versions_are_never_united() -> None:
    there, template_id = _daily()
    there.skip_recurring(template_id, TUESDAY, today=MONDAY, now=NOON)
    here = _copy(there)
    here.restore_recurring(template_id, TUESDAY, now=EVENING)

    merged = _merged(here, there)

    # The later version wins whole: the restored date does not come back.
    assert merged.recurring[0].skipped == []


def test_a_device_a_day_behind_rolls_over_and_agrees() -> None:
    here, template_id = _daily()
    here.skip_recurring(template_id, WEDNESDAY, today=TUESDAY, now=NOON)
    there = _copy(here)
    here.roll_over_to(WEDNESDAY)

    merged = _merged(here, there)

    assert merged.day.date == WEDNESDAY
    assert merged.day.tasks == []
    assert merged.recurring[0].skipped == [WEDNESDAY]


# App: tomorrow is the day after its reference date.

PARIS = timezone(timedelta(hours=1))


def _app(data_dir: Path) -> App:
    return App.open(data_dir, clock=lambda: datetime(2026, 12, 7, 10, 0, tzinfo=PARIS))


def test_app_skips_and_restores_the_day_after_the_reference_date(
    data_dir: Path,
) -> None:
    app = _app(data_dir)
    template = app.add_recurring("water the plants", EVERY_DAY)
    assert not app.skips_tomorrow(template)

    app.skip_tomorrow(template.id)
    stored = load(data_dir=data_dir).recurring[0]
    assert stored.skipped == [TUESDAY]
    assert app.skips_tomorrow(app.session.recurring[0])
    assert [item.id for item in app.recurring_due_tomorrow()] == [template.id]

    app.restore_tomorrow(template.id)
    assert load(data_dir=data_dir).recurring[0].skipped == []
    assert not app.skips_tomorrow(app.session.recurring[0])


def test_app_skips_the_day_a_row_announced_after_the_change_of_day(
    data_dir: Path,
) -> None:
    # The Tomorrow view gives back the day it announced: clicked between
    # midnight and the rollover, Skip still means that day.
    now = [datetime(2026, 12, 7, 23, 50, tzinfo=PARIS)]
    app = App.open(data_dir, clock=lambda: now[0])
    template = app.add_recurring("water the plants", EVERY_DAY)
    announced = app.tomorrow()
    assert announced == TUESDAY

    now[0] += timedelta(hours=5)
    app.skip_tomorrow(template.id, announced)

    assert load(data_dir=data_dir).recurring[0].skipped == [TUESDAY]
    app.ensure_day()
    assert app.session.day.date == TUESDAY
    assert app.session.day.tasks == []


def test_app_restores_the_day_a_row_announced_after_the_change_of_day(
    data_dir: Path,
) -> None:
    now = [datetime(2026, 12, 7, 23, 50, tzinfo=PARIS)]
    app = App.open(data_dir, clock=lambda: now[0])
    template = app.add_recurring("water the plants", EVERY_DAY)
    app.skip_tomorrow(template.id)
    announced = app.tomorrow()

    now[0] += timedelta(hours=5)
    app.restore_tomorrow(template.id, announced)

    assert load(data_dir=data_dir).recurring[0].skipped == []
    app.ensure_day()
    assert [task.text for task in app.session.day.tasks] == ["water the plants"]


def test_app_refuses_to_skip_a_day_the_rollover_opened(data_dir: Path) -> None:
    now = [datetime(2026, 12, 7, 23, 50, tzinfo=PARIS)]
    app = App.open(data_dir, clock=lambda: now[0])
    template = app.add_recurring("water the plants", EVERY_DAY)
    announced = app.tomorrow()
    now[0] += timedelta(hours=5)
    app.ensure_day()

    with pytest.raises(ValueError, match="cannot skip that day"):
        app.skip_tomorrow(template.id, announced)

    assert app.session.recurring[0].skipped == []
    assert [task.text for task in app.session.day.tasks] == ["water the plants"]


def test_app_adds_and_edits_a_monthly_and_a_paused_template(data_dir: Path) -> None:
    app = _app(data_dir)

    rent = app.add_recurring("pay the rent", [], Cadence.MONTHLY, month_day=8)
    choir = app.add_recurring("choir", [1], paused=True)

    assert app.cadence(rent) is Cadence.MONTHLY
    assert [item.id for item in app.recurring_due_tomorrow()] == [rent.id]
    stored = load(data_dir=data_dir).recurring
    assert (stored[0].month_day, stored[1].paused) == (8, True)

    app.edit_recurring(choir.id, paused=False)
    app.edit_recurring(rent.id, cadence=Cadence.MONTHLY, month_day=20)
    stored = load(data_dir=data_dir).recurring
    assert (stored[0].month_day, stored[1].paused) == (20, False)
    assert [item.id for item in app.recurring_due_tomorrow()] == [choir.id]
