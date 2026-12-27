# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs

"""XDG paths, atomic writes and day archiving. Holds no business logic."""

from __future__ import annotations

import contextlib
import errno
import hashlib
import json
import logging
import os
import re
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from rature.core import validation as check
from rature.core.migrations import CURRENT_VERSION, migrate
from rature.core.models import (
    EPOCH,
    PreparedTask,
    RecurringItem,
    ReserveItem,
    Trace,
    TraceList,
    trace_order,
    utc,
)
from rature.core.session import DAY_KEYS, Day, Session

FILE_VERSION = CURRENT_VERSION
_MAIN_FILE = "data.json"
_PRIVATE_COPY = "private-copy.json"
_PRIVATE_COPY_KEYS = frozenset({"data_dir", "written_at", "data"})
_ARCHIVE_DIR = "archive"
_ARCHIVE_NAME = re.compile(r"^\d{4}-\d{2}-\d{2}\.json$")
# The temporary names of _atomic_write_json, _back_up_before_migration and
# copy_aside, and nothing else: a sync tool writes its own temporary files
# in this same folder (.syncthing.data.json.tmp), and removing one would
# break a delivery.
_MAIN_TEMP_NAME = re.compile(
    r"\.data\.json(\.v\d+\.bak|\.\d{8}-\d{6}(-\d+)?\.bak)?\.\d+\.tmp"
)
_ARCHIVE_TEMP_NAME = re.compile(r"\.\d{4}-\d{2}-\d{2}\.json(\.v\d+\.bak)?\.\d+\.tmp")
# The names sync tools give the version they kept aside (SPECIFICATION.md
# §2.9): Syncthing's .sync-conflict-, and pCloud's conflicted, seen both as
# data.json.conflicted and as data [conflicted].json.
_CONFLICT_COPY_NAME = re.compile(r".*(\.sync-conflict-|conflicted).*")
# Where the document portal mounts the folders it hands to a sandboxed
# application, and the attribute in which it gives their path on the host
# (xdg-desktop-portal, "Documents & FUSE").
_PORTAL_PATH = re.compile(r"/run/user/\d+/doc/.+")
_PORTAL_HOST_PATH = "user.document-portal.host-path"
_logger = logging.getLogger(__name__)

# The whole key set of each file, after migration (validation.exact_keys).
_ARCHIVE_KEYS = DAY_KEYS | {"version"}
_MAIN_KEYS = _ARCHIVE_KEYS | {
    "reserve",
    "tomorrow",
    "recurring",
    "reserve_order_modified",
    "tomorrow_order_modified",
}


def _day_part(data: dict[str, Any], removed: list[Any]) -> dict[str, Any]:
    return {**{key: data[key] for key in DAY_KEYS}, "removed": removed}


def cause(error: OSError) -> str:
    """The system cause of ``error`` for the log: errno name, number, text.

    SPECIFICATION.md §3.18: "the folder cannot be reached" alone does not
    tell a folder that is gone (ENOENT) from one that refuses access
    (EACCES) or a portal that went away (ENOTCONN).
    """
    if error.errno is None:
        return type(error).__name__
    name = errno.errorcode.get(error.errno, "unknown errno")
    return f"{name} ({error.errno}): {error.strerror}"


def describe_folder(folder: Path, *, chosen: bool) -> str:
    """What kind of data folder ``folder`` is, for the log (§3.18).

    The default folder or one the user chose, and, for a path handed out
    by the document portal, the folder it stands for on the host when the
    portal says so. Reads one attribute, writes nothing, never raises.
    """
    parts = ["chosen" if chosen else "default"]
    if _PORTAL_PATH.fullmatch(str(folder)):
        parts.append("through the document portal")
        try:
            host = os.getxattr(folder, _PORTAL_HOST_PATH)
        except OSError:
            pass
        else:
            parts.append("on the host: " + host.rstrip(b"\0").decode(errors="replace"))
    return ", ".join(parts)


