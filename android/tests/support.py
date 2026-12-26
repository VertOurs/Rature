# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""What the companion's tests share that is not a fixture."""

import shutil
from collections.abc import Callable
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from rature.core.app import App

PARIS = timezone(timedelta(hours=2))
MONDAY = date(2026, 8, 24)


def on(day: date, hour: int = 10) -> Callable[[], datetime]:
    """A clock stopped on ``day``, in the phone's time zone."""
    return lambda: datetime(day.year, day.month, day.day, hour, 0, tzinfo=PARIS)


class Clock:
    """A clock the test moves, for what depends on time passing."""

    def __init__(self, day: date = MONDAY, hour: int = 10) -> None:
        self.now = on(day, hour)()

    def __call__(self) -> datetime:
        return self.now

    def wait(self, **delay: float) -> None:
        self.now += timedelta(**delay)


def other_device(folder: Path, tmp_path: Path, *, hour: int = 11) -> App:
    """Another device on the synced folder: the desktop, where the data is born."""
    return App.open(folder, state_dir=tmp_path / "other-device", clock=on(MONDAY, hour))


def sync_brings(folder: Path, tmp_path: Path, text: str) -> None:
    """The sync tool drops into ``folder`` a file written on the desktop."""
    desktop = tmp_path / "desktop-folder"
    other_device(desktop, tmp_path).add(text)
    shutil.copy(desktop / "data.json", folder / "data.json")
