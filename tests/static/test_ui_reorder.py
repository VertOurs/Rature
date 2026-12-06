# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""Where a drag-and-drop reorder lands, extracted from TaskRow so it runs
without a display."""

from datetime import UTC, date, datetime

from rature.core.session import Day, Session
from rature.ui.reorder import drop_target_id

# Any moment will do: these tests do not look at modification times.
_GESTURE_TIME = datetime(2026, 8, 24, 12, 0, tzinfo=UTC)


def test_top_half_drops_before_the_row() -> None:
    assert drop_target_id(y=5, height=40, row_id="a", next_id="b") == "a"


def test_bottom_half_drops_before_the_next_row() -> None:
    assert drop_target_id(y=30, height=40, row_id="a", next_id="b") == "b"


def test_bottom_half_of_the_last_row_drops_at_the_end() -> None:
    assert drop_target_id(y=30, height=40, row_id="a", next_id=None) is None


def test_exact_midpoint_counts_as_the_bottom_half() -> None:
    assert drop_target_id(y=20, height=40, row_id="a", next_id="b") == "b"


def test_top_edge_drops_before_the_row() -> None:
    assert drop_target_id(y=0, height=40, row_id="a", next_id="b") == "a"


def test_bottom_half_of_the_row_just_above_changes_nothing() -> None:
    # Dragging "b" onto the bottom half of "a", the row right above it,
    # targets "b" itself: Session.move_reserve_before then leaves the
    # reserve untouched (SPECIFICATION.md §3.3).
    session = Session(Day(date=date(2026, 10, 5)))
    a, b, c = (
        session.add_to_reserve(text, today=date(2026, 10, 5), now=_GESTURE_TIME).id
        for text in ("a", "b", "c")
    )
    target = drop_target_id(y=30, height=40, row_id=a, next_id=b)
    assert target == b
    session.move_reserve_before(b, target, now=_GESTURE_TIME)
    assert [item.id for item in session.reserve] == [a, b, c]