def _read(path: Path) -> bytes:
    """The bytes of ``path``, its size and modification time noted in the log.

    The time is the file's own (SPECIFICATION.md §3.18): a sync tool copies
    it from the device the change came from, which tells where a version
    was written.
    """
    with open(path, "rb") as handle:
        content = handle.read()
        modified = os.fstat(handle.fileno()).st_mtime
    if _logger.isEnabledFor(logging.DEBUG):
        _logger.debug(
            "read %s: %d bytes, modified %s", path, len(content), _file_time(modified)
        )
    return content


def _file_time(seconds: float) -> str:
    # A file can carry any time, one no calendar holds included: a line of
    # the log must never be what makes a read fail.
    try:
        moment = datetime.fromtimestamp(seconds, tz=UTC)
    except (OverflowError, OSError, ValueError):
        return f"out of range ({seconds:.0f} seconds)"
    return moment.isoformat(timespec="seconds")


def xdg_data_dir() -> Path:
    root = os.environ.get("XDG_DATA_HOME")
    base = Path(root) if root else Path.home() / ".local" / "share"
    return base / "rature"


def xdg_state_dir() -> Path:
    """This device's own state, never synced (docs/adr/0010, "Private copy").

    Flatpak sets XDG_STATE_HOME to ~/.var/app/<app-id>/.local/state inside
    the sandbox, so the same rule finds the folder there.
    """
    root = os.environ.get("XDG_STATE_HOME")
    base = Path(root) if root else Path.home() / ".local" / "state"
    return base / "rature"


@dataclass(kw_only=True)
class Store:
    """The whole data file: the current day, the reserve, Tomorrow, templates."""

    day: Day
    reserve: list[ReserveItem] = field(default_factory=list)
    tomorrow: list[PreparedTask] = field(default_factory=list)
    recurring: list[RecurringItem] = field(default_factory=list)
    # docs/adr/0010: the traces of the reserve, Tomorrow and the templates.
    # On disk they share the main file's "removed" list with the day's own
    # traces, each trace naming its list: the day's keys sit at the top
    # level of the main file, so there is only one "removed".
    removed: list[Trace] = field(default_factory=list)
    reserve_order_modified: datetime = EPOCH
    tomorrow_order_modified: datetime = EPOCH

    def __post_init__(self) -> None:
        # Here rather than in Session: a naive time read from the file must
        # fail inside from_dict, where App reports an unreadable file.
        self.reserve_order_modified = utc(self.reserve_order_modified)
        self.tomorrow_order_modified = utc(self.tomorrow_order_modified)

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": FILE_VERSION,
            **self.day.to_dict(),
            "removed": [
                trace.to_dict()
                for trace in sorted(self.day.removed + self.removed, key=trace_order)
            ],
            "reserve": [item.to_dict() for item in self.reserve],
            "tomorrow": [task.to_dict() for task in self.tomorrow],
            "recurring": [item.to_dict() for item in self.recurring],
            "reserve_order_modified": utc(self.reserve_order_modified).isoformat(),
            "tomorrow_order_modified": utc(self.tomorrow_order_modified).isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Store:
        # Every key is required: since version 4 each one is always
        # written, so a missing "reserve" is a damaged file, not an empty
        # reserve to save over the real one.
        check.exact_keys(data, _MAIN_KEYS)
        traces = [Trace.from_dict(trace) for trace in check.objects(data, "removed")]
        day_traces = [t.to_dict() for t in traces if t.list == TraceList.DAY]
        return cls(
            day=Day.from_dict(_day_part(data, day_traces)),
            removed=[trace for trace in traces if trace.list != TraceList.DAY],
            reserve_order_modified=datetime.fromisoformat(
                check.text(data, "reserve_order_modified")
            ),
            tomorrow_order_modified=datetime.fromisoformat(
                check.text(data, "tomorrow_order_modified")
            ),
            reserve=[
                ReserveItem.from_dict(item) for item in check.objects(data, "reserve")
            ],
            tomorrow=[
                PreparedTask.from_dict(task) for task in check.objects(data, "tomorrow")
            ],
            recurring=[
                RecurringItem.from_dict(item)
                for item in check.objects(data, "recurring")
            ],
        )

    @classmethod
    def from_session(cls, session: Session) -> Store:
        return cls(
            day=session.day,
            reserve=session.reserve,
            tomorrow=session.tomorrow,
            recurring=session.recurring,
            removed=session.removed,
            reserve_order_modified=session.reserve_order_modified,
            tomorrow_order_modified=session.tomorrow_order_modified,
        )

    def into_session(self) -> Session:
        return Session(
            self.day,
            reserve=self.reserve,
            tomorrow=self.tomorrow,
            recurring=self.recurring,
            removed=self.removed,
            reserve_order_modified=self.reserve_order_modified,
            tomorrow_order_modified=self.tomorrow_order_modified,
        )


