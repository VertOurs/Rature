# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The companion's state: the data it shows, or why it shows none.

SPECIFICATION.md §3.18. No Flet here: the view reads this state and calls
these methods, as ``ui/`` does with ``core`` on the desktop (docs/adr/0002,
docs/adr/0011-android-companion.md).

Temporary: the folder is opened as the desktop opens its default one, a
first launch included. On a folder the user chose, §2.10 allows neither;
that comes with the choice of the folder, step A5 of chantier 11
(docs/internal/ROADMAP.md).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime
from gettext import gettext as _
from typing import TYPE_CHECKING

from rature.core import storage
from rature.core.app import (
    App,
    DataFileMissingError,
    DataFileUnreadableError,
    DataFolderUnreachableError,
    GestureRefusedError,
)
from rature.core.migrations import FutureVersionError
from rature.core.session import LockedError

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

_logger = logging.getLogger(__name__)

# A read that failed, at startup or before a gesture: §3.6 situations 1
# and 2. None is an OSError, which means a folder Rature cannot use.
_READ_FAILURES = (
    DataFileMissingError,
    DataFileUnreadableError,
    DataFolderUnreachableError,
    FutureVersionError,
)


def device_clock() -> datetime:
    """Now, in the phone's time zone: the day rolls over at 04:00 there."""
    return datetime.now().astimezone()


@dataclass(frozen=True)
class Blocked:
    """A message that takes the place of the views (§3.18, screen 3)."""

    title: str
    detail: str


class Companion:
    """Opens the data, runs the gestures and keeps what each one has to show."""

    def __init__(
        self,
        *,
        data_dir: Path,
        state_dir: Path,
        clock: Callable[[], datetime] = device_clock,
    ) -> None:
        self._data_dir = data_dir
        self._state_dir = state_dir
        self._clock = clock
        self._app: App | None = None
        self.blocked: Blocked | None = None
        self._notice: str | None = None

    @property
    def app(self) -> App:
        """The open data. The views exist only once load() has opened it."""
        if self._app is None:
            raise RuntimeError("no data is open")
        return self._app

    @property
    def write_failed(self) -> bool:
        """Whether the last write failed: the banner of §3.6 situation 3."""
        return self._app is not None and self._app.write_failed

    def take_notice(self) -> str | None:
        """The brief message waiting to be shown, once (§3.18)."""
        notice, self._notice = self._notice, None
        return notice

    def load(self) -> None:
        """Open the data at launch, read it again on Try Again (§3.6).

        Either the views have data to show, or ``blocked`` says why not.
        """
        try:
            if self._app is None:
                self._app = App.open(
                    self._data_dir, state_dir=self._state_dir, clock=self._clock
                )
            else:
                self._app.try_again()
        except OSError:
            # §3.6 situation 4: the cause (rights, space, medium) is outside
            # Rature, so nothing is retried or repaired.
            _logger.exception("cannot use the data folder %s", self._data_dir)
            self.blocked = Blocked(
                _("Rature could not use its data folder."),
                _(
                    "Check that this folder can be read and written, "
                    "and that the disk is not full: %s"
                )
                % self._data_dir,
            )
        except _READ_FAILURES as error:
            self.blocked = self._read_failure(error)
        else:
            self.blocked = None

    def perform(self, gesture: Callable[[App], object]) -> bool:
        """Run one gesture; whether it was applied and written (§3.6).

        A gesture that fails is never silent: the banner, a brief message
        or the blocking message says what happened.
        """
        try:
            gesture(self.app)
        except OSError:
            # The change stays in memory, behind the banner: App does not
            # roll it back, and writes it again with the next gesture.
            _logger.warning("could not write to the data folder %s", self._data_dir)
        except _READ_FAILURES as error:
            self.blocked = self._read_failure(error)
        except GestureRefusedError:
            self._notice = _("This task changed on another device.")
        except (LockedError, KeyError, ValueError):
            # A command the view should have made impossible: a bug, logged
            # and never shown (§3.6, "Refus métier").
            _logger.exception("refused business command")
        else:
            return True
        return False

    def _read_failure(self, error: Exception) -> Blocked:
        """The message of §3.6 for a read that failed, situations 1 and 2."""
        if isinstance(error, FutureVersionError):
            return Blocked(
                _("This file was saved by a newer version of Rature."),
                _(
                    "Opening it could overwrite data. "
                    "Update Rature to open this file: %s"
                )
                % storage.main_file_path(data_dir=self._data_dir),
            )
        if isinstance(error, DataFileUnreadableError):
            return Blocked(
                _("The data file cannot be read."),
                _("It may still be syncing, or it may be damaged: %s")
                % storage.main_file_path(data_dir=self._data_dir),
            )
        if isinstance(error, DataFileMissingError):
            return Blocked(
                _("The data file is missing."),
                _("No data file was found in this folder: %s") % self._data_dir,
            )
        return Blocked(
            _("Rature cannot reach its data folder."),
            _("It may have been moved or deleted, or access to it removed: %s")
            % self._data_dir,
        )
