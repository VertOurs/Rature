# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""Fixtures shared by the companion's tests."""

import gettext
import locale
from collections.abc import Iterator
from pathlib import Path

import pytest

from rature.core import dates
from rature_android import settings
from rature_android.companion import Companion
from support import MONDAY, on, other_device


@pytest.fixture(autouse=True)
def no_real_home(
    tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch
) -> Path:
    """The XDG folders of whoever runs the tests are never touched.

    The companion names its own folders; a test that forgot one would
    otherwise write to the real ~/.local.
    """
    home = tmp_path_factory.mktemp("xdg")
    monkeypatch.setenv("XDG_DATA_HOME", str(home / "data"))
    monkeypatch.setenv("XDG_STATE_HOME", str(home / "state"))
    return home


@pytest.fixture(autouse=True)
def english_names_and_source_texts(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Every test starts untranslated, with English day and month names.

    A test that binds a catalogue or moves LC_TIME cannot change what the
    next one reads.
    """
    monkeypatch.delenv("LANGUAGE", raising=False)
    previous = locale.setlocale(locale.LC_TIME)
    locale.setlocale(locale.LC_TIME, "C")
    yield
    locale.setlocale(locale.LC_TIME, previous)
    gettext.textdomain("messages")
    dates.use_catalogue_format(enabled=True)


@pytest.fixture
def private(tmp_path: Path) -> Path:
    """The application's private storage on the phone."""
    return tmp_path / "private"


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    """The synced folder, as the desktop wrote it: a Monday with no task."""
    folder = tmp_path / "Sync" / "Rature"
    desktop = other_device(folder, tmp_path, hour=9)
    desktop.lock()
    desktop.unlock()
    return folder


@pytest.fixture
def companion(private: Path, folder: Path) -> Companion:
    """A companion started on the folder it chose earlier, one Monday at ten."""
    settings.write_folder(private, folder)
    companion = Companion(private=private, clock=on(MONDAY))
    companion.set_access(granted=True)
    return companion
