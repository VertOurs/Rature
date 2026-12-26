# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The Android companion of Rature: the Day and Reserve views on a phone.

It runs the same ``rature.core`` as the desktop
(docs/adr/0011-android-companion.md). Only ``view`` imports Flet: every
other module is plain Python, tested like ``core``.
"""
