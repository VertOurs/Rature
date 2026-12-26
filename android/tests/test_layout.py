# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""Where things live in the companion, checked on its source.

docs/adr/0011-android-companion.md: Flet stays in the view, the
companion runs nothing of the desktop but what stage.py brings, and its
visible texts are in the desktop's catalogues.
"""

import ast
import gettext
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

import stage

ANDROID = Path(__file__).resolve().parents[1]
REPO = ANDROID.parent
PACKAGE = ANDROID / "src" / "rature_android"
SOURCES = sorted(
    [ANDROID / "stage.py", ANDROID / "src" / "main.py", *PACKAGE.glob("*.py")]
)
LINGUAS = (REPO / "po" / "LINGUAS").read_text(encoding="utf-8").split()


def _tree(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def _imported_names(path: Path) -> set[str]:
    """What a module imports, as dotted names.

    ``from rature.core import storage`` gives ``rature.core.storage``.
    """
    names: set[str] = set()
    for node in ast.walk(_tree(path)):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            assert node.level == 0, f"{path.name} imports by absolute name"
            assert node.module is not None
            names.update(f"{node.module}.{alias.name}" for alias in node.names)
    return names


def _visible_texts(path: Path) -> set[str]:
    """Every literal a module passes to ``_()``."""
    return {
        node.args[0].value
        for node in ast.walk(_tree(path))
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "_"
        and node.args
        and isinstance(node.args[0], ast.Constant)
        and isinstance(node.args[0].value, str)
    }


def test_only_the_view_imports_flet() -> None:
    importers = {
        path.name
        for path in SOURCES
        if any(name.startswith("flet") for name in _imported_names(path))
    }
    assert importers == {"view.py"}


def test_the_companion_runs_only_what_stage_brings_of_the_desktop() -> None:
    brought = {name.removesuffix(".py") for name in stage.SHARED} - {"__init__"}
    foreign = {}
    for path in SOURCES:
        outside = sorted(
            name
            for name in _imported_names(path)
            if name.startswith("rature.") and name.split(".")[1] not in brought
        )
        if outside:
            foreign[path.name] = outside
    assert not foreign, f"not in the APK: {foreign}"


def test_what_stage_brings_beside_core_needs_the_standard_library_only() -> None:
    # tests/test_core_is_portable.py holds core itself to a shorter list.
    beside_core = [
        REPO / "src" / "rature" / name for name in stage.SHARED if name.endswith(".py")
    ]
    assert beside_core
    for path in beside_core:
        roots = {name.split(".")[0] for name in _imported_names(path)}
        assert roots <= sys.stdlib_module_names, (path.name, roots)


def test_flet_is_pinned_to_one_exact_version() -> None:
    project = tomllib.loads((ANDROID / "pyproject.toml").read_text(encoding="utf-8"))
    requirements = [
        *project["project"]["dependencies"],
        *project["dependency-groups"]["build"],
    ]
    pins = {
        requirement.split("==", 1)[1]
        for requirement in requirements
        if requirement.startswith("flet") and "==" in requirement
    }
    assert len(pins) == 1, requirements
    assert all("==" in requirement for requirement in requirements), requirements


def test_the_companion_depends_on_flet_and_its_permission_handler_only() -> None:
    # docs/adr/0011-android-companion.md: two dependencies, and no other
    # without a decision. A name that merely starts with "flet" is another.
    project = tomllib.loads((ANDROID / "pyproject.toml").read_text(encoding="utf-8"))
    allowed = {"flet", "flet-permission-handler"}
    for requirements in (
        project["project"]["dependencies"],
        project["dependency-groups"]["build"],
    ):
        names = {
            requirement.split("==")[0].split("[")[0] for requirement in requirements
        }
        assert names == allowed, requirements


def test_the_apk_asks_for_all_files_access_and_needs_android_11() -> None:
    # SPECIFICATION.md §2.10: the permission exists from API 30, and the
    # companion does nothing without it.
    project = tomllib.loads((ANDROID / "pyproject.toml").read_text(encoding="utf-8"))
    android = project["tool"]["flet"]["android"]
    assert android["permission"] == {"android.permission.MANAGE_EXTERNAL_STORAGE": True}
    assert android["min_sdk_version"] == 30


def test_modules_with_visible_texts_are_in_potfiles() -> None:
    entries = {
        line.strip()
        for line in (REPO / "po" / "POTFILES.in")
        .read_text(encoding="utf-8")
        .splitlines()
    }
    missing = [
        path.relative_to(REPO).as_posix()
        for path in SOURCES
        if _visible_texts(path) and path.relative_to(REPO).as_posix() not in entries
    ]
    assert not missing, f"_() strings not extracted, add to po/POTFILES.in: {missing}"


def test_the_workflow_starts_on_everything_the_apk_is_made_of() -> None:
    # A path missing from the filter lets a change through without a build.
    workflow = REPO / ".github" / "workflows" / "android.yml"
    text = workflow.read_text(encoding="utf-8")
    expected = ["android/**", "po/**", stage.ICON.as_posix()] + [
        f"src/rature/{name}" if name.endswith(".py") else f"src/rature/{name}/**"
        for name in stage.SHARED
    ]
    missing = [path for path in expected if f"- '{path}'" not in text]
    assert not missing, f"not in the paths of {workflow.name}: {missing}"


class _Missing(gettext.NullTranslations):
    """Says which text a catalogue does not hold, instead of returning it."""

    def gettext(self, message: str) -> str:
        raise KeyError(message)


@pytest.mark.parametrize("lang", LINGUAS)
def test_every_visible_text_is_in_the_catalogue(lang: str, tmp_path: Path) -> None:
    texts = sorted(set().union(*(_visible_texts(path) for path in SOURCES)))
    assert texts, "no _() text found in the companion"
    mo = tmp_path / f"{lang}.mo"
    po = REPO / "po" / f"{lang}.po"
    subprocess.run(["msgfmt", str(po), "-o", str(mo)], check=True)
    with mo.open("rb") as handle:
        catalogue = gettext.GNUTranslations(handle)
    catalogue.add_fallback(_Missing())

    for text in texts:
        assert catalogue.gettext(text), (lang, text)
