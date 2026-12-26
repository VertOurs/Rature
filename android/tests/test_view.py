# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The view builds its widgets from the companion's state.

What a test can see without a screen: that each state builds, with the
texts the presentation gives. How it looks is checked on a phone.
"""

import asyncio
import logging
from pathlib import Path
from types import SimpleNamespace

import flet as ft
import pytest
from flet_permission_handler import Permission, PermissionStatus

import stage
from rature.core import storage
from rature_android import settings
from rature_android import view as view_module
from rature_android.companion import Companion
from rature_android.view import CompanionView
from support import MONDAY, Clock, on, other_device, sync_brings

PERMISSION_SCREEN = [
    "Rature",
    "Rature needs access to your files.",
    "Its data lives in a folder that your sync tool keeps up to date. "
    'Allow "All files access" for Rature.',
    "Allow Access",
]
FOLDER_SCREEN = [
    "Rature",
    "Choose the data folder",
    "The folder that your sync tool keeps in sync with your other devices.",
    "Folder path",
    "Browse…",
    "Use This Folder",
]
MENU = ["Main menu", "Data Folder…"]
DAY_HEADER = ["Monday 24 August", "Undo delete", *MENU]
TABS = ["Day", "Reserve"]
EMPTY_DAY = [*DAY_HEADER, "The list is empty.", "Add a task…", *TABS]
EMPTY_RESERVE = [
    "Reserve",
    *MENU,
    "The reserve is empty.",
    "Add to the reserve…",
    *TABS,
]
# What ends a line of the day: its one button, then its menu.
ACTIVE = [
    "Strike through",
    "More options",
    "Mark as priority",
    "Send back to the reserve",
    "Delete",
]
STRUCK = ["Undo the strike", "More options", "Mark as priority", "Delete"]


class _Page:
    """What the view uses of a Flet page."""

    def __init__(self) -> None:
        self.platform = ft.PagePlatform.LINUX
        self.on_app_lifecycle_state_change: object = None
        self.appbar: ft.AppBar | None = None
        self.navigation_bar: ft.NavigationBar | None = None
        self.controls: list[ft.Control] = []
        self.dialogs: list[ft.Control] = []
        self.updates = 0
        self.tasks: list[object] = []

    def run_task(self, handler: object) -> None:
        self.tasks.append(handler)

    def add(self, *controls: ft.Control) -> None:
        self.controls.extend(controls)

    def show_dialog(self, dialog: ft.Control) -> None:
        self.dialogs.append(dialog)

    def update(self) -> None:
        self.updates += 1


class _Picker:
    """The system's folder picker, answering what the test decided."""

    def __init__(self) -> None:
        self.answer: str | None = None

    async def get_directory_path(self) -> str | None:
        return self.answer


class _Permission:
    """Android's "All files access", as the test decided it stands."""

    def __init__(self, status: PermissionStatus | None = None) -> None:
        self.status = status
        # What the user answers on Android's own screen.
        self.answer = status
        self.requested: list[Permission] = []

    async def get_status(self, permission: Permission) -> PermissionStatus | None:
        assert permission is Permission.MANAGE_EXTERNAL_STORAGE
        return self.status

    async def request(self, permission: Permission) -> PermissionStatus | None:
        self.requested.append(permission)
        self.status = self.answer
        return self.status


def _lifecycle(page: _Page, state: ft.AppLifecycleState) -> None:
    event = SimpleNamespace(state=state)
    asyncio.run(page.on_app_lifecycle_state_change(event))  # type: ignore[operator]


def _resume(page: _Page) -> None:
    """The application comes back to the foreground."""
    _lifecycle(page, ft.AppLifecycleState.RESUME)


def _texts(control: object) -> list[str]:
    """Every text a control shows, in the order it is built."""
    found: list[str] = []
    if isinstance(control, str):
        return [control]
    if getattr(control, "visible", True) is False:
        return []
    if isinstance(control, ft.Text):
        return [str(control.value)]
    if isinstance(control, ft.TextField):
        return [str(control.label or control.hint_text)]
    if isinstance(control, ft.NavigationBarDestination):
        return [str(control.label)]
    if isinstance(control, ft.PopupMenuButton | ft.IconButton | ft.Icon):
        found.append(str(control.tooltip))
    names = ("leading", "title", "actions", "items", "content", "controls")
    for name in (*names, "destinations"):
        child = getattr(control, name, None)
        for item in child if isinstance(child, list) else [child]:
            if item is not None:
                found += _texts(item)
    trailing = getattr(control, "trailing", None)
    return found + (_texts(trailing) if trailing is not None else [])


def _shown(page: _Page) -> list[str]:
    assert page.appbar is not None
    (body,) = page.controls
    bar = page.navigation_bar
    return _texts(page.appbar) + _texts(body) + ([] if bar is None else _texts(bar))


def _click(control: object) -> None:
    """Press a button, or choose a menu entry."""
    result = control.on_click()  # type: ignore[attr-defined]
    if result is not None:
        asyncio.run(result)


