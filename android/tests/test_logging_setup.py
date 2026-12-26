# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The companion's technical log: what the views never show is kept."""

import io
import logging
import re
from collections.abc import Iterator
from pathlib import Path

import pytest

from rature.core import storage
from rature_android import logging_setup
from rature_android.companion import Companion
from support import other_device

STAMP = r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d{3}"


@pytest.fixture(autouse=True)
def loggers_as_they_were() -> Iterator[None]:
    """What a test attaches does not stay for the next one."""
    before = {
        name: (logging.getLogger(name).level, list(logging.getLogger(name).handlers))
        for name in logging_setup.LOGGERS
    }
    yield
    for name, (level, handlers) in before.items():
        logger = logging.getLogger(name)
        logger.setLevel(level)
        logger.handlers[:] = handlers


def test_a_merge_leaves_a_line_with_its_date_and_its_module(
    companion: Companion, folder: Path, tmp_path: Path
) -> None:
    """docs/adr/0010, "Technical log": INFO, which Python drops by default."""
    log = io.StringIO()
    logging_setup.configure(log)
    other_device(folder, tmp_path).add("from the desktop")

    companion.resume()

    assert re.search(
        rf"^{STAMP} INFO     rature\.core\.app: merged the data file: 1 added, ",
        log.getvalue(),
        re.MULTILINE,
    )


def test_what_the_companion_itself_logs_is_kept_the_same_way(
    companion: Companion, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def refuse(*_args: object, **_kwargs: object) -> str:
        raise OSError("disk full")

    log = io.StringIO()
    logging_setup.configure(log)
    monkeypatch.setattr(storage, "save", refuse)

    companion.perform(lambda app: app.add("call the plumber"))

    assert re.search(
        rf"^{STAMP} WARNING  rature_android\.companion: "
        rf"could not write to the data folder {re.escape(str(folder))}$",
        log.getvalue(),
        re.MULTILINE,
    )


def test_configuring_twice_does_not_double_the_lines() -> None:
    first, second = io.StringIO(), io.StringIO()
    logging_setup.configure(first)
    logging_setup.configure(second)

    logging.getLogger("rature_android.companion").warning("once")

    assert first.getvalue() == ""
    assert second.getvalue().count("once") == 1


def test_the_log_goes_to_stderr_where_flet_keeps_it(
    capsys: pytest.CaptureFixture[str],
) -> None:
    logging_setup.configure()

    logging.getLogger("rature.core.app").info("kept")

    assert capsys.readouterr().err.endswith("INFO     rature.core.app: kept\n")
