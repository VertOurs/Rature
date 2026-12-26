# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The interface language: the phone's, from the desktop's catalogues.

SPECIFICATION.md §2.10, "Langue": same gettext domain and same catalogues
as the desktop. The desktop's launcher reads the language from the
environment; a phone has none to read, so the view passes the first
language of the device.
"""

from __future__ import annotations

import gettext
import locale
import os
from typing import TYPE_CHECKING

from rature.core.dates import use_catalogue_format
from rature.i18n import align_time_locale

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence
    from pathlib import Path

DOMAIN = "rature"

# What Flet reports for a locale without a language.
_UNDEFINED = "und"


def device_language(locales: Sequence[tuple[str, str | None]]) -> str | None:
    """The first language of the phone, as gettext names it.

    ``locales`` are the device's (language code, country code) pairs, the
    preferred one first: ``fr_FR``, ``fr`` without a country, None when
    the device names no language.
    """
    if not locales:
        return None
    language_code, country_code = locales[0]
    if not language_code or language_code == _UNDEFINED:
        return None
    return f"{language_code}_{country_code}" if country_code else language_code


def use_language(
    preferred: str | None,
    *,
    locale_dir: Path,
    setlocale: Callable[[int, str], str] = locale.setlocale,
) -> None:
    """Translate into ``preferred``, the first language of the phone.

    Only the first: the interface is written in English, so a phone set
    to English then French must stay in English, and gettext would skip
    to French for want of an English catalogue. None leaves the language
    to the environment, as on the desktop.

    Dates follow as on the desktop (§3.8): the catalogue's pattern only
    where the system gives the day and month names in that language.
    """
    if preferred is not None:
        os.environ["LANGUAGE"] = preferred
    gettext.bindtextdomain(DOMAIN, str(locale_dir))
    gettext.textdomain(DOMAIN)
    use_catalogue_format(
        enabled=align_time_locale(environ=os.environ, setlocale=setlocale) is not None
    )
