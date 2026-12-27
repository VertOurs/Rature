# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs

"""Coordinates a Session with storage behind a single injectable clock.

No gi import: this is what a graphical interface calls into, never the
other way around.
"""

from __future__ import annotations

import copy
import enum
import logging
import os
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from rature.core import dates, export, recurrence, search, stats, storage
from rature.core.merge import (
    TRACE_DAYS,
    changes,
    latest_time,
    merge,
    merge_days,
    purged,
)
from rature.core.migrations import FutureVersionError
from rature.core.models import PreparedTask, RecurringItem, ReserveItem, Task

# Cadence is part of this module's interface: ui/ may only import
# rature.core.app, and the recurring wrappers below take it as is.
from rature.core.recurrence import Cadence

# LockedError re-exported: ui/ may only import rature.core.app, and its
# mutation wrappers below raise it straight from Session.
from rature.core.session import Day, LockedError, Session, reference_date
from rature.core.storage import Store

_logger = logging.getLogger(__name__)

# docs/adr/0010, "A modification time per item": how far in this device's
# future a time can be before the technical log notes it.
_CLOCK_TOLERANCE = timedelta(minutes=5)

# docs/adr/0010, "Data from the future": how far ahead of this device's
# clock data can be and still merge. A day, for time zones and a clock that
# is off by hours.
_FUTURE_TOLERANCE = timedelta(days=1)

# docs/adr/0010, "Automatic re-read": how long every read waits for a file
# that is missing or does not load, the time for the sync tool to finish
# writing it. One constant for startup, the timer, the return of focus, a
# gesture and Try Again.
_QUIET_READ_FAILURE = timedelta(seconds=30)


class StartupOutcome(enum.Enum):
    """How a ready App came to be.

    A file newer than this build supports has no place here: it raises
    migrations.FutureVersionError straight out of open(), and no App is
    built at all, so the interface never has to handle a half-valid one.
    The same goes for an unreadable or missing data file, see below.
    """

    LOADED = enum.auto()
    FIRST_LAUNCH = enum.auto()
    STARTED_EMPTY = enum.auto()


class DataFileMissingError(Exception):
    """The data folder exists without data.json: a vanished file (§2.9).

    Not an OSError, which means a folder Rature cannot use (§3.6).
    """


class DataFileUnreadableError(Exception):
    """data.json exists but does not load: it may still be arriving (§3.6)."""


@dataclass(frozen=True, kw_only=True)
class Reach:
    """How far in time data goes: its day, and the latest change it holds."""

    day: date
    changed: datetime

    @classmethod
    def of(cls, store: Store) -> Reach:
        return cls(day=store.day.date, changed=latest_time(store))

    @classmethod
    def allowed(cls, now: datetime) -> Reach:
        """The furthest that still merges, by a clock that reads ``now``."""
        return cls(
            day=reference_date(now) + _FUTURE_TOLERANCE,
            changed=now + _FUTURE_TOLERANCE,
        )

    def ahead_of(self, now: datetime) -> timedelta:
        """How far ahead of ``now`` the data goes, zero within the tolerance."""
        if not self.exceeds(Reach.allowed(now)):
            return timedelta()
        return max(self.changed - now, self.day - reference_date(now))

    def exceeds(self, *limits: Reach) -> bool:
        """Whether the data goes further than every one of ``limits``."""
        return self.day > max(limit.day for limit in limits) or self.changed > max(
            limit.changed for limit in limits
        )

    def latest_day(self, now: datetime) -> date:
        """The day to name to the user, in the time zone of ``now``."""
        try:
            changed = reference_date(self.changed.astimezone(now.tzinfo))
        except OverflowError:
            # The last hours of the year 9999, in another time zone.
            changed = self.changed.date()
        return max(self.day, changed)


class DataFromFutureError(Exception):
    """data.json is dated more than a day after this device's clock (§2.9).

    One of the two clocks is wrong, and merging would close the day on this
    device (docs/adr/0010, "Data from the future"): nothing was merged nor
    written. The user decides: App.save_device_data or App.start_empty set
    the file aside, App.use_data_from_future or ``accepted`` in App.open
    take it as it is.

    ``has_other_data`` is whether this device holds data of its own to go
    back to, memory or the private copy: without any, setting the file
    aside starts from an empty day.
    """

    def __init__(
        self, path: Path, reach: Reach, now: datetime, *, has_other_data: bool
    ) -> None:
        super().__init__(path, reach)
        self.has_other_data = has_other_data
        self.reach = reach
        # What the message names: the date of the file, and this device's.
        self.latest_day = reach.latest_day(now)
        self.today = reference_date(now)


class DataFileNotReadyError(Exception):
    """data.json has been missing or unreadable for less than 30 seconds.

    It may still be arriving (docs/adr/0010, "Automatic re-read"): nothing
    was written, no message is due yet, and the read is to be made again.
    Its cause is the DataFileMissingError or DataFileUnreadableError that
    the same read raises once the 30 seconds are over.
    """


class DataFolderUnreachableError(Exception):
    """The data folder cannot be reached (§3.6 situation 2).

    A chosen folder that is gone or refuses access, at startup or on any
    re-read; or, while running, any folder that refuses access on the read
    before a gesture or on Try Again. Not an OSError, which means a folder
    Rature cannot use (§3.6 situation 4).
    """


class GestureRefusedError(Exception):
    """A gesture no longer applies to data that changed elsewhere (§2.9).

    Expected, not a bug: not a LockedError, KeyError or ValueError, which the
    interface treats as one (§3.6). The gesture was not written; the merge
    of the fresh data may have been (docs/adr/0010).
    """


class JoinRefusal(enum.Enum):
    """Why a folder cannot be joined (SPECIFICATION.md §2.9, §3.17)."""

    CURRENT_FOLDER = enum.auto()
    UNREACHABLE = enum.auto()
    UNREADABLE = enum.auto()
    NEWER_VERSION = enum.auto()
    FROM_FUTURE = enum.auto()


class JoinRefusedError(Exception):
    """A folder that cannot be joined: nothing was written (§3.17).

    ``dated`` is the date of the data, for the reason FROM_FUTURE only.
    """

    def __init__(
        self, folder: Path, reason: JoinRefusal, *, dated: date | None = None
    ) -> None:
        super().__init__(folder, reason)
        self.folder = folder
        self.reason = reason
        self.dated = dated


@dataclass(frozen=True, kw_only=True)
class FolderPreview:
    """What joining a folder will do, for the dialog to say first (§3.17).

    App.join takes it back and carries it out only if examining the folder
    again gives the same preview.
    """

    folder: Path
    # The moment of the examination, which names the set-aside file.
    examined_at: datetime
    has_data: bool
    has_archive: bool
    other_files: bool
    # Where the local data.json will be copied, None when nothing is set aside.
    set_aside_as: Path | None
    # The previous folder, when local archives will stay there.
    archives_stay_in: Path | None


class FolderChangedError(Exception):
    """The folder changed since the dialog showed it: nothing was written.

    Either preview is what joining would now do, or refusal says why it
    can no longer be joined, with JoinRefusedError's dated. The interface
    shows the new state (§3.17).
    """

    def __init__(
        self,
        *,
        preview: FolderPreview | None,
        refusal: JoinRefusal | None,
        dated: date | None = None,
    ) -> None:
        super().__init__(preview, refusal)
        self.preview = preview
        self.refusal = refusal
        self.dated = dated


@dataclass(frozen=True, kw_only=True)
class JoinOutcome:
    """What joining did, the preview's promise as actually kept (§3.17)."""

    set_aside: Path | None


def _default_clock() -> datetime:
    return datetime.now().astimezone()


def _short(fingerprint: str | None) -> str:
    # Enough to tell two versions of the file apart in a log line.
    return fingerprint[:12] if fingerprint is not None else "none"


