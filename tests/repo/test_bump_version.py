# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The version bumper (build-aux/bump-version.py), on a copy of the files."""

import importlib.util
import os
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

import rature

REPO = Path(__file__).resolve().parents[2]
_SCRIPT = REPO / "build-aux" / "bump-version.py"
_spec = importlib.util.spec_from_file_location("bump_version", _SCRIPT)
bump_version = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bump_version)

FILES = [*bump_version.VERSION_LINES, bump_version.METAINFO]
METAINFO = bump_version.METAINFO
SRCINFO = bump_version.SRCINFO
CURRENT = rature.__version__
NEXT = "99.0.0"
TODAY = date(2026, 12, 7)
# Copied to the same place below the copy's root, so that the root it
# computes from its own path is the copy's.
AGREEMENT_TEST = next(REPO.glob("tests/**/test_versions.py")).relative_to(REPO)


@pytest.fixture
def tree(tmp_path: Path) -> Path:
    """The files the script writes, the package and the agreement test."""
    shutil.copytree(
        REPO / "src" / "rature",
        tmp_path / "src" / "rature",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    for name in [*FILES, str(AGREEMENT_TEST)]:
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(REPO / name, target)
    return tmp_path


def _snapshot(tree: Path) -> dict[str, str]:
    return {name: (tree / name).read_text(encoding="utf-8") for name in FILES}


def _replace_everywhere(tree: Path, old: str, new: str) -> None:
    for name, text in _snapshot(tree).items():
        (tree / name).write_text(text.replace(old, new), encoding="utf-8")


def test_the_script_writes_the_repository_by_default() -> None:
    assert bump_version.ROOT == REPO


def test_the_agreement_test_passes_on_the_bumped_files(tree: Path) -> None:
    assert bump_version.bump(tree, NEXT, TODAY) == FILES
    # The inner run gets neither this run's options nor its coverage.
    env = {
        key: value
        for key, value in os.environ.items()
        if key != "PYTEST_ADDOPTS" and not key.startswith(("COV_CORE_", "COVERAGE_"))
    }
    run = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "-p",
            "no:cacheprovider",
            str(AGREEMENT_TEST),
        ],
        cwd=tree,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert run.returncode == 0, run.stdout + run.stderr
    assert (tree / "src" / "rature" / "__init__.py").read_text().count(NEXT) == 1


def test_only_the_version_lines_change(tree: Path) -> None:
    before = _snapshot(tree)
    bump_version.bump(tree, NEXT, TODAY)
    after = _snapshot(tree)
    for name in bump_version.VERSION_LINES:
        assert after[name].count("\n") == before[name].count("\n"), name
        changed = [
            (old, new)
            for old, new in zip(
                before[name].splitlines(), after[name].splitlines(), strict=True
            )
            if old != new
        ]
        assert len(changed) == (2 if name == SRCINFO else 1), name
        for old, new in changed:
            assert new == old.replace(CURRENT, NEXT), name


def test_the_srcinfo_names_the_new_archive(tree: Path) -> None:
    bump_version.bump(tree, NEXT, TODAY)
    text = (tree / SRCINFO).read_text(encoding="utf-8")
    assert f"\tsource = rature-{NEXT}.tar.gz::" in text
    assert f"/v{NEXT}.tar.gz\n" in text
    assert CURRENT not in text


def test_the_metainfo_gains_a_dated_release_above_the_latest(tree: Path) -> None:
    before = (tree / METAINFO).read_text(encoding="utf-8")
    bump_version.bump(tree, NEXT, TODAY)
    latest = before.index(f'    <release version="{CURRENT}"')
    added = f'    <release version="{NEXT}" date="2026-12-07"/>\n'
    assert (tree / METAINFO).read_text(encoding="utf-8") == (
        before[:latest] + added + before[latest:]
    )


@pytest.mark.parametrize(
    "version",
    [
        "2.5",
        "v2.5.0",
        "2.5.0-rc1",
        "2.5.0 ",
        "",
        "2.05.0",
        "2.5.00",
        "\u0662.\u0665.\u0660",
    ],
)
def test_a_version_of_another_form_is_refused(tree: Path, version: str) -> None:
    before = _snapshot(tree)
    with pytest.raises(bump_version.BumpError, match=r"form 1\.2\.3"):
        bump_version.bump(tree, version, TODAY)
    assert _snapshot(tree) == before


@pytest.mark.parametrize("version", [CURRENT, "0.1.0"])
def test_a_version_that_does_not_come_after_is_refused(
    tree: Path, version: str
) -> None:
    before = _snapshot(tree)
    with pytest.raises(bump_version.BumpError, match="does not come after"):
        bump_version.bump(tree, version, TODAY)
    assert _snapshot(tree) == before


