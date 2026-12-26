# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The companion's state: the data it shows, or why it shows none.

SPECIFICATION.md §2.10 and §3.19. No Flet here: the view reads this state
and calls these methods, as ``ui/`` does with ``core`` on the desktop
(docs/adr/0002, docs/adr/0011-android-companion.md).

The data lives in a folder the user chose, which a sync tool keeps up to
date. The companion never creates it and never starts an empty day in it:
the data is born on the desktop.
"""

from __future__ import annotations

import enum
import logging
import os
from dataclasses import dataclass
from datetime import date, datetime
from gettext import gettext as _
from pathlib import Path
from typing import TYPE_CHECKING

from rature.core import storage
from rature.core.app import (
    App,
    DataFileMissingError,
    DataFileNotReadyError,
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


def _same_folder(folder: Path, current: Path) -> bool:
    # By identity, not by text, as on the desktop: Android reaches the
    # shared storage by more than one path (/sdcard, /storage/emulated/0).
    # A path the system cannot look up is not the folder that is open.
    if folder == current:
        return True
    try:
        return os.path.samefile(folder, current)
    except (OSError, ValueError):
        return False


def device_clock() -> datetime:
    """Now, in the phone's time zone: the day rolls over at 04:00 there."""
    return datetime.now().astimezone()


@dataclass(frozen=True)
class Blocked:
    """A message that takes the place of the views (§3.19, screen 3)."""

    title: str
    detail: str


class Screen(enum.Enum):
    """What the companion shows, one screen at a time (§3.19)."""

    PERMISSION = enum.auto()
    FOLDER = enum.auto()
    BLOCKED = enum.auto()
    VIEWS = enum.auto()


