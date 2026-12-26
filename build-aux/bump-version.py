#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs

"""Write a new version number in every file that carries it.

The files are those test_versions.py holds in agreement: pyproject.toml,
android/pyproject.toml, meson.build, src/rature/__init__.py, the
metainfo, the AUR PKGBUILD and .SRCINFO, the COPR and Mageia specs. The
metainfo gains a <release> for the new version, dated today and without a
description: the release note, like the CHANGELOG entry, is written by
hand. Nothing is written unless every file has the expected shape and the
same current version.

Usage: bump-version.py VERSION
"""

from __future__ import annotations

import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

METAINFO = "data/io.github.vertours.Rature.metainfo.xml.in"
SRCINFO = "build-aux/aur/.SRCINFO"

# Each pattern must match exactly once; group 2 is the version, groups 1
# and 3 what surrounds it on the line.
VERSION_LINES = {
    "pyproject.toml": re.compile(r'(?m)^(version = ")([^"]+)(")$'),
    "android/pyproject.toml": re.compile(r'(?m)^(version = ")([^"]+)(")$'),
    "meson.build": re.compile(r"(?m)^(  version: ')([^']+)(',)$"),
    "src/rature/__init__.py": re.compile(r'(?m)^(__version__ = ")([^"]+)(")$'),
    "build-aux/aur/PKGBUILD": re.compile(r"(?m)^(pkgver=)(\S+)()$"),
    SRCINFO: re.compile(r"(?m)^(\tpkgver = )(\S+)()$"),
    "build-aux/copr/rature.spec": re.compile(r"(?m)^(Version:\s+)(\S+)()$"),
    "build-aux/mageia/rature.spec": re.compile(r"(?m)^(Version:\s+)(\S+)()$"),
}
# The first <release> is the latest; the new one goes above it.
LATEST_RELEASE = re.compile(r'(?m)^( *)<release version="([^"]+)"')
# ASCII digits, no leading zero: what a tag and SemVer accept.
VERSION = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")


class BumpError(ValueError):
    """The version or a file is not what this script expects."""


def _parts(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split("."))


def _current(name: str, text: str, pattern: re.Pattern[str]) -> str:
    found = pattern.findall(text)
    if len(found) != 1:
        raise BumpError(f"{name}: expected one version, found {len(found)}")
    return found[0][1]


def _srcinfo_source(text: str, old: str, new: str) -> str:
    """The .SRCINFO source line names the archive by version, twice."""
    line = re.compile(
        rf"(?m)^(\tsource = rature-){re.escape(old)}"
        rf"(\.tar\.gz::\S+/v){re.escape(old)}(\.tar\.gz)$"
    )
    replaced, count = line.subn(rf"\g<1>{new}\g<2>{new}\g<3>", text)
    if count != 1:
        raise BumpError(f"{SRCINFO}: expected one source line, found {count}")
    return replaced


def bump(root: Path, version: str, today: date) -> list[str]:
    """Write `version` in every file under `root`; the paths written."""
    if not VERSION.fullmatch(version):
        raise BumpError(f"{version}: not a version of the form 1.2.3")
    texts = {
        name: (root / name).read_text(encoding="utf-8")
        for name in [*VERSION_LINES, METAINFO]
    }
    current = {
        name: _current(name, texts[name], pattern)
        for name, pattern in VERSION_LINES.items()
    }
    latest = LATEST_RELEASE.search(texts[METAINFO])
    if latest is None:
        raise BumpError(f"{METAINFO}: no <release> to follow")
    current[METAINFO] = latest.group(2)
    if len(set(current.values())) != 1:
        found = ", ".join(f"{name} {value}" for name, value in current.items())
        raise BumpError(f"the files disagree on the current version: {found}")
    old = current[METAINFO]
    if not VERSION.fullmatch(old):
        raise BumpError(f"{old}: the current version is not of the form 1.2.3")
    if _parts(version) <= _parts(old):
        raise BumpError(f"{version} does not come after {old}")

    for name, pattern in VERSION_LINES.items():
        texts[name] = pattern.sub(rf"\g<1>{version}\g<3>", texts[name])
    texts[SRCINFO] = _srcinfo_source(texts[SRCINFO], old, version)
    texts[METAINFO] = LATEST_RELEASE.sub(
        rf'\g<1><release version="{version}" date="{today.isoformat()}"/>\n\g<0>',
        texts[METAINFO],
        count=1,
    )
    for name, text in texts.items():
        (root / name).write_text(text, encoding="utf-8")
    return list(texts)


def main(argv: list[str], root: Path = ROOT) -> int:
    if len(argv) != 1:
        sys.stderr.write(__doc__.rsplit("\n\n", 1)[-1].strip() + "\n")
        return 2
    try:
        written = bump(root, argv[0], date.today())
    except BumpError as error:
        sys.stderr.write(f"{error}\n")
        return 1
    for name in written:
        sys.stdout.write(f"{name}\n")
    sys.stdout.write(
        f"Now describe {argv[0]} in the metainfo <release> and the CHANGELOG.\n"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