@pytest.mark.parametrize(
    ("current", "version"),
    [("9.0.0", "10.0.0"), ("2.4.9", "2.4.10"), ("2.9.0", "2.10.0")],
)
def test_versions_are_ordered_by_number(tree: Path, current: str, version: str) -> None:
    # Each new version sorts before the current one as a string.
    _replace_everywhere(tree, CURRENT, current)
    bump_version.bump(tree, version, TODAY)
    metainfo = (tree / METAINFO).read_text(encoding="utf-8")
    assert bump_version.LATEST_RELEASE.search(metainfo).group(2) == version


@pytest.mark.parametrize(
    ("current", "version"), [("10.0.0", "9.0.0"), ("2.4.10", "2.4.9")]
)
def test_an_earlier_number_is_refused_even_if_it_sorts_after(
    tree: Path, current: str, version: str
) -> None:
    _replace_everywhere(tree, CURRENT, current)
    before = _snapshot(tree)
    with pytest.raises(bump_version.BumpError, match="does not come after"):
        bump_version.bump(tree, version, TODAY)
    assert _snapshot(tree) == before


def test_files_that_disagree_are_refused_and_left_alone(tree: Path) -> None:
    pkgbuild = tree / "build-aux" / "aur" / "PKGBUILD"
    text = pkgbuild.read_text(encoding="utf-8")
    pkgbuild.write_text(text.replace(f"pkgver={CURRENT}", "pkgver=0.0.9"))
    before = _snapshot(tree)
    with pytest.raises(bump_version.BumpError, match="disagree"):
        bump_version.bump(tree, NEXT, TODAY)
    assert _snapshot(tree) == before


def test_a_file_without_its_version_line_is_refused(tree: Path) -> None:
    meson = tree / "meson.build"
    text = meson.read_text(encoding="utf-8")
    meson.write_text(text.replace(f"  version: '{CURRENT}',\n", ""))
    before = _snapshot(tree)
    with pytest.raises(bump_version.BumpError, match=r"meson\.build: .* found 0"):
        bump_version.bump(tree, NEXT, TODAY)
    assert _snapshot(tree) == before


def test_a_srcinfo_without_its_source_line_is_refused(tree: Path) -> None:
    srcinfo = tree / SRCINFO
    lines = srcinfo.read_text(encoding="utf-8").splitlines(keepends=True)
    srcinfo.write_text("".join(x for x in lines if not x.startswith("\tsource = ")))
    before = _snapshot(tree)
    with pytest.raises(bump_version.BumpError, match="source line, found 0"):
        bump_version.bump(tree, NEXT, TODAY)
    assert _snapshot(tree) == before


def test_a_metainfo_without_a_release_is_refused(tree: Path) -> None:
    _replace_everywhere(tree, "<release version=", "<RELEASE version=")
    before = _snapshot(tree)
    with pytest.raises(bump_version.BumpError, match="no <release> to follow"):
        bump_version.bump(tree, NEXT, TODAY)
    assert _snapshot(tree) == before


def test_a_metainfo_that_disagrees_is_refused(tree: Path) -> None:
    metainfo = tree / METAINFO
    text = metainfo.read_text(encoding="utf-8")
    metainfo.write_text(
        text.replace(f'<release version="{CURRENT}"', '<release version="0.0.9"')
    )
    before = _snapshot(tree)
    with pytest.raises(bump_version.BumpError, match="disagree"):
        bump_version.bump(tree, NEXT, TODAY)
    assert _snapshot(tree) == before


def test_a_current_version_of_another_form_is_refused(tree: Path) -> None:
    _replace_everywhere(tree, CURRENT, "2.4rc1")
    before = _snapshot(tree)
    with pytest.raises(bump_version.BumpError, match="current version is not"):
        bump_version.bump(tree, NEXT, TODAY)
    assert _snapshot(tree) == before


def test_main_lists_the_files_and_what_is_left_to_write(
    tree: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert bump_version.main([NEXT], root=tree) == 0
    out = capsys.readouterr().out
    assert out.splitlines()[: len(FILES)] == FILES
    assert f"describe {NEXT} in the metainfo <release> and the CHANGELOG" in out


def test_main_reports_a_refusal(tree: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert bump_version.main(["2.5"], root=tree) == 1
    assert "form 1.2.3" in capsys.readouterr().err


@pytest.mark.parametrize("argv", [[], [NEXT, NEXT]])
def test_main_without_one_version_prints_the_usage(
    tree: Path, capsys: pytest.CaptureFixture[str], argv: list[str]
) -> None:
    before = _snapshot(tree)
    assert bump_version.main(argv, root=tree) == 2
    assert capsys.readouterr().err == "Usage: bump-version.py VERSION\n"
    assert _snapshot(tree) == before


def test_the_copied_script_bumps_the_copy_it_sits_in(tree: Path) -> None:
    script = tree / "build-aux" / "bump-version.py"
    shutil.copy(_SCRIPT, script)
    run = subprocess.run(
        [sys.executable, "-I", str(script), NEXT],
        cwd=tree / "build-aux",
        capture_output=True,
        text=True,
        check=False,
    )
    assert run.returncode == 0, run.stderr
    assert (
        f'__version__ = "{NEXT}"'
        in (tree / "src" / "rature" / "__init__.py").read_text()
    )
