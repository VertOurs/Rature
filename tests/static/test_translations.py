# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The launcher's gettext wiring actually backs a module-level `_()`.

rature.in calls gettext.bindtextdomain and gettext.textdomain (not
locale's, not gettext.install), the pair CLAUDE.md §4 rule 2 requires
every module to rely on through `from gettext import gettext as _`.
This exercises that exact mechanism with a throwaway domain and a
compiled .mo, no GTK or Flatpak needed.
"""

import ast
import gettext
import os
import re
import subprocess
from datetime import date, timedelta
from gettext import gettext as _
from pathlib import Path

import pytest

from rature.core import dates

DOMAIN = "rature-test-fixture"
PO_DIR = Path(__file__).parents[2] / "po"


def test_bindtextdomain_and_textdomain_back_a_module_level_gettext(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    po = tmp_path / "fixture.po"
    po.write_text('msgid "Hello"\nmsgstr "Bonjour"\n', encoding="utf-8")
    mo_dir = tmp_path / "fr" / "LC_MESSAGES"
    mo_dir.mkdir(parents=True)
    subprocess.run(["msgfmt", str(po), "-o", str(mo_dir / f"{DOMAIN}.mo")], check=True)

    monkeypatch.setenv("LANGUAGE", "fr")
    gettext.bindtextdomain(DOMAIN, str(tmp_path))
    gettext.textdomain(DOMAIN)
    try:
        assert _("Hello") == "Bonjour"
    finally:
        gettext.textdomain("messages")


_LINGUAS = (PO_DIR / "LINGUAS").read_text().split()


@pytest.mark.parametrize("lang", _LINGUAS)
def test_catalogue_is_valid_and_fully_translated(lang: str) -> None:
    """Chantier 4's end criterion: msgfmt flags no untranslated string.

    Also runs msgfmt --check, so a %s that drifted between an English
    string and its translation fails here rather than at runtime.
    """
    result = subprocess.run(
        [
            "msgfmt",
            "--check",
            "--statistics",
            "-o",
            os.devnull,
            str(PO_DIR / f"{lang}.po"),
        ],
        capture_output=True,
        text=True,
        env={**os.environ, "LC_ALL": "C"},
    )
    assert result.returncode == 0, result.stderr
    # With LC_ALL=C the tally is English; a complete catalogue prints only
    # "N translated messages." with no "untranslated" or "fuzzy" clause.
    assert re.fullmatch(r"\d+ translated messages?\.\s*", result.stderr), result.stderr


# The date patterns the catalogues translate: every _() literal of
# core/dates.py, so a pattern added there is checked here with no edit.
_DATES_PY = Path(__file__).parents[2] / "src" / "rature" / "core" / "dates.py"
_DATE_FORMATS = sorted(
    node.args[0].value
    for node in ast.walk(ast.parse(_DATES_PY.read_text(encoding="utf-8")))
    if isinstance(node, ast.Call)
    and isinstance(node.func, ast.Name)
    and node.func.id == "_"
)
_PATTERN_PART = re.compile(r"\{[^}]*\}")


def test_core_dates_has_formats_to_check() -> None:
    assert _DATE_FORMATS, "no _() format found in core/dates.py"


@pytest.mark.parametrize("lang", _LINGUAS)
def test_translated_date_formats_keep_the_source_codes(
    lang: str, tmp_path: Path
) -> None:
    """Each translated pattern names the same parts as its source.

    So the date shows the same parts, and renders with no name left in
    braces and no strftime code: the patterns hold none
    (docs/adr/0011-android-companion.md).
    """
    mo = tmp_path / f"{lang}.mo"
    subprocess.run(["msgfmt", str(PO_DIR / f"{lang}.po"), "-o", str(mo)], check=True)
    with mo.open("rb") as handle:
        catalogue = gettext.GNUTranslations(handle)
    for source in _DATE_FORMATS:
        translated = catalogue.gettext(source)
        assert sorted(_PATTERN_PART.findall(translated)) == sorted(
            _PATTERN_PART.findall(source)
        ), (lang, source, translated)
        assert "%" not in translated, (lang, translated)
        rendered = dates._fill(translated, date(2026, 11, 5))
        assert "{" not in rendered and "}" not in rendered, (lang, rendered)
        assert "5" in rendered and "05" not in rendered, (lang, rendered)


# What each catalogue held when the patterns were strftime formats with
# "%-d" (docs/adr/0011-android-companion.md): the long date, the date
# with its year, then the short date without and with its year. On the
# desktop's C library they still give the text Rature showed then, which
# the patterns that replaced them must give too. Only the six languages of
# that day have a row: a language added later has no earlier text to keep,
# and a date translation changed on purpose drops its row.
_FORMATS_BEFORE = {
    "de": ("%A, %-d. %B", "%-d. %B %Y", "%-d. %b", "%-d. %b %Y"),
    "eo": ("%A, la %-d-a de %B", "la %-d-a de %B %Y", "%-d %b", "%-d %b %Y"),
    "es": ("%A, %-d de %B", "%-d de %B de %Y", "%-d %b", "%-d %b %Y"),
    "fr": ("%A %-d %B", "%-d %B %Y", "%-d %b", "%-d %b %Y"),
    "pt_BR": ("%A, %-d de %B", "%-d de %B de %Y", "%-d de %b", "%-d de %b de %Y"),
    "ru": ("%A, %-d %B", "%-d %B %Y", "%-d %b", "%-d %b %Y"),
}


@pytest.mark.parametrize("lang", sorted(_FORMATS_BEFORE))
def test_translated_date_patterns_give_the_text_the_earlier_formats_gave(
    lang: str, tmp_path: Path
) -> None:
    mo = tmp_path / f"{lang}.mo"
    subprocess.run(["msgfmt", str(PO_DIR / f"{lang}.po"), "-o", str(mo)], check=True)
    with mo.open("rb") as handle:
        catalogue = gettext.GNUTranslations(handle)
    patterns = [
        catalogue.gettext("{weekday} {day} {month}"),
        catalogue.gettext("{day} {month} {year}"),
        catalogue.gettext("{short_month} {day}"),
        catalogue.gettext("{short_month} {day}, {year}"),
    ]
    # Two years, one of them a leap year: every weekday, month and day.
    for offset in range(731):
        day = date(2027, 1, 1) + timedelta(days=offset)
        for pattern, before in zip(patterns, _FORMATS_BEFORE[lang], strict=True):
            assert dates._fill(pattern, day) == day.strftime(before)
