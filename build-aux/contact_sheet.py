#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""Gather the pictures of tests/ui/screenshots.py into one HTML page.

    python3 build-aux/contact_sheet.py <folder of pictures> <page>

The pictures go inside the page: CI attaches a single file, which GitHub
opens in the browser without a download. They are named
<screen>.<language>.<size>.<scheme>.png.
"""

from __future__ import annotations

import base64
import html
import sys
from itertools import groupby
from pathlib import Path

# The pictures are drawn at twice their size on screen (screenshots.py).
_SCALE = 2

_HEAD = """<!DOCTYPE html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Rature, every screen</title>
<style>
  body { margin: 2rem; background: #8899aa; color: #111; font-family: sans-serif; }
  section > div { display: flex; flex-wrap: wrap; gap: 1.5rem; align-items: start; }
  figure { margin: 0; }
  img { display: block; max-width: 100%; height: auto; }
</style>
<h1>Rature, every screen</h1>
"""


def _width(png: bytes) -> int:
    # The IHDR chunk always comes first: width is bytes 16 to 19.
    return int.from_bytes(png[16:20], "big")


def _figure(picture: Path) -> str:
    content = picture.read_bytes()
    caption = html.escape(", ".join(picture.name.split(".")[1:-1]))
    data = base64.b64encode(content).decode("ascii")
    return (
        f'<figure><figcaption>{caption}</figcaption><img alt="{caption}" '
        f'width="{_width(content) // _SCALE}" '
        f'src="data:image/png;base64,{data}"></figure>\n'
    )


def page(folder: Path) -> str:
    """The whole page, one section per screen, in the order of the file names."""
    pictures = sorted(folder.glob("*.png"))
    if not pictures:
        raise FileNotFoundError(f"no picture in {folder}")
    parts = [_HEAD]
    for screen, group in groupby(pictures, key=lambda path: path.name.split(".")[0]):
        figures = "".join(_figure(picture) for picture in group)
        parts.append(
            f"<section><h2>{html.escape(screen)}</h2><div>\n{figures}</div></section>\n"
        )
    return "".join(parts)


if __name__ == "__main__":
    source, target = map(Path, sys.argv[1:])
    target.write_text(page(source), encoding="utf-8")
