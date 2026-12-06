# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The Reserve view, without its widgets (SPECIFICATION.md §3.18).

What the view shows and what its gestures do, in plain Python: no Flet
here (docs/adr/0011-android-companion.md). Nothing is deleted from the
reserve on the phone (§2.10).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from rature_android.companion import Companion


@dataclass(frozen=True, kw_only=True)
class ReserveRow:
    """One item of the reserve, as its line shows it."""

    item_id: str
    text: str
    priority: bool


class ReservePresenter:
    """The reserve on screen: its lines, and its gestures."""

    def __init__(self, companion: Companion) -> None:
        self._companion = companion

    @property
    def rows(self) -> list[ReserveRow]:
        """The reserve in its own order, without dates (§3.3)."""
        return [
            ReserveRow(item_id=item.id, text=item.text, priority=item.priority)
            for item in self._companion.app.session.reserve
        ]

    @property
    def can_send(self) -> bool:
        """False on a frozen list: nothing enters the day any more (§2.1)."""
        return not self._companion.app.session.day.locked

    def add(self, text: str) -> bool:
        """Add an item at the end; whether the entry empties.

        A text of spaces only adds nothing, and the entry keeps it; an
        item whose write failed is in the list, and the entry empties. The
        reserve is not the day: a frozen list does not stop it.
        """
        text = text.strip()
        if not text:
            return False
        return self._companion.perform(lambda app: app.add_to_reserve(text))

    def send_to_day(self, item_id: str) -> None:
        """Move an item to the end of the day: a move, not a copy (§2.5)."""
        self._companion.perform(lambda app: app.draw_from_reserve(item_id))

    def set_priority(self, item_id: str, *, priority: bool) -> None:
        """Mark or unmark: a marker only, the item does not move (§2.5)."""
        self._companion.perform(
            lambda app: app.set_reserve_priority(item_id, priority=priority)
        )
