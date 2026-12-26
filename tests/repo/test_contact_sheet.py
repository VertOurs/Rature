# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The page that gathers the pictures (build-aux/contact_sheet.py)."""

import base64
import importlib.util
from pathlib import Path

import pytest

_SCRIPT = Path(__file__).parents[2] / "build-aux" / "contact_sheet.py"
_spec = importlib.util.spec_from_file_location("contact_sheet", _SCRIPT)
contact_sheet = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(contact_sheet)

# Only the start of a PNG is read: signature, IHDR header, width, height.
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR" + (720).to_bytes(4) + bytes(4)


def test_one_section_per_screen_with_every_picture_inside(tmp_path: Path) -> None:
    for name in ("2-reserve.en.wide.light", "1-day.fr.wide.dark", "1-day.en.wide.dark"):
        (tmp_path / f"{name}.png").write_bytes(PNG)

    page = contact_sheet.page(tmp_path)

    assert page.index("<h2>1-day</h2>") < page.index("<h2>2-reserve</h2>")
    assert page.count("<section>") == 2
    assert page.index("en, wide, dark") < page.index("fr, wide, dark")
    assert page.count(f"data:image/png;base64,{base64.b64encode(PNG).decode()}") == 3
    assert page.count('width="360"') == 3


def test_an_empty_folder_is_an_error_not_an_empty_page(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        contact_sheet.page(tmp_path)
