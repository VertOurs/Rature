# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""stage.py brings core, the catalogues and the icon into the APK's folder.

docs/adr/0011-android-companion.md, "Where it lives, and how core is
shared": core has one home, ``src/rature/core``, and the build copies it.
"""

import filecmp
import gettext
import re
import tomllib
from pathlib import Path

import pytest

import stage

REPO = Path(__file__).resolve().parents[2]


def _python_files(folder: Path) -> list[str]:
    return sorted(path.relative_to(folder).as_posix() for path in folder.rglob("*.py"))


def test_core_is_copied_as_it_is(tmp_path: Path) -> None:
    stage.stage(target=tmp_path)

    source, copy = REPO / "src" / "rature" / "core", tmp_path / "rature" / "core"
    names = _python_files(source)
    assert names
    assert _python_files(copy) == names
    _match, mismatch, errors = filecmp.cmpfiles(source, copy, names, shallow=False)
    assert not mismatch
    assert not errors


def test_only_what_the_companion_runs_is_copied(tmp_path: Path) -> None:
    stage.stage(target=tmp_path)

    copied = sorted(path.name for path in (tmp_path / "rature").iterdir())
    assert copied == ["__init__.py", "core", "i18n.py"]
    assert not list(tmp_path.rglob("__pycache__"))


def test_every_catalogue_is_compiled_under_its_language(tmp_path: Path) -> None:
    stage.stage(target=tmp_path)

    languages = (REPO / "po" / "LINGUAS").read_text(encoding="utf-8").split()
    assert sorted(path.name for path in (tmp_path / "locale").iterdir()) == sorted(
        languages
    )
    french = gettext.translation("rature", tmp_path / "locale", languages=["fr"])
    assert french.gettext("The list is empty.") == "La liste est vide."


def test_the_icon_is_the_desktops_under_the_name_the_build_looks_for(
    tmp_path: Path,
) -> None:
    stage.stage(target=tmp_path)

    desktop = REPO / "data" / "icons" / "hicolor" / "scalable" / "apps"
    assert [path.name for path in (tmp_path / "assets").iterdir()] == ["icon.svg"]
    assert (tmp_path / "assets" / "icon.svg").read_bytes() == (
        desktop / "io.github.vertours.Rature.svg"
    ).read_bytes()


def test_the_icon_stands_on_a_colour_that_is_neither_its_page_nor_black() -> None:
    # Android fills what its shape leaves around the icon, and the launch
    # screen what the icon leaves of the screen: white by default, the
    # colour of the page itself. Whether the colour suits is seen on a
    # phone; that it is set, and is not the page's, is checked here.
    settings = tomllib.loads((REPO / "android" / "pyproject.toml").read_text())
    flet = settings["tool"]["flet"]
    page = re.search(
        r'<rect [^>]*fill="(#[0-9a-f]{6})"', (REPO / stage.ICON).read_text()
    )

    assert page is not None
    for background in (
        flet["android"]["adaptive_icon_background"],
        flet["splash"]["color"],
    ):
        assert re.fullmatch(r"#[0-9a-f]{6}", background)
        assert background not in {page.group(1), "#000000"}


def test_the_home_of_core_is_never_a_target(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    (repo / "src" / "rature").mkdir(parents=True)
    (repo / "src" / "rature" / "__init__.py").write_text("")

    with pytest.raises(ValueError, match="would erase the package"):
        stage.stage(repo=repo, target=repo / "src")

    assert (repo / "src" / "rature" / "__init__.py").exists()


def test_staging_again_leaves_nothing_from_the_run_before(tmp_path: Path) -> None:
    stage.stage(target=tmp_path)
    (tmp_path / "rature" / "core" / "removed_since.py").write_text("")
    (tmp_path / "locale" / "xx").mkdir()
    (tmp_path / "assets" / "icon.png").write_bytes(b"an earlier icon")

    stage.stage(target=tmp_path)

    assert not (tmp_path / "rature" / "core" / "removed_since.py").exists()
    assert not (tmp_path / "locale" / "xx").exists()
    # A raster icon left there would win over the SVG at the build.
    assert not (tmp_path / "assets" / "icon.png").exists()
