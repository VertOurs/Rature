# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs

"""Attaches Rature's log handlers: stderr, and the detailed log of a session.

No gi import: like rature.main and rature.i18n, this must stay importable
on an interpreter without PyGObject.
"""

from __future__ import annotations

import contextlib
import logging
import os
import platform
import re
import sys
from collections.abc import Callable, Mapping
from datetime import datetime
from pathlib import Path
from typing import TextIO

from rature.core.storage import FILE_VERSION, cause, xdg_state_dir

LOGGER_NAME = "rature"
ENV_VAR = "RATURE_LOG_LEVEL"
DEFAULT_LEVEL = "INFO"

# SPECIFICATION.md §3.18: the detailed log of a session. The variable is for
# a problem at startup, before any preference can be reached.
DETAILED_ENV_VAR = "RATURE_DETAILED_LOG"
SESSION_LOGS_KEPT = 10
SESSION_LOG_MAX_BYTES = 5 * 1024 * 1024

_FORMAT = "%(asctime)s %(levelname)-8s %(name)s: %(message)s"
_ENABLED = frozenset({"1", "true", "yes", "on"})
_SESSION_LOG_NAME = re.compile(r"rature-(\d{8}-\d{6})(?:-(\d+))?\.log")
# Above every level: a detailed log switched off receives nothing.
_SILENT = logging.CRITICAL + 1


def session_log_dir() -> Path:
    """Where the detailed logs live: this device's state, never synced."""
    return xdg_state_dir() / "logs"


def ensure_session_log_dir() -> Path:
    """The folder of the detailed logs, created if needed, for the user to open.

    Raises OSError for a folder that cannot be created.
    """
    directory = session_log_dir()
    _make_private_dir(directory)
    return directory


def _make_private_dir(directory: Path) -> None:
    # Its parent too, the state folder: created here first, it would
    # otherwise get the default mode, and the private copy lives there
    # (docs/adr/0010, "Private copy").
    directory.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    directory.mkdir(exist_ok=True, mode=0o700)


class _SessionFormatter(logging.Formatter):
    """Local time with its UTC offset, to the millisecond.

    Two devices' logs are read side by side: without the offset, the same
    instant reads differently on a device set to another time zone.
    """

    def formatTime(  # noqa: N802, the name logging.Formatter calls
        self, record: logging.LogRecord, datefmt: str | None = None
    ) -> str:
        moment = datetime.fromtimestamp(record.created).astimezone()
        return moment.isoformat(timespec="milliseconds")


class _SessionLogHandler(logging.Handler):
    """Writes one session's detailed log, SPECIFICATION.md §3.18.

    One file per session, named after the moment it starts and private to
    the user (0o600): it holds paths and identifiers, never a task text.
    A file that reaches SESSION_LOG_MAX_BYTES is closed and the session
    goes on in a new one, so that the latest lines are never the ones
    lost. Each new file removes the oldest beyond SESSION_LOGS_KEPT.
    """

    def __init__(
        self, directory: Path, *, preamble: str, clock: Callable[[], datetime]
    ) -> None:
        super().__init__(logging.DEBUG)
        self.setFormatter(_SessionFormatter(_FORMAT))
        self._directory = directory
        self._preamble = preamble.encode("utf-8")
        self._clock = clock
        # Started by RATURE_DETAILED_LOG: the preference cannot stop it.
        self.kept_for_the_run = False
        _make_private_dir(directory)
        self.path, self._file, self._size = self._open_next(b"")

    @property
    def running(self) -> bool:
        return self.level != _SILENT

    def pause(self) -> None:
        self.setLevel(_SILENT)

    def resume(self) -> None:
        """Take lines again, in a new file if the user removed this one.

        Raises OSError when that new file cannot be created.
        """
        if os.fstat(self._file).st_nlink == 0:
            self._move_on(b"")
        self.setLevel(logging.DEBUG)

    def _open_next(self, opening: bytes) -> tuple[Path, int, int]:
        """A new file, its descriptor and the size of what it opens on."""
        stamp = self._clock().strftime("%Y%m%d-%H%M%S")
        path = self._directory / f"rature-{stamp}.log"
        suffix = 2
        while True:
            try:
                # Exclusive: never into a file that is already there, a
                # link placed under the name included.
                descriptor = os.open(
                    path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_APPEND, 0o600
                )
                break
            except FileExistsError:
                path = self._directory / f"rature-{stamp}-{suffix}.log"
                suffix += 1
        try:
            size = os.write(descriptor, self._preamble + opening)
            _prune(self._directory, keep=path)
        except BaseException:
            os.close(descriptor)
            raise
        return path, descriptor, size

    def _move_on(self, opening: bytes) -> None:
        # The new file first: if it cannot be opened, this one stays the
        # handler's own. Closed first, its descriptor's number would go to
        # whatever the process opens next, and be closed under it later.
        path, descriptor, size = self._open_next(opening)
        os.close(self._file)
        self.path, self._file, self._size = path, descriptor, size

    def emit(self, record: logging.LogRecord) -> None:
        try:
            line = (self.format(record) + "\n").encode("utf-8", "backslashreplace")
            if self._size + len(line) > SESSION_LOG_MAX_BYTES:
                self._move_on(f"continued from {self.path.name}\n".encode())
            self._size += os.write(self._file, line)
        except Exception:
            # A log that cannot be written stops, Rature goes on: one
            # report on stderr (logging.Handler.handleError), not one per
            # line.
            self.pause()
            self.handleError(record)

    def close(self) -> None:
        with contextlib.suppress(OSError):
            os.close(self._file)
        super().close()


