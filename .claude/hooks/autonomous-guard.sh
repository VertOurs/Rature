#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
#
# PreToolUse hook: guard rails for unattended cloud sessions, see
# docs/internal/MODE-AUTONOME.md. Cloud sessions set CLAUDE_CODE_REMOTE to
# "true"; anywhere else this exits at once, so local sessions need no Python
# and see no change.

[ "${CLAUDE_CODE_REMOTE:-}" = "true" ] || exit 0
exec python3 "$(dirname "$0")/autonomous_guard.py"
