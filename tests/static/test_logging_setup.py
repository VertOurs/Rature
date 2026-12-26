# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The stderr handler, RATURE_LOG_LEVEL and the detailed log of a session.

ROADMAP chantier 6 for the first two, SPECIFICATION.md §3.18 for the log.
"""

from __future__ import annotations

import errno
import io
import logging
import os
import re
import stat
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from rature import logging_setup
from rature.core.storage import FILE_VERSION
from rature.logging_setup import (
    DETAILED_ENV_VAR,
    ENV_VAR,
    LOGGER_NAME,
    SESSION_LOGS_KEPT,
    configure,
    ensure_session_log_dir,
    session_log_dir,
    start_session_log,
    stop_session_log,
)


@pytest.fixture(autouse=True)
def _reset_rature_logger():
    logger = logging.getLogger(LOGGER_NAME)
    handlers_before = list(logger.handlers)
    level_before = logger.level
    yield
    for handler in logger.handlers:
        if handler not in handlers_before:
            handler.close()
    logger.handlers[:] = handlers_before
    logger.setLevel(level_before)


def test_defaults_to_info() -> None:
    configure(environ={})
    assert logging.getLogger(LOGGER_NAME).level == logging.INFO


def test_reads_the_level_from_the_environment() -> None:
    configure(environ={ENV_VAR: "DEBUG"})
    assert logging.getLogger(LOGGER_NAME).level == logging.DEBUG


def test_the_level_is_case_insensitive() -> None:
    configure(environ={ENV_VAR: "warning"})
    assert logging.getLogger(LOGGER_NAME).level == logging.WARNING


def test_an_unknown_level_falls_back_to_info() -> None:
    configure(environ={ENV_VAR: "not-a-level"})
    assert logging.getLogger(LOGGER_NAME).level == logging.INFO


def test_writes_to_the_given_stream() -> None:
    stream = io.StringIO()
    configure(environ={}, stream=stream)
    logging.getLogger("rature.somewhere").info("hello")
    assert "hello" in stream.getvalue()


def test_a_second_call_replaces_the_handler_instead_of_stacking_one() -> None:
    configure(environ={}, stream=io.StringIO())
    configure(environ={}, stream=io.StringIO())
    assert len(logging.getLogger(LOGGER_NAME).handlers) == 1


def test_defaults_to_the_real_environment_when_none_is_given(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(ENV_VAR, "ERROR")
    configure()
    assert logging.getLogger(LOGGER_NAME).level == logging.ERROR


# The detailed log of a session, SPECIFICATION.md §3.18.

_START = datetime(2026, 8, 24, 10, 0, 0)


def _start(directory: Path, moment: datetime = _START) -> Path | None:
    return start_session_log(version="9.9.9", directory=directory, clock=lambda: moment)


def test_no_detailed_log_unless_asked(state_dir: Path) -> None:
    configure(environ={}, stream=io.StringIO())
    logging.getLogger("rature.somewhere").warning("hello")
    assert not session_log_dir().exists()


def test_the_detailed_log_lives_in_the_state_folder(state_dir: Path) -> None:
    assert session_log_dir() == state_dir / "logs"


def test_a_session_gets_one_private_file_named_after_its_start(
    tmp_path: Path,
) -> None:
    path = _start(tmp_path / "logs")
    assert path == tmp_path / "logs" / "rature-20260824-100000.log"
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert stat.S_IMODE(path.parent.stat().st_mode) == 0o700


def test_the_file_opens_on_the_version_and_the_data_format(tmp_path: Path) -> None:
    path = _start(tmp_path)
    first = path.read_text().splitlines()[0]
    assert first.startswith(f"Rature 9.9.9, data format {FILE_VERSION}, Python ")
    assert first.endswith("not a Flatpak")


def test_the_file_says_when_it_runs_in_a_flatpak(tmp_path: Path) -> None:
    path = start_session_log(
        version="9.9.9",
        directory=tmp_path,
        clock=lambda: _START,
        environ={"FLATPAK_ID": "io.github.vertours.Rature"},
    )
    assert path.read_text().splitlines()[0].endswith(", Flatpak")


def test_the_detailed_log_takes_debug_lines_and_stderr_does_not(
    tmp_path: Path,
) -> None:
    stream = io.StringIO()
    configure(environ={}, stream=stream)
    path = _start(tmp_path)
    logging.getLogger("rature.somewhere").debug("a detail")
    logging.getLogger("rature.somewhere").info("a fact")
    assert "a detail" in path.read_text()
    assert "a detail" not in stream.getvalue()
    assert "a fact" in path.read_text()
    assert "a fact" in stream.getvalue()


def test_each_line_carries_its_time_with_the_utc_offset(tmp_path: Path) -> None:
    path = _start(tmp_path)
    logging.getLogger("rature.somewhere").debug("a detail")
    line = path.read_text().splitlines()[-1]
    moment, level, logger, message = line.split(maxsplit=3)
    assert datetime.fromisoformat(moment).tzinfo is not None
    # To the millisecond, with the offset: 2026-08-24T10:00:00.123+02:00.
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}[+-]\d\d:\d\d", moment)
    assert (level, logger, message) == ("DEBUG", "rature.somewhere:", "a detail")


def test_starting_twice_keeps_the_same_file(tmp_path: Path) -> None:
    first = _start(tmp_path)
    second = _start(tmp_path, _START + timedelta(hours=1))
    assert second == first
    assert len(list(tmp_path.iterdir())) == 1


def test_stopping_ends_the_lines_and_keeps_the_file(tmp_path: Path) -> None:
    stream = io.StringIO()
    configure(environ={}, stream=stream)
    path = _start(tmp_path)
    stop_session_log()
    logging.getLogger("rature.somewhere").debug("a detail")
    logging.getLogger("rature.somewhere").info("a fact")
    assert "detailed log stopped" in path.read_text()
    assert "a detail" not in path.read_text()
    assert "a fact" not in path.read_text()
    # Stderr goes on at its own level.
    assert "a fact" in stream.getvalue()
    assert logging.getLogger(LOGGER_NAME).level == logging.INFO


def test_stopping_without_stderr_lets_the_logger_follow_its_parent(
    tmp_path: Path,
) -> None:
    # The UI tests never call configure: a paused log must not silence
    # the warnings the other tests read.
    _start(tmp_path)
    stop_session_log()
    assert logging.getLogger(LOGGER_NAME).level == logging.NOTSET


def test_switched_on_again_the_log_goes_on_in_the_same_file(tmp_path: Path) -> None:
    path = _start(tmp_path)
    stop_session_log()
    again = _start(tmp_path, _START + timedelta(hours=1))
    logging.getLogger("rature.somewhere").debug("a detail")
    assert again == path
    assert "a detail" in path.read_text()
    assert len(list(tmp_path.iterdir())) == 1


def test_stopping_twice_or_before_any_start_does_nothing(tmp_path: Path) -> None:
    stop_session_log()
    path = _start(tmp_path)
    stop_session_log()
    stop_session_log()
    assert path.read_text().count("detailed log stopped") == 1


def test_two_sessions_started_in_the_same_second_get_two_files(
    tmp_path: Path,
) -> None:
    first = _start(tmp_path)
    configure(environ={}, stream=io.StringIO())  # ends the first session's log
    second = _start(tmp_path)
    assert first.name == "rature-20260824-100000.log"
    assert second.name == "rature-20260824-100000-2.log"


def test_only_the_ten_latest_files_are_kept(tmp_path: Path) -> None:
    for day in range(1, 13):
        (tmp_path / f"rature-202608{day:02d}-100000.log").write_text("old\n")
    (tmp_path / "rature-20260801-100000-2.log").write_text("old\n")
    (tmp_path / "notes.txt").write_text("not a log\n")
    link = tmp_path / "rature-20260701-100000.log"
    link.symlink_to(tmp_path / "notes.txt")

    path = _start(tmp_path, datetime(2026, 8, 24, 10, 0, 0))

    logs = sorted(p.name for p in tmp_path.glob("rature-202608*.log"))
    assert len(logs) == SESSION_LOGS_KEPT
    assert logs[0] == "rature-20260804-100000.log"
    assert logs[-1] == path.name
    # Neither a file of another name nor a link is ever removed.
    assert (tmp_path / "notes.txt").exists()
    assert link.is_symlink()


def test_a_file_that_cannot_be_removed_is_left(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for day in range(1, 12):
        (tmp_path / f"rature-202608{day:02d}-100000.log").write_text("old\n")

    def refuse(_path: str) -> None:
        raise PermissionError(errno.EACCES, "Permission denied")

    monkeypatch.setattr(os, "unlink", refuse)
    assert _start(tmp_path) is not None
    assert len(list(tmp_path.iterdir())) == 12


def test_a_full_file_hands_over_to_a_new_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(logging_setup, "SESSION_LOG_MAX_BYTES", 400)
    moments = iter(_START + timedelta(minutes=n) for n in range(10))
    first = start_session_log(
        version="9.9.9", directory=tmp_path, clock=lambda: next(moments)
    )
    logger = logging.getLogger("rature.somewhere")
    for number in range(6):
        logger.debug("line %d %s", number, "x" * 60)

    files = sorted(tmp_path.iterdir())
    assert len(files) > 1
    assert files[0] == first
    assert all(path.stat().st_size <= 400 for path in files)
    second = files[1].read_text().splitlines()
    assert second[0].startswith("Rature 9.9.9, data format ")
    assert second[1] == f"continued from {first.name}"
    everything = "".join(path.read_text() for path in files)
    assert all(f"line {number} " in everything for number in range(6))


def test_a_log_that_cannot_be_written_stops_without_stopping_rature(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    path = _start(tmp_path)
    logger = logging.getLogger("rature.somewhere")

    def full(_descriptor: int, _data: bytes) -> int:
        raise OSError(errno.ENOSPC, "No space left on device")

    with monkeypatch.context() as patch:
        patch.setattr(os, "write", full)
        logger.debug("lost")
        logger.debug("lost too")
    logger.debug("after")

    # One report, from logging's own handleError, then silence.
    assert capsys.readouterr().err.count("--- Logging error ---") == 1
    assert "after" not in path.read_text()


def test_a_folder_that_cannot_be_created_only_warns(tmp_path: Path) -> None:
    stream = io.StringIO()
    configure(environ={}, stream=stream)
    blocker = tmp_path / "a-file"
    blocker.write_text("not a folder")

    assert _start(blocker / "logs") is None

    assert "could not start the detailed log" in stream.getvalue()
    assert "EEXIST (17): File exists" in stream.getvalue()
    logging.getLogger("rature.somewhere").info("still running")
    assert "still running" in stream.getvalue()


@pytest.mark.parametrize("value", ["1", "true", "YES", " on "])
def test_the_environment_starts_the_detailed_log(state_dir: Path, value: str) -> None:
    configure(environ={DETAILED_ENV_VAR: value}, stream=io.StringIO(), version="9.9.9")
    logging.getLogger("rature.somewhere").debug("a detail")
    (path,) = session_log_dir().iterdir()
    assert "Rature 9.9.9" in path.read_text()
    assert "a detail" in path.read_text()


@pytest.mark.parametrize("value", ["", "0", "false", "no"])
def test_other_values_do_not_start_it(state_dir: Path, value: str) -> None:
    configure(environ={DETAILED_ENV_VAR: value}, stream=io.StringIO())
    assert not session_log_dir().exists()


def test_the_environment_keeps_the_log_whatever_the_preference_says(
    state_dir: Path,
) -> None:
    configure(environ={DETAILED_ENV_VAR: "1"}, stream=io.StringIO())
    stop_session_log()
    logging.getLogger("rature.somewhere").debug("a detail")
    (path,) = session_log_dir().iterdir()
    assert "a detail" in path.read_text()
    assert "detailed log stopped" not in path.read_text()


def test_the_environment_cannot_stop_rature_from_starting(
    state_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    state_dir.parent.mkdir(parents=True, exist_ok=True)
    state_dir.write_text("a file where the state folder should be")
    stream = io.StringIO()
    configure(environ={DETAILED_ENV_VAR: "1"}, stream=stream)
    assert "could not start the detailed log" in stream.getvalue()


def test_the_log_folder_is_created_for_the_user_to_open(state_dir: Path) -> None:
    folder = ensure_session_log_dir()
    assert folder == state_dir / "logs"
    assert stat.S_IMODE(folder.stat().st_mode) == 0o700
    assert ensure_session_log_dir() == folder


def test_the_state_folder_stays_private_when_the_log_creates_it(
    state_dir: Path,
) -> None:
    # The private copy lives there (ADR 0010): the log folder must not
    # create it with the default mode before the copy does.
    configure(environ={DETAILED_ENV_VAR: "1"}, stream=io.StringIO())
    assert stat.S_IMODE(state_dir.stat().st_mode) == 0o700


def test_a_clock_set_back_never_removes_the_file_just_opened(tmp_path: Path) -> None:
    for day in range(1, 11):
        (tmp_path / f"rature-202609{day:02d}-100000.log").write_text("later\n")

    path = _start(tmp_path)  # 24 August: the oldest name of all
    logging.getLogger("rature.somewhere").debug("a detail")

    assert path.exists()
    assert "a detail" in path.read_text()
    assert len(list(tmp_path.iterdir())) == SESSION_LOGS_KEPT
    assert not (tmp_path / "rature-20260901-100000.log").exists()


def test_a_handover_that_fails_keeps_the_file_it_has(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(logging_setup, "SESSION_LOG_MAX_BYTES", 300)
    path = _start(tmp_path)
    logger = logging.getLogger("rature.somewhere")
    closed: list[int] = []
    real_close, real_open = os.close, os.open

    def refuse(*_args: object, **_kwargs: object) -> int:
        raise OSError(errno.ENOSPC, "No space left on device")

    def close(descriptor: int) -> None:
        closed.append(descriptor)
        real_close(descriptor)

    monkeypatch.setattr(os, "close", close)
    monkeypatch.setattr(os, "open", refuse)
    for number in range(6):
        logger.debug("line %d %s", number, "x" * 60)

    # The descriptor of the file it still holds was never closed: its
    # number would go to whatever the process opens next.
    assert closed == []
    assert capsys.readouterr().err.count("--- Logging error ---") == 1

    # Switched on again once there is room: the same session goes on.
    monkeypatch.setattr(os, "open", real_open)
    again = _start(tmp_path, _START + timedelta(minutes=5))
    logger.debug("after")
    assert again is not None
    assert "after" in "".join(p.read_text() for p in tmp_path.iterdir())
    assert path.exists()


def test_a_new_file_that_cannot_be_written_is_not_left_open(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    stream = io.StringIO()
    configure(environ={}, stream=stream)
    opened: list[int] = []
    closed: list[int] = []
    real_open, real_close = os.open, os.close

    def note_open(*args: object, **kwargs: object) -> int:
        descriptor = real_open(*args, **kwargs)
        opened.append(descriptor)
        return descriptor

    def note_close(descriptor: int) -> None:
        closed.append(descriptor)
        real_close(descriptor)

    def full(_descriptor: int, _data: bytes) -> int:
        raise OSError(errno.ENOSPC, "No space left on device")

    monkeypatch.setattr(os, "open", note_open)
    monkeypatch.setattr(os, "close", note_close)
    monkeypatch.setattr(os, "write", full)

    assert _start(tmp_path) is None

    assert opened and closed == opened
    assert "ENOSPC (28): No space left on device" in stream.getvalue()


def test_switched_on_again_after_its_file_was_removed_the_log_takes_a_new_one(
    tmp_path: Path,
) -> None:
    first = _start(tmp_path)
    stop_session_log()
    first.unlink()

    second = _start(tmp_path)
    logging.getLogger("rature.somewhere").debug("a detail")

    # A file on disk again, not lines sent to the one that was removed.
    assert second.exists()
    assert second.read_text().startswith("Rature 9.9.9, data format ")
    assert "a detail" in second.read_text()


def test_a_log_that_cannot_start_again_only_warns(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    stream = io.StringIO()
    configure(environ={}, stream=stream)
    first = _start(tmp_path)
    stop_session_log()
    first.unlink()

    def refuse(*_args: object, **_kwargs: object) -> int:
        raise PermissionError(errno.EACCES, "Permission denied")

    monkeypatch.setattr(os, "open", refuse)

    assert _start(tmp_path, _START + timedelta(hours=1)) is None
    assert "could not start the detailed log again" in stream.getvalue()
    assert "EACCES (13): Permission denied" in stream.getvalue()
