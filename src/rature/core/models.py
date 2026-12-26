# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs

"""Pure data structures for a day, the reserve and the recurring templates."""

from __future__ import annotations

import enum
import json
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from typing import Any, Protocol
from uuid import uuid4

from rature.core import validation as check


class Origin(enum.StrEnum):
    """Where a task came from."""

    DAY = "day"
    RESERVE = "reserve"
    RECURRING = "recurring"


def _new_id() -> str:
    return str(uuid4())


# The modification time of an item never changed since format version 5:
# what the migration from version 4 gives every item (docs/adr/0010), so
# that any real change wins over it.
EPOCH = datetime(1970, 1, 1, tzinfo=UTC)


def utc(moment: datetime) -> datetime:
    """``moment`` in UTC; refuses a naive datetime.

    Modification times are compared across devices and serialised for the
    merge's tie-break (docs/adr/0010-merge-across-devices.md): one offset
    for all of them keeps both exact.
    """
    if moment.tzinfo is None:
        raise ValueError("a modification time must carry a UTC offset")
    return moment.astimezone(UTC)


def _modified_from_dict(data: dict[str, Any]) -> datetime:
    return datetime.fromisoformat(check.text(data, "modified"))


class TraceList(enum.StrEnum):
    """The list a removal trace belongs to (docs/adr/0010).

    A trace is only valid in its own list: the same identifier moves from
    the day to Tomorrow and back, and a reserve item returns under its
    source_id.
    """

    DAY = "day"
    RESERVE = "reserve"
    TOMORROW = "tomorrow"
    RECURRING = "recurring"


_TRACE_KEYS = frozenset({"id", "list", "at"})


@dataclass(frozen=True, kw_only=True)
class Trace:
    """An item that left a list, and when (docs/adr/0010, "Removals").

    At a merge, an item survives a trace of its list only if it was
    modified after it.
    """

    id: str
    list: TraceList
    at: datetime

    def __post_init__(self) -> None:
        object.__setattr__(self, "at", utc(self.at))

    def to_dict(self) -> dict[str, Any]:
        return {"id": self.id, "list": self.list.value, "at": self.at.isoformat()}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Trace:
        check.exact_keys(data, _TRACE_KEYS)
        return cls(
            id=check.text(data, "id"),
            list=TraceList(check.text(data, "list")),
            at=datetime.fromisoformat(check.text(data, "at")),
        )


def trace_order(trace: Trace) -> tuple[datetime, str, str]:
    """The order traces are written in: by time, then list, then id.

    Their order in memory follows the gestures, which differ between
    devices: written in a fixed order, two versions holding the same
    traces are the same data (docs/adr/0010, "When the merge writes").
    """
    return (trace.at, trace.list.value, trace.id)


@dataclass(frozen=True, kw_only=True)
class ReserveSource:
    """The reserve item a task was drawn from, SPECIFICATION.md §2.5.

    Both halves travel together: the id brings the original item back to
    the reserve, the creation date keeps its age (§2.7.1).
    """

    id: str
    created: date


def _source_to_dict(source: ReserveSource | None) -> dict[str, Any]:
    # Serialised as two flat keys, the format since version 1: grouping the
    # fields in memory changes nothing on disk, so no migration.
    return {
        "source_id": source.id if source else None,
        "source_created": source.created.isoformat() if source else None,
    }


def _source_from_dict(data: dict[str, Any]) -> ReserveSource | None:
    source_id = check.optional_text(data, "source_id")
    created = check.optional_text(data, "source_created")
    if source_id is None and created is None:
        return None
    if source_id is None or created is None:
        raise ValueError("source_id and source_created go together")
    return ReserveSource(id=source_id, created=date.fromisoformat(created))


def _optional_datetime(data: dict[str, Any], key: str) -> datetime | None:
    value = check.optional_text(data, key)
    return datetime.fromisoformat(value) if value is not None else None


def _optional_date(data: dict[str, Any], key: str) -> date | None:
    value = check.optional_text(data, key)
    return date.fromisoformat(value) if value is not None else None


def _check_source(origin: Origin, source: ReserveSource | None) -> None:
    if (origin == Origin.RESERVE) != (source is not None):
        raise ValueError(
            "a task has a reserve source exactly when it comes from the reserve"
        )


# The keys each to_dict writes, and so the only ones from_dict accepts
# (validation.exact_keys). test_core_validation checks both stay equal.
_SOURCE_KEYS = frozenset({"source_id", "source_created"})
_TASK_KEYS = _SOURCE_KEYS | {
    "id",
    "modified",
    "num",
    "text",
    "done",
    "done_at",
    "origin",
    "template_id",
    "priority",
}
_PREPARED_TASK_KEYS = _SOURCE_KEYS | {"id", "text", "origin", "priority", "modified"}
_RESERVE_ITEM_KEYS = frozenset(
    {"id", "text", "created", "priority", "scheduled", "modified"}
)
_RECURRING_ITEM_KEYS = frozenset(
    {
        "id",
        "text",
        "weekdays",
        "every_other_week_from",
        "month_day",
        "skipped",
        "paused",
        "modified",
    }
)
# A deletion entry carries no modification time: undo dates the task it
# restores (Session.undo_deletion).
_DELETION_KEYS = (_TASK_KEYS - {"modified"}) | {"index", "deleted_at"}