def _same_folder(folder: Path, current: Path) -> bool:
    # By identity, not by text: the portal hands out its own path to a
    # folder (/run/user/…/doc/…). A current folder out of reach is not the
    # one being examined, which then fails on its own.
    try:
        return os.path.samefile(folder, current)
    except OSError:
        return False


def _examine(folder: Path, current: Path, now: datetime) -> storage.FolderContents:
    if _same_folder(folder, current):
        raise JoinRefusedError(folder, JoinRefusal.CURRENT_FOLDER)
    try:
        contents = storage.examine_folder(folder)
    except FutureVersionError as error:
        raise JoinRefusedError(folder, JoinRefusal.NEWER_VERSION) from error
    except OSError as error:
        _logger.warning(
            "cannot examine the folder %s: %s", folder, storage.cause(error)
        )
        raise JoinRefusedError(folder, JoinRefusal.UNREACHABLE) from error
    except (ValueError, KeyError, TypeError) as error:
        _logger.warning(
            "the data file of %s cannot be read (%s)", folder, type(error).__name__
        )
        raise JoinRefusedError(folder, JoinRefusal.UNREADABLE) from error
    if contents.store is not None:
        reach = Reach.of(contents.store)
        if reach.exceeds(Reach.allowed(now)):
            dated = reach.latest_day(now)
            _logger.warning("the data file of %s is dated %s", folder, dated)
            raise JoinRefusedError(folder, JoinRefusal.FROM_FUTURE, dated=dated)
    return contents


def examine_folder(
    folder: Path,
    *,
    current: Path,
    clock: Callable[[], datetime] = _default_clock,
) -> FolderPreview:
    """Look at a folder before joining it with no local data (§3.17).

    For when no App could open current, the data folder from the settings,
    out of reach: nothing will be set aside or copied. Writes nothing.
    Raises JoinRefusedError for a folder that cannot be joined.
    """
    now = clock()
    contents = _examine(folder, current, now)
    return FolderPreview(
        folder=folder,
        examined_at=now,
        has_data=contents.main is not None,
        has_archive=contents.has_archive,
        other_files=contents.other_files,
        set_aside_as=None,
        archives_stay_in=None,
    )


def confirm_folder(shown: FolderPreview, *, current: Path) -> None:
    """Examine shown.folder again before joining it with no local data (§3.17).

    The counterpart of the check App.join makes, for when no App exists: at
    the moment of the shown examination, anything different from what the
    user accepted raises FolderChangedError. Writes nothing.
    """
    try:
        again = examine_folder(
            shown.folder, current=current, clock=lambda: shown.examined_at
        )
    except JoinRefusedError as refused:
        raise FolderChangedError(
            preview=None, refusal=refused.reason, dated=refused.dated
        ) from refused
    if again != shown:
        raise FolderChangedError(preview=again, refusal=None)


def _parse(content: bytes, data_dir: Path) -> Store:
    try:
        return storage.parse_main(content, data_dir=data_dir)
    except (ValueError, KeyError, TypeError) as error:
        path = storage.main_file_path(data_dir=data_dir)
        # The kind of error, never its message: it can quote the file, and
        # the file holds the texts (SPECIFICATION.md §3.18).
        _logger.warning(
            "the data file cannot be read: %s (%s)", path, type(error).__name__
        )
        raise DataFileUnreadableError(path) from error


def _read_private_copy() -> storage.PrivateCopy | None:
    """The private copy, or None without one that loads (docs/adr/0010)."""
    try:
        return storage.read_private_copy()
    except FileNotFoundError:
        return None
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        FutureVersionError,
    ) as error:
        path = storage.private_copy_path()
        _logger.warning(
            "ignored a private copy that does not load: %s (%s)",
            path,
            type(error).__name__,
        )
        return None


def _too_old(copy: storage.PrivateCopy, day: date) -> bool:
    # docs/adr/0010, "Private copy": the traces of what was removed since
    # are kept as long, not longer.
    if copy.written_at.date() >= day - timedelta(days=TRACE_DAYS):
        return False
    _logger.info("ignored a private copy older than %d days", TRACE_DAYS)
    return True


def _private_copy_can_replace(data_dir: Path, now: datetime) -> bool:
    """Whether App.start_empty would bring data back from the private copy."""
    copy = _read_private_copy()
    return (
        copy is not None
        and _same_folder(copy.data_dir, data_dir)
        and not _too_old(copy, reference_date(now))
        and not Reach.of(copy.store).exceeds(Reach.allowed(now))
    )


def _data_from_future(
    reach: Reach, data_dir: Path, now: datetime, *, has_other_data: bool
) -> DataFromFutureError:
    error = DataFromFutureError(
        storage.main_file_path(data_dir=data_dir),
        reach,
        now,
        has_other_data=has_other_data,
    )
    _logger.warning(
        "the data file is dated %s, this device's date is %s: not merged",
        error.latest_day,
        error.today,
    )
    return error


def _write_archive(day: Day, data_dir: Path, *, create_data_dir: bool) -> None:
    """Write day's archive, merged with the one already there (docs/adr/0010).

    The other device may have archived the same day. One that does not
    load is renamed out of the way first: it cannot be merged, and is not
    lost either. One from a newer version raises FutureVersionError, like
    the main file: never written over (SPECIFICATION.md §2.9). Raises
    OSError for a folder or file it cannot reach.
    """
    try:
        earlier = storage.archived_day(day.date, data_dir=data_dir)
    except (ValueError, KeyError, TypeError):
        aside = storage.set_archive_aside(day.date, data_dir=data_dir)
        _logger.warning("set an archive that does not load aside: %s", aside)
        earlier = None
    if earlier is not None:
        day = merge_days(earlier, day)
    storage.archive(day, data_dir=data_dir, create_data_dir=create_data_dir)


def _check_reachable(data_dir: Path) -> None:
    # SPECIFICATION.md §3.6 situation 2: a chosen folder that is gone or
    # refuses access, the portal's access removed included.
    try:
        os.stat(data_dir)
    except OSError as error:
        _logger.warning(
            "cannot reach the data folder %s: %s", data_dir, storage.cause(error)
        )
        raise DataFolderUnreachableError(data_dir) from error


def _set_file_aside(now: datetime, data_dir: Path) -> None:
    # Called once the reading error is handled, never from inside its
    # except block: an OSError raised here would carry that error as its
    # context, and the interface logs the whole chain. The message of a
    # reading error can quote the file, which holds the texts (§3.18).
    aside = storage.set_aside(now, data_dir=data_dir)
    _logger.warning("set the data file aside: %s", aside)


def _made(result: object) -> str:
    """What a gesture created, for the log: an identifier, never a text."""
    if isinstance(result, Task):
        return f": task {result.id}, number {result.num}"
    if isinstance(result, (PreparedTask, ReserveItem, RecurringItem)):
        return f": item {result.id}"
    return ""


class _Patience:
    """The 30 seconds a missing or unreadable data.json is waited for.

    docs/adr/0010, "Automatic re-read": they count from the first read that
    failed, by this device's clock, and start again after a read that
    succeeds or when the user asks to try again.
    """

    def __init__(self) -> None:
        self._failing_since: datetime | None = None

    def start_again(self) -> None:
        self._failing_since = None

    def lasts(self, now: datetime) -> bool:
        """Whether a read that just failed, at now, is still waited for."""
        if self._failing_since is None:
            self._failing_since = now
        return now - self._failing_since < _QUIET_READ_FAILURE


