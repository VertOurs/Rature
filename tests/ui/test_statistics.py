# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The columns of the Statistics window, through its real widgets (§3.14)."""

from collections.abc import Iterator
from datetime import datetime, timedelta

import pytest
from gi.repository import Graphene, Gtk
from ui_helpers import process_events

from rature.core.app import App
from rature.ui.application import RatureApplication
from rature.ui.statistics_row import StatisticsRow
from rature.ui.statistics_window import StatisticsWindow


@pytest.fixture
def statistics(
    application: RatureApplication, app: App, now: list[datetime]
) -> Iterator[StatisticsWindow]:
    app.add_struck("buy bread")
    now[0] += timedelta(days=1)
    app.ensure_day()
    app.add("the gesture that archives the first day")
    window = StatisticsWindow(app=app, application=application)
    window.present()
    process_events()
    yield window
    window.destroy()
    process_events()


def _edges(label: Gtk.Label, window: Gtk.Window) -> tuple[float, float]:
    """Where the label starts and ends, across the window."""
    ok, bounds = label.compute_bounds(window)
    assert ok
    start: Graphene.Point = bounds.get_top_left()
    return start.x, start.x + bounds.get_width()


def _cells(row: StatisticsRow) -> list[Gtk.Label]:
    return [row.added_cell, row.struck_cell, row.deleted_cell, row.reserve_cell]


def test_headings_figures_and_totals_line_up(statistics: StatisticsWindow) -> None:
    headings = [
        statistics.heading_added,
        statistics.heading_struck,
        statistics.heading_deleted,
        statistics.heading_reserve,
    ]
    # Wider than the figures, as in most languages.
    for heading, label in zip(
        headings,
        ["Hinzugefügt am Tag", "Durchgestrichen", "Gelöscht", "In den Vorrat"],
        strict=True,
    ):
        heading.set_label(label)
    statistics.refresh()
    # Broadway paints about once a second: laid out here instead.
    statistics.get_child().allocate(900, 400, -1, None)

    row = statistics.rows.get_row_at_index(0).get_child()
    totals = [
        statistics.total_added,
        statistics.total_struck,
        statistics.total_deleted,
        statistics.total_reserve,
    ]

    where = [_edges(heading, statistics) for heading in headings]
    assert [_edges(cell, statistics) for cell in _cells(row)] == where
    assert [_edges(total, statistics) for total in totals] == where