@dataclass(kw_only=True)
class Task:
    """One entry in the day's numbered list."""

    num: int
    text: str
    origin: Origin
    id: str = field(default_factory=_new_id)
    done: bool = False
    done_at: datetime | None = None
    source: ReserveSource | None = None
    template_id: str | None = None
    priority: bool = False
    modified: datetime = EPOCH

    def __post_init__(self) -> None:
        self.modified = utc(self.modified)
        if self.done_at is not None and self.done_at.tzinfo is None:
            raise ValueError("done_at must carry a UTC offset")
        if self.done != (self.done_at is not None):
            raise ValueError("done and done_at must agree")
        _check_source(self.origin, self.source)

    @property
    def can_go_back_to_reserve(self) -> bool:
        """SPECIFICATION.md §2.5: active, and not from a recurring template.

        The rollover drops a recurring task anyway; sending it back would
        duplicate its own template. A struck task is done.
        """
        return not self.done and self.origin != Origin.RECURRING

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "num": self.num,
            "text": self.text,
            "done": self.done,
            "done_at": self.done_at.isoformat() if self.done_at else None,
            "origin": self.origin.value,
            **_source_to_dict(self.source),
            "template_id": self.template_id,
            "priority": self.priority,
            "modified": self.modified.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Task:
        check.exact_keys(data, _TASK_KEYS)
        return cls(
            id=check.text(data, "id"),
            num=check.integer(data, "num"),
            text=check.text(data, "text"),
            done=check.flag(data, "done"),
            done_at=_optional_datetime(data, "done_at"),
            origin=Origin(check.text(data, "origin")),
            source=_source_from_dict(data),
            template_id=check.optional_text(data, "template_id"),
            priority=check.flag(data, "priority"),
            modified=_modified_from_dict(data),
        )


@dataclass(kw_only=True)
class PreparedTask:
    """One entry in the Tomorrow list, SPECIFICATION.md §2.5.

    No number and no strike: a number is only given when the task enters
    a day (§2.4), and nothing is struck in Tomorrow.
    """

    text: str
    origin: Origin
    id: str = field(default_factory=_new_id)
    source: ReserveSource | None = None
    priority: bool = False
    modified: datetime = EPOCH

    def __post_init__(self) -> None:
        self.modified = utc(self.modified)
        if self.origin == Origin.RECURRING:
            # A recurring task never moves to Tomorrow; Tomorrow only shows
            # the templates due, read-only.
            raise ValueError("a prepared task cannot come from a recurring template")
        _check_source(self.origin, self.source)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "text": self.text,
            "origin": self.origin.value,
            **_source_to_dict(self.source),
            "priority": self.priority,
            "modified": self.modified.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PreparedTask:
        check.exact_keys(data, _PREPARED_TASK_KEYS)
        return cls(
            id=check.text(data, "id"),
            text=check.text(data, "text"),
            origin=Origin(check.text(data, "origin")),
            source=_source_from_dict(data),
            priority=check.flag(data, "priority"),
            modified=_modified_from_dict(data),
        )


@dataclass(kw_only=True)
class ReserveItem:
    """One entry in the reserve, the mother list.

    scheduled is the date the item enters the day by itself, or None
    (SPECIFICATION.md §2.5, docs/adr/0012): not a deadline, it is gone
    once the item has entered a day.
    """

    text: str
    created: date
    id: str = field(default_factory=_new_id)
    priority: bool = False
    scheduled: date | None = None
    modified: datetime = EPOCH

    def __post_init__(self) -> None:
        self.modified = utc(self.modified)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "text": self.text,
            "created": self.created.isoformat(),
            "priority": self.priority,
            "scheduled": self.scheduled.isoformat() if self.scheduled else None,
            "modified": self.modified.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ReserveItem:
        check.exact_keys(data, _RESERVE_ITEM_KEYS)
        return cls(
            id=check.text(data, "id"),
            text=check.text(data, "text"),
            created=date.fromisoformat(check.text(data, "created")),
            priority=check.flag(data, "priority"),
            scheduled=_optional_date(data, "scheduled"),
            modified=_modified_from_dict(data),
        )


