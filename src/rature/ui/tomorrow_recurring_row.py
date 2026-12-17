# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs

"""A row of the Tomorrow view's upper block. SPECIFICATION.md §3.16.

A recurring task due tomorrow, which can be skipped for that day, or a
reserve item scheduled for tomorrow, read-only.
"""

from __future__ import annotations

from gettext import gettext as _
from typing import TYPE_CHECKING

import gi

gi.require_version("Gtk", "4.0")

from gi.repository import Gtk  # noqa: E402

if TYPE_CHECKING:
    from collections.abc import Callable


@Gtk.Template(resource_path="/io/github/vertours/Rature/ui/tomorrow_recurring_row.ui")
class TomorrowRecurringRow(Gtk.ListBoxRow):
    """Text, and for a recurring task one button: no number, menu or drag.

    ``toggle_skip`` is given for a recurring task only: the button skips
    tomorrow, or restores it when ``skipped``. A skipped row stays in its
    place, dimmed (§3.16). The row decides nothing: the view tells it
    whether the template skips tomorrow, and core holds the date.
    """

    __gtype_name__ = "RatureTomorrowRecurringRow"

    spacer: Gtk.Button = Gtk.Template.Child()
    text_label: Gtk.Label = Gtk.Template.Child()
    skip_button: Gtk.Button = Gtk.Template.Child()

    def __init__(
        self,
        text: str,
        *,
        toggle_skip: Callable[[], None] | None = None,
        skipped: bool = False,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        # Neither drawn nor focusable, but keeps its width.
        self.spacer.set_child_visible(False)
        self.text_label.set_label(text)
        if toggle_skip is None:
            return
        self.skip_button.set_label(_("Restore") if skipped else _("Skip Tomorrow"))
        self.skip_button.set_visible(True)
        self.skip_button.connect("clicked", lambda _button: toggle_skip())
        if skipped:
            self.text_label.add_css_class("dim-label")
