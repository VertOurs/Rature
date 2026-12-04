# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""Fixtures shared by every test module."""

from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def state_dir(
    tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch
) -> Path:
    """This device's state folder, where the private copy lives (ADR 0010).

    For every test: a test that writes data must never touch the real
    ~/.local/state of whoever runs it. Outside tmp_path, which some tests
    use as their data folder and list.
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
