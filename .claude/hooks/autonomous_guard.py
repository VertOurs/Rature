# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""Refuse the few actions an unattended session must never take.

Called by autonomous-guard.sh in cloud sessions only, with the PreToolUse
event as JSON on stdin. A refusal exits with status 2 and a reason on stderr:
Claude Code blocks the call and hands the reason to the agent, which moves
on instead of waiting for a human. The rules and their reasons live in
docs/internal/MODE-AUTONOME.md.

A safety net against mistakes, not a security boundary: a command written
in an unusual form can slip past the patterns below.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

RULES = "docs/internal/MODE-AUTONOME.md"

# Paths relative to the repository root. A trailing slash protects a folder.
PROTECTED_PATHS = (
    ".github/",
    ".claude/",
    "build-aux/flatpak/",
    "pyproject.toml",
    "CLAUDE.md",
    "LICENSE",
    "docs/internal/CADRAGE-ANDROID.md",
    "docs/internal/CADRAGE-FILEN.md",
    "docs/internal/CADRAGE-FUSION.md",
    "docs/internal/MODE-AUTONOME.md",
)

# Files a session may still write inside a protected folder: a new
# workflow of its own cannot weaken the checks of ci.yml
# (CADRAGE-ANDROID.md, D9).
ALLOWED_PATHS = (".github/workflows/android.yml",)

# `git`, then any `-C <dir>` or `-c <key=value>` options, then the subcommand.
_GIT = r"\bgit(?:\s+-[cC]\s+\S+)*\s+"
# The rest of one simple command: stops at a shell separator.
_ARGS = r"[^;&|\n]*"

FORBIDDEN_COMMANDS = (
    (
        re.compile(_GIT + r"push\b" + _ARGS + r"(?:--force|\s-f\b|\s\+\S)"),
        "no force push",
    ),
    (
        re.compile(_GIT + r"push\b" + _ARGS + r"(?:\smain\b|:main\b)"),
        "never push to main, only to the working branch",
    ),
    (re.compile(_GIT + r"reset\b" + _ARGS + r"--hard"), "no git reset --hard"),
    (re.compile(r"--no-verify\b"), "checks are never skipped"),
    (re.compile(_GIT + r"tag\b"), "no tags: releases are made by VertOurs"),
    (re.compile(r"\bgh\s+release\b"), "no releases: they are made by VertOurs"),
    (re.compile(r"\bgh\s+pr\s+merge\b"), "pull requests are merged by VertOurs"),
    (
        # Only the REST routes that merge: a branch or a note may well
        # contain "/merge" (feat/merge-like-keepass did).
        re.compile(
            r"\bgh\s+api\b" + _ARGS + r"\bpulls/\d+/(?:ccr/)?(?:merge|auto_merge)\b"
        ),
        "pull requests are merged by VertOurs",
    ),
)

FILE_TOOLS = {
    "Edit": "file_path",
    "Write": "file_path",
    "NotebookEdit": "notebook_path",
}


def _project_root() -> Path:
    return Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path.cwd()).resolve()


def _protected(file_path: str, root: Path) -> str | None:
    path = Path(file_path)
    if not path.is_absolute():
        path = root / path
    try:
        relative = path.resolve().relative_to(root).as_posix()
    except ValueError:
        return None  # outside the repository: not ours to guard
    if relative in ALLOWED_PATHS:
        return None
    for protected in PROTECTED_PATHS:
        if protected.endswith("/"):
            if relative.startswith(protected):
                return protected
        elif relative == protected:
            return protected
    return None


def refusal(event: dict[str, object], root: Path) -> str | None:
    """The reason to refuse this tool call, or None to let it through."""
    tool = event.get("tool_name")
    tool_input = event.get("tool_input")
    if not isinstance(tool_input, dict):
        tool_input = {}
    if tool == "AskUserQuestion":
        return (
            "no questions in an unattended session: decide by the three rules "
            "of docs/internal/CADRAGE-FUSION.md and write the decision in the "
            "journal as DÉCISION À VALIDER"
        )
    if tool in FILE_TOOLS:
        file_path = tool_input.get(FILE_TOOLS[tool])
        if isinstance(file_path, str):
            protected = _protected(file_path, root)
            if protected is not None:
                return f"{protected} is protected in an unattended session"
    if tool == "Bash":
        command = tool_input.get("command")
        if isinstance(command, str):
            for pattern, reason in FORBIDDEN_COMMANDS:
                if pattern.search(command):
                    return reason
    return None


def main() -> int:
    try:
        event = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0  # not an event this guard understands: let Claude Code decide
    if not isinstance(event, dict):
        return 0
    reason = refusal(event, _project_root())
    if reason is None:
        return 0
    print(
        f"Refused by the autonomous-mode guard: {reason}. See {RULES}.", file=sys.stderr
    )
    return 2


if __name__ == "__main__":
    sys.exit(main())