@dataclass(kw_only=True)
class RecurringItem:
    """A task template injected on its weekdays, or on a day of the month.

    Weekly or monthly, never both (SPECIFICATION.md §2.5, docs/adr/0012).
    Weekly: weekdays is not empty, and every_other_week_from is the Monday
    of one active week, or None for a template that applies every week
    (§2.7.7). Monthly: month_day is the day of the month, weekdays is
    empty. skipped holds the dates the template is not injected on, and
    paused stops it altogether; neither changes the cadence.
    """

    text: str
    weekdays: list[int]
    id: str = field(default_factory=_new_id)
    every_other_week_from: date | None = None
    month_day: int | None = None
    skipped: list[date] = field(default_factory=list)
    paused: bool = False
    modified: datetime = EPOCH

    def __post_init__(self) -> None:
        self.modified = utc(self.modified)
        # Sorted and unique whatever came in: two equal lists must be the
        # same data for the merge's tie-break.
        self.skipped = sorted(set(self.skipped))
        start = self.every_other_week_from
        if self.month_day is not None:
            if self.weekdays:
                raise ValueError("a template is weekly or monthly, never both")
            if self.month_day not in range(1, 32):
                raise ValueError("month_day must be 1..31")
            if start is not None:
                raise ValueError("a monthly template has no active week")
            return
        # SPECIFICATION.md §2.7.2: a weekly template's weekdays is never
        # empty, so no state of a template means "every day" by accident.
        if not self.weekdays:
            raise ValueError("weekdays must not be empty")
        if any(day not in range(7) for day in self.weekdays):
            raise ValueError("weekdays entries must be 0..6, Monday is 0")
        if start is not None and start.weekday() != 0:
            raise ValueError("every_other_week_from must be a Monday")

    def to_dict(self) -> dict[str, Any]:
        start = self.every_other_week_from
        return {
            "id": self.id,
            "text": self.text,
            "weekdays": list(self.weekdays),
            "every_other_week_from": start.isoformat() if start else None,
            "month_day": self.month_day,
            "skipped": [day.isoformat() for day in self.skipped],
            "paused": self.paused,
            "modified": self.modified.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> RecurringItem:
        check.exact_keys(data, _RECURRING_ITEM_KEYS)
        return cls(
            id=check.text(data, "id"),
            text=check.text(data, "text"),
            weekdays=check.integers(data, "weekdays"),
            every_other_week_from=_optional_date(data, "every_other_week_from"),
            month_day=check.optional_integer(data, "month_day"),
            skipped=[date.fromisoformat(day) for day in check.texts(data, "skipped")],
            paused=check.flag(data, "paused"),
            modified=_modified_from_dict(data),
        )


@dataclass(kw_only=True)
class Deletion:
    """A journal entry for a deleted task. Never shown, see ADR 0005.

    Carries enough of the task's state (done, done_at, source, template_id,
    priority, index) to restore it exactly when the deletion
    is undone.
    """

    id: str
    num: int
    text: str
    origin: Origin
    deleted_at: datetime
    index: int
    source: ReserveSource | None = None
    template_id: str | None = None
    done: bool = False
    done_at: datetime | None = None
    priority: bool = False

    def __post_init__(self) -> None:
        if self.deleted_at.tzinfo is None:
            raise ValueError("deleted_at must carry a UTC offset")
        if self.done != (self.done_at is not None):
            raise ValueError("done and done_at must agree")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "num": self.num,
            "text": self.text,
            "origin": self.origin.value,
            **_source_to_dict(self.source),
            "template_id": self.template_id,
            "done": self.done,
            "done_at": self.done_at.isoformat() if self.done_at else None,
            "priority": self.priority,
            "index": self.index,
            "deleted_at": self.deleted_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Deletion:
        check.exact_keys(data, _DELETION_KEYS)
        return cls(
            id=check.text(data, "id"),
            num=check.integer(data, "num"),
            text=check.text(data, "text"),
            origin=Origin(check.text(data, "origin")),
            source=_source_from_dict(data),
            template_id=check.optional_text(data, "template_id"),
            done=check.flag(data, "done"),
            done_at=_optional_datetime(data, "done_at"),
            priority=check.flag(data, "priority"),
            index=check.integer(data, "index"),
            deleted_at=datetime.fromisoformat(check.text(data, "deleted_at")),
        )


class Dated(Protocol):
    """What the merge needs of an item: an identifier, a time, a dict."""

    id: str
    modified: datetime

    def to_dict(self) -> dict[str, Any]: ...


def canonical_json(value: object) -> str:
    """``value`` as canonical JSON: sorted keys, no spaces (docs/adr/0010)."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def canonical(item: Dated) -> str:
    """``item``'s dict as canonical JSON, the tie-break of a merge."""
    return canonical_json(item.to_dict())


def newest[T: Dated](first: T, second: T) -> T:
    """Which of two versions of one item a merge keeps (docs/adr/0010).

    The greater ``modified`` wins whole; on a perfect tie, the smaller
    canonical JSON. Symmetric: the order of the arguments never matters.
    """
    if first.modified != second.modified:
        return first if first.modified > second.modified else second
    return first if canonical(first) <= canonical(second) else second