def _button(page: _Page, label: str) -> ft.Control:
    """The button or the menu entry that carries this label."""

    def search(control: object) -> ft.Control | None:
        if getattr(control, "on_click", None) and _texts(control) == [label]:
            return control  # type: ignore[return-value]
        for name in ("actions", "items", "content", "controls", "trailing"):
            child = getattr(control, name, None)
            for item in child if isinstance(child, list) else [child]:
                if item is not None and not isinstance(item, str):
                    hit = search(item)
                    if hit is not None:
                        return hit
        return None

    (body,) = page.controls
    found = search(page.appbar) or search(body)
    assert found is not None, f"no button {label!r} in {_shown(page)}"
    return found


def _in_row(row: ft.Control, label: str) -> ft.Control:
    """The button or the menu entry of one line that carries this label."""
    for control in row.trailing.controls:  # type: ignore[attr-defined]
        for item in [control, *getattr(control, "items", [])]:
            if getattr(item, "on_click", None) and _texts(item) == [label]:
                return item  # type: ignore[no-any-return]
    raise AssertionError(f"no {label!r} in {_texts(row)}")


def _rows(view: CompanionView) -> list[ft.ListTile]:
    return view._list.content.controls  # type: ignore[union-attr, return-value]


def _go_to(view: CompanionView, tab: str) -> None:
    """Touch a destination of the navigation bar."""
    bar = view._navigation
    bar.selected_index = TABS.index(tab)
    bar.on_change()  # type: ignore[misc, call-arg]


@pytest.fixture
def page() -> _Page:
    return _Page()


@pytest.fixture
def picker() -> _Picker:
    return _Picker()


@pytest.fixture
def view(page: _Page, picker: _Picker, companion: Companion) -> CompanionView:
    """The view of a companion started on its folder."""
    return CompanionView(page, companion, picker=picker, permission=None)  # type: ignore[arg-type]


@pytest.fixture
def first_launch(page: _Page, picker: _Picker, private: Path) -> CompanionView:
    """The view of a device that never chose a folder, started."""
    companion = Companion(private=private, clock=on(MONDAY))
    view = CompanionView(page, companion, picker=picker, permission=None)  # type: ignore[arg-type]
    asyncio.run(view.start())
    return view


# The permission screen.


def _on_android(page: _Page, private: Path, permission: _Permission) -> CompanionView:
    companion = Companion(private=private, clock=on(MONDAY))
    view = CompanionView(page, companion, picker=_Picker(), permission=permission)  # type: ignore[arg-type]
    asyncio.run(view.start())
    return view


@pytest.mark.parametrize(
    "status",
    [None, PermissionStatus.DENIED, PermissionStatus.PERMANENTLY_DENIED],
)
def test_without_the_access_the_permission_screen_comes_first(
    page: _Page, private: Path, folder: Path, status: PermissionStatus | None
) -> None:
    settings.write_folder(private, folder)

    _on_android(page, private, _Permission(status))

    assert _shown(page) == PERMISSION_SCREEN


def test_allow_access_asks_android_and_goes_on_once_granted(
    page: _Page, private: Path, folder: Path
) -> None:
    settings.write_folder(private, folder)
    permission = _Permission(PermissionStatus.DENIED)
    _on_android(page, private, permission)
    permission.answer = PermissionStatus.GRANTED

    _click(_button(page, "Allow Access"))

    assert permission.requested == [Permission.MANAGE_EXTERNAL_STORAGE]
    assert _shown(page) == EMPTY_DAY


def test_an_access_refused_on_the_screen_of_android_stays_on_the_permission_screen(
    page: _Page, private: Path
) -> None:
    permission = _Permission(PermissionStatus.DENIED)
    _on_android(page, private, permission)

    _click(_button(page, "Allow Access"))

    assert permission.requested == [Permission.MANAGE_EXTERNAL_STORAGE]
    assert _shown(page) == PERMISSION_SCREEN


def test_the_access_is_read_again_at_each_return_to_the_foreground(
    page: _Page, private: Path
) -> None:
    permission = _Permission(PermissionStatus.DENIED)
    _on_android(page, private, permission)
    permission.status = PermissionStatus.GRANTED

    _resume(page)

    assert _shown(page) == FOLDER_SCREEN, "granted in the settings of Android"

    permission.status = PermissionStatus.DENIED
    _resume(page)

    assert _shown(page) == PERMISSION_SCREEN


