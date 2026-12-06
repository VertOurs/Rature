# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""Bring into ``android/src`` what the APK takes from the rest of the repository.

docs/adr/0011-android-companion.md, "Where it lives, and how core is
shared": ``flet build`` packages the folder ``android/src`` and nothing
else. ``core`` is never copied into the repository: this script copies it
there before a build, next to the compiled catalogues and the icon. Git
ignores all three.

Run before ``flet build apk``, and before ``flet run``::

    python android/stage.py
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

ANDROID = Path(__file__).resolve().parent
REPO = ANDROID.parent

# What the companion runs of the desktop's package: core, and the locale
# helper beside it. Neither imports gi (docs/adr/0002).
SHARED = ("__init__.py", "i18n.py", "core")

DOMAIN = "rature"

# The icon of the application: the desktop's, its one source. `flet build`
# draws every Android icon from `assets/icon.svg`.
ICON = Path("data/icons/hicolor/scalable/apps/io.github.vertours.Rature.svg")


def _emptied(folder: Path) -> Path:
    """The folder, without what an earlier run left in it."""
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    return folder


def stage(*, repo: Path = REPO, target: Path = ANDROID / "src") -> None:
    """Copy the shared modules and the icon, compile the catalogues, into ``target``."""
    if target.resolve() == (repo / "src").resolve():
        raise ValueError("staging into src/ would erase the package it copies")
    package = _emptied(target / "rature")
    for name in SHARED:
        source = repo / "src" / "rature" / name
        if source.is_dir():
            shutil.copytree(
                source, package / name, ignore=shutil.ignore_patterns("__pycache__")
            )
        else:
            shutil.copy2(source, package / name)

    locale_dir = _emptied(target / "locale")
    for lang in (repo / "po" / "LINGUAS").read_text(encoding="utf-8").split():
        messages = locale_dir / lang / "LC_MESSAGES"
        messages.mkdir(parents=True)
        subprocess.run(
            [
                "msgfmt",
                str(repo / "po" / f"{lang}.po"),
                "-o",
                str(messages / f"{DOMAIN}.mo"),
            ],
            check=True,
        )

    shutil.copy2(repo / ICON, _emptied(target / "assets") / "icon.svg")


if __name__ == "__main__":
    stage()
