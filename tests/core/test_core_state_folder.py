# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""A state folder passed in, for a device without XDG folders.

docs/adr/0011-android-companion.md, "A portable core": the private copy
(docs/adr/0010) lives in the XDG state folder by default, the desktop's,
and in the folder the caller names otherwise. The default itself is
covered by tests/core/test_core_private_copy.py, unchanged.
"""

from __future__ import annotations

import logging
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

from rature.core import storage
from rature.core.app import App, DataFileMissingError
from rature.core.storage import load

PARIS = timezone(timedelta(hours=2))
MONDAY = date(2026, 8, 24)


def _on(day: date, hour: int = 10):
    return lambda: datetime(day.year, day.month, day.day, hour, 0, tzinfo=PARIS)


@pytest.fixture
def private(tmp_path: Path) -> Path:
    """The device's own private folder, which does not exist yet."""
    return tmp_path / "app-private" / "state"


def _phone(data_dir: Path, private: Path, hour: int = 10) -> App:
    return App.open(data_dir, state_dir=private, clock=_on(MONDAY, hour))


def _texts(tasks: list) -> list[str]:
    return sorted(task.text for task in tasks)


def test_a_write_keeps_its_private_copy_in_the_folder_passed_in(
    data_dir: Path, private: Path, state_dir: Path
) -> None:
    _phone(data_dir, private).add("from the phone")

    copy = storage.read_private_copy(state_dir=private)

    assert copy.data_dir == data_dir
    assert copy.store == load(data_dir=data_dir)
    assert storage.private_copy_path(state_dir=private) == (
        private / "private-copy.json"
    )
    assert (private / "private-copy.json").stat().st_mode & 0o777 == 0o600
    assert not state_dir.exists(), "nothing goes to the XDG state folder"


def test_a_change_overwritten_while_closed_comes_back_from_that_folder(
    data_dir: Path, private: Path
) -> None:
    phone = _phone(data_dir, private)
    phone.add("from the phone")
    before = (data_dir / "data.json").read_bytes()
    phone.clock = _on(MONDAY, 11)
    phone.add("overwritten while closed")
    (data_dir / "data.json").write_bytes(before)

    reopened = _phone(data_dir, private, hour=12)

    expected = ["from the phone", "overwritten while closed"]
    assert _texts(reopened.session.day.tasks) == expected
    assert _texts(load(data_dir=data_dir).day.tasks) == expected


def test_the_xdg_copy_is_not_read_when_a_folder_is_passed_in(
    data_dir: Path, private: Path
) -> None:
    desktop = App.open(data_dir, clock=_on(MONDAY))
    desktop.add("from the desktop")
    before = (data_dir / "data.json").read_bytes()
    desktop.clock = _on(MONDAY, 11)
    desktop.add("only in the XDG copy")
    (data_dir / "data.json").write_bytes(before)

    phone = _phone(data_dir, private, hour=12)

    assert _texts(phone.session.day.tasks) == ["from the desktop"]


def test_a_copy_that_does_not_load_is_named_by_its_own_path(
    data_dir: Path, private: Path, caplog: pytest.LogCaptureFixture
) -> None:
    _phone(data_dir, private).add("from the phone")
    (private / "private-copy.json").write_text("{ half written")

    with caplog.at_level(logging.WARNING, logger="rature.core.app"):
        reopened = _phone(data_dir, private)

    assert _texts(reopened.session.day.tasks) == ["from the phone"]
    assert "ignored a private copy that does not load" in caplog.text
    assert str(private / "private-copy.json") in caplog.text


def test_a_copy_that_cannot_be_kept_is_named_by_its_own_path(
    data_dir: Path, private: Path, caplog: pytest.LogCaptureFixture
) -> None:
    private.parent.mkdir()
    private.write_text("a file where the folder should be")
    phone = _phone(data_dir, private)

    with caplog.at_level(logging.WARNING, logger="rature.core.app"):
        phone.add("from the phone")

    assert not phone.write_failed
    assert _texts(load(data_dir=data_dir).day.tasks) == ["from the phone"]
    assert "could not keep the private copy" in caplog.text
    assert str(private / "private-copy.json") in caplog.text


def test_starting_empty_keeps_its_copy_in_the_folder_passed_in(
    tmp_path: Path, private: Path, state_dir: Path
) -> None:
    chosen = tmp_path / "Sync" / "rature"
    chosen.mkdir(parents=True)
    with pytest.raises(DataFileMissingError):
        App.open(chosen, chosen=True, state_dir=private, clock=_on(MONDAY))

    App.start_empty(chosen, chosen=True, state_dir=private, clock=_on(MONDAY))

    assert storage.read_private_copy(state_dir=private).data_dir == chosen
    assert not state_dir.exists()


def test_a_file_delivered_before_starting_empty_keeps_the_folder_passed_in(
    data_dir: Path, private: Path, state_dir: Path
) -> None:
    App.open(data_dir, clock=_on(MONDAY)).add("delivered in the meantime")
    storage.forget_private_copy()

    phone = App.start_empty(data_dir, state_dir=private, clock=_on(MONDAY, 11))
    phone.add("from the phone")

    assert storage.read_private_copy(state_dir=private).data_dir == data_dir
    assert not storage.private_copy_path().exists()


def test_joining_a_folder_forgets_the_copy_in_the_folder_passed_in(
    tmp_path: Path, private: Path, state_dir: Path
) -> None:
    local, chosen = tmp_path / "local", tmp_path / "Sync" / "rature"
    chosen.mkdir(parents=True)
    phone = _phone(local, private)
    phone.add("local task")

    phone.join(phone.examine(chosen))

    assert not storage.private_copy_path(state_dir=private).exists()
    phone.add("after joining")
    assert storage.read_private_copy(state_dir=private).data_dir == chosen
    assert not state_dir.exists()


def test_a_copy_that_cannot_be_removed_is_named_by_its_own_path(
    tmp_path: Path,
    private: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    local, chosen = tmp_path / "local", tmp_path / "Sync" / "rature"
    chosen.mkdir(parents=True)
    phone = _phone(local, private)
    phone.add("local task")

    def refuse(*, state_dir: Path | None = None) -> None:
        raise OSError("read-only file system")

    monkeypatch.setattr(storage, "forget_private_copy", refuse)

    with caplog.at_level(logging.WARNING, logger="rature.core.app"):
        phone.join(phone.examine(chosen))

    assert phone.data_dir == chosen
    assert "could not remove the private copy" in caplog.text
    assert str(private / "private-copy.json") in caplog.text
