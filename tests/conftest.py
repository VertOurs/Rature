# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""Fixtures shared by every test module."""

from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def home_dir(
    tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch
) -> Path:
    """A throwaway home: no test can reach the data of whoever runs it.

    HOME as well as the XDG variables, which a test may unset to check the
    fallback. Outside tmp_path, which some tests use as their data folder
    and list.
    """
    home = tmp_path_factory.mktemp("home")
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("XDG_DATA_HOME", str(home / ".local" / "share"))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(home / ".config"))
    return home


@pytest.fixture(autouse=True)
def state_dir(
    tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch
) -> Path:
    """This device's state folder, where the private copy lives (ADR 0010).

    For every test, and outside tmp_path, as home_dir above.
    """
    state = tmp_path_factory.mktemp("state")
    monkeypatch.setenv("XDG_STATE_HOME", str(state))
    return state / "rature"


@pytest.fixture
def data_dir(tmp_path: Path) -> Path:
    """A data folder that does not exist yet, as on a real first launch.

    Not tmp_path itself: a data folder that exists without data.json is a
    vanished file (SPECIFICATION.md §2.9), not a first launch.
    """
    return tmp_path / "rature"
