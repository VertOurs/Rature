# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""XDG resolution, atomic round-trips and the never-overwrite archive rule."""

import json
import logging
import os
import stat
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

from rature.core import storage
from rature.core.migrations import FutureVersionError
from rature.core.models import (
    Origin,
    PreparedTask,
    RecurringItem,
    ReserveItem,
    ReserveSource,
    Task,
)
from rature.core.session import Day, Session
from rature.core.storage import (
    FILE_VERSION,
    Store,
    _atomic_write_json,
    _back_up_before_migration,
    archive,
    copy_aside,
    data_dir_exists,
    list_archives,
    load,
    load_archive,
    main_file_path,
    remove_stale_temp_files,
    restrict_data_dir_permissions,
    save,
    set_aside,
    xdg_data_dir,
)

PARIS = timezone(timedelta(hours=2))
STAMP = datetime(2026, 8, 24, 14, 32, 7, tzinfo=PARIS)


def make_store() -> Store:
    session = Session(Day(date=date(2026, 8, 24)))
    session.add("café résumé", now=STAMP)
    done = session.add("done thing", now=STAMP)
    session.strike(done.id, now=STAMP)
    dropped = session.add("dropped", now=STAMP)
    session.delete(dropped.id, now=STAMP)
    return Store(
        day=session.day,
        reserve=[ReserveItem(text="someday", created=date(2026, 8, 20))],
        tomorrow=[
            PreparedTask(text="book the train", origin=Origin.DAY),
            PreparedTask(
                text="call the insurance",
                origin=Origin.RESERVE,
                source=ReserveSource(id="r1", created=date(2026, 8, 19)),
                priority=True,
            ),
        ],
        recurring=[RecurringItem(text="water plants", weekdays=[0, 3])],
    )


def test_xdg_data_dir_uses_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("XDG_DATA_HOME", "/somewhere/xdg")
    assert xdg_data_dir() == Path("/somewhere/xdg/rature")


def test_xdg_data_dir_falls_back_to_local_share(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("XDG_DATA_HOME", raising=False)
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: Path("/home/u")))
    assert xdg_data_dir() == Path("/home/u/.local/share/rature")


def test_save_then_load_round_trips(tmp_path: Path) -> None:
    store = make_store()
    save(store, data_dir=tmp_path)
    assert load(data_dir=tmp_path) == store


def test_save_creates_the_directory(tmp_path: Path) -> None:
    nested = tmp_path / "not" / "there" / "yet"
    save(make_store(), data_dir=nested)
    assert (nested / "data.json").is_file()


@contextmanager
def _permissive_umask():
    # 0o700/0o600 must hold even under the most permissive umask a
    # caller could plausibly have; a restrictive one on the test runner
    # (0o077, common on some distributions) would let the bug hide.
    previous = os.umask(0o022)
    try:
        yield
    finally:
        os.umask(previous)


def test_save_creates_the_directory_at_owner_only_permissions(
    tmp_path: Path,
) -> None:
    nested = tmp_path / "not" / "there" / "yet"
    with _permissive_umask():
        save(make_store(), data_dir=nested)
    assert stat.S_IMODE(nested.stat().st_mode) == 0o700


def test_save_writes_data_json_at_owner_only_permissions(tmp_path: Path) -> None:
    with _permissive_umask():
        save(make_store(), data_dir=tmp_path)
    path = tmp_path / "data.json"
    assert stat.S_IMODE(path.stat().st_mode) == 0o600


def test_archive_creates_the_directory_at_owner_only_permissions(
    tmp_path: Path,
) -> None:
    with _permissive_umask():
        archive(Day(date=date(2026, 8, 24)), data_dir=tmp_path)
    assert stat.S_IMODE((tmp_path / "archive").stat().st_mode) == 0o700


def test_archive_writes_the_file_at_owner_only_permissions(tmp_path: Path) -> None:
    with _permissive_umask():
        archive(Day(date=date(2026, 8, 24)), data_dir=tmp_path)
    path = tmp_path / "archive" / "2026-08-24.json"
    assert stat.S_IMODE(path.stat().st_mode) == 0o600


