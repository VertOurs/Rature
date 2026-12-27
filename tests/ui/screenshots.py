# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""One picture of each screen, light and dark, wide and narrow.

Not a test_*.py file, so a plain run of tests/ui leaves it out:
build-aux/ui-tests.sh names it, once per language, when it is
asked for a contact sheet. RATURE_SCREENSHOTS is where they go. Nothing compares pixels:
a run fails when a screen cannot be reached, and a person judges the rest.
"""

import gettext
import locale
import os
from collections.abc import Callable, Iterator
from datetime import date, datetime, timedelta
from math import ceil
from pathlib import Path

import pytest
from gi.repository import Adw, GLib, Graphene, Gsk, Gtk
from rature.config import LOCALEDIR
from ui_helpers import process_events

from rature.core.app import App, Cadence, DataFromFutureError, Reach
from rature.core.dates import use_catalogue_format
from rature.i18n import align_time_locale, message_language
from rature.ui import list_helpers
from rature.ui.application import RatureApplication
from rature.ui.archives_window import ArchivesWindow
from rature.ui.preferences_dialog import PreferencesDialog
from rature.ui.recurring_form import RecurringForm
from rature.ui.schedule_dialog import ScheduleDialog
from rature.ui.statistics_window import StatisticsWindow
from rature.ui.window import RatureWindow

if "RATURE_SCREENSHOTS" not in os.environ:
    pytest.skip("pictures are only taken on request", allow_module_level=True)

_SIZES = {"wide": (900, 600), "narrow": (360, 640)}
# Sharp enough to judge the text on a high-density screen.
_SCALE = 2
_SCHEMES = {
    "light": Adw.ColorScheme.FORCE_LIGHT,
    "dark": Adw.ColorScheme.FORCE_DARK,
}

Shoot = Callable[..., None]


@pytest.fixture(scope="session", autouse=True)
def language() -> str:
    """The launcher's locale setup (src/rature.in), which tests go without."""
    has_dates = align_time_locale(environ=os.environ) is not None
    use_catalogue_format(enabled=has_dates)
    for library in (gettext, locale):
        library.bindtextdomain("rature", LOCALEDIR)
        library.textdomain("rature")
    chosen = (message_language(os.environ) or "en").split("_")[0]
    # Otherwise a missing locale would give English pictures labelled "fr".
    assert chosen == "en" or has_dates, f"no {chosen} locale installed"
    return chosen


@pytest.fixture(scope="session", autouse=True)
def gnome_look() -> None:
    """What a GNOME session sets and broadway does not, without animations."""
    settings = Gtk.Settings.get_default()
    settings.props.gtk_font_name = "Adwaita Sans 11"
    settings.props.gtk_enable_animations = False


@pytest.fixture(params=list(_SIZES))
def size(request: pytest.FixtureRequest) -> str:
    return request.param


@pytest.fixture
def app(app: App, now: list[datetime]) -> App:
    """Two archived days, then a day with something in every list."""
    for text in ("Water the plants", "Call the garage", "Send the invoice"):
        app.add(text)
    app.strike(app.session.active[0].id)
    _next_day(app, now)
    app.add_struck("Book the train")
    _next_day(app, now)

    app.add_recurring("Put the bins out", [now[0].weekday() + 1])
    app.add_recurring("Back up the laptop", [4], Cadence.EVERY_OTHER_FROM_THIS_WEEK)
    for text in ("Sort the photos", "Read the chapter on gardens", "Fix the shelf"):
        app.add_to_reserve(text)
    app.set_reserve_priority(app.session.reserve[1].id, priority=True)
    app.schedule_reserve(app.session.reserve[0].id, date(2026, 8, 27))
    app.schedule_reserve(app.session.reserve[2].id, date(2026, 9, 3))
    app.add_recurring("Pay the rent", [], Cadence.MONTHLY, month_day=5)
    app.add_recurring("Swimming lesson", [2], paused=True)
    skipped = app.add_recurring("Water the plants", [3])
    app.skip_tomorrow(skipped.id)
    for text in ("Write to Alice", "Buy bread", "Return the library books"):
        app.add(text)
    app.strike(app.session.active[-1].id)
    app.set_priority(app.session.active[0].id, priority=True)
    app.add_to_tomorrow("Prepare the parcel")
    return app


def _next_day(app: App, now: list[datetime]) -> None:
    now[0] += timedelta(days=1)
    app.ensure_day()


@pytest.fixture
def shoot(language: str, size: str) -> Iterator[Shoot]:
    folder = Path(os.environ["RATURE_SCREENSHOTS"])
    folder.mkdir(parents=True, exist_ok=True)
    manager = Adw.StyleManager.get_default()

    def take(name: str, window: Gtk.Window, popover: Gtk.Popover | None = None) -> None:
        # A breakpoint or a dialog takes a frame to be laid out, the next shows it.
        _wait_for_frame(window)
        for scheme, color_scheme in _SCHEMES.items():
            manager.set_color_scheme(color_scheme)
            picture = folder / f"{name}.{language}.{size}.{scheme}.png"
            _save(window, popover, picture)

    yield take
    manager.set_color_scheme(Adw.ColorScheme.DEFAULT)


@pytest.fixture(autouse=True)
def sized_window(window: RatureWindow, size: str) -> RatureWindow:
    _resize(window, size)
    return window


def _resize(window: Gtk.Window, size: str) -> None:
    window.set_default_size(*_SIZES[size])
    _wait_for_frame(window)


