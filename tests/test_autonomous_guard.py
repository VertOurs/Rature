# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The autonomous-mode guard (.claude/hooks/, docs/internal/MODE-AUTONOME.md)."""

import json
import os
import subprocess
from pathlib import Path

import pytest

_ROOT = Path(__file__).parent.parent
_HOOK = _ROOT / ".claude" / "hooks" / "autonomous-guard.sh"
_SETTINGS = _ROOT / ".claude" / "settings.json"


def _run(event: dict[str, object], *, remote: bool) -> subprocess.CompletedProcess[str]:
    env = {
        key: value
        for key, value in os.environ.items()
        if key not in {"CLAUDE_CODE_REMOTE", "CLAUDE_PROJECT_DIR"}
    }
    env["CLAUDE_PROJECT_DIR"] = str(_ROOT)
    if remote:
        env["CLAUDE_CODE_REMOTE"] = "true"
    return subprocess.run(
        [str(_HOOK)],
        input=json.dumps(event),
        capture_output=True,
        text=True,
        env=env,
        check=False,
        timeout=30,
    )


def _bash(command: str) -> dict[str, object]:
    return {"tool_name": "Bash", "tool_input": {"command": command}}


def _edit(path: str) -> dict[str, object]:
    return {"tool_name": "Edit", "tool_input": {"file_path": path}}


@pytest.mark.parametrize(
    "command",
    [
        "git push --force origin feat/merge-like-keepass",
        "git push -f origin feat/merge-like-keepass",
        "git push --force-with-lease origin feat/merge-like-keepass",
        "git push origin +feat/merge-like-keepass",
        "git push origin main",
        "git push origin HEAD:main",
        "git -C /home/claude/rature push origin main",
        "git reset --hard origin/main",
        "git commit --no-verify -m 'feat(core): add merge'",
        "git tag -a v2.4.0 -m v2.4.0",
        "gh release create v2.4.0",
        "gh pr merge 240 --squash",
        "gh api -X PUT repos/VertOurs/rature/pulls/240/merge",
        "gh api -X PUT repos/VertOurs/rature/pulls/240/ccr/auto_merge",
        "ruff check . && git push --force origin feat/x",
    ],
)
def test_forbidden_commands_are_refused_in_the_cloud(command: str) -> None:
    result = _run(_bash(command), remote=True)
    assert result.returncode == 2
    assert "MODE-AUTONOME.md" in result.stderr


@pytest.mark.parametrize(
    "command",
    [
        "git push -u origin feat/merge-like-keepass",
        "git commit -m 'docs: explain the release tag in the roadmap'",
        "git log --oneline origin/main",
        "git reset --soft HEAD~1",
        "gh api 'repos/VertOurs/rature/actions/runs?branch=feat/x&per_page=1'",
        "gh api repos/VertOurs/rature/pulls -f title=t -f head=feat/x -f base=main",
        # The branch the scoping sheet imposes: refused on 3 December 2026.
        "gh api repos/VertOurs/rature/pulls -f head=feat/merge-like-keepass -f t=x",
        "gh api repos/VertOurs/rature/pulls/240 -f body='see feat/merge-like-keepass'",
        "pytest --cov --ignore=tests/ui",
    ],
)
def test_ordinary_commands_go_through(command: str) -> None:
    assert _run(_bash(command), remote=True).returncode == 0


@pytest.mark.parametrize(
    "path",
    [
        ".github/workflows/ci.yml",
        ".github/workflows/other.yml",
        "pyproject.toml",
        "CLAUDE.md",
        "LICENSE",
        ".claude/settings.json",
        "build-aux/flatpak/io.github.vertours.Rature.json",
        "docs/internal/CADRAGE-ANDROID.md",
        "docs/internal/CADRAGE-FILEN.md",
        "docs/internal/CADRAGE-FUSION.md",
        str(_ROOT / "docs" / "internal" / "MODE-AUTONOME.md"),
    ],
)
def test_protected_files_are_refused_in_the_cloud(path: str) -> None:
    result = _run(_edit(path), remote=True)
    assert result.returncode == 2
    assert "protected" in result.stderr


@pytest.mark.parametrize(
    "path",
    [
        "src/rature/core/session.py",
        "docs/internal/STATE.md",
        "docs/internal/JOURNAL-AUTONOME.md",
        ".github/workflows/android.yml",
        "/var/lib/outside-the-repository.txt",
    ],
)
def test_other_files_go_through(path: str) -> None:
    assert _run(_edit(path), remote=True).returncode == 0


def test_a_question_is_refused_with_the_way_forward() -> None:
    result = _run({"tool_name": "AskUserQuestion", "tool_input": {}}, remote=True)
    assert result.returncode == 2
    assert "DÉCISION À VALIDER" in result.stderr


def test_nothing_is_refused_outside_the_cloud() -> None:
    assert _run(_bash("git push --force origin main"), remote=False).returncode == 0
    assert _run(_edit("CLAUDE.md"), remote=False).returncode == 0


def test_malformed_input_is_left_to_claude_code() -> None:
    env = {**os.environ, "CLAUDE_CODE_REMOTE": "true"}
    result = subprocess.run(
        [str(_HOOK)],
        input="not json",
        capture_output=True,
        text=True,
        env=env,
        check=False,
        timeout=30,
    )
    assert result.returncode == 0


def test_settings_run_the_guard_before_each_guarded_tool() -> None:
    settings = json.loads(_SETTINGS.read_text(encoding="utf-8"))
    (entry,) = settings["hooks"]["PreToolUse"]
    assert set(entry["matcher"].split("|")) == {
        "AskUserQuestion",
        "Bash",
        "Edit",
        "NotebookEdit",
        "Write",
    }
    assert entry["hooks"][0]["command"].endswith("/.claude/hooks/autonomous-guard.sh")