class App:
    """Coordinates a Session with storage, behind a single injectable clock.

    A save failure in the middle of a mutation raises, and the in-memory
    Session mutation it followed is not rolled back. Undoing it would need
    a snapshot and restore around every mutation, harder to get right than
    it looks, for a failure mode (disk I/O erroring mid-write) that already
    surfaces immediately as a raised exception the caller cannot silently
    ignore.
    """

    def __init__(
        self,
        *,
        data_dir: Path,
        session: Session,
        clock: Callable[[], datetime],
        startup: StartupOutcome,
        chosen: bool = False,
    ) -> None:
        self.data_dir = data_dir
        # A folder the user chose (§2.9): never created, its rights untouched.
        self._chosen = chosen
        self.session = session
        self.clock = clock
        self.startup = startup
        # Days rolled over in memory and not yet archived, oldest first: the
        # first gesture writes them (SPECIFICATION.md §2.5). More than one
        # when the application stays open several nights without a gesture.
        self._pending_archives: list[Day] = []
        # Dates archived since take_written_archives last ran.
        self._written_archives: list[date] = []
        # The main file as last read or written, None until there is one.
        self._fingerprint: str | None = None
        # A write failed and its change lives only in memory (§2.9).
        self._write_failed = False
        # The failed write was a merge's, outside a gesture: the next read
        # tries it again (docs/adr/0010, "When the merge writes").
        self._merge_unsaved = False
        # How long a re-read has found the file unreadable or missing.
        self._patience = _Patience()
        # Fresh data was merged into memory since take_reloaded last ran.
        self._reloaded = False
        # Identifiers of this device's deletions since launch, most recent
        # last (SPECIFICATION.md §3.2, ADR 0009). Here rather than in Session
        # because it outlives the data it points into.
        self._undo_stack: list[str] = []
        # How far ahead of the clock the data the user chose to use anyway
        # goes (docs/adr/0010, "Data from the future"): for this session.
        self._accepted_ahead = timedelta()
        # A private copy from the future that could not be renamed.
        self._private_copy_stays = False
        self._conflict_copies = False
        self._look_for_conflict_copies()

    @property
    def can_undo(self) -> bool:
        """A deletion made on this device today can still be undone."""
        return bool(self._undo_stack)

    @classmethod
    def open(
        cls,
        data_dir: Path | None = None,
        *,
        chosen: bool = False,
        clock: Callable[[], datetime] = _default_clock,
        accepted: Reach | None = None,
    ) -> App:
        """Load the data file, then catch up on any due rollover.

        Returns an App whose day already matches the current reference
        date (SPECIFICATION.md §2.5): the caller never has to know a
        rollover happened, let alone run it itself. Never replaces a file
        (§2.9): a first launch starts on an empty day in memory, born on
        disk with the first gesture, and a loaded file is written only to
        merge the private copy into it (docs/adr/0010). Raises
        DataFileMissingError or DataFileUnreadableError for start_empty to
        settle once the user has decided, FutureVersionError for a newer
        file, and OSError for a folder or file it cannot reach (§3.6).
        DataFromFutureError for a file dated after tomorrow, unless it goes
        no further than ``accepted``, the reach the user was shown.

        chosen is for a folder the user chose (§2.9, §3.17): absent or
        refusing access, it raises DataFolderUnreachableError, never a first
        launch, and its rights are never changed.
        """
        resolved_dir = data_dir if data_dir is not None else storage.xdg_data_dir()
        _logger.info("starting, data directory: %s", resolved_dir)
        if chosen:
            _check_reachable(resolved_dir)
        storage.remove_stale_temp_files(data_dir=resolved_dir)
        if storage.data_dir_exists(data_dir=resolved_dir):
            app = cls._load(resolved_dir, clock, chosen=chosen, accepted=accepted)
        else:
            app = cls._empty(resolved_dir, clock, StartupOutcome.FIRST_LAUNCH)
        app.ensure_day()
        app.log_context()
        return app

    @classmethod
    def start_empty(
        cls,
        data_dir: Path,
        *,
        chosen: bool = False,
        clock: Callable[[], datetime] = _default_clock,
        from_future: bool = False,
    ) -> App:
        """The user's confirmed way out of a file that does not open (§3.6).

        Reads again first: a file delivered while the confirmation was open is
        opened as at startup, never replaced. Otherwise a file that is
        unreadable is set aside, or one from the future if ``from_future`` says
        that the user was told, and the empty day is written at once: the
        confirmation is the gesture. This folder's private copy is
        merged into that day first, as into a file that loads (docs/adr/0010,
        "Private copy"): what this device wrote last is written back, never
        replaced by the empty day. A failed write leaves write_failed set, for
        the banner of §3.6 situation 3. A failed set-aside raises OSError,
        situation 4.
        """
        in_the_way = False
        try:
            return cls.open(data_dir, chosen=chosen, clock=clock)
        except DataFileMissingError:
            pass
        except DataFileUnreadableError:
            in_the_way = True
        except DataFromFutureError:
            if not from_future:
                raise
            in_the_way = True
        if in_the_way:
            _set_file_aside(clock(), data_dir)
        app = cls._empty(data_dir, clock, StartupOutcome.STARTED_EMPTY, chosen=chosen)
        app._take_private_copy(Store.from_session(app.session))
        if app._fingerprint is None and not app._write_failed:
            # No copy to merge, or one that adds nothing: the merge wrote
            # nothing, and the empty day still has to reach the disk.
            app._save_confirmed()
        app.log_context()
        return app

    def save_device_data(self, *, from_future: bool = False) -> None:
        """The user's confirmed way out of a failed re-read while running (§3.6).

        Memory holds the last successful read, reserve and recurring tasks
        included, so that is what gets written, never an empty day. Reads again
        first: a file delivered while the confirmation was open is merged, never
        replaced. Otherwise a file that is unreadable is set aside, or one from
        the future if ``from_future`` says that the user was told, and memory is
        written at once: an empty day if memory is from the future as well.
        After a failed write, the next gesture writes without asking: the user
        has already chosen. A failed set-aside raises OSError, situation 4.
        """
        in_the_way = False
        try:
            self.reread()
        except DataFileMissingError:
            pass
        except DataFileUnreadableError:
            in_the_way = True
        except DataFromFutureError:
            if not from_future:
                raise
            in_the_way = True
        else:
            return
        if in_the_way:
            _set_file_aside(self.clock(), self.data_dir)
        if from_future and self._memory_from_future():
            self._leave_memory(Store(day=Day(date=reference_date(self.clock()))))
        self._fingerprint = None
        self._save_confirmed()

    def use_data_from_future(self, accepted: Reach) -> None:
        """The other way out of DataFromFutureError: merge the file as it is.

        ``accepted`` is the reach the user was shown: a file that goes
        further since raises again. Data as far ahead of the clock then merges
        for the rest of the session: the other device keeps moving.
        """
        _logger.info("the user accepted data dated %s", accepted.day)
        self._read_again(accepted=accepted)
        self._patience.start_again()

    def _save_confirmed(self) -> None:
        # The confirmation is the gesture. A failed write leaves write_failed
        # set, for the banner of §3.6 situation 3.
        try:
            self._save()
        except OSError as error:
            _logger.warning(
                "could not write the data in %s: %s",
                self.data_dir,
                storage.cause(error),
            )

    def log_context(self) -> None:
        """Note the data folder and what memory holds in the detailed log.

        SPECIFICATION.md §3.18: counts and identifiers only, never a text.
        At the end of every opening, and when the detailed log is switched
        on while running, so that the file says what it starts from.
        """
        if not _logger.isEnabledFor(logging.DEBUG):
            return
        session = self.session
        _logger.debug(
            "data folder: %s (%s)",
            self.data_dir,
            storage.describe_folder(self.data_dir, chosen=self._chosen),
        )
        _logger.debug(
            "in memory: day %s, %d tasks, %d deletions, counter %d, %s; "
            "reserve %d, tomorrow %d, recurring %d, traces %d; "
            "fingerprint %s, %d archives to write, write failed: %s",
            session.day.date,
            len(session.day.tasks),
            len(session.day.deletions),
            session.day.counter,
            "frozen" if session.day.locked else "not frozen",
            len(session.reserve),
            len(session.tomorrow),
            len(session.recurring),
            len(session.day.removed) + len(session.removed),
            _short(self._fingerprint),
            len(self._pending_archives),
            self._write_failed,
        )

    @classmethod
    def _load(
        cls,
        data_dir: Path,
        clock: Callable[[], datetime],
        *,
        chosen: bool,
        accepted: Reach | None = None,
    ) -> App:
        path = storage.main_file_path(data_dir=data_dir)
        try:
            content = storage.read_main(data_dir=data_dir)
        except FileNotFoundError as error:
            _logger.warning("the data file is missing: %s", path)
            raise DataFileMissingError(path) from error
        store = _parse(content, data_dir)
        now = clock()
        reach = Reach.of(store)
        limits = [Reach.allowed(now)] + ([accepted] if accepted is not None else [])
        if reach.exceeds(*limits):
            raise _data_from_future(
                reach,
                data_dir,
                now,
                has_other_data=_private_copy_can_replace(data_dir, now),
            )
        if not chosen:
            # Never on a chosen folder (§2.9): its rights belong to the user.
            try:
                storage.restrict_data_dir_permissions(data_dir=data_dir)
            except OSError as error:
                # Self-healing, not a startup requirement (ADR 0003 addendum):
                # the folder exists, since the file was just read from it, and
                # a permission narrowing is nice, not essential, to have.
                _logger.warning(
                    "could not restrict data directory permissions: %s: %s",
                    data_dir,
                    storage.cause(error),
                )
        app = cls(
            data_dir=data_dir,
            session=store.into_session(),
            clock=clock,
            startup=StartupOutcome.LOADED,
            chosen=chosen,
        )
        app._fingerprint = storage.fingerprint(content)
        app._accepted_ahead = reach.ahead_of(now)
        app._take_private_copy(store)
        return app

    def _take_private_copy(self, file: Store) -> None:
        # docs/adr/0010, "Private copy": a change the sync tool overwrote
        # while Rature was closed comes back, merged with the file at
        # startup, or with the empty day of start_empty. Only a copy of
        # this folder, recent enough that the file still holds the traces
        # of what was removed since.
        copy = _read_private_copy()
        if copy is None:
            return
        if not _same_folder(copy.data_dir, self.data_dir):
            _logger.info("ignored the private copy of another data folder")
            return
        now = self.clock()
        # A file from the future, used anyway, would make any copy too old.
        if _too_old(copy, min(file.day.date, reference_date(now))):
            return
        if Reach.of(copy.store).exceeds(self._furthest(now)):
            # docs/adr/0010, "Data from the future": kept under another
            # name, since the next write replaces the copy.
            self._set_private_copy_aside(now)
            return
        self._merge(copy.store, file)

    def _set_private_copy_aside(self, now: datetime) -> None:
        try:
            aside = storage.set_private_copy_aside(now)
        except OSError as error:
            _logger.warning(
                "could not set aside a private copy from the future: %s",
                storage.cause(error),
            )
            self._private_copy_stays = True
        else:
            _logger.warning("set aside a private copy from the future: %s", aside)
            self._private_copy_stays = False

    def _furthest(self, now: datetime) -> Reach:
        """How far data may go: a day ahead, or what the user accepted."""
        try:
            return Reach.allowed(now + self._accepted_ahead)
        except OverflowError:
            # Accepted up to the year 9999: nothing goes further.
            return Reach(day=date.max, changed=datetime.max.replace(tzinfo=UTC))

    def _memory_from_future(self) -> bool:
        # docs/adr/0010, "Data from the future": this device's own clock was
        # ahead, and was set right while Rature was running.
        reach = Reach.of(Store.from_session(self.session))
        return reach.exceeds(self._furthest(self.clock()))

    def _leave_memory(self, store: Store) -> None:
        """Take ``store`` in place of a memory from the future, kept aside.

        What memory holds was dated by a clock since set right: merged, it
        would take every device to that date.
        """
        self._keep_private_copy(Store.from_session(self.session))
        self._set_private_copy_aside(self.clock())
        if not self._write_failed:
            # Rolled over by the wrong clock alone. After a failed write they
            # may hold the only version of a change: archived, then merged.
            self._pending_archives.clear()
        self.session = store.into_session()
        self._write_failed = False
        self._merge_unsaved = False
        self._filter_undo_stack()
        self._reloaded = True
        self.ensure_day()

    @classmethod
    def _empty(
        cls,
        data_dir: Path,
        clock: Callable[[], datetime],
        startup: StartupOutcome,
        *,
        chosen: bool = False,
    ) -> App:
        return cls(
            data_dir=data_dir,
            session=Session(Day(date=reference_date(clock()))),
            clock=clock,
            startup=startup,
            chosen=chosen,
        )

    def ensure_day(self) -> Day | None:
        """Run the SPECIFICATION.md §2.5 rollover in memory if due.

        Never writes: the first gesture does, through _save. Returns the day
        it rolled away from, or None when nothing was due. The undo stack
        empties here, since the journal leaves with the day.
        """
        now = self.clock()
        if not self.session.rollover_due(now):
            return None
        archived = self.session.roll_over(now)
        self._undo_stack.clear()
        self._pending_archives.append(archived)
        _logger.info(
            "day rolled over from %s to %s", archived.date, self.session.day.date
        )
        _logger.debug(
            "rollover: %d tasks in the day that ended, %d in the day that "
            "opens; reserve %d, tomorrow %d, %d archives to write",
            len(archived.tasks),
            len(self.session.day.tasks),
            len(self.session.reserve),
            len(self.session.tomorrow),
            len(self._pending_archives),
        )
        return archived

    def archives(self) -> list[date]:
        """Dates with an archived day, most recent first."""
        return storage.list_archives(data_dir=self.data_dir)

    def search_archives(self, query: str) -> list[date]:
        """SPECIFICATION.md §3.13: archived dates holding a task that matches query.

        Same order as archives(), most recent first. A query that is empty
        or only whitespace returns archives() unchanged. An archive that
        fails to read is skipped, never raised: one unreadable file does
        not sink the whole search (§3.5, §3.13). Matching is the case- and
        accent-insensitive substring test of search.day_matches.
        """
        if not query.strip():
            return self.archives()
        matches: list[date] = []
        for day_date in self.archives():
            try:
                day = self.read_archive(day_date)
            except (OSError, ValueError, KeyError, TypeError, FutureVersionError):
                continue
            if search.day_matches(day, query):
                matches.append(day_date)
        return matches

    def read_archive(self, day_date: date) -> Day:
        """Load one archived day. See storage.load_archive for what can raise."""
        return storage.load_archive(day_date, data_dir=self.data_dir)

    def archive_matches(self, day: Day, query: str) -> bool:
        """SPECIFICATION.md §3.13's match test against an already-loaded day.

        The Archives window reads each archive once (read_archive) and
        keeps the Day for its lifetime, then filters with this instead of
        search_archives, which would reread every file per keystroke.
        ui/ goes through App and never imports rature.core.search.
        """
        return search.day_matches(day, query)

    def statistics(self) -> list[tuple[date, stats.DayCounts]]:
        """SPECIFICATION.md §3.14: (date, counts) per archived day.

        Most recent first, exactly archives()' order. An archive that fails
        to read is skipped, never raised, like search_archives (§3.13).
        Per-period totals are summed in the interface, not here.
        """
        rows: list[tuple[date, stats.DayCounts]] = []
        for day_date in self.archives():
            try:
                day = self.read_archive(day_date)
            except (OSError, ValueError, KeyError, TypeError, FutureVersionError):
                continue
            rows.append((day_date, stats.day_counts(day)))
        return rows

    def archived_session(self, day_date: date) -> Session:
        """A read-only Session wrapping one archived day.

        SPECIFICATION.md §3.2: block order (struck above active) is
        Session.view()'s, never recomputed in the interface. This gives the
        Archives window (§3.5) the same struck/active split the Day view
        reads from the live session. Raises whatever read_archive raises.
        """
        return Session(self.read_archive(day_date))

    def archive_session_from(self, day: Day) -> Session:
        """A read-only Session around an already-loaded archived Day.

        Same result as archived_session(day_date), for a caller that holds
        the Day itself: the Archives window caches parsed archives and
        should not reread the file to render one. Keeps Session out of ui/
        (ARCHITECTURE.md: only App bridges ui/ to core/).
        """
        return Session(day)

    def day_text(self) -> str:
        """SPECIFICATION.md §3.12: the current day as plain text."""
        return export.day_text(self.session)

    def archived_day_text(self, day_date: date) -> str:
        """SPECIFICATION.md §3.12: an archived day as plain text.

        Raises whatever archived_session raises for a missing or unreadable
        archive.
        """
        return export.day_text(self.archived_session(day_date))

    def take_written_archives(self) -> list[date]:
        """Dates archived since the last call, for the windows that show them.

        Filled by the write of a gesture (§2.5), even if the main file then
        fails: the archive is on disk either way (§3.6 situation 3).
        """
        written, self._written_archives = self._written_archives, []
        return written

    def _save(self) -> None:
        # SPECIFICATION.md §2.5: the archives, oldest first, then the main
        # file. Each archive leaves the list once on disk, so a later retry
        # writes only what is still missing, and a failed archive stops
        # everything after it.
        self._write_failed = True
        # docs/adr/0010, "Removals leave a trace": the file-level traces are
        # purged at every write, from the date of the day written, never
        # from the clock.
        self.session.removed = purged(self.session.removed, self.session.day.date)
        while self._pending_archives:
            day = self._pending_archives[0]
            _write_archive(day, self.data_dir, create_data_dir=not self._chosen)
            del self._pending_archives[0]
            self._written_archives.append(day.date)
        store = Store.from_session(self.session)
        self._fingerprint = storage.save(
            store, data_dir=self.data_dir, create_data_dir=not self._chosen
        )
        self._write_failed = False
        self._merge_unsaved = False
        _logger.debug(
            "wrote the data file: day %s, fingerprint %s",
            store.day.date,
            _short(self._fingerprint),
        )
        self._keep_private_copy(store)
        self._look_for_conflict_copies()

    def _keep_private_copy(self, store: Store) -> None:
        # docs/adr/0010, "Private copy": after every successful write. The
        # data file is written: a copy that fails costs only the next
        # startup's safety net, never the gesture.
        if self._private_copy_stays:
            self._set_private_copy_aside(self.clock())
            if self._private_copy_stays:
                return
        try:
            storage.keep_private_copy(
                store, data_dir=self.data_dir, written_at=self.clock()
            )
        except OSError as error:
            path = storage.private_copy_path()
            _logger.warning(
                "could not keep the private copy: %s: %s", path, storage.cause(error)
            )

    def _look_for_conflict_copies(self) -> None:
        # SPECIFICATION.md §3.17: at startup, with every read of the main file
        # and after every write. A folder that cannot be listed says nothing
        # about the copies, so the last answer stands.
        try:
            self._conflict_copies = storage.has_conflict_copies(data_dir=self.data_dir)
        except OSError as error:
            _logger.warning(
                "could not look for conflict copies in %s: %s",
                self.data_dir,
                storage.cause(error),
            )

    @property
    def has_conflict_copies(self) -> bool:
        """Whether a conflict copy existed at the last look (§3.17)."""
        return self._conflict_copies

    def reread(self) -> bool:
        """Read the main file again, and merge what changed (§2.9).

        docs/adr/0010, "When the merge writes": a changed file is merged
        with memory, and the result written at once if it differs from the
        file, pending archives first. A failed write of the merge keeps it
        in memory and sets write_failed, as after a gesture; the next read
        tries again, the file changed or not.

        Returns whether the file changed. An unchanged file leaves memory
        alone, a due rollover included: the gesture applies to the day on
        screen, and the timer rolls over within the minute. Raises what
        open() raises for a file that vanished, no longer loads or is dated
        in the future, and
        DataFolderUnreachableError for a chosen folder that is gone. A folder
        that refuses access raises OSError as is: what it means depends on
        the caller (§3.1, §3.6).

        A read that succeeds, whoever asked for it, starts the 30 seconds
        again that poll, a gesture and Try Again wait for a file.
        """
        changed = self._read_again()
        self._patience.start_again()
        return changed

    def _read_again(self, *, accepted: Reach | None = None) -> bool:
        self._look_for_conflict_copies()
        try:
            content = storage.read_main(data_dir=self.data_dir)
        except FileNotFoundError as error:
            if self._chosen:
                _check_reachable(self.data_dir)
            if self._fingerprint is None:
                # Not written yet: a first launch, or a failed write.
                if self._memory_from_future() and not self._write_failed:
                    self._leave_memory(
                        Store(day=Day(date=reference_date(self.clock())))
                    )
                return False
            path = storage.main_file_path(data_dir=self.data_dir)
            _logger.warning("the data file is missing: %s", path)
            raise DataFileMissingError(path) from error
        digest = storage.fingerprint(content)
        memory_from_future = self._memory_from_future()
        if digest == self._fingerprint and not memory_from_future:
            if self._merge_unsaved:
                self._write_merge()
            return False
        # Parsed before the fingerprint is taken: a file that does not load
        # must stay "changed", so that every read raises again (§3.6).
        fresh = _parse(content, self.data_dir)
        now = self.clock()
        reach = Reach.of(fresh)
        limits = [self._furthest(now)] + ([accepted] if accepted is not None else [])
        if reach.exceeds(*limits):
            raise _data_from_future(
                reach, self.data_dir, now, has_other_data=not memory_from_future
            )
        self._accepted_ahead = max(self._accepted_ahead, reach.ahead_of(now))
        _logger.debug(
            "the data file changed: fingerprint %s, was %s",
            _short(digest),
            _short(self._fingerprint),
        )
        self._fingerprint = digest
        if self._memory_from_future():
            self._leave_memory(fresh)
            return True
        self._merge(Store.from_session(self.session), fresh)
        self._reloaded = True
        return True

    def _merge(self, mine: Store, fresh: Store) -> None:
        """Merge ``mine`` with the file's ``fresh`` data, writing if needed.

        docs/adr/0010: ``mine`` is memory, or the private copy at startup.
        """
        memory = Store.from_session(self.session)
        merged = merge(mine, fresh)
        _logger.debug(
            "merging: this device holds the day %s, the file the day %s, "
            "the result the day %s",
            mine.day.date,
            fresh.day.date,
            merged.store.day.date,
        )
        if merged.store.to_dict() != memory.to_dict():
            # docs/adr/0010, "Technical log": counts only, never a text. A
            # merge that only reorders or freezes logs zeros.
            changed = changes(memory, merged.store)
            _logger.info(
                "merged the data file: %d added, %d removed, %d replaced, "
                "%d renumbered",
                changed.added,
                changed.removed,
                changed.replaced,
                changed.renumbered,
            )
        latest = latest_time(fresh)
        if latest > self.clock() + _CLOCK_TOLERANCE:
            _logger.warning("the data file holds a time in the future: %s", latest)
        if merged.ended is not None:
            self._add_pending_archive(merged.ended)
        self.session = merged.store.into_session()
        self._filter_undo_stack()
        # docs/adr/0010, "When the merge writes": compared on the data, not
        # on the bytes. A merge equal to the file writes nothing, which ends
        # the back and forth between two open devices; with no archive left
        # to write, nothing then lives only in memory.
        if merged.store.to_dict() != fresh.to_dict():
            _logger.debug("the merge differs from the file: writing it")
            self._write_merge()
        else:
            _logger.debug("the merge equals the file: nothing to write")
            if not self._pending_archives:
                self._write_failed = False
                self._merge_unsaved = False
        self.ensure_day()

    def _write_merge(self) -> None:
        # docs/adr/0010, "When the merge writes": a failed write outside a
        # gesture is a gesture's failed write (§3.6 situation 3), never a
        # reason to stop: the merge stays in memory, write_failed shows the
        # banner, and the next read tries again.
        try:
            self._save()
        except OSError as error:
            if not self._merge_unsaved:
                _logger.warning(
                    "could not write the merged data in %s: %s",
                    self.data_dir,
                    storage.cause(error),
                )
            self._merge_unsaved = True

    def _add_pending_archive(self, day: Day) -> None:
        """Keep ``day`` to archive, merged with a pending day of its date."""
        for index, pending in enumerate(self._pending_archives):
            if pending.date == day.date:
                self._pending_archives[index] = merge_days(pending, day)
                return
        self._pending_archives.append(day)
        self._pending_archives.sort(key=lambda pending: pending.date)

    def _filter_undo_stack(self) -> None:
        # SPECIFICATION.md §3.2: only entries still in the journal can be
        # undone. A merge, or a task back in the day, can take one out.
        journal = {entry.id for entry in self.session.day.deletions}
        self._undo_stack = [item for item in self._undo_stack if item in journal]

    def examine(self, folder: Path) -> FolderPreview:
        """What joining folder would do, writing nothing (§3.17).

        Raises JoinRefusedError for a folder that cannot be joined.
        """
        preview, _ = self._preview(folder, self.clock())
        return preview

    def _preview(
        self, folder: Path, now: datetime
    ) -> tuple[FolderPreview, storage.FolderContents]:
        contents = _examine(folder, self.data_dir, now)
        has_data = contents.main is not None
        aside = None
        if has_data and self._fingerprint is not None:
            aside = storage.set_aside_path(now, data_dir=self.data_dir)
        copies_archives = not has_data and not contents.has_archive
        preview = FolderPreview(
            folder=folder,
            examined_at=now,
            has_data=has_data,
            has_archive=contents.has_archive,
            other_files=contents.other_files,
            set_aside_as=aside,
            archives_stay_in=(
                None
                if copies_archives or not self._has_local_archives()
                else self.data_dir
            ),
        )
        return preview, contents

    def _has_local_archives(self) -> bool:
        # Days rolled over in memory count, unless the previous folder does
        # not exist: a first launch before any gesture keeps none of them.
        if not storage.data_dir_exists(data_dir=self.data_dir):
            return False
        return bool(self._pending_archives) or bool(self.archives())

    def join(self, shown: FolderPreview) -> JoinOutcome:
        """Make shown.folder the data folder, as the dialog said (§2.9, §3.17).

        Joining writes, so it reads again first, like a gesture, and raises
        what a gesture raises when that fails, with nothing written. Then the
        folder is examined again, at the moment of the shown examination:
        anything different from what the user accepted raises
        FolderChangedError, with nothing written.

        A data.json there is loaded from the bytes that examination read,
        backup before migration included, before anything else is written:
        a failure leaves the previous folder as it was. Then the local file
        is set aside under the name the dialog gave. With no data.json,
        memory is written there, and the archives go along if the folder has
        no archive/. Days rolled over in memory are written to the previous
        folder first: they are local archives like the others. An OSError on
        a later write stops the join there and goes up; nothing before it is
        undone.
        """
        self._read_before_writing()
        try:
            preview, contents = self._preview(shown.folder, shown.examined_at)
        except JoinRefusedError as refused:
            raise FolderChangedError(
                preview=None, refusal=refused.reason, dated=refused.dated
            ) from refused
        if preview != shown:
            raise FolderChangedError(preview=preview, refusal=None)
        folder = shown.folder
        taken = None
        if contents.main is not None:
            taken = _parse(contents.main, folder), contents.main
        try:
            if storage.data_dir_exists(data_dir=self.data_dir):
                self._write_pending_archives()
            # A first launch before any gesture: its folder does not exist,
            # and its days rolled over in memory are empty. Nothing to keep.
            self._pending_archives.clear()
            if taken is None:
                outcome = self._copy_into(preview)
            else:
                outcome = self._take(preview, *taken)
        except OSError as error:
            _logger.warning(
                "could not join the data folder %s: %s", folder, storage.cause(error)
            )
            raise
        self.data_dir = folder
        self._chosen = True
        self._write_failed = False
        self._merge_unsaved = False
        # docs/adr/0010, "Private copy": joining starts it again from zero.
        self._forget_private_copy()
        self._undo_stack.clear()
        self._reloaded = True
        self._look_for_conflict_copies()
        self.ensure_day()
        _logger.info("joined the data folder %s", folder)
        self.log_context()
        return outcome

    def _forget_private_copy(self) -> None:
        try:
            storage.forget_private_copy()
        except OSError as error:
            path = storage.private_copy_path()
            _logger.warning(
                "could not remove the private copy: %s: %s", path, storage.cause(error)
            )

    def _write_pending_archives(self) -> None:
        # The previous folder exists: never created here, whoever chose it.
        while self._pending_archives:
            _write_archive(
                self._pending_archives[0], self.data_dir, create_data_dir=False
            )
            del self._pending_archives[0]

    def _take(
        self, preview: FolderPreview, store: Store, content: bytes
    ) -> JoinOutcome:
        aside = None
        if preview.set_aside_as is not None:
            # A copy, never a rename: the previous folder may be synchronised,
            # and its data.json must stay for the other devices (#235).
            aside = storage.copy_aside(preview.examined_at, data_dir=self.data_dir)
            _logger.info("kept a copy of the local data file: %s", aside)
        if self._write_failed:
            # SPECIFICATION.md §2.9, known limits.
            _logger.warning("joined data replaced a change that could not be saved")
        self.session = store.into_session()
        self._fingerprint = storage.fingerprint(content)
        return JoinOutcome(set_aside=aside)

    def _copy_into(self, preview: FolderPreview) -> JoinOutcome:
        folder = preview.folder
        copied = storage.copy_archives(source=self.data_dir, target=folder)
        self._fingerprint = storage.save(
            Store.from_session(self.session), data_dir=folder, create_data_dir=False
        )
        if not copied and preview.archives_stay_in is None and self.archives():
            # The preview promised a copy, but archive/ arrived meanwhile: a
            # race of milliseconds, too rare for a message of its own.
            _logger.warning("local archives stayed in %s", self.data_dir)
        return JoinOutcome(set_aside=None)

    def _read_before_writing(self) -> bool:
        """Read again before a gesture or a join (§2.9, §3.6).

        As reread, with two differences. A file missing or unreadable for
        less than 30 seconds raises DataFileNotReadyError: the same wait as
        poll, counted from the same first failure, and nothing is written
        meanwhile. A folder refusing access is out of reach: nothing failed
        to write, so the write-failure banner would be wrong.
        """
        try:
            return self.reread()
        except (DataFileUnreadableError, DataFileMissingError) as error:
            if self._patience.lasts(self.clock()):
                _logger.debug("the data file is not ready yet: nothing is written")
                raise DataFileNotReadyError(*error.args) from error
            raise
        except OSError as error:
            _logger.warning(
                "cannot reach the data folder %s: %s",
                self.data_dir,
                storage.cause(error),
            )
            raise DataFolderUnreachableError(self.data_dir) from error

    def try_again(self) -> bool:
        """Read again on Try Again while running (§3.6).

        The user asks to wait for the file once more: the 30 seconds start
        again, so a file still missing or unreadable raises
        DataFileNotReadyError, and the message comes back only once they are
        over. A folder refusing access is out of reach at once: the message
        the user can quit from comes back.
        """
        self._patience.start_again()
        return self._read_before_writing()

    def catch_up(self) -> None:
        """Take what changed elsewhere and a due rollover: poll's read.

        Writes only a merge that differs from the file (docs/adr/0010): an
        unchanged file with no rollover due leaves memory untouched, so
        nothing needs rebuilding, and a due rollover waits for a gesture.
        Without poll's patience: a file missing or unreadable raises at once.
        """
        self.reread()
        self.ensure_day()

    def poll(self) -> None:
        """Read again without a gesture (docs/adr/0010, "Automatic re-read").

        Every few seconds, and on return of focus. As catch_up, except that
        a file found unreadable or missing is ignored for 30 seconds, by
        this device's clock, the time for the sync tool to finish writing
        it. Past that, the error goes up as from catch_up, at every call,
        until a read succeeds again (reread) or the user asks to try again.
        """
        try:
            self.catch_up()
        except (DataFileUnreadableError, DataFileMissingError):
            if self._patience.lasts(self.clock()):
                return
            raise

    @property
    def has_local_data(self) -> bool:
        """Whether joining a folder has data of this device to keep (§3.17).

        False only on a first launch before any gesture: then a folder
        without data.json leads to the empty-day confirmation, not to a copy.
        A first gesture whose write failed lives in memory, and counts.
        """
        return self._fingerprint is not None or self._write_failed

    @property
    def write_failed(self) -> bool:
        """Whether a change lives only in memory after a failed write."""
        return self._write_failed

    def take_reloaded(self) -> bool:
        """Whether fresh data was merged into memory since the last call."""
        reloaded, self._reloaded = self._reloaded, False
        return reloaded

    def _gesture[T](
        self, name: str, apply: Callable[[Session], T], target: str | None = None
    ) -> T:
        """One gesture (§2.9): read again, apply once, write.

        name and target are for the detailed log (§3.18): the action and
        the identifier it aims at, never a text.

        A file missing or unreadable for less than 30 seconds stops the
        gesture with DataFileNotReadyError, unwritten (_read_before_writing).
        Refused on data that changed, the gesture raises GestureRefusedError
        and memory is exactly the data as merged: the gesture is not written,
        the merge was if it differed from the file (docs/adr/0010). On data
        that did not change, a refusal stays the bug it always was, and
        raises as is. A failed write leaves the change in memory, see the
        class docstring.
        """
        # SPECIFICATION.md §3.6 situation 2: a read refused before a gesture
        # is out of reach, not a failed write.
        _logger.debug("gesture %s%s", name, f" on {target}" if target else "")
        fresh = copy.deepcopy(self.session) if self._read_before_writing() else None
        try:
            result = apply(self.session)
        except (LockedError, KeyError, ValueError) as error:
            if fresh is None:
                _logger.debug("gesture %s refused: %s", name, type(error).__name__)
                raise
            self.session = fresh
            _logger.info("the gesture %s no longer applies to the fresh data", name)
            raise GestureRefusedError from error
        _logger.debug("gesture %s applied%s", name, _made(result))
        self._filter_undo_stack()
        try:
            self._save()
        except OSError as error:
            # Not every failure comes from the file itself: a folder that
            # cannot be created, an archive that cannot be merged (§3.18).
            _logger.warning(
                "could not write the gesture %s in %s: %s",
                name,
                self.data_dir,
                storage.cause(error),
            )
            raise
        return result

    # Mutations below name the matching Session method for _gesture, and
    # supply now/today from self.clock() where the operation needs one.
    # Business errors (LockedError, KeyError, ValueError) come straight from
    # Session when the data did not change.

    def add(self, text: str) -> Task:
        return self._gesture("add", lambda session: session.add(text, now=self.clock()))

    def add_struck(self, text: str) -> Task:
        return self._gesture(
            "add_struck", lambda session: session.add_struck(text, now=self.clock())
        )

    def strike(self, task_id: str) -> None:
        self._gesture(
            "strike",
            lambda session: session.strike(task_id, now=self.clock()),
            task_id,
        )

    def unstrike(self, task_id: str) -> None:
        self._gesture(
            "unstrike",
            lambda session: session.unstrike(task_id, now=self.clock()),
            task_id,
        )

    def rename(self, task_id: str, text: str) -> None:
        self._gesture(
            "rename",
            lambda session: session.rename(task_id, text, now=self.clock()),
            task_id,
        )

    def set_priority(self, task_id: str, *, priority: bool) -> None:
        self._gesture(
            "set_priority",
            lambda session: session.set_priority(
                task_id, priority=priority, now=self.clock()
            ),
            f"{task_id} to {priority}",
        )

    def delete(self, task_id: str) -> None:
        def apply(session: Session) -> None:
            session.delete(task_id, now=self.clock())
            # Before the write: a failed write leaves the deletion in memory
            # (see the class docstring), and it stays undoable.
            self._undo_stack.append(task_id)

        self._gesture("delete", apply, task_id)

    def move_before(self, task_id: str, target_id: str | None) -> None:
        self._gesture(
            "move_before",
            lambda session: session.move_before(task_id, target_id, now=self.clock()),
            f"{task_id} before {target_id}",
        )

    def undo_last_deletion(self) -> Task:
        """Undo this device's most recent deletion still on the stack.

        The target is chosen before reading again: gone from the fresh
        journal, the undo is refused rather than moved to an older deletion.
        """
        if not self._undo_stack:
            raise ValueError("no deletion to undo")
        target = self._undo_stack[-1]

        def apply(session: Session) -> Task:
            task = session.undo_deletion(target, now=self.clock())
            # Before the write: a failed write leaves the task restored in
            # memory (see the class docstring), and undoing it again would
            # raise.
            self._undo_stack.pop()
            return task

        return self._gesture("undo_last_deletion", apply, target)

    def lock(self) -> None:
        self._gesture("lock", lambda session: session.lock(now=self.clock()))

    def unlock(self) -> None:
        self._gesture("unlock", lambda session: session.unlock(now=self.clock()))

    def add_to_reserve(self, text: str) -> ReserveItem:
        return self._gesture(
            "add_to_reserve",
            lambda session: session.add_to_reserve(
                text, today=reference_date(self.clock()), now=self.clock()
            ),
        )

    def rename_reserve(self, item_id: str, text: str) -> None:
        self._gesture(
            "rename_reserve",
            lambda session: session.rename_reserve(item_id, text, now=self.clock()),
            item_id,
        )

    def set_reserve_priority(self, item_id: str, *, priority: bool) -> None:
        self._gesture(
            "set_reserve_priority",
            lambda session: session.set_reserve_priority(
                item_id, priority=priority, now=self.clock()
            ),
            f"{item_id} to {priority}",
        )

    def delete_from_reserve(self, item_id: str) -> None:
        self._gesture(
            "delete_from_reserve",
            lambda session: session.delete_from_reserve(item_id, now=self.clock()),
            item_id,
        )

    def move_reserve_before(self, item_id: str, target_id: str | None) -> None:
        self._gesture(
            "move_reserve_before",
            lambda session: session.move_reserve_before(
                item_id, target_id, now=self.clock()
            ),
            f"{item_id} before {target_id}",
        )

    def schedule_reserve(self, item_id: str, day: date) -> None:
        """Give a reserve item the date it enters the day (§2.5, §3.3)."""
        self._gesture(
            "schedule_reserve",
            lambda session: session.schedule_reserve(
                item_id, day, today=reference_date(self.clock()), now=self.clock()
            ),
            f"{item_id} for {day}",
        )

    def unschedule_reserve(self, item_id: str) -> None:
        self._gesture(
            "unschedule_reserve",
            lambda session: session.unschedule_reserve(item_id, now=self.clock()),
            item_id,
        )

    def first_schedulable_day(self) -> date:
        """The earliest date schedule_reserve accepts: the interface computes none."""
        return reference_date(self.clock()) + timedelta(days=1)

    def scheduled_text(self, item: ReserveItem) -> str | None:
        """``item``'s date as its row shows it, None without one (§3.3)."""
        if item.scheduled is None:
            return None
        return dates.short_date(item.scheduled, today=reference_date(self.clock()))

    def scheduled_for_tomorrow(self) -> list[ReserveItem]:
        """Reserve items the next rollover would bring into the day (§3.16)."""
        return self.session.scheduled_for_tomorrow(reference_date(self.clock()))

    def draw_from_reserve(self, item_id: str) -> Task:
        return self._gesture(
            "draw_from_reserve",
            lambda session: session.draw_from_reserve(item_id, now=self.clock()),
            item_id,
        )

    def send_to_reserve(self, task_id: str) -> ReserveItem:
        return self._gesture(
            "send_to_reserve",
            lambda session: session.send_to_reserve(
                task_id, today=reference_date(self.clock()), now=self.clock()
            ),
            task_id,
        )

    def add_to_tomorrow(self, text: str) -> PreparedTask:
        return self._gesture(
            "add_to_tomorrow",
            lambda session: session.add_to_tomorrow(text, now=self.clock()),
        )

    def rename_tomorrow(self, task_id: str, text: str) -> None:
        self._gesture(
            "rename_tomorrow",
            lambda session: session.rename_tomorrow(task_id, text, now=self.clock()),
            task_id,
        )

    def set_tomorrow_priority(self, task_id: str, *, priority: bool) -> None:
        self._gesture(
            "set_tomorrow_priority",
            lambda session: session.set_tomorrow_priority(
                task_id, priority=priority, now=self.clock()
            ),
            f"{task_id} to {priority}",
        )

    def delete_from_tomorrow(self, task_id: str) -> None:
        self._gesture(
            "delete_from_tomorrow",
            lambda session: session.delete_from_tomorrow(task_id, now=self.clock()),
            task_id,
        )

    def move_tomorrow_before(self, task_id: str, target_id: str | None) -> None:
        self._gesture(
            "move_tomorrow_before",
            lambda session: session.move_tomorrow_before(
                task_id, target_id, now=self.clock()
            ),
            f"{task_id} before {target_id}",
        )

    def move_to_tomorrow(self, task_id: str) -> PreparedTask:
        return self._gesture(
            "move_to_tomorrow",
            lambda session: session.move_to_tomorrow(task_id, now=self.clock()),
            task_id,
        )

    def move_reserve_to_tomorrow(self, item_id: str) -> PreparedTask:
        return self._gesture(
            "move_reserve_to_tomorrow",
            lambda session: session.move_reserve_to_tomorrow(item_id, now=self.clock()),
            item_id,
        )

    def move_to_today(self, task_id: str) -> Task:
        return self._gesture(
            "move_to_today",
            lambda session: session.move_to_today(task_id, now=self.clock()),
            task_id,
        )

    def send_tomorrow_to_reserve(self, task_id: str) -> ReserveItem:
        return self._gesture(
            "send_tomorrow_to_reserve",
            lambda session: session.send_tomorrow_to_reserve(
                task_id, today=reference_date(self.clock()), now=self.clock()
            ),
            task_id,
        )

    def add_recurring(
        self,
        text: str,
        weekdays: list[int],
        cadence: Cadence = Cadence.WEEKLY,
        *,
        month_day: int | None = None,
        paused: bool = False,
    ) -> RecurringItem:
        return self._gesture(
            "add_recurring",
            lambda session: session.add_recurring(
                text,
                weekdays,
                cadence=cadence,
                month_day=month_day,
                paused=paused,
                today=reference_date(self.clock()),
                now=self.clock(),
            ),
        )

    def edit_recurring(
        self,
        item_id: str,
        *,
        text: str | None = None,
        weekdays: list[int] | None = None,
        cadence: Cadence | None = None,
        month_day: int | None = None,
        paused: bool | None = None,
    ) -> RecurringItem:
        return self._gesture(
            "edit_recurring",
            lambda session: session.edit_recurring(
                item_id,
                text=text,
                weekdays=weekdays,
                cadence=cadence,
                month_day=month_day,
                paused=paused,
                today=reference_date(self.clock()),
                now=self.clock(),
            ),
            item_id,
        )

    def tomorrow(self) -> date:
        """The day the Tomorrow view announces: the reference date plus one."""
        return reference_date(self.clock()) + timedelta(days=1)

    def skip_tomorrow(self, item_id: str, day: date | None = None) -> None:
        """Keep a template out of ``day``: by default, tomorrow (§3.16).

        The Tomorrow view gives back the day its row announced, so that a
        click between the change of day and the rollover still means that
        day. The day must come after the one in memory: once the rollover
        has opened it, the task is in the list and the skip is refused.
        """
        skipped = day or self.tomorrow()
        self._gesture(
            "skip_tomorrow",
            lambda session: session.skip_recurring(
                item_id, skipped, today=session.day.date, now=self.clock()
            ),
            f"{item_id} for {skipped}",
        )

    def restore_tomorrow(self, item_id: str, day: date | None = None) -> None:
        """Undo skip_tomorrow for the same ``day`` (§3.16)."""
        restored = day or self.tomorrow()
        self._gesture(
            "restore_tomorrow",
            lambda session: session.restore_recurring(
                item_id, restored, now=self.clock()
            ),
            f"{item_id} for {restored}",
        )

    def skips_tomorrow(self, item: RecurringItem) -> bool:
        """Whether ``item`` skips the day after the reference date (§3.16)."""
        return self.tomorrow() in item.skipped

    def cadence(self, item: RecurringItem) -> Cadence:
        """``item``'s cadence seen from the reference date's week.

        Feeds the row subtitle and the form's preselection
        (SPECIFICATION.md §3.4): the interface computes no parity.
        """
        return recurrence.cadence_on(item, reference_date(self.clock()))

    def recurring_due_tomorrow(self) -> list[RecurringItem]:
        """Templates due the day after the reference date (§3.16).

        One that skips that day is listed too (skips_tomorrow tells), a
        paused one is not.
        """
        return self.session.recurring_due_tomorrow(reference_date(self.clock()))

    def delete_recurring(self, item_id: str) -> None:
        self._gesture(
            "delete_recurring",
            lambda session: session.delete_recurring(item_id, now=self.clock()),
            item_id,
        )


class Opening:
    """The data folder being opened at startup, a file given time to arrive.

    docs/adr/0010, "Automatic re-read": App.open says at once that data.json
    is missing or does not load, and App.start_empty relies on it. The
    interface opens through attempt instead, and calls it again while it
    raises DataFileNotReadyError: for 30 seconds from the first attempt
    that failed, by this device's clock, the wait of App.poll. Past them
    the failure itself goes up, at every call. A new Opening starts the 30
    seconds again, for Try Again.
    """

    def __init__(
        self,
        data_dir: Path | None = None,
        *,
        chosen: bool = False,
        clock: Callable[[], datetime] = _default_clock,
        accepted: Reach | None = None,
    ) -> None:
        self._data_dir = data_dir
        self._chosen = chosen
        self._clock = clock
        self._accepted = accepted
        self._patience = _Patience()

    def attempt(self) -> App:
        """App.open, a missing or unreadable file waited for. Writes nothing."""
        try:
            return App.open(
                self._data_dir,
                chosen=self._chosen,
                clock=self._clock,
                accepted=self._accepted,
            )
        except (DataFileUnreadableError, DataFileMissingError) as error:
            if self._patience.lasts(self._clock()):
                raise DataFileNotReadyError(*error.args) from error
            raise
