# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""``rature.core`` runs wherever Python does, the Android companion included.

docs/adr/0011-android-companion.md, "A portable core": the phone runs the
same ``core`` as the desktop. Two things would tie it to the desktop
without any test noticing on Linux: an import that only a desktop has, and
a strftime code with a flag, an extension that the C and POSIX standards
do not define.
"""

import ast
import re
from pathlib import Path

CORE_DIR = Path(__file__).parents[2] / "src" / "rature" / "core"

# The standard-library modules core may import: pure Python or present on
# every platform CPython runs on, Android included. A new import is added
# here on purpose, after checking that, never by reflex.
PORTABLE_MODULES = frozenset(
    {
        "__future__",
        "calendar",
        "collections",
        "contextlib",
        "copy",
        "dataclasses",
        "datetime",
        "enum",
        "errno",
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
# letter is an extension of strftime, born in the GNU C library. The text
# of each file is searched, comments included.
_STRFTIME_FLAG = re.compile(r"%[-_^#][A-Za-z]")


def _core_sources() -> list[Path]:
    """core, and the package's __init__, which importing core runs."""
    return sorted([CORE_DIR.parent / "__init__.py", *CORE_DIR.rglob("*.py")])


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


def test_core_uses_no_strftime_code_with_a_flag() -> None:
    offenders = {
        path.name: sorted(set(_STRFTIME_FLAG.findall(text)))
        for path in _core_sources()
        if _STRFTIME_FLAG.search(text := path.read_text(encoding="utf-8"))
    }
    assert not offenders, f"strftime codes with a flag in core: {offenders}"


def test_the_strftime_flag_check_sees_what_it_must() -> None:
    assert _STRFTIME_FLAG.search('day.strftime("%A %-d %B")')
    assert not _STRFTIME_FLAG.search('now.strftime("%Y%m%d-%H%M%S")')
    assert not _STRFTIME_FLAG.search('"merged: %d added, %d removed"')
