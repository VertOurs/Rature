# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""Attaches the one log handler of the companion: stderr, as on the desktop.

``core`` logs what the views never show: a merge and its counts
(docs/adr/0010, "Technical log"), a write that failed, a file from the
future. Without a handler, Python drops everything under WARNING and
prints the rest bare, with neither a date nor a module.

A built Flet application keeps what goes to stderr in a ``console.log``
file of its cache folder, whose path is in ``FLET_APP_CONSOLE``.
"""

from __future__ import annotations

import logging
import sys
from typing import TextIO

# The desktop's package, which the companion runs, and the companion's own.
LOGGERS = ("rature", "rature_android")
# The format of the desktop (rature.logging_setup): one log reads like
# the other.
FORMAT = "%(asctime)s %(levelname)-8s %(name)s: %(message)s"


def configure(stream: TextIO | None = None) -> None:
    """Send both logger trees to ``stream``, stderr by default, from INFO up.

    Idempotent: a second call replaces the handler instead of stacking a
    duplicate, which would double every line.
    """
    handler = logging.StreamHandler(stream if stream is not None else sys.stderr)
    handler.setFormatter(logging.Formatter(FORMAT))
    for name in LOGGERS:
        logger = logging.getLogger(name)
        logger.setLevel(logging.INFO)
        for attached in list(logger.handlers):
            logger.removeHandler(attached)
        logger.addHandler(handler)