def test_restrict_data_dir_permissions_narrows_an_existing_directory(
    tmp_path: Path,
) -> None:
    tmp_path.chmod(0o755)
    restrict_data_dir_permissions(data_dir=tmp_path)
    assert stat.S_IMODE(tmp_path.stat().st_mode) == 0o700


def test_restrict_data_dir_permissions_raises_on_a_missing_directory(
    tmp_path: Path,
) -> None:
    with pytest.raises(OSError):
        restrict_data_dir_permissions(data_dir=tmp_path / "missing")


def test_save_leaves_no_temporary_file(tmp_path: Path) -> None:
    save(make_store(), data_dir=tmp_path)
    assert [p.name for p in tmp_path.iterdir()] == ["data.json"]


def test_a_failed_write_leaves_no_temporary_file(tmp_path: Path) -> None:
    with pytest.raises(TypeError):
        _atomic_write_json(tmp_path / "data.json", {"bad": object()})
    assert list(tmp_path.iterdir()) == []


@pytest.mark.skipif(os.geteuid() == 0, reason="root ignores permissions")
def test_save_into_a_read_only_directory_raises(tmp_path: Path) -> None:
    tmp_path.chmod(0o500)
    try:
        with pytest.raises(OSError):
            save(make_store(), data_dir=tmp_path)
        assert list(tmp_path.iterdir()) == []
    finally:
        tmp_path.chmod(0o700)


