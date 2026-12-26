# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""Copies that never overwrite, on a storage that refuses hard links.

A synced folder reached through the document portal refused one
(docs/adr/0009-sync-through-a-chosen-folder.md, addendum of 2026-12-06):
the backup before migration is then created exclusively, and still never
replaces a file. Where os.link works, nothing changes.
"""

from __future__ import annotations

import errno
import json
import logging
import os
import shutil
import stat
from collections.abc import Callable
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

from rature.core import storage
from rature.core.app import App, StartupOutcome
from rature.core.migrations import CURRENT_VERSION
from rature.core.session import Day
from rature.core.storage import Store, copy_archives, copy_aside, load, save

PARIS = timezone(timedelta(hours=2))
STAMP = datetime(2026, 8, 24, 14, 32, 7, tzinfo=PARIS)
V4_DIR = Path(__file__).parents[1] / "data" / "formats" / "v2.1.1"

# What a file system can answer to a hard link it does not make: the code
# differs with the kernel and the file system, so none is singled out.
REFUSALS = [errno.EPERM, errno.ENOSYS, errno.EOPNOTSUPP, errno.EACCES]


def _refuse_links(monkeypatch: pytest.MonkeyPatch, code: int = errno.EPERM) -> None:
    def refused(src: str, dst: str) -> None:
        raise OSError(code, os.strerror(code), str(dst))

    monkeypatch.setattr(os, "link", refused)


@pytest.fixture
def no_hard_link(monkeypatch: pytest.MonkeyPatch) -> None:
    _refuse_links(monkeypatch)


def _old_file(folder: Path) -> bytes:
    """A format 4 data file, as version 2.1.1 wrote it; its bytes."""
    folder.mkdir(exist_ok=True)
    shutil.copy(V4_DIR / "data.json", folder / "data.json")
    return (folder / "data.json").read_bytes()


def _names(folder: Path) -> list[str]:
    return sorted(path.name for path in folder.iterdir())


@pytest.mark.parametrize("code", REFUSALS)
def test_the_backup_is_made_byte_for_byte_whatever_the_refusal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, code: int
) -> None:
    raw = _old_file(tmp_path)
    _refuse_links(monkeypatch, code)
    load(data_dir=tmp_path)
    backup = tmp_path / "data.json.v4.bak"
    assert backup.read_bytes() == raw
    assert stat.S_IMODE(backup.stat().st_mode) == 0o600
    assert (tmp_path / "data.json").read_bytes() == raw
    assert _names(tmp_path) == ["data.json", "data.json.v4.bak"]


@pytest.mark.usefixtures("no_hard_link")
def test_an_existing_backup_is_kept(tmp_path: Path) -> None:
    # Seen before any copy is tried: the next test is the one that reaches
    # the exclusive creation.
    _old_file(tmp_path)
    backup = tmp_path / "data.json.v4.bak"
    backup.write_bytes(b"the true original")
    load(data_dir=tmp_path)
    assert backup.read_bytes() == b"the true original"
    assert _names(tmp_path) == ["data.json", "data.json.v4.bak"]


def test_a_backup_that_arrives_meanwhile_is_kept(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Another device's backup, delivered between the look and the creation:
    # the exclusive creation refuses the name, and the load still succeeds.
    _old_file(tmp_path)
    backup = tmp_path / "data.json.v4.bak"

    def refused(src: str, dst: str) -> None:
        backup.write_bytes(b"the winner")
        raise OSError(errno.EPERM, os.strerror(errno.EPERM), str(dst))

    monkeypatch.setattr(os, "link", refused)
    load(data_dir=tmp_path)
    assert backup.read_bytes() == b"the winner"
    assert _names(tmp_path) == ["data.json", "data.json.v4.bak"]


@pytest.mark.usefixtures("no_hard_link")
def test_a_copy_that_fails_before_it_is_safe_leaves_no_backup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A backup cut short and left behind would pass for the original at
    # the next start.
    raw = _old_file(tmp_path)
    flushed: list[int] = []

    def full(descriptor: int) -> None:
        # The first flush is the temporary file's, the second the copy's.
        flushed.append(descriptor)
        if len(flushed) == 2:
            raise OSError(errno.ENOSPC, os.strerror(errno.ENOSPC))

    monkeypatch.setattr(os, "fsync", full)
    with pytest.raises(OSError) as raised:
        load(data_dir=tmp_path)
    assert raised.value.errno == errno.ENOSPC
    assert len(flushed) == 2
    assert _names(tmp_path) == ["data.json"]
    assert (tmp_path / "data.json").read_bytes() == raw


@pytest.mark.usefixtures("no_hard_link")
def test_a_copy_that_cannot_be_created_raises_and_leaves_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The exclusive creation refused for a reason of its own, not a name
    # already taken: no migrated data is written without a backup.
    raw = _old_file(tmp_path)
    open_private = storage._open_private

    def read_only(path: str, flags: int) -> int:
        if flags & os.O_EXCL:
            raise OSError(errno.EROFS, os.strerror(errno.EROFS), path)
        return open_private(path, flags)

    monkeypatch.setattr(storage, "_open_private", read_only)
    with pytest.raises(OSError) as raised:
        load(data_dir=tmp_path)
    assert raised.value.errno == errno.EROFS
    assert _names(tmp_path) == ["data.json"]
    assert (tmp_path / "data.json").read_bytes() == raw


@pytest.mark.usefixtures("no_hard_link")
def test_a_failed_creation_never_removes_a_file_that_was_there(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The creation fails for a reason other than the name being taken, on a
    # network mount for instance: the file under that name is not ours.
    target = tmp_path / "copy"
    target.write_bytes(b"not ours")
    open_private = storage._open_private

    def unreachable(path: str, flags: int) -> int:
        if flags & os.O_EXCL:
            raise OSError(errno.EIO, os.strerror(errno.EIO), path)
        return open_private(path, flags)

    monkeypatch.setattr(storage, "_open_private", unreachable)
    with pytest.raises(OSError) as raised:
        storage._write_new(target, b"ours")
    assert raised.value.errno == errno.EIO
    assert target.read_bytes() == b"not ours"
    assert _names(tmp_path) == ["copy"]


def _fail_the_second_flush(
    monkeypatch: pytest.MonkeyPatch, before_failing: Callable[[], None]
) -> None:
    # The first flush is the temporary file's, the second the copy's.
    flushed: list[int] = []

    def full(descriptor: int) -> None:
        flushed.append(descriptor)
        if len(flushed) == 2:
            before_failing()
            raise OSError(errno.ENOSPC, os.strerror(errno.ENOSPC))

    monkeypatch.setattr(os, "fsync", full)


@pytest.mark.usefixtures("no_hard_link")
def test_a_file_delivered_during_a_failed_copy_is_kept(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The sync tool renames its own file over the name while ours is being
    # written, then our write fails: what is under the name is no longer
    # ours to remove.
    target = tmp_path / "copy"
    delivery = tmp_path / "delivery"

    def deliver() -> None:
        delivery.write_bytes(b"from another device")
        os.replace(delivery, target)

    _fail_the_second_flush(monkeypatch, deliver)
    with pytest.raises(OSError) as raised:
        storage._write_new(target, b"ours")
    assert raised.value.errno == errno.ENOSPC
    assert target.read_bytes() == b"from another device"
    assert _names(tmp_path) == ["copy"]


@pytest.mark.usefixtures("no_hard_link")
def test_a_copy_gone_before_its_failure_raises_the_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Nothing is left under the name to remove: the error reported is the
    # one of the write, not one of the cleaning up.
    target = tmp_path / "copy"
    _fail_the_second_flush(monkeypatch, target.unlink)
    with pytest.raises(OSError) as raised:
        storage._write_new(target, b"ours")
    assert raised.value.errno == errno.ENOSPC
    assert _names(tmp_path) == []


@pytest.mark.usefixtures("no_hard_link")
def test_a_backup_cut_short_by_a_kill_is_not_replaced(tmp_path: Path) -> None:
    # The accepted cost of the fallback
    # (docs/adr/0009-sync-through-a-chosen-folder.md, addendum of
    # 2026-12-06): a process killed during the copy leaves it cut short, and
    # it is a backup that exists like any other, seen before any copy is
    # tried. The data file is still the original.
    raw = _old_file(tmp_path)
    backup = tmp_path / "data.json.v4.bak"
    backup.write_bytes(raw[:10])
    load(data_dir=tmp_path)
    assert backup.read_bytes() == raw[:10]
    assert (tmp_path / "data.json").read_bytes() == raw


@pytest.mark.usefixtures("no_hard_link")
def test_the_refusal_is_logged_with_the_folder_and_its_reason_only(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    # The reason is the system's: which one a storage gives is not known.
    _old_file(tmp_path)
    with caplog.at_level(logging.INFO, logger="rature.core.storage"):
        load(data_dir=tmp_path)
    reason = os.strerror(errno.EPERM)
    assert f"no hard link in {tmp_path}: {reason}" in caplog.text
    assert "call the bank" not in caplog.text


def test_where_a_hard_link_can_be_made_nothing_changes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    raw = _old_file(tmp_path)

    def unexpected(path: Path, content: bytes) -> bool:
        raise AssertionError("the fallback ran although os.link works")

    monkeypatch.setattr(storage, "_create_new", unexpected)
    with caplog.at_level(logging.INFO, logger="rature.core.storage"):
        load(data_dir=tmp_path)
    assert (tmp_path / "data.json.v4.bak").read_bytes() == raw
    assert "no hard link" not in caplog.text


@pytest.mark.usefixtures("no_hard_link")
def test_an_old_folder_opens_and_is_rewritten_beside_its_backup(
    tmp_path: Path,
) -> None:
    # What 2.4.0 met at its first launch: a format 4 file in a synced folder.
    raw = _old_file(tmp_path)
    app = App.open(
        tmp_path,
        chosen=True,
        clock=lambda: datetime(2026, 8, 27, 18, 0, tzinfo=PARIS),
    )
    assert app.startup is StartupOutcome.LOADED
    app.add("trigger a save")
    assert not app.write_failed
    assert (tmp_path / "data.json.v4.bak").read_bytes() == raw
    on_disk = json.loads((tmp_path / "data.json").read_text(encoding="utf-8"))
    assert on_disk["version"] == CURRENT_VERSION


@pytest.mark.usefixtures("no_hard_link")
def test_an_old_archive_of_another_device_is_backed_up_too(tmp_path: Path) -> None:
    # The merge of an archive written by an older version keeps it first,
    # through the same copy (docs/adr/0010).
    first_day = date(2026, 8, 26)
    data_dir = tmp_path / "data"
    clock = [datetime(2026, 8, 26, 18, 0, tzinfo=PARIS)]
    app = App.open(data_dir, clock=lambda: clock[0])
    app.add("written on the first day")
    (data_dir / "archive").mkdir()
    original = V4_DIR / "archive" / "2026-08-26.json"
    shutil.copy(original, data_dir / "archive" / "2026-08-26.json")
    clock[0] += timedelta(days=1)
    app.ensure_day()
    app.add("first gesture of the next day")
    backup = data_dir / "archive" / "2026-08-26.json.v4.bak"
    assert backup.read_bytes() == original.read_bytes()
    assert storage.list_archives(data_dir=data_dir) == [first_day]


# The two copies of "joining another folder" (SPECIFICATION.md §3.17) go
# through the same function. Only the desktop joins a folder, and a
# desktop folder without hard links (a FAT key) gets the same guarantee.


@pytest.mark.usefixtures("no_hard_link")
def test_copy_aside_copies_and_leaves_the_main_file(tmp_path: Path) -> None:
    save(Store(day=Day(date=date(2026, 8, 24))), data_dir=tmp_path)
    original = (tmp_path / "data.json").read_bytes()
    dest = copy_aside(STAMP, data_dir=tmp_path)
    assert dest == tmp_path / "data.json.20260824-143207.bak"
    assert dest.read_bytes() == original
    assert (tmp_path / "data.json").read_bytes() == original
    assert stat.S_IMODE(dest.stat().st_mode) == 0o600


@pytest.mark.usefixtures("no_hard_link")
def test_copy_aside_takes_the_next_name_if_one_appears_meanwhile(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "data.json").write_text("ours", encoding="utf-8")
    taken = tmp_path / "data.json.20260824-143207.bak"
    real = storage.set_aside_path

    def late(now: datetime, *, data_dir: Path | None = None) -> Path:
        path = real(now, data_dir=data_dir)
        if not taken.exists():
            taken.write_text("arrived meanwhile", encoding="utf-8")
        return path

    monkeypatch.setattr(storage, "set_aside_path", late)
    dest = copy_aside(STAMP, data_dir=tmp_path)
    assert dest == tmp_path / "data.json.20260824-143207-2.bak"
    assert dest.read_text(encoding="utf-8") == "ours"
    assert taken.read_text(encoding="utf-8") == "arrived meanwhile"


@pytest.mark.usefixtures("no_hard_link")
def test_copy_archives_copies_every_archive(tmp_path: Path) -> None:
    source, target = tmp_path / "source", tmp_path / "target"
    target.mkdir()
    for day in (date(2026, 8, 20), date(2026, 8, 21)):
        storage.archive(Day(date=day), data_dir=source)
    assert copy_archives(source=source, target=target)
    assert _names(target / "archive") == ["2026-08-20.json", "2026-08-21.json"]
    for name in _names(target / "archive"):
        copied = target / "archive" / name
        assert copied.read_bytes() == (source / "archive" / name).read_bytes()
        assert stat.S_IMODE(copied.stat().st_mode) == 0o600


@pytest.mark.usefixtures("no_hard_link")
def test_copy_archives_keeps_an_archive_that_arrives_meanwhile(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source, target = tmp_path / "source", tmp_path / "target"
    target.mkdir()
    for day in (date(2026, 8, 20), date(2026, 8, 21)):
        storage.archive(Day(date=day), data_dir=source)
    write_new = storage._write_new

    def arrived_first(path: Path, content: bytes) -> bool:
        if path.name == "2026-08-20.json":
            path.write_text("theirs")
        return write_new(path, content)

    monkeypatch.setattr(storage, "_write_new", arrived_first)
    assert copy_archives(source=source, target=target)
    assert (target / "archive" / "2026-08-20.json").read_text() == "theirs"
    assert _names(target / "archive") == ["2026-08-20.json", "2026-08-21.json"]