def _wait_for_frame(widget: Gtk.Widget) -> None:
    """Let ``widget`` paint once: about a second, broadway's pace without a client."""
    painted = expired = False

    def on_paint(_clock: object) -> None:
        nonlocal painted
        painted = True

    def on_timeout() -> bool:
        nonlocal expired
        expired = True
        return GLib.SOURCE_CONTINUE

    clock = widget.get_native().get_surface().get_frame_clock()
    handler = clock.connect("after-paint", on_paint)
    timeout = GLib.timeout_add_seconds(10, on_timeout)
    context = GLib.MainContext.default()
    try:
        widget.queue_draw()
        while not painted:
            assert not expired, f"{widget} never painted"
            context.iteration(may_block=True)
    finally:
        clock.disconnect(handler)
        GLib.source_remove(timeout)


def _save(window: Gtk.Window, popover: Gtk.Popover | None, path: Path) -> None:
    """Draw ``window``, and ``popover`` where it opened over it, into a PNG.

    Broadway has no screen to photograph. The widgets are drawn again by
    GTK's own software renderer, from what they last painted.
    """
    _wait_for_frame(window)
    width, height = window.get_width(), window.get_height()

    snapshot = Gtk.Snapshot()
    snapshot.scale(_SCALE, _SCALE)
    # Made after the frame: before it, a changed widget has nothing to show.
    Gtk.WidgetPaintable.new(window).snapshot(snapshot, width, height)
    if popover is not None:
        _wait_for_frame(popover)
        offset = _offset(popover, window)
        snapshot.translate(offset)
        Gtk.WidgetPaintable.new(popover).snapshot(
            snapshot, popover.get_width(), popover.get_height()
        )
        # A menu may stick out of its window, as it does on a real desktop.
        width = max(width, ceil(offset.x) + popover.get_width())
        height = max(height, ceil(offset.y) + popover.get_height())

    renderer = Gsk.CairoRenderer()
    renderer.realize_for_display(window.get_display())
    try:
        texture = renderer.render_texture(
            snapshot.to_node(),
            Graphene.Rect().init(0, 0, width * _SCALE, height * _SCALE),
        )
    finally:
        renderer.unrealize()
    assert texture.save_to_png(str(path))


def _offset(popover: Gtk.Popover, window: Gtk.Window) -> Graphene.Point:
    """Where ``popover`` sits in ``window``: each has a surface of its own."""
    surface = popover.get_surface()
    inside_x, inside_y = popover.get_surface_transform()
    margin_x, margin_y = window.get_surface_transform()
    return Graphene.Point().init(
        surface.get_position_x() + inside_x - margin_x,
        surface.get_position_y() + inside_y - margin_y,
    )


def _open_menu(row: Gtk.ListBoxRow) -> Gtk.Popover:
    row.row_popover.popup()
    process_events()
    return row.row_popover


def test_day(window: RatureWindow, shoot: Shoot) -> None:
    shoot("1-day", window)


def test_day_menu(window: RatureWindow, shoot: Shoot) -> None:
    row = next(iter(list_helpers.rows(window.day_view.active_list)))
    shoot("2-day-menu", window, _open_menu(row))


def test_tomorrow(window: RatureWindow, shoot: Shoot) -> None:
    window.activate_action("win.view-tomorrow")
    shoot("3-tomorrow", window)


def test_reserve(window: RatureWindow, shoot: Shoot) -> None:
    window.activate_action("win.view-reserve")
    shoot("4-reserve", window)


def test_reserve_menu(window: RatureWindow, shoot: Shoot) -> None:
    window.activate_action("win.view-reserve")
    row = next(iter(list_helpers.rows(window.reserve_view.item_list)))
    shoot("4-reserve-menu", window, _open_menu(row))


def test_schedule(window: RatureWindow, shoot: Shoot) -> None:
    window.activate_action("win.view-reserve")
    row = next(iter(list_helpers.rows(window.reserve_view.item_list)))
    row.schedule_button.emit("clicked")
    process_events()
    assert isinstance(window.get_visible_dialog(), ScheduleDialog)
    shoot("4-schedule", window)


def test_recurring(window: RatureWindow, shoot: Shoot) -> None:
    window.activate_action("win.view-recurring")
    shoot("5-recurring", window)


def test_recurring_form(window: RatureWindow, shoot: Shoot) -> None:
    window.activate_action("win.view-recurring")
    window.recurring_view.add_button.emit("clicked")
    process_events()
    assert isinstance(window.get_visible_dialog(), RecurringForm)
    shoot("6-recurring-form", window)


def test_recurring_form_monthly(window: RatureWindow, shoot: Shoot) -> None:
    window.activate_action("win.view-recurring")
    window.recurring_view.add_button.emit("clicked")
    process_events()
    window.get_visible_dialog().monthly_toggle.set_active(True)
    shoot("6-recurring-form-monthly", window)


def test_preferences(window: RatureWindow, shoot: Shoot) -> None:
    dialog = PreferencesDialog()
    dialog.present(window)
    process_events()
    shoot("7-preferences", window)


def test_data_from_the_future(
    application: RatureApplication, window: RatureWindow, app: App, shoot: Shoot
) -> None:
    reach = Reach(day=date(2026, 10, 3), changed=app.clock())
    error = DataFromFutureError(
        app.data_dir / "data.json", reach, app.clock(), has_other_data=True
    )
    application.report_read_failure(window, error)
    process_events()
    shoot("10-data-from-the-future", window)


@pytest.mark.parametrize(
    ("name", "window_class"),
    [("8-archives", ArchivesWindow), ("9-statistics", StatisticsWindow)],
)
def test_secondary_window(
    application: RatureApplication,
    app: App,
    size: str,
    shoot: Shoot,
    name: str,
    window_class: type[Adw.Window],
) -> None:
    secondary = window_class(app=app, application=application)
    secondary.present()
    _resize(secondary, size)
    shoot(name, secondary)
    secondary.destroy()