def test_an_access_that_cannot_be_read_does_not_keep_the_data_from_being_read(
    page: _Page,
    private: Path,
    folder: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings.write_folder(private, folder)
    permission = _Permission(PermissionStatus.GRANTED)
    _on_android(page, private, permission)
    other_device(folder, tmp_path).add("from the desktop")

    async def fail(_permission: Permission) -> PermissionStatus | None:
        raise TimeoutError("the permission service did not answer")

    monkeypatch.setattr(permission, "get_status", fail)

    with pytest.raises(TimeoutError):
        _resume(page)

    assert "from the desktop" in _shown(page)


def test_an_application_that_leaves_while_android_answers_stays_paused(
    page: _Page,
    private: Path,
    folder: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Flet runs each change of state in its own task: they can cross."""
    settings.write_folder(private, folder)
    permission = _Permission(PermissionStatus.GRANTED)
    view = _on_android(page, private, permission)
    handler = page.on_app_lifecycle_state_change

    async def back_then_away() -> None:
        answer = asyncio.Event()

        async def slow(_permission: Permission) -> PermissionStatus | None:
            await answer.wait()
            return PermissionStatus.GRANTED

        monkeypatch.setattr(permission, "get_status", slow)
        back = SimpleNamespace(state=ft.AppLifecycleState.RESUME)
        away = SimpleNamespace(state=ft.AppLifecycleState.PAUSE)
        returning = asyncio.create_task(handler(back))  # type: ignore[operator]
        await asyncio.sleep(0)
        await handler(away)  # type: ignore[operator]
        answer.set()
        await returning

    asyncio.run(back_then_away())
    other_device(folder, tmp_path).add("from the desktop")
    updates = page.updates

    view._tick()

    assert page.updates == updates, "nothing is read behind another application"
    assert "from the desktop" not in _shown(page)


def test_leaving_the_foreground_redraws_nothing(page: _Page, private: Path) -> None:
    _on_android(page, private, _Permission(PermissionStatus.GRANTED))
    updates = page.updates

    _lifecycle(page, ft.AppLifecycleState.PAUSE)

    assert page.updates == updates


# The folder screen.


def test_a_device_that_never_chose_shows_the_folder_screen(
    first_launch: CompanionView, page: _Page
) -> None:
    assert _shown(page) == FOLDER_SCREEN
    assert first_launch._path.value == ""
    assert not page.dialogs


def test_browse_fills_the_field_with_what_the_picker_gives(
    first_launch: CompanionView, page: _Page, picker: _Picker, folder: Path
) -> None:
    picker.answer = str(folder)

    updates = page.updates

    _click(_button(page, "Browse…"))

    assert first_launch._path.value == str(folder)
    assert page.updates == updates + 1, "the field is drawn again"
    assert _shown(page) == FOLDER_SCREEN, "nothing opens before Use This Folder"


def test_browse_says_at_once_when_the_picker_gives_no_real_path(
    first_launch: CompanionView, page: _Page, picker: _Picker, folder: Path
) -> None:
    picker.answer = "/storage/emulated/0/d27819108288"

    _click(_button(page, "Browse…"))

    assert first_launch._path.value == "/storage/emulated/0/d27819108288"
    assert first_launch._path.error == (
        "The system did not give the path of the folder. Type it by hand."
    )

    picker.answer = str(folder)
    _click(_button(page, "Browse…"))

    assert first_launch._path.error is None


def test_a_path_with_no_folder_is_refused_under_the_field(
    first_launch: CompanionView, page: _Page, tmp_path: Path, folder: Path
) -> None:
    first_launch._path.value = str(tmp_path / "nowhere")

    _click(_button(page, "Use This Folder"))

    assert _shown(page) == FOLDER_SCREEN
    assert first_launch._path.value == str(tmp_path / "nowhere")
    assert first_launch._path.error == "There is no folder at this path."

    first_launch._path.value = str(folder)
    _click(_button(page, "Use This Folder"))

    assert _shown(page) == EMPTY_DAY

    _click(_button(page, "Data Folder…"))

    assert first_launch._path.error is None, "the refusal left with the screen"


def test_the_folder_already_chosen_and_gone_leads_back_to_the_blocking_message(
    page: _Page, picker: _Picker, private: Path, tmp_path: Path
) -> None:
    gone = tmp_path / "Sync" / "Rature"
    settings.write_folder(private, gone)
    companion = Companion(private=private, clock=on(MONDAY))
    view = CompanionView(page, companion, picker=picker, permission=None)  # type: ignore[arg-type]
    asyncio.run(view.start())
    blocking = _shown(page)
    assert "Rature cannot reach its data folder." in blocking

    _click(_button(page, "Choose a Folder…"))
    assert view._path.value == str(gone)
    _click(_button(page, "Use This Folder"))

    assert _shown(page) == blocking
    assert view._path.error is None


def test_a_picker_closed_without_a_folder_leaves_the_field(
    first_launch: CompanionView, page: _Page, picker: _Picker
) -> None:
    first_launch._path.value = "/typed/by/hand"
    updates = page.updates

    _click(_button(page, "Browse…"))

    assert first_launch._path.value == "/typed/by/hand"
    assert page.updates == updates


def test_use_this_folder_opens_the_day_of_the_folder(
    first_launch: CompanionView, page: _Page, folder: Path, private: Path
) -> None:
    first_launch._path.value = str(folder)

    _click(_button(page, "Use This Folder"))

    assert _shown(page) == EMPTY_DAY
    assert settings.read_folder(private) == folder


def test_use_this_folder_on_an_empty_field_stays_on_the_folder_screen(
    first_launch: CompanionView, page: _Page
) -> None:
    _click(_button(page, "Use This Folder"))

    assert _shown(page) == FOLDER_SCREEN


def test_the_menu_leads_to_the_folder_screen_which_carries_the_current_path(
    view: CompanionView, page: _Page, folder: Path
) -> None:
    asyncio.run(view.start())

    _click(_button(page, "Data Folder…"))

    assert _shown(page) == FOLDER_SCREEN
    assert view._path.value == str(folder)

    view._path.value = "/typed/by/hand"
    view.show()

    assert view._path.value == "/typed/by/hand", "a redraw keeps what is typed"

    view._path.value = str(folder)
    _click(_button(page, "Use This Folder"))

    assert _shown(page) == EMPTY_DAY


def test_another_folder_is_refused_with_a_message_while_a_change_is_not_written(
    view: CompanionView,
    page: _Page,
    companion: Companion,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def refuse(*_args: object, **_kwargs: object) -> str:
        raise OSError("disk full")

    asyncio.run(view.start())
    with monkeypatch.context() as patch:
        patch.setattr(storage, "save", refuse)
        companion.perform(lambda app: app.add("call the plumber"))
    _click(_button(page, "Data Folder…"))

    (tmp_path / "Elsewhere").mkdir()
    view._path.value = str(tmp_path / "Elsewhere")
    _click(_button(page, "Use This Folder"))

    assert "Changes could not be saved to disk." in _shown(page)
    assert "call the plumber" in _shown(page)
    (snack_bar,) = page.dialogs
    assert _texts(snack_bar) == [
        "Rature stays on this folder until the changes are saved."
    ]


# The Day view.


def test_a_launch_on_a_chosen_folder_shows_the_day(
    view: CompanionView, page: _Page
) -> None:
    asyncio.run(view.start())

    assert _shown(page) == EMPTY_DAY
    assert page.updates == 1
    assert not page.dialogs


def test_a_redraw_of_the_day_keeps_its_controls(
    view: CompanionView, page: _Page, companion: Companion
) -> None:
    view.show()
    (body,) = page.controls
    bar = page.appbar
    companion.perform(lambda app: app.add("call the plumber"))

    view.show()

    (kept,) = page.controls
    assert kept is body, "the entry keeps its focus and the keyboard"
    assert page.appbar is bar
    assert _shown(page) == [
        *DAY_HEADER,
        "1",
        "call the plumber",
        *ACTIVE,
        "Add a task…",
        *TABS,
    ]


def test_the_rows_show_the_number_and_the_text_struck_ones_crossed_out(
    view: CompanionView, page: _Page, companion: Companion
) -> None:
    companion.perform(lambda app: app.add("call the plumber"))
    companion.perform(lambda app: app.add("buy bread"))
    view.show()

    _click(_in_row(_rows(view)[0], "Strike through"))

    assert _shown(page) == [
        *DAY_HEADER,
        "1",
        "call the plumber",
        *STRUCK,
        "2",
        "buy bread",
        *ACTIVE,
        "Add a task…",
        *TABS,
    ]
    struck, active = _rows(view)
    assert struck.title.style.decoration == ft.TextDecoration.LINE_THROUGH  # type: ignore[union-attr]
    assert active.title.style.decoration is None  # type: ignore[union-attr]


def test_a_struck_row_offers_to_undo_the_strike(
    view: CompanionView, page: _Page, companion: Companion
) -> None:
    companion.perform(lambda app: app.add("call the plumber"))
    (task,) = companion.app.session.view()
    companion.perform(lambda app: app.strike(task.id))
    view.show()

    _click(_in_row(_rows(view)[0], "Undo the strike"))

    assert _shown(page) == [
        *DAY_HEADER,
        "1",
        "call the plumber",
        *ACTIVE,
        "Add a task…",
        *TABS,
    ]
    assert not companion.app.session.view()[0].done


def test_the_row_menu_marks_as_priority_then_offers_to_remove_it(
    view: CompanionView, page: _Page, companion: Companion
) -> None:
    companion.perform(lambda app: app.add("call the plumber"))
    view.show()

    _click(_in_row(_rows(view)[0], "Mark as priority"))

    assert _shown(page) == [
        *DAY_HEADER,
        "1",
        "call the plumber",
        "Priority",
        "Strike through",
        "More options",
        "Remove priority",
        "Send back to the reserve",
        "Delete",
        "Add a task…",
        *TABS,
    ]

    _click(_in_row(_rows(view)[0], "Remove priority"))

    assert _shown(page) == [
        *DAY_HEADER,
        "1",
        "call the plumber",
        *ACTIVE,
        "Add a task…",
        *TABS,
    ]


def test_the_priority_marker_takes_the_accent_colour(
    view: CompanionView, companion: Companion
) -> None:
    companion.perform(lambda app: app.add("call the plumber"))
    (task,) = companion.app.session.view()
    companion.perform(lambda app: app.set_priority(task.id, priority=True))

    view.show()

    marker = _rows(view)[0].trailing.controls[0]  # type: ignore[union-attr]
    assert (marker.icon, marker.color) == (ft.Icons.STAR, ft.Colors.PRIMARY)


def test_the_row_menu_sends_an_active_task_back_to_the_reserve(
    view: CompanionView, page: _Page, companion: Companion
) -> None:
    companion.perform(lambda app: app.add("call the plumber"))
    view.show()

    _click(_in_row(_rows(view)[0], "Send back to the reserve"))

    assert _shown(page) == EMPTY_DAY
    assert [item.text for item in companion.app.session.reserve] == ["call the plumber"]


def test_delete_is_the_last_entry_of_the_row_menu_and_asks_nothing(
    view: CompanionView, page: _Page, companion: Companion
) -> None:
    companion.perform(lambda app: app.add("call the plumber"))
    view.show()
    assert _texts(_rows(view)[0])[-1] == "Delete"

    _click(_in_row(_rows(view)[0], "Delete"))

    assert _shown(page) == EMPTY_DAY
    assert not page.dialogs, "no confirmation, and no message"


def test_undo_delete_is_disabled_until_a_deletion_then_brings_the_task_back(
    view: CompanionView, page: _Page, companion: Companion
) -> None:
    companion.perform(lambda app: app.add("call the plumber"))
    view.show()
    undo = _button(page, "Undo delete")
    assert undo.disabled

    _click(_in_row(_rows(view)[0], "Delete"))

    assert not undo.disabled

    _click(undo)

    assert _shown(page) == [
        *DAY_HEADER,
        "1",
        "call the plumber",
        *ACTIVE,
        "Add a task…",
        *TABS,
    ]
    assert undo.disabled


def _submit(view: CompanionView, text: str) -> None:
    """Type a text in the entry of the day, then press the keyboard's key."""
    view._day_entry.value = text
    asyncio.run(view._on_add())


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
    _submit(view, "call the plumber")

    assert _shown(page) == [
        *DAY_HEADER,
        "1",
        "call the plumber",
        *ACTIVE,
        "Add a task…",
        *TABS,
    ]
    assert view._day_entry.value == ""
    assert focused == [view._day_entry]


def test_a_text_of_spaces_stays_in_the_entry(
    view: CompanionView, page: _Page, focused: list[ft.TextField]
) -> None:
    _submit(view, "   ")

    assert view._day_entry.value == "   "
    assert _shown(page) == EMPTY_DAY
    assert focused == [view._day_entry]


def test_an_add_that_meets_a_read_failure_asks_no_focus_of_the_removed_entry(
    view: CompanionView,
    page: _Page,
    companion: Companion,
    monkeypatch: pytest.MonkeyPatch,
    focused: list[ft.TextField],
) -> None:
    def refuse(*_args: object, **_kwargs: object) -> bytes:
        raise PermissionError("no access")

    companion.perform(lambda app: app.add("call the plumber"))
    monkeypatch.setattr(storage, "read_main", refuse)
    _submit(view, "buy bread")

    assert _shown(page)[1] == "Rature cannot reach its data folder."
    assert view._day_entry.value == "buy bread"
    assert focused == []


def test_an_add_on_a_file_still_arriving_keeps_the_text_in_the_entry(
    view: CompanionView, folder: Path, focused: list[ft.TextField]
) -> None:
    (folder / "data.json").write_text("{ half written")

    _submit(view, "buy bread")

    assert view._day_entry.value == "buy bread"
    assert focused == [view._day_entry]


def test_a_frozen_list_disables_the_entry_and_says_so(
    view: CompanionView, page: _Page, companion: Companion
) -> None:
    companion.app.lock()

    view.show()

    assert view._day_entry.disabled
    assert _shown(page) == [
        *DAY_HEADER,
        "The list is empty.",
        "The list is frozen.",
        *TABS,
    ]

    companion.app.unlock()
    view.show()

    assert not view._day_entry.disabled
    assert _shown(page) == EMPTY_DAY


def test_a_frozen_list_leaves_every_other_gesture_of_the_day(
    view: CompanionView, page: _Page, companion: Companion
) -> None:
    companion.perform(lambda app: app.add("call the plumber"))
    companion.perform(lambda app: app.add("buy bread"))
    companion.app.lock()
    view.show()

    _click(_in_row(_rows(view)[0], "Strike through"))
    _click(_in_row(_rows(view)[0], "Undo the strike"))
    _click(_in_row(_rows(view)[0], "Mark as priority"))
    _click(_in_row(_rows(view)[1], "Send back to the reserve"))
    _click(_in_row(_rows(view)[0], "Delete"))

    assert _shown(page) == [
        *DAY_HEADER,
        "The list is empty.",
        "The list is frozen.",
        *TABS,
    ]
    assert [item.text for item in companion.app.session.reserve] == ["buy bread"]

    _click(_button(page, "Undo delete"))

    assert _texts(_rows(view)[0])[:3] == ["1", "call the plumber", "Priority"]


def test_an_add_that_could_not_be_written_is_not_added_twice_by_a_second_press(
    view: CompanionView,
    page: _Page,
    focused: list[ft.TextField],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def refuse(*_args: object, **_kwargs: object) -> str:
        raise OSError("disk full")

    view.show()
    monkeypatch.setattr(storage, "save", refuse)

    _submit(view, "call the plumber")

    assert view._day_entry.value == "", "emptied: the task is in the list"

    asyncio.run(view._on_add())

    assert _shown(page).count("call the plumber") == 1


def test_a_failed_write_shows_the_banner_above_the_list_until_a_write_succeeds(
    view: CompanionView,
    page: _Page,
    companion: Companion,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def refuse(*_args: object, **_kwargs: object) -> str:
        raise OSError("disk full")

    with monkeypatch.context() as patch:
        patch.setattr(storage, "save", refuse)
        companion.perform(lambda app: app.add("call the plumber"))

    view.show()

    assert _shown(page)[4] == "Changes could not be saved to disk."

    companion.perform(lambda app: app.add("buy bread"))
    view.show()

    assert "Changes could not be saved to disk." not in _shown(page)


def test_a_brief_message_is_shown_once(
    view: CompanionView,
    page: _Page,
    companion: Companion,
    folder: Path,
    tmp_path: Path,
) -> None:
    companion.perform(lambda app: app.add("call the plumber"))
    (task,) = companion.app.session.view()
    other_device(folder, tmp_path).delete(task.id)

    view.show()
    _click(_in_row(_rows(view)[0], "Strike through"))
    view.show()

    (snack_bar,) = page.dialogs
    assert _texts(snack_bar) == ["This task changed on another device."]


# The Reserve view, behind the navigation bar.

RESERVE_ROW = ["Send to the day", "More options", "Mark as priority"]


def test_the_navigation_bar_leads_to_the_reserve_and_back(
    view: CompanionView, page: _Page
) -> None:
    view.show()
    (body,) = page.controls

    _go_to(view, "Reserve")

    assert _shown(page) == EMPTY_RESERVE, "no Undo delete: nothing is deleted here"
    (kept,) = page.controls
    assert kept is body, "the same control, not one built alike"

    _go_to(view, "Day")

    assert _shown(page) == EMPTY_DAY


def test_each_view_keeps_what_is_typed_in_its_own_entry(
    view: CompanionView, page: _Page
) -> None:
    view.show()
    view._day_entry.value = "half a senten"

    _go_to(view, "Reserve")

    assert view._reserve_entry.value == ""

    view._reserve_entry.value = "for later"
    _go_to(view, "Day")

    assert view._day_entry.value == "half a senten"
    assert view._reserve_entry.value == "for later"


def _submit_to_reserve(view: CompanionView, text: str) -> None:
    """Type a text in the entry of the reserve, then press the keyboard's key."""
    view._reserve_entry.value = text
    asyncio.run(view._on_add_to_reserve())


def test_adding_to_the_reserve_shows_the_item_and_empties_the_entry(
    view: CompanionView, page: _Page, focused: list[ft.TextField]
) -> None:
    view.show()
    _go_to(view, "Reserve")

    _submit_to_reserve(view, "sort the photos")

    assert _shown(page) == [
        "Reserve",
        *MENU,
        "sort the photos",
        *RESERVE_ROW,
        "Add to the reserve…",
        *TABS,
    ]
    assert view._reserve_entry.value == ""
    assert focused == [view._reserve_entry]


def test_a_text_of_spaces_stays_in_the_entry_of_the_reserve(
    view: CompanionView, page: _Page, focused: list[ft.TextField]
) -> None:
    view.show()
    _go_to(view, "Reserve")

    _submit_to_reserve(view, "   ")

    assert view._reserve_entry.value == "   "
    assert _shown(page) == EMPTY_RESERVE


def test_send_to_the_day_moves_the_item_to_the_end_of_the_day(
    view: CompanionView, page: _Page, companion: Companion
) -> None:
    companion.perform(lambda app: app.add("call the plumber"))
    companion.perform(lambda app: app.add_to_reserve("sort the photos"))
    view.show()
    _go_to(view, "Reserve")

    _click(_in_row(_rows(view)[0], "Send to the day"))

    assert _shown(page) == EMPTY_RESERVE

    _go_to(view, "Day")

    assert _shown(page) == [
        *DAY_HEADER,
        "1",
        "call the plumber",
        *ACTIVE,
        "2",
        "sort the photos",
        *ACTIVE,
        "Add a task…",
        *TABS,
    ]


def test_a_frozen_list_disables_send_to_the_day_and_not_the_entry(
    view: CompanionView, companion: Companion
) -> None:
    companion.perform(lambda app: app.add_to_reserve("sort the photos"))
    companion.app.lock()
    view.show()

    _go_to(view, "Reserve")

    assert _in_row(_rows(view)[0], "Send to the day").disabled
    assert not view._reserve_entry.disabled

    companion.app.unlock()
    view.show()

    assert not _in_row(_rows(view)[0], "Send to the day").disabled


def test_the_row_menu_of_the_reserve_marks_as_priority_then_removes_it(
    view: CompanionView, page: _Page, companion: Companion
) -> None:
    companion.perform(lambda app: app.add_to_reserve("sort the photos"))
    view.show()
    _go_to(view, "Reserve")

    _click(_in_row(_rows(view)[0], "Mark as priority"))

    assert _shown(page) == [
        "Reserve",
        *MENU,
        "sort the photos",
        "Priority",
        "Send to the day",
        "More options",
        "Remove priority",
        "Add to the reserve…",
        *TABS,
    ]

    _click(_in_row(_rows(view)[0], "Remove priority"))

    assert _texts(_rows(view)[0]) == ["sort the photos", *RESERVE_ROW]


def test_the_reserve_offers_no_deletion(
    view: CompanionView, companion: Companion
) -> None:
    companion.perform(lambda app: app.add_to_reserve("sort the photos"))
    view.show()

    _go_to(view, "Reserve")

    assert "Delete" not in _texts(_rows(view)[0])
    assert not view._undo.visible


def test_a_change_made_elsewhere_shows_in_the_reserve_without_a_gesture(
    view: CompanionView, page: _Page, folder: Path, tmp_path: Path
) -> None:
    asyncio.run(view.start())
    _go_to(view, "Reserve")
    view._reserve_entry.value = "half a senten"
    other_device(folder, tmp_path).add_to_reserve("from the desktop")

    view._tick()

    assert _shown(page) == [
        "Reserve",
        *MENU,
        "from the desktop",
        *RESERVE_ROW,
        "Add to the reserve…",
        *TABS,
    ]
    assert view._reserve_entry.value == "half a senten"


def test_a_failed_write_shows_the_banner_in_the_reserve_too(
    view: CompanionView,
    page: _Page,
    focused: list[ft.TextField],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def refuse(*_args: object, **_kwargs: object) -> str:
        raise OSError("disk full")

    view.show()
    _go_to(view, "Reserve")
    monkeypatch.setattr(storage, "save", refuse)

    _submit_to_reserve(view, "sort the photos")

    assert _shown(page)[3] == "Changes could not be saved to disk."
    assert "sort the photos" in _shown(page)
    assert view._reserve_entry.value == "", "emptied: the item is in the list"


def test_the_other_screens_have_no_navigation_bar(
    view: CompanionView, page: _Page
) -> None:
    view.show()
    assert page.navigation_bar is view._navigation

    _click(_button(page, "Data Folder…"))

    assert page.navigation_bar is None

    _click(_button(page, "Use This Folder"))

    assert page.navigation_bar is view._navigation


# Reading again.


def test_the_start_leaves_the_poll_running(view: CompanionView, page: _Page) -> None:
    asyncio.run(view.start())

    assert page.tasks == [view._poll_forever]


def test_the_poll_waits_five_seconds_between_two_reads(
    view: CompanionView,
    page: _Page,
    folder: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    asyncio.run(view.start())
    waits: list[float] = []

    async def sleep(seconds: float) -> None:
        waits.append(seconds)
        if len(waits) == 1:
            other_device(folder, tmp_path).add("from the desktop")
        if len(waits) == 3:
            raise asyncio.CancelledError

    monkeypatch.setattr(asyncio, "sleep", sleep)
    updates = page.updates

    with pytest.raises(asyncio.CancelledError):
        asyncio.run(view._poll_forever())

    assert waits == [5, 5, 5]
    assert "from the desktop" in _shown(page)
    assert page.updates == updates + 1, "the second read found nothing new"


def test_a_read_that_goes_wrong_does_not_end_the_poll(
    view: CompanionView,
    page: _Page,
    folder: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    asyncio.run(view.start())
    waits: list[float] = []
    poll = view._companion.poll

    def poll_once_broken() -> bool:
        if len(waits) == 1:
            raise RuntimeError("an error nobody foresaw")
        return poll()

    async def sleep(seconds: float) -> None:
        waits.append(seconds)
        if len(waits) == 2:
            other_device(folder, tmp_path).add("from the desktop")
        if len(waits) == 3:
            raise asyncio.CancelledError

    monkeypatch.setattr(asyncio, "sleep", sleep)
    monkeypatch.setattr(view._companion, "poll", poll_once_broken)

    with (
        caplog.at_level(logging.ERROR, logger="rature_android.view"),
        pytest.raises(asyncio.CancelledError),
    ):
        asyncio.run(view._poll_forever())

    assert "the re-read failed" in caplog.text
    assert "from the desktop" in _shown(page)


def test_a_change_made_elsewhere_shows_without_a_gesture_and_keeps_the_entry(
    view: CompanionView, page: _Page, folder: Path, tmp_path: Path
) -> None:
    asyncio.run(view.start())
    (body,) = page.controls
    view._day_entry.value = "half a senten"
    other_device(folder, tmp_path).add("from the desktop")

    view._tick()

    assert _shown(page) == [
        *DAY_HEADER,
        "1",
        "from the desktop",
        *ACTIVE,
        "Add a task…",
        *TABS,
    ]
    (kept,) = page.controls
    assert kept is body, "the same control, not one built alike"
    assert view._day_entry.value == "half a senten"


def test_nothing_is_read_while_the_application_is_behind_another(
    view: CompanionView, page: _Page, folder: Path, tmp_path: Path
) -> None:
    asyncio.run(view.start())
    _lifecycle(page, ft.AppLifecycleState.INACTIVE)
    _lifecycle(page, ft.AppLifecycleState.PAUSE)
    other_device(folder, tmp_path).add("from the desktop")
    updates = page.updates

    view._tick()

    assert page.updates == updates
    assert _shown(page) == EMPTY_DAY

    _resume(page)

    assert "from the desktop" in _shown(page)

    other_device(folder, tmp_path).add("a second one")
    view._tick()

    assert "a second one" in _shown(page), "the re-read goes on after the return"


def test_a_file_unreadable_for_too_long_shows_the_blocking_message_by_itself(
    page: _Page, picker: _Picker, private: Path, folder: Path
) -> None:
    clock = Clock()
    settings.write_folder(private, folder)
    companion = Companion(private=private, clock=clock)
    view = CompanionView(page, companion, picker=picker, permission=None)  # type: ignore[arg-type]
    asyncio.run(view.start())
    (folder / "data.json").write_text("{ half written")

    view._tick()
    assert _shown(page) == EMPTY_DAY
    clock.wait(seconds=31)
    view._tick()

    assert _shown(page)[1] == "The data file cannot be read."


def test_a_day_that_starts_while_the_companion_is_open_is_said_briefly(
    page: _Page, picker: _Picker, private: Path, folder: Path
) -> None:
    clock = Clock(hour=23)
    settings.write_folder(private, folder)
    companion = Companion(private=private, clock=clock)
    view = CompanionView(page, companion, picker=picker, permission=None)  # type: ignore[arg-type]
    asyncio.run(view.start())
    clock.wait(hours=6)

    view._tick()

    assert _shown(page)[0] == "Tuesday 25 August"
    (snack_bar,) = page.dialogs
    assert _texts(snack_bar) == ["A new day has started."]


# The blocking message.


def test_a_blocking_message_takes_the_place_of_the_day(
    first_launch: CompanionView, page: _Page, tmp_path: Path
) -> None:
    empty = tmp_path / "Sync" / "Rature"
    empty.mkdir(parents=True)
    first_launch._path.value = str(empty)

    _click(_button(page, "Use This Folder"))

    assert _shown(page) == [
        "Rature",
        "The data file is missing.",
        f"No data file was found in this folder: {empty}",
        "Try Again",
        "Choose a Folder…",
    ]

    _click(_button(page, "Try Again"))

    assert _shown(page)[1] == "The data file is missing.", "nothing came yet"

    sync_brings(empty, tmp_path, "from the desktop")
    _click(_button(page, "Try Again"))

    assert _shown(page) == [
        *DAY_HEADER,
        "1",
        "from the desktop",
        *ACTIVE,
        "Add a task…",
        *TABS,
    ]


def test_the_blocking_message_leads_to_the_folder_screen(
    first_launch: CompanionView, page: _Page, tmp_path: Path, folder: Path
) -> None:
    # A folder the sync tool has not filled yet.
    (tmp_path / "empty").mkdir()
    first_launch._path.value = str(tmp_path / "empty")
    _click(_button(page, "Use This Folder"))

    _click(_button(page, "Choose a Folder…"))

    assert _shown(page) == FOLDER_SCREEN
    assert first_launch._path.value == str(tmp_path / "empty")

    first_launch._path.value = str(folder)
    _click(_button(page, "Use This Folder"))

    assert _shown(page) == EMPTY_DAY


# The start.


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


def test_the_start_opens_the_chosen_folder_in_the_language_of_the_phone(
    private: Path,
    folder: Path,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path_factory: pytest.TempPathFactory,
    focused: list[ft.TextField],
) -> None:
    staged = tmp_path_factory.mktemp("staged")
    stage.stage(target=staged)
    monkeypatch.setattr(view_module, "_LOCALE_DIR", staged / "locale")
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(private))
    settings.write_folder(private, folder)
    device = _Device(("fr", "FR"), ("en", "US"))

    asyncio.run(view_module.main(device))  # type: ignore[arg-type]

    assert device.title == "Rature"
    assert _shown(device)[1:] == [
        "Annuler la suppression",
        "Menu principal",
        "Dossier de données…",
        "La liste est vide.",
        "Ajouter une tâche…",
        "Jour",
        "Réserve",
    ]

    (body,) = device.controls
    entry = body.content.controls[-1]  # type: ignore[attr-defined]
    entry.value = "x"
    asyncio.run(entry.on_submit())

    assert focused == [entry]
    assert [task.text for task in storage.load(data_dir=folder).day.tasks] == ["x"]
    assert storage.read_private_copy(state_dir=private / "state").data_dir == folder


def test_a_first_start_asks_for_the_folder_in_the_language_of_the_phone(
    private: Path,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    staged = tmp_path_factory.mktemp("staged")
    stage.stage(target=staged)
    monkeypatch.setattr(view_module, "_LOCALE_DIR", staged / "locale")
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(private))
    device = _Device(("fr", "FR"))

    asyncio.run(view_module.main(device))  # type: ignore[arg-type]

    assert _shown(device) == [
        "Rature",
        "Choisir le dossier de données",
        "Le dossier que votre outil de synchronisation garde synchronisé avec "
        "vos autres appareils.",
        "Chemin du dossier",
        "Parcourir…",
        "Utiliser ce dossier",
    ]
    assert not private.exists(), "nothing is written before a folder is chosen"


def test_on_android_the_start_asks_for_the_access_first(
    private: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(private))
    monkeypatch.setattr(view_module, "PermissionHandler", _Permission)
    device = _Device()
    device.platform = ft.PagePlatform.ANDROID

    asyncio.run(view_module.main(device))  # type: ignore[arg-type]

    assert _shown(device) == PERMISSION_SCREEN
    assert not private.exists()


def test_a_device_that_names_no_language_starts_in_english(
    private: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(private))
    device = _Device()

    asyncio.run(view_module.main(device))  # type: ignore[arg-type]

    assert _shown(device) == FOLDER_SCREEN
