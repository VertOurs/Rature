# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The companion's one setting: the data folder (SPECIFICATION.md §2.10).

It lives in the application's private storage, never in the synced
folder: each device chooses its own. No Flet here
(docs/adr/0011-android-companion.md).
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path

_logger = logging.getLogger(__name__)

SETTINGS_FILE = "settings.json"
VERSION = 1


def read_folder(private: Path) -> Path | None:
    """The folder chosen on this device, None when there is none.

    A settings file that does not load counts as no choice: the folder
    screen asks again, and nothing was lost but the path.
    """
    path = private / SETTINGS_FILE
    try:
        folder = json.loads(path.read_text(encoding="utf-8"))["data_dir"]
    except FileNotFoundError:
        return None
    except (OSError, ValueError, KeyError, TypeError):
        _logger.warning("ignored settings that do not load: %s", path)
        return None
    if not isinstance(folder, str) or not folder:
        _logger.warning("ignored settings without a folder: %s", path)
        return None
    return Path(folder)


def write_folder(private: Path, folder: Path) -> None:
    """Remember the chosen folder, the file replaced in one step."""
    private.mkdir(parents=True, exist_ok=True)
    content = json.dumps({"version": VERSION, "data_dir": str(folder)})
    temp = private / f".{SETTINGS_FILE}.tmp"
    temp.write_text(content, encoding="utf-8")
    os.replace(temp, private / SETTINGS_FILE)
