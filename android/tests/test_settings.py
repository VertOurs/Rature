# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The chosen folder is remembered in the private storage.

SPECIFICATION.md §2.10: the choice of the folder never goes to the synced
folder, and a device without a choice shows no data.
"""

import json
import logging
from pathlib import Path

import pytest

from rature_android import settings


def test_a_device_that_never_chose_has_no_folder(private: Path) -> None:
    assert settings.read_folder(private) is None
    assert not private.exists()


def test_the_chosen_folder_is_read_back(private: Path, tmp_path: Path) -> None:
    settings.write_folder(private, tmp_path / "Sync" / "Rature")

    assert settings.read_folder(private) == tmp_path / "Sync" / "Rature"
    assert [entry.name for entry in private.iterdir()] == ["settings.json"]
    assert not (tmp_path / "Sync").exists()


def test_a_second_choice_replaces_the_first(private: Path, tmp_path: Path) -> None:
    settings.write_folder(private, tmp_path / "first")
    settings.write_folder(private, tmp_path / "second")

    assert settings.read_folder(private) == tmp_path / "second"
    assert [entry.name for entry in private.iterdir()] == ["settings.json"]


def test_the_settings_carry_their_version(private: Path, tmp_path: Path) -> None:
    settings.write_folder(private, tmp_path / "Sync")

    written = json.loads((private / "settings.json").read_text(encoding="utf-8"))
    assert written == {"version": 1, "data_dir": str(tmp_path / "Sync")}


@pytest.mark.parametrize(
    "content",
    [
        "{ half written",
        "[]",
        "{}",
        '{"data_dir": 3}',
        '{"data_dir": ""}',
    ],
)
def test_settings_that_do_not_load_count_as_no_choice(
    private: Path, content: str, caplog: pytest.LogCaptureFixture
) -> None:
    private.mkdir()
    (private / "settings.json").write_text(content, encoding="utf-8")

    with caplog.at_level(logging.WARNING, logger="rature_android.settings"):
        assert settings.read_folder(private) is None

    assert str(private / "settings.json") in caplog.text
    assert (private / "settings.json").read_text(encoding="utf-8") == content


def test_settings_that_cannot_be_read_count_as_no_choice(private: Path) -> None:
    (private / "settings.json").mkdir(parents=True)

    assert settings.read_folder(private) is None
