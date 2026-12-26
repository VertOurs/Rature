# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs

"""Data format migrations, one function per version step."""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

CURRENT_VERSION = 6
_logger = logging.getLogger(__name__)


class FutureVersionError(Exception):
    """The data file was written by a newer version of Rature than this one.

    Deliberately not a ValueError subclass: a caller distinguishing this
    case from a genuinely corrupted file (see App.open) must not depend on
    the order of its except clauses to do it correctly.
    """


# One entry per version step, keyed by the version it upgrades from. Each
# function returns the data with "version" bumped.
type Migration = Callable[[dict[str, Any]], dict[str, Any]]

_MIGRATIONS: dict[int, Migration] = {}


def _migration(from_version: int) -> Callable[[Migration], Migration]:
    def register(func: Migration) -> Migration:
        _MIGRATIONS[from_version] = func
        return func

    return register


@_migration(1)
def _every_other_week(data: dict[str, Any]) -> dict[str, Any]:
    """Version 2: every recurring template gains every_other_week_from.

    null means every week, what every version 1 template was. Archive
    files carry no "recurring" key; they only get the version bump. A
    template that is not an object raises TypeError, which App.open
    folds into the corrupted-file path. Builds a new dict, never edits
    the one it was given.
    """
    migrated = {**data, "version": 2}
    if "recurring" in data:
        migrated["recurring"] = [
            {**item, "every_other_week_from": None} for item in data["recurring"]
        ]
    return migrated


@_migration(2)
def _priority(data: dict[str, Any]) -> dict[str, Any]:
    """Version 3: tasks, deletion entries and reserve items gain priority.

    false for all of them, what every version 2 entry was. Archive files
    carry no "reserve" key; their tasks and deletions still get the
    field. Same guarantees as _every_other_week: a new dict, and an
    entry that is not an object raises TypeError.
    """
    migrated = {**data, "version": 3}
    for key in ("tasks", "deletions", "reserve"):
        if key in data:
            migrated[key] = [{**entry, "priority": False} for entry in data[key]]
    return migrated


@_migration(3)
def _tomorrow(data: dict[str, Any]) -> dict[str, Any]:
    """Version 4: the main file gains an empty "tomorrow" list.

    SPECIFICATION.md §2.5: the Tomorrow list lives in the main file only.
    Archive files carry no "reserve" key and get the version bump alone.
    A new dict, like the steps above.
    """
    migrated = {**data, "version": 4}
    if "reserve" in data:
        migrated["tomorrow"] = []
    return migrated


# What version 5 gives every modification time it adds: 1 January 1970,
# UTC, as models.EPOCH serialises it. Fixed text, so that two devices
# migrating the same file get exactly the same result.
_EPOCH_TEXT = "1970-01-01T00:00:00+00:00"


@_migration(4)
def _modification_times(data: dict[str, Any]) -> dict[str, Any]:
    """Version 5: what the merge needs (docs/adr/0010-merge-across-devices.md).

    Every task, prepared task, reserve item and template gains "modified";
    every file gains the day's "removed", "order_modified" and
    "locked_modified"; the main file also gains the reserve's and
    Tomorrow's order times. All dated 1 January 1970, traces empty: any
    real change wins over them. Deletion entries do not change. A new dict,
    and an entry that is not an object raises TypeError, like the steps
    above. A list that is not a list is left as it is, for validation to
    refuse: iterating a dict would quietly turn it into an empty list.
    """
    migrated = {
        **data,
        "version": 5,
        "removed": [],
        "order_modified": _EPOCH_TEXT,
        "locked_modified": _EPOCH_TEXT,
    }
    for key in ("tasks", "reserve", "tomorrow", "recurring"):
        if isinstance(data.get(key), list):
            migrated[key] = [{**entry, "modified": _EPOCH_TEXT} for entry in data[key]]
    if "reserve" in data:
        migrated["reserve_order_modified"] = _EPOCH_TEXT
        migrated["tomorrow_order_modified"] = _EPOCH_TEXT
    return migrated


@_migration(5)
def _schedule_and_recurring_options(data: dict[str, Any]) -> dict[str, Any]:
    """Version 6: a date on reserve items, three options on templates.

    docs/adr/0012-schedule-and-recurring-options.md. Every reserve item
    gains "scheduled", null; every template gains "month_day", null,
    "skipped", empty, and "paused", false: what every version 5 entry
    was. No "modified" changes, so two devices migrating the same file
    get the same bytes and the merge sees the same items as before.
    Archive files carry neither list and get the version bump alone. A
    new dict; an entry that is not an object raises TypeError, and a list
    that is not a list is left for validation to refuse, like the steps
    above.
    """
    migrated = {**data, "version": 6}
    if isinstance(data.get("reserve"), list):
        migrated["reserve"] = [{**item, "scheduled": None} for item in data["reserve"]]
    if isinstance(data.get("recurring"), list):
        migrated["recurring"] = [
            {**item, "month_day": None, "skipped": [], "paused": False}
            for item in data["recurring"]
        ]
    return migrated


def migrate(
    data: dict[str, Any],
    *,
    target: int = CURRENT_VERSION,
    registry: dict[int, Migration] | None = None,
) -> dict[str, Any]:
    """Bring a raw data dict up to ``target``, or raise if it cannot."""
    steps = _MIGRATIONS if registry is None else registry
    if not isinstance(data, dict):
        # A valid JSON file whose top level is a list, string or number:
        # data.get below would raise AttributeError, which neither App.open
        # nor the Archives window catches. Fold it into the corrupted-file
        # path they already handle.
        raise ValueError(f"data must be a JSON object, got {type(data).__name__}")
    version = data.get("version")
    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
        raise ValueError(f"missing or invalid data version: {version!r}")
    if version > target:
        raise FutureVersionError(
            f"data version {version} is newer than supported {target}"
        )
    while version < target:
        step = steps.get(version)
        if step is None:
            raise ValueError(f"no migration from version {version}")
        data = step(data)
        new_version = data.get("version")
        if not isinstance(new_version, int) or new_version <= version:
            raise RuntimeError(f"migration from version {version} did not advance it")
        _logger.info("migrated data from version %d to %d", version, new_version)
        version = new_version
    return data
