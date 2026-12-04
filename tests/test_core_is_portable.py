# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""``rature.core`` runs wherever Python does, the Android companion included.

docs/adr/0011-android-companion.md, "A portable core": the phone runs the
same ``core`` as the desktop. Two things would tie it to the desktop
without any test noticing on Linux: an import that only a desktop has, and
a strftime code that only the GNU C library knows.
"""

import ast
import re
from pathlib import Path

CORE_DIR = Path(__file__).parent.parent / "src" / "rature" / "core"

# The standard-library modules core may import: pure Python or present on
# every platform CPython runs on, Android included. A new import is added
# here on purpose, after checking that, never by reflex.
PORTABLE_MODULES = frozenset(
    {
        "__future__",
        "collections",
        "copy",
        "dataclasses",
        "datetime",
        "enum",
        "gettext",
        "hashlib",
        "json",
        "logging",
        "os",
        "pathlib",
        "re",
        "typing",
        "unicodedata",
        "uuid",
    }
)

# "%-d", "%_H", "%^a", "%#Z": a flag between the percent sign and the
# letter is a GNU extension of strftime.
_GNU_STRFTIME_FLAG = re.compile(r"%[-_^#][A-Za-z]")


def _core_sources() -> list[Path]:
    return sorted(CORE_DIR.rglob("*.py"))


def _imported_modules(tree: ast.AST) -> set[str]:
    """Absolute imports only: core has no relative import to resolve."""
    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            assert node.level == 0, "core imports by absolute name"
            assert node.module is not None
            modules.add(node.module)
    return modules


def test_core_has_sources_to_check() -> None:
    assert _core_sources()


def test_core_imports_only_itself_and_portable_standard_modules() -> None:
    offenders: dict[str, set[str]] = {}
    for path in _core_sources():
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        foreign = {
            module
            for module in _imported_modules(tree)
            if module != "rature.core"
            and not module.startswith("rature.core.")
            and module.split(".")[0] not in PORTABLE_MODULES
        }
        if foreign:
            offenders[path.name] = foreign
    assert not offenders, f"imports that tie core to one platform: {offenders}"


def test_core_uses_no_gnu_only_strftime_code() -> None:
    offenders = {
        path.name: sorted(set(_GNU_STRFTIME_FLAG.findall(text)))
        for path in _core_sources()
        if _GNU_STRFTIME_FLAG.search(text := path.read_text(encoding="utf-8"))
    }
    assert not offenders, f"GNU-only strftime codes in core: {offenders}"


def test_the_gnu_strftime_check_sees_what_it_must() -> None:
    assert _GNU_STRFTIME_FLAG.search('day.strftime("%A %-d %B")')
    assert not _GNU_STRFTIME_FLAG.search('now.strftime("%Y%m%d-%H%M%S")')
    assert not _GNU_STRFTIME_FLAG.search('"merged: %d added, %d removed"')
