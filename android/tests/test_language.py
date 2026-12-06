# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The interface takes the phone's first language (SPECIFICATION.md §2.10)."""

import locale
import os
from datetime import date
from gettext import gettext as _
from pathlib import Path

import pytest

import stage
from rature.core.dates import long_date
from rature_android.language import device_language, use_language

THURSDAY = date(2026, 10, 29)


@pytest.fixture(scope="module")
def locale_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The catalogues as the APK holds them."""
    target = tmp_path_factory.mktemp("staged")
    stage.stage(target=target)
    return target / "locale"


def _no_such_locale(_category: int, _name: str) -> str:
    raise locale.Error("unsupported locale setting")


def _any_locale(_category: int, name: str) -> str:
    return name


@pytest.mark.parametrize(
    ("locales", "expected"),
    [
        ([("fr", "FR")], "fr_FR"),
        ([("fr", None)], "fr"),
        ([("pt", "BR"), ("fr", "FR")], "pt_BR"),
        ([("en", "US"), ("fr", "FR")], "en_US"),
        ([], None),
        ([("und", None)], None),
        ([("", None)], None),
    ],
)
def test_the_first_locale_of_the_device_names_the_language(
    locales: list[tuple[str, str | None]], expected: str | None
) -> None:
    assert device_language(locales) == expected


def test_the_texts_come_from_the_catalogue_of_that_language(locale_dir: Path) -> None:
    use_language("fr_FR", locale_dir=locale_dir, setlocale=_no_such_locale)

    assert _("The list is empty.") == "La liste est vide."
    assert _("Try Again") == "Réessayer"


def test_a_language_without_a_catalogue_keeps_the_english_texts(
    locale_dir: Path,
) -> None:
    use_language("en_US", locale_dir=locale_dir)

    assert _("The list is empty.") == "The list is empty."


def test_without_a_language_the_environment_decides(
    locale_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LANGUAGE", "es")

    use_language(None, locale_dir=locale_dir, setlocale=_no_such_locale)

    assert os.environ["LANGUAGE"] == "es"
    assert _("Try Again") == "Reintentar"


def test_dates_keep_the_source_pattern_when_the_names_stay_english(
    locale_dir: Path,
) -> None:
    # Android has no Spanish day names to give: the Spanish pattern over
    # English names would read "Thursday, 29 de October" (§3.8).
    use_language("es_ES", locale_dir=locale_dir, setlocale=_no_such_locale)

    assert long_date(THURSDAY) == "Thursday 29 October"


def test_dates_take_the_pattern_of_the_catalogue_when_the_names_follow(
    locale_dir: Path,
) -> None:
    # The fake setlocale accepts the locale without moving LC_TIME, so the
    # names stay English here: the pattern alone shows the catalogue.
    use_language("es_ES", locale_dir=locale_dir, setlocale=_any_locale)

    assert long_date(THURSDAY) == "Thursday, 29 de October"
