# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""No test reaches the data of whoever runs the suite (tests/conftest.py)."""

import os
import pwd
from pathlib import Path

import pytest

from rature.core import storage
from rature.core.app import App


def _real_home() -> Path:
    # From the account, not from $HOME, which conftest.py replaces.
    return Path(pwd.getpwuid(os.getuid()).pw_dir)


@pytest.mark.parametrize("variables", ["set", "unset"])
def test_the_default_folders_are_not_the_real_ones(
    monkeypatch: pytest.MonkeyPatch, variables: str
) -> None:
    if variables == "unset":
        for name in ("XDG_DATA_HOME", "XDG_STATE_HOME", "XDG_CONFIG_HOME"):
            monkeypatch.delenv(name)

    assert Path.home() != _real_home()
    for folder in (storage.xdg_data_dir(), storage.xdg_state_dir()):
        assert not folder.is_relative_to(_real_home() / ".local")


def test_an_app_opened_without_a_folder_writes_in_the_throwaway_home(
    home_dir: Path,
) -> None:
    app = App.open()
    app.add("only a test")

    assert app.data_dir.is_relative_to(home_dir)
    assert (app.data_dir / "data.json").is_file()
