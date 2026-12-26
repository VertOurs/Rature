# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The long-form date takes its pattern from the catalogue (SPECIFICATION.md §3.8).

The expected texts written with strftime's "%-d" are deliberate: on the
desktop's C library that code gives the text Rature showed before the
portable patterns (docs/adr/0011-android-companion.md), so these tests
prove the desktop shows the same date.
"""

import locale
from collections.abc import Iterator
from datetime import date, timedelta

import pytest

from rature.core import dates
from rature.core.dates import long_date


@pytest.fixture(autouse=True)
def c_time_locale() -> Iterator[None]:
    # The expected names below are English: pin LC_TIME to C, so a test or
    # plugin that ran setlocale(LC_ALL, "") earlier cannot turn them French.
    previous = locale.setlocale(locale.LC_TIME)
    locale.setlocale(locale.LC_TIME, "C")
    yield
    locale.setlocale(locale.LC_TIME, previous)


def test_without_a_catalogue_the_format_is_weekday_day_month() -> None:
    assert long_date(date(2026, 10, 29)) == date(2026, 10, 29).strftime("%A %-d %B")


def test_a_translated_format_reorders_the_parts_and_adds_words(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The Spanish catalogue's format. The C locale keeps the names in
    # English, which is enough to see the catalogue's order and words.
    monkeypatch.setattr(dates, "_", lambda message: "{weekday}, {day} de {month}")
    assert long_date(date(2026, 10, 29)) == "Thursday, 29 de October"
    assert long_date(date(2026, 11, 5)) == "Thursday, 5 de November"


def test_a_single_digit_day_drops_its_leading_zero(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The French catalogue's format: "jeudi 5 novembre", not "jeudi 05".
    monkeypatch.setattr(dates, "_", lambda message: "{weekday} {day} {month}")
    assert long_date(date(2026, 11, 5)) == "Thursday 5 November"
    assert long_date(date(2026, 10, 29)) == "Thursday 29 October"


def test_without_a_matching_time_locale_the_source_format_is_kept(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # A Spanish catalogue over English names would read "Thursday, 29 de
    # October": the launcher turns the catalogue format off instead.
    monkeypatch.setattr(dates, "_", lambda message: "{weekday}, {day} de {month}")
    monkeypatch.setattr(dates, "_use_catalogue", True)
    dates.use_catalogue_format(enabled=False)
    assert long_date(date(2026, 10, 29)) == date(2026, 10, 29).strftime("%A %-d %B")
    dates.use_catalogue_format(enabled=True)
    assert long_date(date(2026, 10, 29)) == "Thursday, 29 de October"


def test_the_date_with_year_drops_the_weekday_and_the_leading_zero() -> None:
    assert dates.date_with_year(date(2026, 11, 5)) == "5 November 2026"


def test_the_date_with_year_follows_the_catalogue_or_falls_back(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(dates, "_", lambda message: "{day} de {month} de {year}")
    monkeypatch.setattr(dates, "_use_catalogue", True)
    assert dates.date_with_year(date(2026, 10, 5)) == "5 de October de 2026"
    dates.use_catalogue_format(enabled=False)
    assert dates.date_with_year(date(2026, 10, 5)) == "5 October 2026"


# Every day of two years, one of them a leap year: single-digit days,
# every weekday and every month.
_TWO_YEARS = [date(2027, 1, 1) + timedelta(days=offset) for offset in range(731)]


def test_the_source_patterns_give_the_text_the_earlier_formats_gave() -> None:
    # Each catalogue's own patterns: tests/static/test_translations.py.
    other_year = date(2026, 12, 7)
    for day in _TWO_YEARS:
        assert long_date(day) == day.strftime("%A %-d %B")
        assert dates.date_with_year(day) == day.strftime("%-d %B %Y")
        assert dates.short_date(day, today=day) == day.strftime("%b %-d")
        assert dates.short_date(day, today=other_year) == day.strftime("%b %-d, %Y")


def test_a_pattern_part_named_twice_or_unknown_never_raises(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # A catalogue is data: a mistake in one must not stop the Day view.
    monkeypatch.setattr(dates, "_use_catalogue", True)
    monkeypatch.setattr(dates, "_", lambda message: "{day} {day} {era} {0} {")
    assert long_date(date(2026, 11, 5)) == "5 5 {era} {0} {"


# The short date of a scheduled reserve item (SPECIFICATION.md §3.3).


def test_a_short_date_has_no_year_within_the_reference_year() -> None:
    today = date(2026, 12, 7)
    assert dates.short_date(date(2026, 12, 23), today=today) == "Dec 23"
    assert dates.short_date(date(2026, 12, 8), today=today) == "Dec 8"


def test_a_short_date_in_another_year_shows_it() -> None:
    assert dates.short_date(date(2027, 1, 5), today=date(2026, 12, 7)) == "Jan 5, 2027"


_DAY_FIRST = {
    "{short_month} {day}": "{day} {short_month}",
    "{short_month} {day}, {year}": "{day} {short_month} {year}",
}


def test_a_translated_short_date_follows_the_catalogue(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(dates, "_", _DAY_FIRST.__getitem__)
    today = date(2026, 12, 7)
    assert dates.short_date(date(2026, 12, 23), today=today) == "23 Dec"
    assert dates.short_date(date(2027, 1, 5), today=today) == "5 Jan 2027"


def test_without_a_time_locale_the_short_date_keeps_the_source_format(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(dates, "_", _DAY_FIRST.__getitem__)
    monkeypatch.setattr(dates, "_use_catalogue", False)
    today = date(2026, 12, 7)
    assert dates.short_date(date(2026, 12, 23), today=today) == "Dec 23"
    assert dates.short_date(date(2027, 1, 5), today=today) == "Jan 5, 2027"