def _is_folder(folder: Path) -> bool:
    # What a path has to be to be chosen: a folder that exists, named from
    # the root. A path the system cannot look up is none: os.path.isdir
    # never raises, which Path.is_dir does for some errors before 3.14.
    return folder.is_absolute() and os.path.isdir(folder)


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
        # Why the folder screen refused the path of its field (§3.19).
        self.folder_error: str | None = None
        self._app: App | None = None
        self.blocked: Blocked | None = None
        self._notice: str | None = None
        # On screen or not: nothing is read behind another application.
        self._foreground = True
        # The day the views last showed, to tell when it has moved on.
        self._shown_date: date | None = None
        # The re-read already logged that the folder refuses access.
        self._reread_failing = False

    @property
    def screen(self) -> Screen:
        """The screen to show, in the order of priority of §3.19."""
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
        """The brief message waiting to be shown, once (§3.19)."""
        notice, self._notice = self._notice, None
        return notice

    def set_access(self, *, granted: bool) -> None:
        """Take what Android says of "All files access" (§2.10, §3.19).

        The view reads it at launch and at every return to the foreground.
        Without it the companion does nothing; once granted, the folder
        chosen at an earlier launch opens without another gesture.
        """
        self._access = granted
        if not granted:
            # The folder screen starts afresh once the access is back.
            self.folder_error = None
        waiting = self._app is None and self.blocked is None
        if granted and self._folder is not None and waiting:
            self.load()

    def choose_folder(self) -> None:
        """Go to the folder screen, which carries the current path (§3.19)."""
        self._choosing = True

    def picked(self, text: str) -> None:
        """Take what the system's picker gave for the field (§3.19).

        Android's picker does not always give a real path: on some phones
        it gives an identifier of its own. The field takes it all the
        same, for the user to correct, and says so at once.
        """
        if _is_folder(Path(text)):
            self.folder_error = None
            return
        _logger.warning("the picker gave no folder path: %s", text)
        self.folder_error = _(
            "The system did not give the path of the folder. Type it by hand."
        )

    def use_folder(self, text: str) -> bool:
        """Open the folder whose path the field holds; whether it had one.

        Choosing a folder is a start on that folder (§2.9): nothing is
        written there but what a start writes itself. A path with no
        folder behind it is refused here, on the folder screen, which says
        why: nothing is kept of it. The choice of a folder that exists is
        kept even when its data does not open: the blocking message offers
        to try again, once the sync tool has brought the data.

        What a failed write left in memory is never abandoned (§3.19): the
        open folder stays, whatever the path says, until it is written.
        """
        path = text.strip()
        if not path:
            self.folder_error = None
            return False
        folder = Path(path)
        if self._folder is not None and _same_folder(folder, self._folder):
            # The folder already chosen: nothing starts again. Behind a
            # blocking message, the same folder is Try Again, even when it
            # is the folder itself that is gone.
            self._leave_folder_screen()
            if self._app is None or self.blocked is not None:
                self.load()
            return True
        if not _is_folder(folder):
            # A typo, or what a picker gave instead of a path: a blocking
            # message on a folder that never was would hide the mistake.
            _logger.warning("refused a data folder that does not exist: %s", folder)
            self.folder_error = _("There is no folder at this path.")
            return True
        self._leave_folder_screen()
        if self.write_failed:
            # Another folder: leaving would lose the change, without a
            # word.
            _logger.warning("kept the data folder: a change is not written yet")
            self._notice = _("Rature stays on this folder until the changes are saved.")
            return True
        try:
            settings.write_folder(self._private, folder)
        except OSError:
            # The folder is used all the same. The next launch does not
            # know of it: it opens the earlier choice, or asks again.
            _logger.warning("could not remember the data folder %s", folder)
        self._folder = folder
        self._app = None
        self._shown_date = None
        self.load()
        return True

    def _leave_folder_screen(self) -> None:
        self._choosing = False
        self.folder_error = None

    def load(self) -> None:
        """Open the chosen folder, or read it again on Try Again (§3.6).

        Either the views have data to show, or ``blocked`` says why not.
        Nothing is written to a folder that does not open (§2.10).
        """
        data_dir = self._data_dir
        try:
            if self._app is None:
                if not data_dir.is_absolute() or "\0" in str(data_dir):
                    # A path typed by hand: relative to nowhere on a phone,
                    # or one that no file system can hold.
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
        except DataFileNotReadyError:
            # Try Again gives the file 30 seconds more (§3.6): the views come
            # back with what memory holds, and poll() blocks again after them.
            self.blocked = None
        else:
            self.blocked = None
            self._changed_under_the_views()

    def pause(self) -> None:
        """The application left the foreground: nothing is read behind it."""
        self._foreground = False

    def resume(self) -> None:
        """Back in the foreground: read at once (§2.10).

        The user is looking, so without the 30 seconds of the poll. Behind
        a blocking message, it is Try Again without the gesture.
        """
        self._foreground = True
        if self.screen is Screen.BLOCKED:
            self.load()
        elif self.screen is Screen.VIEWS:
            self._read_again(self.app.catch_up)

    def poll(self) -> bool:
        """The re-read of every 5 seconds; whether the views changed (§2.10).

        Only in the foreground, and only under the views: a blocking
        message reads again on its own terms. The day rolls over here too,
        in memory, at 04:00 or at the first read after it (§2.5).
        """
        if not self._foreground or self.screen is not Screen.VIEWS:
            return False
        return self._read_again(self.app.poll)

    def _read_again(self, read: Callable[[], None]) -> bool:
        banner = self.app.write_failed
        try:
            read()
        except _READ_FAILURES as error:
            self.blocked = self._read_failure(error)
            return True
        except OSError:
            # As on the desktop: no gesture was lost, so no banner. The
            # next gesture meets the same error and shows it.
            if not self._reread_failing:
                _logger.warning("could not read the data file again", exc_info=True)
            self._reread_failing = True
            return False
        self._reread_failing = False
        changed = self._changed_under_the_views()
        return changed or self.app.write_failed != banner

    def _changed_under_the_views(self) -> bool:
        """Whether the data or the day moved since the views last drew them.

        A day that moves on while the companion is open says so, briefly
        (§3.19): at 04:00, or with the file of a device that passed it.
        """
        app = self.app
        today = app.session.day.date
        moved_on = self._shown_date is not None and today != self._shown_date
        if moved_on:
            self._notice = _("A new day has started.")
        self._shown_date = today
        return app.take_reloaded() or moved_on

    def perform(self, gesture: Callable[[App], object]) -> bool:
        """Run one gesture; whether it was applied (§3.6).

        Applied is not written: a gesture whose write fails is on screen
        all the same, behind the banner. A gesture that fails is never
        silent: the banner, a brief message or the blocking message says
        what happened.
        """
        done = False
        try:
            gesture(self.app)
        except OSError:
            # The change stays in memory, behind the banner: App does not
            # roll it back, and writes it again with the next gesture. A
            # read that fails never comes here: App raises it as a folder
            # out of reach.
            _logger.warning("could not write to the data folder %s", self._data_dir)
            done = True
        except _READ_FAILURES as error:
            self.blocked = self._read_failure(error)
        except DataFileNotReadyError:
            # The file may still be arriving (docs/adr/0010, "Automatic
            # re-read"): the gesture is not written, and the entry keeps
            # its text.
            self._notice = _("The data file is not ready yet. Try again in a moment.")
        except GestureRefusedError:
            self._notice = _("This task changed on another device.")
        except (LockedError, KeyError, ValueError):
            # A command the view should have made impossible: a bug, logged
            # and never shown (§3.6, "Refus métier").
            _logger.exception("refused business command")
        else:
            done = True
        # The view draws again after every gesture: what the gesture's own
        # read brought is on screen with it.
        self._changed_under_the_views()
        return done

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