@pytest.mark.skipif(os.geteuid() == 0, reason="root ignores permissions")
def test_a_write_failure_is_logged_at_error(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    tmp_path.chmod(0o500)
    try:
        with (
            caplog.at_level(logging.ERROR, logger="rature.core.storage"),
            pytest.raises(OSError),
        ):
            save(make_store(), data_dir=tmp_path)
    finally:
        tmp_path.chmod(0o700)
    assert caplog.records[0].levelno == logging.ERROR
    assert str(tmp_path / "data.json") in caplog.text


def test_main_file_path_is_data_json_under_the_data_dir(tmp_path: Path) -> None:
    assert main_file_path(data_dir=tmp_path) == tmp_path / "data.json"


def test_load_missing_file_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load(data_dir=tmp_path)


def test_load_rejects_an_unknown_version(tmp_path: Path) -> None:
    (tmp_path / "data.json").write_text('{"version": 99}', encoding="utf-8")
    with pytest.raises(FutureVersionError):
        load(data_dir=tmp_path)


def test_load_invalid_json_raises(tmp_path: Path) -> None:
    (tmp_path / "data.json").write_text("not json", encoding="utf-8")
    with pytest.raises(ValueError):
        load(data_dir=tmp_path)


def test_load_truncated_json_raises(tmp_path: Path) -> None:
    save(make_store(), data_dir=tmp_path)
    path = tmp_path / "data.json"
    text = path.read_text(encoding="utf-8")
    path.write_text(text[: len(text) // 2], encoding="utf-8")
    with pytest.raises(ValueError):
        load(data_dir=tmp_path)


def test_set_aside_renames_the_main_file(tmp_path: Path) -> None:
    save(make_store(), data_dir=tmp_path)
    dest = set_aside(STAMP, data_dir=tmp_path)
    assert dest == tmp_path / "data.json.20260824-143207.bak"
    assert dest.exists()
    assert not (tmp_path / "data.json").exists()


def test_set_aside_preserves_the_content(tmp_path: Path) -> None:
    save(make_store(), data_dir=tmp_path)
    original = (tmp_path / "data.json").read_text(encoding="utf-8")
    dest = set_aside(STAMP, data_dir=tmp_path)
    assert dest.read_text(encoding="utf-8") == original


def test_set_aside_does_not_overwrite_a_same_second_collision(
    tmp_path: Path,
) -> None:
    (tmp_path / "data.json.20260824-143207.bak").write_text("first", encoding="utf-8")
    (tmp_path / "data.json").write_text("second", encoding="utf-8")
    dest = set_aside(STAMP, data_dir=tmp_path)
    assert dest == tmp_path / "data.json.20260824-143207-2.bak"
    assert dest.read_text(encoding="utf-8") == "second"
    assert (tmp_path / "data.json.20260824-143207.bak").read_text(
        encoding="utf-8"
    ) == "first"


# Joining another folder copies the main file aside, never renames it
# (issue #235): the previous folder may be synchronised with other devices.


def test_copy_aside_copies_and_leaves_the_main_file(tmp_path: Path) -> None:
    save(make_store(), data_dir=tmp_path)
    original = (tmp_path / "data.json").read_bytes()
    dest = copy_aside(STAMP, data_dir=tmp_path)
    assert dest == tmp_path / "data.json.20260824-143207.bak"
    assert dest.read_bytes() == original
    assert (tmp_path / "data.json").read_bytes() == original
    assert stat.S_IMODE(dest.stat().st_mode) == 0o600


def test_copy_aside_does_not_overwrite_a_same_second_collision(
    tmp_path: Path,
) -> None:
    (tmp_path / "data.json.20260824-143207.bak").write_text("first", encoding="utf-8")
    (tmp_path / "data.json").write_text("second", encoding="utf-8")
    dest = copy_aside(STAMP, data_dir=tmp_path)
    assert dest == tmp_path / "data.json.20260824-143207-2.bak"
    assert dest.read_text(encoding="utf-8") == "second"
    assert (tmp_path / "data.json.20260824-143207.bak").read_text(
        encoding="utf-8"
    ) == "first"


def test_copy_aside_takes_the_next_name_if_one_appears_meanwhile(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A file that takes the name between the look and the write: the copy
    # goes to the next free name, and the name returned is the copy's.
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


def test_reserve_and_recurring_survive_the_round_trip(tmp_path: Path) -> None:
    save(make_store(), data_dir=tmp_path)
    loaded = load(data_dir=tmp_path)
    assert loaded.reserve[0].text == "someday"
    assert loaded.recurring[0].weekdays == [0, 3]


def test_tomorrow_survives_the_round_trip_in_order(tmp_path: Path) -> None:
    store = make_store()
    save(store, data_dir=tmp_path)
    assert load(data_dir=tmp_path).tomorrow == store.tomorrow


def test_tomorrow_reaches_the_session_and_back() -> None:
    store = make_store()
    session = store.into_session()
    assert session.tomorrow is store.tomorrow
    assert Store.from_session(session).tomorrow is store.tomorrow


def test_an_archive_carries_no_tomorrow_list(tmp_path: Path) -> None:
    path = archive(make_store().day, data_dir=tmp_path)
    assert "tomorrow" not in json.loads(path.read_text(encoding="utf-8"))


def test_accented_text_stays_readable(tmp_path: Path) -> None:
    save(make_store(), data_dir=tmp_path)
    text = (tmp_path / "data.json").read_text(encoding="utf-8")
    assert "café résumé" in text


def test_archive_is_named_after_the_day_date(tmp_path: Path) -> None:
    day = Day(date=date(2026, 8, 24))
    path = archive(day, data_dir=tmp_path)
    assert path == tmp_path / "archive" / "2026-08-24.json"


def test_archive_overwrites_the_same_date(tmp_path: Path) -> None:
    first = archive(Day(date=date(2026, 8, 24), counter=5), data_dir=tmp_path)
    second = archive(Day(date=date(2026, 8, 24), counter=9), data_dir=tmp_path)
    assert first == second
    assert json.loads(second.read_text(encoding="utf-8"))["counter"] == 9
    assert list((tmp_path / "archive").iterdir()) == [second]


def test_archive_carries_a_version(tmp_path: Path) -> None:
    path = archive(Day(date=date(2026, 8, 24)), data_dir=tmp_path)
    assert json.loads(path.read_text(encoding="utf-8"))["version"] == FILE_VERSION


def test_archive_logs_the_written_path(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger="rature.core.storage"):
        path = archive(Day(date=date(2026, 8, 24)), data_dir=tmp_path)
    assert str(path) in caplog.text


def test_archive_keeps_the_deletion_journal(tmp_path: Path) -> None:
    session = Session(Day(date=date(2026, 8, 24)))
    gone = session.add("gone", now=STAMP)
    session.delete(gone.id, now=STAMP)
    path = archive(session.day, data_dir=tmp_path)
    archived = json.loads(path.read_text(encoding="utf-8"))
    assert archived["deletions"][0]["text"] == "gone"


def test_list_archives_is_empty_without_an_archive_directory(tmp_path: Path) -> None:
    assert list_archives(data_dir=tmp_path) == []


def test_list_archives_orders_most_recent_first(tmp_path: Path) -> None:
    archive(Day(date=date(2026, 8, 20)), data_dir=tmp_path)
    archive(Day(date=date(2026, 8, 24)), data_dir=tmp_path)
    archive(Day(date=date(2026, 8, 22)), data_dir=tmp_path)
    assert list_archives(data_dir=tmp_path) == [
        date(2026, 8, 24),
        date(2026, 8, 22),
        date(2026, 8, 20),
    ]


def test_list_archives_ignores_a_corrupted_archives_content(tmp_path: Path) -> None:
    archive_dir = tmp_path / "archive"
    archive_dir.mkdir()
    (archive_dir / "2026-08-24.json").write_text("not json", encoding="utf-8")
    assert list_archives(data_dir=tmp_path) == [date(2026, 8, 24)]


def test_list_archives_ignores_a_non_dated_name(tmp_path: Path) -> None:
    archive_dir = tmp_path / "archive"
    archive_dir.mkdir()
    (archive_dir / "notes.json").write_text("{}", encoding="utf-8")
    assert list_archives(data_dir=tmp_path) == []


def test_list_archives_ignores_an_impossible_date(tmp_path: Path) -> None:
    archive_dir = tmp_path / "archive"
    archive_dir.mkdir()
    (archive_dir / "2026-02-30.json").write_text("{}", encoding="utf-8")
    (archive_dir / "2026-08-24.json").write_text("{}", encoding="utf-8")
    assert list_archives(data_dir=tmp_path) == [date(2026, 8, 24)]


def test_list_archives_ignores_an_orphaned_tmp_file(tmp_path: Path) -> None:
    archive_dir = tmp_path / "archive"
    archive_dir.mkdir()
    (archive_dir / ".2026-08-24.json.12345.tmp").write_text("{}", encoding="utf-8")
    assert list_archives(data_dir=tmp_path) == []


def test_list_archives_ignores_a_file_without_the_json_extension(
    tmp_path: Path,
) -> None:
    archive_dir = tmp_path / "archive"
    archive_dir.mkdir()
    (archive_dir / "2026-08-24.txt").write_text("{}", encoding="utf-8")
    assert list_archives(data_dir=tmp_path) == []


def test_load_archive_returns_the_day(tmp_path: Path) -> None:
    day = Day(date=date(2026, 8, 24), counter=3)
    archive(day, data_dir=tmp_path)
    assert load_archive(date(2026, 8, 24), data_dir=tmp_path) == day


def test_load_archive_raises_for_a_missing_date(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_archive(date(2026, 8, 24), data_dir=tmp_path)


def test_load_archive_raises_for_invalid_json(tmp_path: Path) -> None:
    archive_dir = tmp_path / "archive"
    archive_dir.mkdir()
    (archive_dir / "2026-08-24.json").write_text("not json", encoding="utf-8")
    with pytest.raises(ValueError):
        load_archive(date(2026, 8, 24), data_dir=tmp_path)


def test_store_from_session_captures_the_three_parts() -> None:
    session = Session(Day(date=date(2026, 8, 24)))
    session.add("day task", now=STAMP)
    session.add_to_reserve("later", today=date(2026, 8, 20), now=STAMP)
    session.add_recurring("weekly", [2], now=STAMP)
    store = Store.from_session(session)
    assert store.day is session.day
    assert store.reserve is session.reserve
    assert store.recurring is session.recurring


def test_store_into_session_hands_the_three_parts_back() -> None:
    store = make_store()
    session = store.into_session()
    assert session.day is store.day
    assert session.reserve is store.reserve
    assert session.recurring is store.recurring


def test_a_session_survives_save_from_session_then_into_session(tmp_path: Path) -> None:
    session = Session(Day(date=date(2026, 8, 24)))
    item = session.add_to_reserve("errand", today=date(2026, 8, 10), now=STAMP)
    drawn = session.draw_from_reserve(item.id, now=STAMP)
    save(Store.from_session(session), data_dir=tmp_path)
    loaded = load(data_dir=tmp_path).into_session()
    assert loaded.day.tasks[0].source.created == drawn.source.created


def test_a_hand_written_task_round_trips(tmp_path: Path) -> None:
    day = Day(
        date=date(2026, 8, 24),
        counter=2,
        tasks=[
            Task(
                num=1,
                text="x",
                origin=Origin.RESERVE,
                source=ReserveSource(id="abc", created=date(2026, 8, 20)),
            )
        ],
    )
    save(Store(day=day), data_dir=tmp_path)
    assert load(data_dir=tmp_path).day == day


@pytest.mark.parametrize(
    "name",
    [
        ".data.json.4242.tmp",
        ".data.json.v3.bak.4242.tmp",
        ".data.json.20261203-184500.bak.4242.tmp",
        ".data.json.20261203-184500-2.bak.4242.tmp",
    ],
)
def test_remove_stale_temp_files_removes_rature_names_next_to_the_data_file(
    tmp_path: Path, name: str
) -> None:
    (tmp_path / name).write_text("left by a crash")
    remove_stale_temp_files(data_dir=tmp_path)
    assert not (tmp_path / name).exists()


def test_remove_stale_temp_files_removes_rature_names_in_the_archive(
    tmp_path: Path,
) -> None:
    archive_dir = tmp_path / "archive"
    archive_dir.mkdir()
    stale = archive_dir / ".2026-08-24.json.4242.tmp"
    stale.write_text("left by a crash")
    remove_stale_temp_files(data_dir=tmp_path)
    assert not stale.exists()


def test_remove_stale_temp_files_removes_an_archive_backup_left_halfway(
    tmp_path: Path,
) -> None:
    # archived_day backs an older archive up through _write_new, which
    # writes this temporary name first (docs/adr/0010).
    archive_dir = tmp_path / "archive"
    archive_dir.mkdir()
    stale = archive_dir / ".2026-08-24.json.v4.bak.4242.tmp"
    stale.write_text("left by a crash")
    remove_stale_temp_files(data_dir=tmp_path)
    assert not stale.exists()


@pytest.mark.parametrize(
    "name",
    [
        "data.json",
        "data.json.v3.bak",
        # A delivery in progress: removing it would break Syncthing's copy.
        ".syncthing.data.json.tmp",
        "data.sync-conflict-20261101-120000-ABCDEFG.json",
        ".data.sync-conflict-20261101-120000-ABCDEFG.json.4242.tmp",
        ".data.json.tmp",
        ".data.json.abc.tmp",
        ".data.json.v3.bak.tmp",
        ".data.json.4242.tmp.bak",
        "x.data.json.4242.tmp",
        ".data.json.bad.4242.tmp",
        ".data.json.2026-12-03.bak.4242.tmp",
        ".data.json.20261203-184500.bak.tmp",
        # An archive's temporary name means nothing outside archive/.
        ".2026-08-24.json.4242.tmp",
    ],
)
def test_remove_stale_temp_files_keeps_near_names_next_to_the_data_file(
    tmp_path: Path, name: str
) -> None:
    (tmp_path / name).write_text("not ours")
    remove_stale_temp_files(data_dir=tmp_path)
    assert (tmp_path / name).read_text() == "not ours"


@pytest.mark.parametrize(
    "name",
    [
        "2026-08-24.json",
        # A delivery in progress: removing it would break Syncthing's copy.
        ".syncthing.2026-08-24.json.tmp",
        "2026-08-24.sync-conflict-20261101-120000-ABCDEFG.json",
        ".2026-08-24.json.tmp",
        ".2026-08-24.json.abc.tmp",
        "x.2026-08-24.json.4242.tmp",
        # The main file's temporary name means nothing inside archive/.
        ".data.json.4242.tmp",
    ],
)
def test_remove_stale_temp_files_keeps_near_names_in_the_archive(
    tmp_path: Path, name: str
) -> None:
    archive_dir = tmp_path / "archive"
    archive_dir.mkdir()
    (archive_dir / name).write_text("not ours")
    remove_stale_temp_files(data_dir=tmp_path)
    assert (archive_dir / name).read_text() == "not ours"


def test_remove_stale_temp_files_matches_what_the_writers_really_use(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Ties the patterns to the code that makes these names: a writer that
    # changed its naming would otherwise leave orphans nothing ever removes.
    used: list[Path] = []
    real_replace, real_link = os.replace, os.link

    def spy_replace(source: Path, destination: Path) -> None:
        used.append(Path(source))
        real_replace(source, destination)

    def spy_link(source: Path, destination: Path) -> None:
        used.append(Path(source))
        real_link(source, destination)

    monkeypatch.setattr(os, "replace", spy_replace)
    monkeypatch.setattr(os, "link", spy_link)
    save(make_store(), data_dir=tmp_path)
    archive(Day(date=date(2026, 8, 24)), data_dir=tmp_path)
    _back_up_before_migration(main_file_path(data_dir=tmp_path), b"{}", 3)
    copy_aside(datetime(2026, 12, 3, 18, 45, tzinfo=PARIS), data_dir=tmp_path)
    assert len(used) == 4
    for path in used:
        path.write_text("left by a crash")

    remove_stale_temp_files(data_dir=tmp_path)

    assert not any(path.exists() for path in used)


def test_remove_stale_temp_files_ignores_a_symbolic_link(tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    target = outside / "precious"
    target.write_text("keep me")
    folder = tmp_path / "data"
    folder.mkdir()
    link = folder / ".data.json.4242.tmp"
    link.symlink_to(target)

    remove_stale_temp_files(data_dir=folder)

    assert link.is_symlink()
    assert target.read_text() == "keep me"


def test_remove_stale_temp_files_ignores_a_directory(tmp_path: Path) -> None:
    directory = tmp_path / ".data.json.4242.tmp"
    directory.mkdir()
    remove_stale_temp_files(data_dir=tmp_path)
    assert directory.is_dir()


def test_remove_stale_temp_files_does_nothing_on_a_missing_folder(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    missing = tmp_path / "missing"
    with caplog.at_level(logging.WARNING, logger="rature.core.storage"):
        remove_stale_temp_files(data_dir=missing)
    assert not missing.exists()
    assert not caplog.records


def test_remove_stale_temp_files_warns_when_a_folder_cannot_be_listed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    def refuse(_path: Path) -> None:
        raise PermissionError("no access")

    monkeypatch.setattr(os, "scandir", refuse)
    with caplog.at_level(logging.WARNING, logger="rature.core.storage"):
        remove_stale_temp_files(data_dir=tmp_path)
    assert caplog.records[0].levelno == logging.WARNING
    assert str(tmp_path) in caplog.text


def test_remove_stale_temp_files_warns_and_goes_on_when_a_removal_fails(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    refused = tmp_path / ".data.json.1.tmp"
    removed = tmp_path / ".data.json.2.tmp"
    refused.write_text("stuck")
    removed.write_text("stale")
    real_unlink = os.unlink

    def refuse_one(path: str) -> None:
        if Path(path) == refused:
            raise PermissionError("no access")
        real_unlink(path)

    monkeypatch.setattr(os, "unlink", refuse_one)
    with caplog.at_level(logging.WARNING, logger="rature.core.storage"):
        remove_stale_temp_files(data_dir=tmp_path)
    assert refused.exists()
    assert not removed.exists()
    assert caplog.records[0].levelno == logging.WARNING
    assert refused.name in caplog.text


def test_data_dir_exists_tells_a_missing_folder(tmp_path: Path) -> None:
    assert data_dir_exists(data_dir=tmp_path) is True
    assert data_dir_exists(data_dir=tmp_path / "missing") is False


def test_data_dir_exists_lets_a_refused_access_go_up(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Path.exists would answer False here, and a folder out of reach would
    # pass for a first launch.
    def refuse(_path: Path) -> None:
        raise PermissionError("no access")

    monkeypatch.setattr(os, "stat", refuse)
    with pytest.raises(PermissionError):
        data_dir_exists(data_dir=tmp_path)
