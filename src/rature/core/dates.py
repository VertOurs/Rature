# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs

"""Displayed dates (SPECIFICATION.md §3.8): the long form of the Day view
and Archives titles, the Statistics Day column and the clipboard copy,
and the Archives sidebar's date with its year.

No gi: gettext and strftime only. strftime supplies the weekday and month
names from LC_TIME; the pattern itself comes from the catalogue, since
word order and connecting words ("jueves, 29 de octubre") differ by
language.
"""

from __future__ import annotations

from gettext import gettext as _
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import date

# The catalogue's pattern only reads right when strftime's names are in the
# same language. Without a matching locale installed (common in a Flatpak,
# which ships the system's languages only), "{weekday}, {day} de {month}"
# would wrap English names: "Thursday, 29 de October". The source pattern
# has no connecting words, so it stays in one language whatever LC_TIME is.
_use_catalogue = True


def use_catalogue_format(*, enabled: bool) -> None:
    """Whether dates take their pattern from the catalogue.

    The launcher passes whether LC_TIME could follow the interface
    language (rature.i18n.align_time_locale).
    """
    global _use_catalogue
    _use_catalogue = enabled


def _fill(pattern: str, day: date) -> str:
    """The pattern with each named part replaced by day's.

    The day of the month is written here, not by strftime: its code for a
    number without a leading zero is an extension outside the C and POSIX
    standards, which no other system has to know
    (docs/adr/0011-android-companion.md).
    """
    return (
        pattern.replace("{weekday}", day.strftime("%A"))
        .replace("{day}", str(day.day))
        .replace("{month}", day.strftime("%B"))
        .replace("{year}", day.strftime("%Y"))
    )


def long_date(day: date) -> str:
    """The date with its weekday, in the interface language's own order."""
    if not _use_catalogue:
        return _fill("{weekday} {day} {month}", day)
    # Translators: the pattern of a long date with its weekday, e.g.
    # "Thursday 5 November". {weekday} is the name of the day, {day} the
    # day of the month without a leading zero, {month} the name of the
    # month; the names come out in your language. Reorder them and add
    # words as your language needs. Do not translate the names in braces.
    return _fill(_("{weekday} {day} {month}"), day)


def date_with_year(day: date) -> str:
    """The date with its year and no weekday, for the Archives sidebar."""
    if not _use_catalogue:
        return _fill("{day} {month} {year}", day)
    # Translators: the pattern of a date with its year, e.g.
    # "5 November 2026", in the Archives sidebar. {day} is the day of the
    # month without a leading zero, {month} the name of the month, {year}
    # the year. Reorder them and add words as your language needs. Do not
    # translate the names in braces.
    return _fill(_("{day} {month} {year}"), day)
