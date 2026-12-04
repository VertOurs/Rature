# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The view builds its widgets from the companion's state.

What a test can see without a screen: that each state builds, with the
texts the presentation gives. How it looks is checked on a phone.
"""

from pathlib import Path
from types import SimpleNamespace

import flet as ft
import pytest

from rature.core import storage
from rature.core.app import App
from rature_android.companion import Companion
from rature_android.view import CompanionView
from support import MONDAY, on


class _Page:
    """What the view uses of a Flet page."""

    def __init__(self) -> None:
        self.appbar: ft.AppBar | None = None
        self.controls: list[ft.Control] = []
        self.dialogs: list[ft.Control] = []
        self.updates = 0

    def add(self, *controls: ft.Control) -> None:
        self.controls.extend(controls)

    def show_dialog(self, dialog: ft.Control) -> None:
        self.dialogs.append(dialog)

    def update(self) -> None:
        self.updates += 1


def _texts(control: object) -> list[str]:
    """Every text under a control, in the order it is built."""
    found: list[str] = []
    if isinstance(control, str):
        return [control]
    if isinstance(control, ft.Text):
        return [str(control.value)]
    if isinstance(control, ft.TextField):
        return [str(control.hint_text)]
    for name in ("leading", "title", "content", "controls", "trailing"):
        child = getattr(control, name, None)
        for item in child if isinstance(child, list) else [child]:
            if item is not None:
                found += _texts(item)
    return found


def _shown(page: _Page) -> list[str]:
    assert page.appbar is not None
    (body,) = page.controls
    return _texts(page.appbar) + _texts(body)


@pytest.fixture
def page() -> _Page:
    return _Page()


@pytest.fixture
def view(page: _Page, companion: Companion) -> CompanionView:
    return CompanionView(page, companion)  # type: ignore[arg-type]


def test_an_empty_day_shows_its_date_the_empty_text_and_the_entry(
    view: CompanionView, page: _Page
) -> None:
    view.show()

    assert _shown(page) == ["Monday 24 August", "The list is empty.", "Add a task…"]
    assert page.updates == 1
    assert not page.dialogs


def test_the_rows_show_the_number_and_the_text_struck_ones_crossed_out(
    view: CompanionView, page: _Page, companion: Companion
) -> None:
    companion.perform(lambda app: app.add("call the plumber"))
    companion.perform(lambda app: app.add("buy bread"))
    (plumber, _bread) = companion.app.session.view()

    view._on_strike(SimpleNamespace(control=SimpleNamespace(data=plumber.id)))  # type: ignore[arg-type]

    assert _shown(page) == [
        "Monday 24 August",
        "1",
        "call the plumber",
        "2",
        "buy bread",
        "Add a task…",
    ]
    (body,) = page.controls
    struck, active = body.content.controls[0].controls  # type: ignore[attr-defined]
    assert struck.title.style.decoration == ft.TextDecoration.LINE_THROUGH
    assert struck.trailing is None
    assert active.title.style.decoration is None
    assert active.trailing.tooltip == "Strike through"


def test_a_frozen_list_disables_the_entry(
    view: CompanionView, page: _Page, companion: Companion
) -> None:
    companion.app.lock()

    view.show()

    (body,) = page.controls
    assert body.content.controls[-1].disabled  # type: ignore[attr-defined]


def test_a_failed_write_shows_the_banner_above_the_list(
    view: CompanionView,
    page: _Page,
    companion: Companion,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def refuse(*_args: object, **_kwargs: object) -> str:
        raise OSError("disk full")

    monkeypatch.setattr(storage, "save", refuse)
    companion.perform(lambda app: app.add("call the plumber"))

    view.show()

    assert _shown(page)[1] == "Changes could not be saved to disk."


def test_a_brief_message_is_shown_once(
    view: CompanionView,
    page: _Page,
    companion: Companion,
    data_dir: Path,
    tmp_path: Path,
) -> None:
    companion.perform(lambda app: app.add("call the plumber"))
    (task,) = companion.app.session.view()
    desktop = App.open(data_dir, state_dir=tmp_path / "desktop", clock=on(MONDAY, 11))
    desktop.delete(task.id)

    view._on_strike(SimpleNamespace(control=SimpleNamespace(data=task.id)))  # type: ignore[arg-type]
    view.show()

    (snack_bar,) = page.dialogs
    assert _texts(snack_bar) == ["This task changed on another device."]


def test_a_blocking_message_takes_the_place_of_the_day(
    page: _Page, data_dir: Path, state_dir: Path
) -> None:
    data_dir.mkdir(parents=True)
    (data_dir / "data.json").write_text("{ half written")
    companion = Companion(data_dir=data_dir, state_dir=state_dir)
    companion.load()
    view = CompanionView(page, companion)  # type: ignore[arg-type]

    view.show()

    assert _shown(page) == [
        "Rature",
        "The data file cannot be read.",
        f"It may still be syncing, or it may be damaged: {data_dir / 'data.json'}",
        "Try Again",
    ]

    (data_dir / "data.json").unlink()
    data_dir.rmdir()
    view._on_try_again(SimpleNamespace())  # type: ignore[arg-type]

    assert _shown(page)[1:] == ["The list is empty.", "Add a task…"]
