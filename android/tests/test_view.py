# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The view builds its widgets from the companion's state.

What a test can see without a screen: that each state builds, with the
texts the presentation gives. How it looks is checked on a phone.
"""

import asyncio
from pathlib import Path
from types import SimpleNamespace

import flet as ft
import pytest

import stage
from rature.core import storage
from rature.core.app import App
from rature_android import view as view_module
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


def _submit(view: CompanionView, text: str) -> None:
    asyncio.run(view._on_add(SimpleNamespace(control=SimpleNamespace(value=text))))  # type: ignore[arg-type]


@pytest.fixture
def focused(monkeypatch: pytest.MonkeyPatch) -> list[ft.TextField]:
    """The entries asked to take the focus, instead of a real page's."""
    asked: list[ft.TextField] = []

    async def focus(self: ft.TextField) -> None:
        asked.append(self)

    monkeypatch.setattr(ft.TextField, "focus", focus)
    return asked


def test_adding_shows_the_task_and_empties_the_entry_which_keeps_the_focus(
    view: CompanionView, page: _Page, focused: list[ft.TextField]
) -> None:
    view._entry.value = "call the plumber"

    _submit(view, "call the plumber")

    assert _shown(page) == ["Monday 24 August", "1", "call the plumber", "Add a task…"]
    assert view._entry.value == ""
    assert focused == [view._entry]


def test_a_text_of_spaces_stays_in_the_entry(
    view: CompanionView, page: _Page, focused: list[ft.TextField]
) -> None:
    view._entry.value = "   "

    _submit(view, "   ")

    assert view._entry.value == "   "
    assert _shown(page)[1] == "The list is empty."
    assert focused == [view._entry]


def test_an_add_that_meets_a_read_failure_asks_no_focus_of_the_removed_entry(
    view: CompanionView,
    page: _Page,
    companion: Companion,
    data_dir: Path,
    focused: list[ft.TextField],
) -> None:
    companion.perform(lambda app: app.add("call the plumber"))
    (data_dir / "data.json").write_text("{ half written")
    view._entry.value = "buy bread"

    _submit(view, "buy bread")

    assert _shown(page)[1] == "The data file cannot be read."
    assert view._entry.value == "buy bread"
    assert focused == []


class _Device(_Page):
    """A page that also answers what the start asks of the device."""

    def __init__(self, *locales: tuple[str, str | None]) -> None:
        super().__init__()
        self.title = ""
        self._locales = [
            SimpleNamespace(language_code=language, country_code=country)
            for language, country in locales
        ]

    async def get_device_info(self) -> SimpleNamespace:
        return SimpleNamespace(locales=self._locales)


def test_the_start_opens_the_private_storage_in_the_language_of_the_phone(
    private: Path,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path_factory: pytest.TempPathFactory,
    focused: list[ft.TextField],
) -> None:
    staged = tmp_path_factory.mktemp("staged")
    stage.stage(target=staged)
    monkeypatch.setattr(view_module, "_LOCALE_DIR", staged / "locale")
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(private))
    device = _Device(("fr", "FR"), ("en", "US"))

    asyncio.run(view_module.main(device))  # type: ignore[arg-type]

    assert device.title == "Rature"
    assert _shown(device)[1:] == ["La liste est vide.", "Ajouter une tâche…"]

    (body,) = device.controls
    entry = body.content.controls[-1]  # type: ignore[attr-defined]
    asyncio.run(entry.on_submit(SimpleNamespace(control=SimpleNamespace(value="x"))))

    assert focused == [entry]
    assert [task.text for task in storage.load(data_dir=private / "data").day.tasks]
    assert storage.read_private_copy(state_dir=private / "state").data_dir == (
        private / "data"
    )


def test_a_device_that_names_no_language_starts_in_english(
    private: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(private))
    device = _Device()

    asyncio.run(view_module.main(device))  # type: ignore[arg-type]

    assert _shown(device)[1:] == ["The list is empty.", "Add a task…"]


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
