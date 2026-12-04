# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The companion's state: the data it shows, or why it shows none.

SPECIFICATION.md §2.10 and §3.18. No Flet here: the view reads this state
and calls these methods, as ``ui/`` does with ``core`` on the desktop
(docs/adr/0002, docs/adr/0011-android-companion.md).

The data lives in a folder the user chose, which a sync tool keeps up to
date. The companion never creates it and never starts an empty day in it:
the data is born on the desktop.
"""

from __future__ import annotations

import enum
import logging
from dataclasses import dataclass
from datetime import datetime
from gettext import gettext as _
from pathlib import Path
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
from rature_android import settings

if TYPE_CHECKING:
    from collections.abc import Callable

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


class Screen(enum.Enum):
    """What the companion shows, one screen at a time (§3.18)."""

    PERMISSION = enum.auto()
    FOLDER = enum.auto()
    BLOCKED = enum.auto()
    VIEWS = enum.auto()


class Companion:
    """Opens the data, runs the gestures and keeps what each one has to show.

    ``private`` is the application's private storage: the choice of the
    folder and the private copy (docs/adr/0010) live there, never in the
    synced folder.
    """

    def __init__(
        self, *, private: Path, clock: Callable[[], datetime] = device_clock
    ) -> None:
        self._private = private
        self._clock = clock
        # Android's "All files access", unknown until the view has asked.
        self._access = False
        self._folder = settings.read_folder(private)
        # The folder screen was asked for, with a folder already chosen.
        self._choosing = False
        self._app: App | None = None
        self.blocked: Blocked | None = None
        self._notice: str | None = None

    @property
    def screen(self) -> Screen:
        """The screen to show, in the order of priority of §3.18."""
        if not self._access:
            return Screen.PERMISSION
        if self._folder is None or self._choosing:
            return Screen.FOLDER
        if self.blocked is not None:
            return Screen.BLOCKED
        return Screen.VIEWS

    @property
    def folder(self) -> Path | None:
        """The data folder chosen on this device, None before any choice."""
        return self._folder

    @property
    def _data_dir(self) -> Path:
        if self._folder is None:
            raise RuntimeError("no folder is chosen")
        return self._folder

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

    def set_access(self, *, granted: bool) -> None:
        """Take what Android says of "All files access" (§2.10, §3.18).

        The view reads it at launch and at every return to the foreground.
        Without it the companion does nothing; once granted, the folder
        chosen at an earlier launch opens without another gesture.
        """
        self._access = granted
        waiting = self._app is None and self.blocked is None
        if granted and self._folder is not None and waiting:
            self.load()

    def choose_folder(self) -> None:
        """Go to the folder screen, which carries the current path (§3.18)."""
        self._choosing = True

    def use_folder(self, text: str) -> bool:
        """Open the folder whose path the field holds; whether it had one.

        Choosing a folder is a start on that folder (§2.9): nothing is
        written there but what a start writes itself. The choice is kept
        even when the folder does not open: the blocking message offers to
        try again, once the sync tool has brought the data.
        """
        path = text.strip()
        if not path:
            return False
        folder = Path(path)
        self._choosing = False
        if folder == self._folder and self._app is not None and self.blocked is None:
            return True  # the folder already open: nothing to start again
        try:
            settings.write_folder(self._private, folder)
        except OSError:
            # The folder is used all the same; the next launch asks again.
            _logger.warning("could not remember the data folder %s", folder)
        self._folder = folder
        self._app = None
        self.load()
        return True

    def load(self) -> None:
        """Open the chosen folder, or read it again on Try Again (§3.6).

        Either the views have data to show, or ``blocked`` says why not.
        Nothing is written to a folder that does not open (§2.10).
        """
        data_dir = self._data_dir
        try:
            if self._app is None:
                if not data_dir.is_absolute():
                    # A path typed by hand, relative to nowhere on a phone.
                    raise DataFolderUnreachableError(data_dir)
                self._app = App.open(
                    data_dir,
                    chosen=True,
                    state_dir=self._private / "state",
                    clock=self._clock,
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