def _open_private(path: str, flags: int) -> int:
    # ADR 0003 addendum: 0o600 has no group/other bit for the umask to
    # remove, so this is the actual mode on every platform, not just
    # ones with a permissive default umask.
    return os.open(path, flags, 0o600)


def _encode(obj: dict[str, Any]) -> bytes:
    return (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def _atomic_write_json(path: Path, obj: dict[str, Any]) -> bytes:
    """Write obj to path atomically and return the bytes written."""
    # docs/adr/0003-single-json-file.md: temp file in the same directory,
    # flush, fsync the file, replace, then fsync the directory.
    content = _encode(obj)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        with open(tmp, "wb", opener=_open_private) as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    except OSError as error:
        # Path only, never the content: obj carries task and reserve text.
        _logger.error("failed to write %s: %s", path, cause(error))
        raise
    finally:
        # A no-op after a successful replace; removes the orphan on failure.
        tmp.unlink(missing_ok=True)
    _fsync_dir(path.parent)
    _logger.debug("wrote %s: %d bytes", path, len(content))
    return content


def main_file_path(*, data_dir: Path | None = None) -> Path:
    """Where the main data file lives, resolved the same way load/save do."""
    return (data_dir or xdg_data_dir()) / _MAIN_FILE


def fingerprint(content: bytes) -> str:
    """What tells two versions of the main file apart (SPECIFICATION.md §2.9).

    The content, never the modification time: a sync tool copies that one
    from the device the change came from.
    """
    return hashlib.sha256(content).hexdigest()


def read_main(*, data_dir: Path | None = None) -> bytes:
    """The main file's bytes, for parse_main and fingerprint to share one read."""
    return _read(main_file_path(data_dir=data_dir))


def load(*, data_dir: Path | None = None) -> Store:
    return parse_main(read_main(data_dir=data_dir), data_dir=data_dir)


def parse_main(original: bytes, *, data_dir: Path | None = None) -> Store:
    """Migrate and validate the main file's bytes, as read from data_dir."""
    store, version = _decode_main(original)
    if version < CURRENT_VERSION:
        _back_up_before_migration(main_file_path(data_dir=data_dir), original, version)
    return store


def _decode_main(original: bytes) -> tuple[Store, int]:
    """The Store in the main file's bytes and the version they were written in.

    Writes nothing: the backup before migration is parse_main's to make.
    """
    raw = json.loads(original.decode("utf-8"))
    store = Store.from_dict(migrate(raw))
    # migrate has validated raw: a dict with an int version.
    return store, raw["version"]


@dataclass(frozen=True, kw_only=True)
class FolderContents:
    """What a folder holds before Rature joins it, SPECIFICATION.md §3.17."""

    # The bytes of a valid data.json, None when there is none.
    main: bytes | None
    has_archive: bool
    # A visible entry other than data.json and archive/.
    other_files: bool


def examine_folder(folder: Path) -> FolderContents:
    """Look at a folder before joining it, writing nothing (§3.17).

    Names starting with a dot are not visible, Syncthing's own .stfolder,
    .stignore and .stversions included: otherwise no Syncthing folder would
    ever be empty. A data.json is validated without the backup before
    migration, which waits for the load that follows joining. Raises
    OSError for a folder or file it cannot read, what parse_main raises for
    a data.json that does not load, FutureVersionError included.
    """
    with os.scandir(folder) as entries:
        names = {entry.name for entry in entries}
    main: bytes | None = None
    if _MAIN_FILE in names:
        main = read_main(data_dir=folder)
        _decode_main(main)
    return FolderContents(
        main=main,
        has_archive=_ARCHIVE_DIR in names,
        other_files=any(
            not name.startswith(".") and name not in {_MAIN_FILE, _ARCHIVE_DIR}
            for name in names
        ),
    )


def _back_up_before_migration(path: Path, original: bytes, version: int) -> None:
    """Copy the on-disk file to data.json.v<N>.bak, SPECIFICATION.md §2.7.10.

    _write_new never overwrites: an existing backup, the true original, is
    kept. Where a hard link can be made, an interrupted copy leaves no
    truncated backup behind; _create_new says what the other case costs.
    """
    backup = path.with_name(f"{path.name}.v{version}.bak")
    if backup.exists():
        return
    try:
        written = _write_new(backup, original)
    except OSError as error:
        _logger.error("failed to back up %s before migration: %s", path, cause(error))
        raise
    if written:
        _fsync_dir(path.parent)
        _logger.info("backed up the data file before migration: %s", backup)


def _write_new(path: Path, content: bytes) -> bool:
    """Write content to path only if no file has that name; return whether.

    A temporary file then os.link, which never replaces an existing name:
    an interrupted write leaves no truncated file under the final name. The
    caller fsyncs the directory, once for however many files it writes.
    Where no hard link can be made, _create_new takes over.
    """
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        with open(tmp, "wb", opener=_open_private) as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        try:
            os.link(tmp, path)
        except FileExistsError:
            return False
        except OSError as refusal:
            _logger.info("no hard link in %s: %s", path.parent, refusal.strerror)
            return _create_new(path, content)
    finally:
        tmp.unlink(missing_ok=True)
    _logger.debug("wrote %s: %d bytes", path, len(content))
    return True


def _create_new(path: Path, content: bytes) -> bool:
    """Write content to path only if no file has that name, without a link.

    For a storage that refuses hard links: a synced folder reached through
    the document portal did, with EPERM
    (docs/adr/0009-sync-through-a-chosen-folder.md, addendum of
    2026-12-06). The file is created exclusively, which never replaces a
    name either, and written through that one handle. What a failed write
    leaves is removed, as long as the name still leads to the file created
    here. A write that does not end, a process killed above all, can leave
    a file cut short under the name, which os.link rules out.
    """
    ours: os.stat_result | None = None
    try:
        with open(path, "xb", opener=_open_private) as handle:
            ours = os.fstat(handle.fileno())
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
    except FileExistsError:
        return False
    except OSError:
        if ours is not None:
            _remove_if_still(path, ours)
        raise
    _logger.debug("wrote %s: %d bytes", path, len(content))
    return True


def _remove_if_still(path: Path, ours: os.stat_result) -> None:
    """Remove path if it is still the file ours describes, and only then.

    A sync tool may have delivered another file under the name since: that
    one is not ours to remove.
    """
    with contextlib.suppress(OSError):
        if os.path.samestat(os.stat(path, follow_symlinks=False), ours):
            path.unlink()


def _fsync_dir(directory: Path) -> None:
    dir_fd = os.open(directory, os.O_RDONLY)
    try:
        os.fsync(dir_fd)
    finally:
        os.close(dir_fd)


def save(
    store: Store, *, data_dir: Path | None = None, create_data_dir: bool = True
) -> str:
    """Write the main file and return the fingerprint of what was written.

    create_data_dir=False is for a folder the user chose (SPECIFICATION.md
    §2.9): moved or deleted, it is never created again, and the write fails.
    """
    target = data_dir or xdg_data_dir()
    if create_data_dir:
        # Explicit 0o700, not the umask-masked default: same reasoning as
        # _open_private (ADR 0003 addendum).
        target.mkdir(parents=True, exist_ok=True, mode=0o700)
    return fingerprint(_atomic_write_json(target / _MAIN_FILE, store.to_dict()))


def create(store: Store, *, data_dir: Path) -> str | None:
    """As save, for a folder with no main file yet: None if it has one now.

    A sync tool may deliver the file at any moment (SPECIFICATION.md
    §3.17), and save would replace it.
    """
    content = _encode(store.to_dict())
    if not _write_new(main_file_path(data_dir=data_dir), content):
        return None
    _fsync_dir(data_dir)
    return fingerprint(content)


def data_dir_exists(*, data_dir: Path | None = None) -> bool:
    """Whether the data folder exists: its absence means a first launch.

    os.stat rather than Path.exists, which also answers False on a refused
    access: a folder Rature cannot reach is not a first launch, and any
    OSError but FileNotFoundError goes up to the caller (SPECIFICATION.md
    §2.9, §3.6).
    """
    try:
        os.stat(data_dir or xdg_data_dir())
    except FileNotFoundError:
        return False
    return True


def restrict_data_dir_permissions(*, data_dir: Path | None = None) -> None:
    """Narrow the data directory itself to owner-only access (0o700).

    Called once per App.open (ADR 0003 addendum), not on every write: a
    directory at 0o700 already denies access to everything inside it,
    whatever each individual file's own mode is, so this alone also
    covers a data directory or archives created before this restriction
    existed, self-healing on every launch rather than only a fresh
    install. Raises OSError uncaught; the caller decides whether that is
    fatal.
    """
    target = data_dir or xdg_data_dir()
    os.chmod(target, 0o700)


def remove_stale_temp_files(*, data_dir: Path | None = None) -> None:
    """Remove Rature's own temporary files left behind by a crash (ADR 0009).

    Exact names only, in the data folder and in archive/. Symbolic links are
    ignored. A missing folder is nothing to do. Never raises: this is
    housekeeping, and a folder that is really unusable fails on the read
    that follows, with the error that belongs to it.
    """
    target = data_dir or xdg_data_dir()
    _remove_matching(target, _MAIN_TEMP_NAME)
    _remove_matching(target / _ARCHIVE_DIR, _ARCHIVE_TEMP_NAME)


def _remove_matching(directory: Path, name: re.Pattern[str]) -> None:
    try:
        with os.scandir(directory) as entries:
            stale = [entry for entry in entries if name.fullmatch(entry.name)]
    except FileNotFoundError:
        return
    except OSError as error:
        _logger.warning(
            "could not look for temporary files in %s: %s", directory, cause(error)
        )
        return
    for entry in stale:
        try:
            if entry.is_file(follow_symlinks=False):
                os.unlink(entry.path)
                _logger.info("removed a stale temporary file: %s", entry.path)
        except OSError as error:
            _logger.warning(
                "could not remove a temporary file: %s: %s", entry.path, cause(error)
            )


def has_conflict_copies(*, data_dir: Path | None = None) -> bool:
    """Whether a sync tool left a conflict copy, SPECIFICATION.md §3.17.

    Looks at names only, next to the main file and in archive/. A missing
    folder holds none. Raises OSError for a folder that cannot be listed.
    """
    target = data_dir or xdg_data_dir()
    return _holds_conflict_copy(target) or _holds_conflict_copy(target / _ARCHIVE_DIR)


def _holds_conflict_copy(directory: Path) -> bool:
    try:
        with os.scandir(directory) as entries:
            return any(_CONFLICT_COPY_NAME.fullmatch(entry.name) for entry in entries)
    except FileNotFoundError:
        return False


@dataclass(frozen=True, kw_only=True)
class PrivateCopy:
    """What this device last wrote, and where (docs/adr/0010, "Private copy")."""

    data_dir: Path
    written_at: datetime
    store: Store


def private_copy_path() -> Path:
    return xdg_state_dir() / _PRIVATE_COPY


def keep_private_copy(store: Store, *, data_dir: Path, written_at: datetime) -> None:
    """Write the private copy of what was just written to data_dir.

    Atomic and private, as the main file: it holds the same texts.
    """
    target = xdg_state_dir()
    target.mkdir(parents=True, exist_ok=True, mode=0o700)
    copy = {
        "data_dir": str(data_dir),
        "written_at": utc(written_at).isoformat(),
        "data": store.to_dict(),
    }
    _atomic_write_json(target / _PRIVATE_COPY, copy)


def read_private_copy() -> PrivateCopy:
    """The private copy, its data migrated as the main file's are.

    Raises FileNotFoundError without one, and ValueError, KeyError,
    TypeError or FutureVersionError for one that does not load.
    """
    raw = check.mapping(json.loads(_read(private_copy_path())), "copy")
    check.exact_keys(raw, _PRIVATE_COPY_KEYS)
    return PrivateCopy(
        data_dir=Path(check.text(raw, "data_dir")),
        written_at=utc(datetime.fromisoformat(check.text(raw, "written_at"))),
        store=Store.from_dict(migrate(raw["data"])),
    )


def forget_private_copy() -> None:
    private_copy_path().unlink(missing_ok=True)


def set_aside_path(now: datetime, *, data_dir: Path | None = None) -> Path:
    """The name a file set aside now gets: data.json.<stamp>.bak.

    The stamp comes from the caller, not the system clock: storage never
    reads it. On a name collision (two within the same second), a numeric
    suffix is added rather than overwriting the earlier file.
    """
    path = (data_dir or xdg_data_dir()) / _MAIN_FILE
    stamp = now.strftime("%Y%m%d-%H%M%S")
    dest = path.with_name(f"{path.name}.{stamp}.bak")
    suffix = 2
    while dest.exists():
        dest = path.with_name(f"{path.name}.{stamp}-{suffix}.bak")
        suffix += 1
    return dest


def set_aside(now: datetime, *, data_dir: Path | None = None) -> Path:
    """Rename the main file to set_aside_path's name; return its new path.

    Only ever on the user's confirmation (SPECIFICATION.md §3.6).
    """
    dest = set_aside_path(now, data_dir=data_dir)
    main_file_path(data_dir=data_dir).rename(dest)
    return dest


def copy_aside(now: datetime, *, data_dir: Path | None = None) -> Path:
    """Copy the main file to set_aside_path's name; return the copy's path.

    Joining another folder (SPECIFICATION.md §3.17): the main file stays
    where it is, untouched. In a synchronised folder, a rename would reach
    every other device, which would lose its data file (issue #235). The
    copy never overwrites a file, like the backup before migration.
    """
    content = _read(main_file_path(data_dir=data_dir))
    return _write_aside(content, now, data_dir=data_dir)


def keep_aside(store: Store, now: datetime, *, data_dir: Path) -> Path:
    """Write store beside data_dir's main file, under set_aside_path's name.

    Joining a folder that has data once the previous one is out of reach
    (SPECIFICATION.md §3.17): there is no local file left to copy.
    """
    return _write_aside(_encode(store.to_dict()), now, data_dir=data_dir)


def _write_aside(content: bytes, now: datetime, *, data_dir: Path | None) -> Path:
    dest = set_aside_path(now, data_dir=data_dir)
    # A file that took the name since set_aside_path looked: the next free
    # name, so that the name returned is always the copy's.
    while not _write_new(dest, content):
        dest = set_aside_path(now, data_dir=data_dir)
    _fsync_dir(dest.parent)
    return dest


def copy_archives(*, source: Path, target: Path) -> bool:
    """Copy source's archives into target, if target has no archive/ (§2.9).

    Returns whether they were copied. archive/ is created here, never
    entered if it already exists: the other device's archives may have
    arrived since the folder was examined, and none is ever overwritten.
    For the same reason a file already there is kept. Only exact
    AAAA-MM-JJ.json names are copied. No local archive/, nothing to copy,
    and nothing is created. Raises OSError for a copy that fails.
    """
    local = source / _ARCHIVE_DIR
    if not local.is_dir():
        return False
    directory = target / _ARCHIVE_DIR
    try:
        directory.mkdir(mode=0o700)
    except FileExistsError:
        return False
    for path in sorted(local.iterdir()):
        if _ARCHIVE_NAME.match(path.name):
            _write_new(directory / path.name, _read(path))
    _fsync_dir(directory)
    _fsync_dir(target)
    _logger.info("copied the archives into %s", directory)
    return True


def archive(
    day: Day, *, data_dir: Path | None = None, create_data_dir: bool = True
) -> Path:
    """Write the day to archive/<day.date>.json, overwriting any earlier archive.

    The caller merges an earlier archive in first (archived_day, App).
    archive/ is always created if missing. With create_data_dir=False, the
    data folder above it never is: see save.
    """
    directory = (data_dir or xdg_data_dir()) / _ARCHIVE_DIR
    directory.mkdir(parents=create_data_dir, exist_ok=True, mode=0o700)
    path = directory / f"{day.date.isoformat()}.json"
    _atomic_write_json(path, {"version": FILE_VERSION, **day.to_dict()})
    _logger.info("archived %s", path)
    return path


def list_archives(*, data_dir: Path | None = None) -> list[date]:
    """Dates with an archive file, most recent first.

    Reads file names only, never a file's content, so a corrupted
    archive cannot make this fail. Only names matching AAAA-MM-JJ.json
    count: _atomic_write_json's .<name>.<pid>.tmp sibling can survive
    a crash mid-write, and archive/ is exactly where it would land. A
    name of that shape that is not a real date (2026-02-30.json) is
    skipped, not raised on.
    """
    directory = (data_dir or xdg_data_dir()) / _ARCHIVE_DIR
    if not directory.is_dir():
        return []
    dates: list[date] = []
    for path in directory.iterdir():
        if not _ARCHIVE_NAME.match(path.name):
            continue
        try:
            dates.append(date.fromisoformat(path.name.removesuffix(".json")))
        except ValueError:
            continue
    return sorted(dates, reverse=True)


def archived_day(day_date: date, *, data_dir: Path | None = None) -> Day | None:
    """The archive of day_date already on disk, to merge with, or None.

    docs/adr/0010, "Two versions at different dates": an archive that
    exists is merged, never overwritten, and one in an older format is
    first backed up like the main file before a migration
    (SPECIFICATION.md §2.7.10), as archive/<date>.json.v<N>.bak. Raises
    what load_archive raises for an archive that does not load, and
    ValueError for one that holds another date than its name.
    """
    path = (data_dir or xdg_data_dir()) / _ARCHIVE_DIR / f"{day_date.isoformat()}.json"
    try:
        original = _read(path)
    except FileNotFoundError:
        return None
    day, version = _decode_archive(original)
    if day.date != day_date:
        raise ValueError(f"{path.name} holds the day of {day.date}")
    if version < CURRENT_VERSION:
        _back_up_before_migration(path, original, version)
    return day


def _decode_archive(original: bytes) -> tuple[Day, int]:
    """The Day in an archive's bytes and the version they were written in."""
    raw = json.loads(original.decode("utf-8"))
    migrated = migrate(raw)
    check.exact_keys(migrated, _ARCHIVE_KEYS)
    # migrate has validated raw: a dict with an int version.
    return Day.from_dict(_day_part(migrated, migrated["removed"])), raw["version"]


def set_archive_aside(day_date: date, *, data_dir: Path | None = None) -> Path:
    """Rename an archive that does not load out of the way; return its new name.

    archive/<date>.json.unreadable.bak, or .unreadable-2.bak and so on:
    never over an earlier one. Before writing this device's version of the
    day, which cannot be merged with it (docs/adr/0010): nothing is lost.
    """
    directory = (data_dir or xdg_data_dir()) / _ARCHIVE_DIR
    name = f"{day_date.isoformat()}.json"
    dest = directory / f"{name}.unreadable.bak"
    suffix = 2
    while dest.exists():
        dest = directory / f"{name}.unreadable-{suffix}.bak"
        suffix += 1
    (directory / name).rename(dest)
    return dest


def load_archive(day_date: date, *, data_dir: Path | None = None) -> Day:
    """Load, migrate and return the archived Day for day_date.

    Raises whatever the file's actual problem is, uncaught: OSError if
    it is missing or unreadable, ValueError/KeyError/TypeError for
    invalid JSON or a malformed Day, and migrations.FutureVersionError
    for a version this build does not support. FutureVersionError does
    not subclass ValueError on purpose (see migrations.py): a caller
    copying App.open's except (ValueError, KeyError, TypeError)
    verbatim would let it through uncaught.
    """
    directory = (data_dir or xdg_data_dir()) / _ARCHIVE_DIR
    path = directory / f"{day_date.isoformat()}.json"
    return _decode_archive(_read(path))[0]
