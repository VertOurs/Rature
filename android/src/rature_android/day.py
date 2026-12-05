# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The Day view, without its widgets (SPECIFICATION.md §3.18).

What the view shows and what its gestures do, in plain Python: no Flet
here (docs/adr/0011-android-companion.md).
"""

from __future__ import annotations

from dataclasses import dataclass
from gettext import gettext as _
from typing import TYPE_CHECKING

from rature.core.dates import long_date

if TYPE_CHECKING:
    from rature_android.companion import Companion


@dataclass(frozen=True, kw_only=True)
class Row:
    """One task of the day, as its line shows it."""

    task_id: str
    num: int
    text: str
    struck: bool
    priority: bool
    # Whether the line offers to send the task back to the reserve (§3.2).
    can_go_back: bool


class DayPresenter:
    """The day on screen: its date, its lines, and its gestures."""

    def __init__(self, companion: Companion) -> None:
        self._companion = companion

    @property
    def title(self) -> str:
        """The long date of the day (§3.8)."""
        return long_date(self._companion.app.session.day.date)

    @property
    def rows(self) -> list[Row]:
        """The struck block on top, then the active tasks (§3.2)."""
        return [
            Row(
                task_id=task.id,
                num=task.num,
                text=task.text,
                struck=task.done,
                priority=task.priority,
                can_go_back=task.can_go_back_to_reserve,
            )
            for task in self._companion.app.session.view()
        ]

    @property
    def can_add(self) -> bool:
        """False on a list frozen on the desktop: adding is refused (§2.1)."""
        return not self._companion.app.session.day.locked

    @property
    def entry_hint(self) -> str:
        """What the empty entry says (§3.18).

        The companion has no lock button: on a list frozen on the desktop,
        the entry itself says so.
        """
        if not self.can_add:
            return _("The list is frozen.")
        return _("Add a task…")

    @property
    def can_undo(self) -> bool:
        """Whether a deletion made on this device can still be undone (§3.2)."""
        return self._companion.app.can_undo

    def add(self, text: str) -> bool:
        """Add a task; whether the entry empties (§3.2).

        A text of spaces only adds nothing, and the entry keeps it. A task
        whose write failed is in the list: the entry empties, or the next
        press of the key would add it twice.
        """
        text = text.strip()
        if not text:
            return False
        return self._companion.perform(lambda app: app.add(text))

    def strike(self, task_id: str) -> None:
        self._companion.perform(lambda app: app.strike(task_id))

    def unstrike(self, task_id: str) -> None:
        """Undo the strike: the task goes back among the active ones (§3.2)."""
        self._companion.perform(lambda app: app.unstrike(task_id))

    def set_priority(self, task_id: str, *, priority: bool) -> None:
        """Mark or unmark: a marker only, the task does not move (§2.5)."""
        self._companion.perform(
            lambda app: app.set_priority(task_id, priority=priority)
        )

    def send_back(self, task_id: str) -> None:
        """Send an active task back to the end of the reserve (§2.5)."""
        self._companion.perform(lambda app: app.send_to_reserve(task_id))

    def delete(self, task_id: str) -> None:
        """Delete without a confirmation (§2.3): the undo is what protects."""
        self._companion.perform(lambda app: app.delete(task_id))

    def undo_delete(self) -> None:
        """Bring back the last task deleted on this device (§3.2)."""
        self._companion.perform(lambda app: app.undo_last_deletion())
