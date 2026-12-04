# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""What the companion's tests share that is not a fixture."""

from collections.abc import Callable
from datetime import date, datetime, timedelta, timezone

PARIS = timezone(timedelta(hours=2))
MONDAY = date(2026, 8, 24)


def on(day: date, hour: int = 10) -> Callable[[], datetime]:
    """A clock stopped on ``day``, in the phone's time zone."""
    return lambda: datetime(day.year, day.month, day.day, hour, 0, tzinfo=PARIS)