def _prune(directory: Path, *, keep: Path) -> None:
    """Remove the oldest detailed logs of ``directory`` beyond SESSION_LOGS_KEPT.

    ``keep``, the file just opened, counts among those kept and is never
    removed, even when a clock set back makes its name the oldest. Exact
    names only, and never through a symbolic link. A file that cannot be
    removed is left: the next session tries again.
    """
    logs: list[tuple[tuple[str, int], str]] = []
    with os.scandir(directory) as entries:
        for entry in entries:
            name = _SESSION_LOG_NAME.fullmatch(entry.name)
            if (
                name is not None
                and entry.name != keep.name
                and entry.is_file(follow_symlinks=False)
            ):
                logs.append(((name[1], int(name[2] or 1)), entry.path))
    for _order, path in sorted(logs)[: -(SESSION_LOGS_KEPT - 1)]:
        with contextlib.suppress(OSError):
            os.unlink(path)


def _session_handler() -> _SessionLogHandler | None:
    for handler in logging.getLogger(LOGGER_NAME).handlers:
        if isinstance(handler, _SessionLogHandler):
            return handler
    return None


def _follow_the_handlers(logger: logging.Logger) -> None:
    # The logger lets through what its most detailed handler wants: DEBUG
    # while a detailed log runs, the level of stderr otherwise. With no
    # handler left listening, it goes back to following its parent.
    levels = [handler.level for handler in logger.handlers if handler.level != _SILENT]
    logger.setLevel(min(levels, default=logging.NOTSET))


def start_session_log(
    *,
    version: str,
    directory: Path | None = None,
    clock: Callable[[], datetime] = datetime.now,
    environ: Mapping[str, str] | None = None,
) -> Path | None:
    """Start this session's detailed log, or go on with it (§3.18).

    Returns its file, or None when the folder or the file cannot be
    created: a warning says why on stderr, and Rature goes on without it.
    Switched off then on again in the same session, the log goes on in the
    same file, or in a new one if the user removed it meanwhile.
    """
    logger = logging.getLogger(LOGGER_NAME)
    handler = _session_handler()
    if handler is None:
        env = environ if environ is not None else os.environ
        target = directory if directory is not None else session_log_dir()
        packaging = "Flatpak" if "FLATPAK_ID" in env else "not a Flatpak"
        preamble = (
            f"Rature {version}, data format {FILE_VERSION}, "
            f"Python {platform.python_version()}, {packaging}\n"
        )
        try:
            handler = _SessionLogHandler(target, preamble=preamble, clock=clock)
        except OSError as error:
            logger.warning(
                "could not start the detailed log in %s: %s", target, cause(error)
            )
            return None
        logger.addHandler(handler)
    elif handler.running:
        return handler.path
    else:
        try:
            handler.resume()
        except OSError as error:
            logger.warning(
                "could not start the detailed log again in %s: %s",
                handler.path.parent,
                cause(error),
            )
            return None
    _follow_the_handlers(logger)
    logger.info("detailed log started: %s", handler.path)
    return handler.path


def stop_session_log() -> None:
    """Stop writing this session's detailed log; its file stays (§3.18).

    Without effect on a log started by RATURE_DETAILED_LOG, which lasts as
    long as the run it was asked for.
    """
    logger = logging.getLogger(LOGGER_NAME)
    handler = _session_handler()
    if handler is None or handler.kept_for_the_run or not handler.running:
        return
    logger.info("detailed log stopped")
    handler.pause()
    _follow_the_handlers(logger)


def configure(
    *,
    environ: Mapping[str, str] | None = None,
    stream: TextIO = sys.stderr,
    version: str = "",
) -> None:
    """Attach a stderr handler to the "rature" logger tree.

    Every module logs through ``logging.getLogger(__name__)``, a child of
    "rature", so configuring the level and handler here once is enough for
    all of them. The level comes from RATURE_LOG_LEVEL (DEBUG, INFO,
    WARNING, ERROR or CRITICAL, case-insensitive); an unset or unknown
    value falls back to INFO rather than raising, since a typo in the
    environment must not stop the application from starting.

    RATURE_DETAILED_LOG set to 1, true, yes or on also starts the detailed
    log of the session (SPECIFICATION.md §3.18), for the whole run and
    whatever the preference says: it is there for a problem at startup,
    before any preference can be reached.

    Idempotent: a second call replaces the handlers instead of stacking
    duplicates, so re-running it (tests) does not double every line.
    """
    env = environ if environ is not None else os.environ
    raw_level = env.get(ENV_VAR, DEFAULT_LEVEL).upper()
    level = logging.getLevelNamesMapping().get(raw_level, logging.INFO)

    logger = logging.getLogger(LOGGER_NAME)
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        if isinstance(handler, _SessionLogHandler):
            handler.close()
    handler = logging.StreamHandler(stream)
    handler.setLevel(level)
    handler.setFormatter(logging.Formatter(_FORMAT))
    logger.addHandler(handler)
    _follow_the_handlers(logger)
    if env.get(DETAILED_ENV_VAR, "").strip().lower() in _ENABLED:
        start_session_log(version=version, environ=env)
        session = _session_handler()
        if session is not None:
            session.kept_for_the_run = True
