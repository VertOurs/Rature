# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs

"""Displayed dates (SPECIFICATION.md §3.8): the long form of the Day view
and Archives titles, the Statistics Day column and the clipboard copy,
the Archives sidebar's date with its year, and the short date of a
scheduled reserve item.

No gi: gettext and strftime only. strftime supplies the weekday and month
names from LC_TIME; the format itself comes from the catalogue, since
word order and connecting words ("jueves, 29 de octubre") differ by
language.
"""

from __future__ import annotations

from gettext import gettext as _
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import date

# The catalogue's format only reads right when strftime's names are in the
# same language. Without a matching locale installed (common in a Flatpak,
# which ships the system's languages only), "%A, %-d de %B" would wrap
# English names: "Thursday, 29 de October". The source format has no
# connecting words, so it stays in one language whatever LC_TIME is.
_use_catalogue = True


def use_catalogue_format(*, enabled: bool) -> None:
    """Whether dates take their format from the catalogue.

    The launcher passes whether LC_TIME could follow the interface
    language (rature.i18n.align_time_locale).
    """
    global _use_catalogue
    _use_catalogue = enabled


def long_date(day: date) -> str:
    """The date with its weekday, in the interface language's own order."""
    # Translators: a strftime format for a long date with its weekday,
    # e.g. "Thursday 5 November". %A is the weekday, %-d the day of the
    # month without a leading zero, %B the month; the names come out in
    # your language. Reorder them and add words as your language needs.
    # Do not translate the codes themselves.
    return day.strftime(_("%A %-d %B") if _use_catalogue else "%A %-d %B")


def date_with_year(day: date) -> str:
    """The date with its year and no weekday, for the Archives sidebar."""
    # Translators: a strftime format for a date with its year, e.g.
    # "5 November 2026", in the Archives sidebar. %-d is the day of the
    # month without a leading zero, %B the month, %Y the year. Reorder
    # them and add words as your language needs. Do not translate the
    # codes themselves.
    return day.strftime(_("%-d %B %Y") if _use_catalogue else "%-d %B %Y")


def short_date(day: date, *, today: date) -> str:
    """The date a reserve item is scheduled for, on its row (§3.3).

    Short, with its year only when it is not ``today``'s: "Dec 23" reads
    wrong for a date more than a year away.
    """
    if day.year == today.year:
        # Translators: a strftime format for a short date without its
        # year, e.g. "Dec 23", next to a reserve item scheduled for that
        # day. %b is the abbreviated month, %-d the day of the month
        # without a leading zero. Reorder them and add words as your
        # language needs. Do not translate the codes themselves.
        return day.strftime(_("%b %-d") if _use_catalogue else "%b %-d")
    # Translators: the same short date with its year, e.g. "Jan 5, 2028",
    # for a reserve item scheduled in another year. %Y is the year. Do not
    # translate the codes themselves.
    return day.strftime(_("%b %-d, %Y") if _use_catalogue else "%b %-d, %Y")
