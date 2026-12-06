# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The Flet view: widgets only (SPECIFICATION.md §3.18).

The one module that imports Flet. What it shows comes from the
presentation modules, and every gesture goes back through them
(docs/adr/0011-android-companion.md). Its rendering is checked by a human,
on a phone: nothing here can be tested without a screen.
"""

from __future__ import annotations

import asyncio
import logging
import os
from collections.abc import Callable
from gettext import gettext as _
from pathlib import Path

import flet as ft
from flet_permission_handler import Permission, PermissionHandler, PermissionStatus

from rature_android import logging_setup
from rature_android.companion import Blocked, Companion, Screen
from rature_android.day import DayPresenter, Row
from rature_android.language import device_language, use_language
from rature_android.reserve import ReservePresenter, ReserveRow

_logger = logging.getLogger(__name__)

# Where stage.py compiles the catalogues, next to the package.
_LOCALE_DIR = Path(__file__).resolve().parent.parent / "locale"

_MARGIN = 16

# SPECIFICATION.md §2.10: the data is read again every 5 seconds.
_POLL_SECONDS = 5

# The place of the Day view in the navigation bar; the Reserve follows.
_DAY = 0


class CompanionView:
    """Draws the companion's state on the page, again after every gesture."""

    def __init__(
        self,
        page: ft.Page,
        companion: Companion,
        *,
        picker: ft.FilePicker,
        permission: PermissionHandler | None,
    ) -> None:
        self._page = page
        self._companion = companion
        self._day = DayPresenter(companion)
        self._reserve = ReservePresenter(companion)
        self._picker = picker
        # None where "All files access" does not exist: anywhere but Android.
        self._permission = permission
        self._shown: Screen | None = None
        # The last state Android gave: on screen, or behind something.
        self._in_front = True
        # The views keep their controls from one redraw to the next, and
        # only what they hold changes: an entry keeps its text, its focus
        # and the keyboard. Each view has its own entry.
        self._day_entry = ft.TextField(
            text_input_action=ft.TextInputAction.DONE,
            on_submit=self._on_add,
        )
        self._reserve_entry = ft.TextField(
            hint_text=_("Add to the reserve…"),
            text_input_action=ft.TextInputAction.DONE,
            on_submit=self._on_add_to_reserve,
        )
        self._banner = self._write_failure_banner()
        self._list = ft.Container(expand=True)
        self._views = ft.Column(
            expand=True,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[self._banner, self._list, self._day_entry],
        )
        self._undo = ft.IconButton(
            icon=ft.Icons.RESTORE_FROM_TRASH,
            tooltip=_("Undo delete"),
            on_click=self._do(self._day.undo_delete),
        )
        self._bar = ft.AppBar(actions=[self._undo, self._main_menu()])
        self._navigation = ft.NavigationBar(
            selected_index=_DAY,
            destinations=[
                ft.NavigationBarDestination(icon=ft.Icons.TODAY, label=_("Day")),
                ft.NavigationBarDestination(
                    icon=ft.Icons.INVENTORY_2_OUTLINED, label=_("Reserve")
                ),
            ],
            on_change=self.show,
        )
        self._path = ft.TextField(label=_("Folder path"), error_max_lines=3)

    async def start(self) -> None:
        """Read the permission, then draw the first screen."""
        self._page.on_app_lifecycle_state_change = self._on_lifecycle
        await self._read_access()
        self.show()
        self._page.run_task(self._poll_forever)

    async def _poll_forever(self) -> None:
        while True:
            await asyncio.sleep(_POLL_SECONDS)
            try:
                self._tick()
            except Exception:
                # One read that goes wrong must not end them all (§2.10).
                _logger.exception("the re-read failed")

    def _tick(self) -> None:
        # Drawn again only when something changed: a redraw under the
        # finger is never free.
        if self._companion.poll():
            self.show()

    async def _read_access(self) -> None:
        granted = True
        if self._permission is not None:
            status = await self._permission.get_status(
                Permission.MANAGE_EXTERNAL_STORAGE
            )
            granted = status is PermissionStatus.GRANTED
        self._companion.set_access(granted=granted)

    def show(self) -> None:
        """Redraw the screen the companion is on (§3.18)."""
        screen = self._companion.screen
        if screen is Screen.VIEWS:
            self._fill_views()
            self._page.appbar = self._bar
            self._page.navigation_bar = self._navigation
            content: ft.Control = self._views
        else:
            self._page.appbar = ft.AppBar(title=_("Rature"))
            self._page.navigation_bar = None
            blocked = self._companion.blocked
            if screen is Screen.PERMISSION:
                content = self._permission_screen()
            elif screen is Screen.BLOCKED and blocked is not None:
                content = self._blocking_message(blocked)
            else:
                content = self._folder_screen(entering=screen is not self._shown)
        if screen is not Screen.VIEWS or screen is not self._shown:
            self._page.controls.clear()
            self._page.add(ft.SafeArea(expand=True, content=content))
        self._shown = screen
        notice = self._companion.take_notice()
        if notice is not None:
            self._page.show_dialog(ft.SnackBar(content=ft.Text(notice)))
        self._page.update()

    def _main_menu(self) -> ft.Control:
        return ft.PopupMenuButton(
            icon=ft.Icons.MORE_VERT,
            tooltip=_("Main menu"),
            items=[
                ft.PopupMenuItem(
                    content=_("Data Folder…"), on_click=self._on_choose_folder
                )
            ],
        )

    def _permission_screen(self) -> ft.Control:
        return ft.Container(
            expand=True,
            padding=_MARGIN,
            content=ft.Column(
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Text(
                        _("Rature needs access to your files."),
                        theme_style=ft.TextThemeStyle.TITLE_MEDIUM,
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.Text(
                        _(
                            "Its data lives in a folder that your sync tool "
                            'keeps up to date. Allow "All files access" for '
                            "Rature."
                        ),
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.FilledButton(
                        content=_("Allow Access"), on_click=self._on_allow_access
                    ),
                ],
            ),
        )

    def _folder_screen(self, *, entering: bool) -> ft.Control:
        if entering:
            # The path the field carries on arrival; then the user's own.
            folder = self._companion.folder
            self._path.value = "" if folder is None else str(folder)
        # Why the path was refused, under the field that holds it.
        self._path.error = self._companion.folder_error
        return ft.Container(
            expand=True,
            padding=_MARGIN,
            content=ft.Column(
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=[
                    ft.Text(
                        _("Choose the data folder"),
                        theme_style=ft.TextThemeStyle.TITLE_MEDIUM,
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.Text(
                        _(
                            "The folder that your sync tool keeps in sync "
                            "with your other devices."
                        ),
                        text_align=ft.TextAlign.CENTER,
                    ),
                    self._path,
                    ft.OutlinedButton(content=_("Browse…"), on_click=self._on_browse),
                    ft.FilledButton(
                        content=_("Use This Folder"), on_click=self._on_use_folder
                    ),
                ],
            ),
        )

    def _blocking_message(self, blocked: Blocked) -> ft.Control:
        return ft.Container(
            expand=True,
            padding=_MARGIN,
            content=ft.Column(
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Text(
                        blocked.title,
                        theme_style=ft.TextThemeStyle.TITLE_MEDIUM,
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.Text(blocked.detail, text_align=ft.TextAlign.CENTER),
                    ft.FilledButton(
                        content=_("Try Again"), on_click=self._on_try_again
                    ),
                    ft.OutlinedButton(
                        content=_("Choose a Folder…"), on_click=self._on_choose_folder
                    ),
                ],
            ),
        )

    def _fill_views(self) -> None:
        """Put in the kept controls what the chosen view shows now."""
        on_day = self._navigation.selected_index == _DAY
        self._banner.visible = self._companion.write_failed
        self._undo.visible = on_day
        entry = self._day_entry if on_day else self._reserve_entry
        if self._views.controls[-1] is not entry:
            self._views.controls[-1] = entry
        if on_day:
            self._fill_day()
        else:
            self._fill_reserve()

    def _fill_day(self) -> None:
        self._fill_list(
            [self._task_row(row) for row in self._day.rows],
            empty=_("The list is empty."),
        )
        self._day_entry.disabled = not self._day.can_add
        self._day_entry.hint_text = self._day.entry_hint
        self._undo.disabled = not self._day.can_undo
        self._bar.title = self._day.title

    def _fill_reserve(self) -> None:
        self._fill_list(
            [self._reserve_row(row) for row in self._reserve.rows],
            empty=_("The reserve is empty."),
        )
        self._bar.title = _("Reserve")

    def _fill_list(self, rows: list[ft.Control], *, empty: str) -> None:
        if rows:
            self._list.alignment = None
            self._list.content = ft.ListView(controls=rows)
        else:
            self._list.alignment = ft.Alignment.CENTER
            self._list.content = ft.Text(empty)

    def _write_failure_banner(self) -> ft.Container:
        return ft.Container(
            bgcolor=ft.Colors.ERROR_CONTAINER,
            padding=12,
            content=ft.Text(
                _("Changes could not be saved to disk."),
                color=ft.Colors.ON_ERROR_CONTAINER,
            ),
        )

    def _task_row(self, row: Row) -> ft.Control:
        task_id = row.task_id
        decoration = ft.TextDecoration.LINE_THROUGH if row.struck else None
        if row.struck:
            strike = ft.IconButton(
                icon=ft.Icons.UNDO,
                tooltip=_("Undo the strike"),
                on_click=self._do(lambda: self._day.unstrike(task_id)),
            )
        else:
            strike = ft.IconButton(
                icon=ft.Icons.CHECK,
                tooltip=_("Strike through"),
                on_click=self._do(lambda: self._day.strike(task_id)),
            )
        # Deleting is never a button of the line (§2.2): the last entry of
        # its menu.
        menu = [
            self._priority_entry(
                lambda: self._day.set_priority(task_id, priority=not row.priority),
                marked=row.priority,
            )
        ]
        if row.can_go_back:
            menu.append(
                ft.PopupMenuItem(
                    content=_("Send back to the reserve"),
                    on_click=self._do(lambda: self._day.send_back(task_id)),
                )
            )
        menu.append(
            ft.PopupMenuItem(
                content=_("Delete"),
                on_click=self._do(lambda: self._day.delete(task_id)),
            )
        )
        return ft.ListTile(
            leading=ft.Text(str(row.num)),
            title=ft.Text(row.text, style=ft.TextStyle(decoration=decoration)),
            trailing=self._end_of_row(strike, menu, priority=row.priority),
        )

    def _reserve_row(self, row: ReserveRow) -> ft.Control:
        item_id = row.item_id
        send = ft.IconButton(
            icon=ft.Icons.ARROW_UPWARD,
            tooltip=_("Send to the day"),
            # Nothing enters a frozen list (§2.1).
            disabled=not self._reserve.can_send,
            on_click=self._do(lambda: self._reserve.send_to_day(item_id)),
        )
        menu = [
            self._priority_entry(
                lambda: self._reserve.set_priority(item_id, priority=not row.priority),
                marked=row.priority,
            )
        ]
        return ft.ListTile(
            title=ft.Text(row.text),
            trailing=self._end_of_row(send, menu, priority=row.priority),
        )

    def _priority_entry(
        self, toggle: Callable[[], object], *, marked: bool
    ) -> ft.PopupMenuItem:
        label = _("Remove priority") if marked else _("Mark as priority")
        return ft.PopupMenuItem(content=label, on_click=self._do(toggle))

    def _end_of_row(
        self, button: ft.IconButton, menu: list[ft.PopupMenuItem], *, priority: bool
    ) -> ft.Control:
        """What ends a line: the marker, its one button, then its menu."""
        controls: list[ft.Control] = []
        if priority:
            # In the accent colour, never in red (§3.2).
            controls.append(
                ft.Icon(ft.Icons.STAR, color=ft.Colors.PRIMARY, tooltip=_("Priority"))
            )
        controls.append(button)
        controls.append(
            ft.PopupMenuButton(
                icon=ft.Icons.MORE_VERT, tooltip=_("More options"), items=menu
            )
        )
        return ft.Row(tight=True, spacing=0, controls=controls)

    def _do(self, gesture: Callable[[], object]) -> Callable[[], None]:
        """A handler that runs one gesture, then draws what it changed."""

        def handler() -> None:
            gesture()
            self.show()

        return handler

    async def _on_add(self) -> None:
        await self._add(self._day_entry, self._day.add)

    async def _on_add_to_reserve(self) -> None:
        await self._add(self._reserve_entry, self._reserve.add)

    async def _add(self, entry: ft.TextField, add: Callable[[str], bool]) -> None:
        """Add what the entry holds; it empties and keeps the focus (§3.2)."""
        if add(entry.value or ""):
            entry.value = ""
        self.show()
        # A read that failed replaced the entry by the blocking message.
        if self._companion.screen is Screen.VIEWS:
            await entry.focus()

    def _on_try_again(self) -> None:
        self._companion.load()
        self.show()

    async def _on_allow_access(self) -> None:
        # Android answers on its own screen; what it says is read on the
        # way back, here and at every return to the foreground.
        if self._permission is not None:
            await self._permission.request(Permission.MANAGE_EXTERNAL_STORAGE)
        await self._read_access()
        self.show()

    async def _on_lifecycle(self, event: ft.AppLifecycleStateChangeEvent) -> None:
        self._in_front = event.state is ft.AppLifecycleState.RESUME
        if not self._in_front:
            # On its way out or behind another application (§2.10).
            self._companion.pause()
            return
        try:
            await self._read_access()
        finally:
            # An access that cannot be read stands as it stood: the data
            # is read again all the same (§2.10). Unless the application
            # left while Android answered: each change of state runs in
            # its own task, and the last one to arrive is the one that
            # stands.
            if self._in_front:
                self._companion.resume()
                self.show()

    def _on_choose_folder(self) -> None:
        self._companion.choose_folder()
        self.show()

    async def _on_browse(self) -> None:
        # The system's picker does not always give a real path: what it
        # gives goes to the field, where the user can correct it, and the
        # field says so when it is not a folder (§3.18).
        picked = await self._picker.get_directory_path()
        if picked:
            self._path.value = picked
            self._companion.picked(picked)
            self._path.error = self._companion.folder_error
            self._page.update()

    def _on_use_folder(self) -> None:
        self._companion.use_folder(self._path.value or "")
        self.show()


async def main(page: ft.Page) -> None:
    info = await page.get_device_info()
    locales = info.locales if info is not None else []
    use_language(
        device_language(
            [(locale.language_code, locale.country_code) for locale in locales]
        ),
        locale_dir=_LOCALE_DIR,
    )
    page.title = _("Rature")
    companion = Companion(private=Path(os.environ["FLET_APP_STORAGE_DATA"]))
    # Only Android has "All files access": elsewhere, as under `flet run`
    # on a computer, files are reached without it.
    on_android = page.platform is ft.PagePlatform.ANDROID
    view = CompanionView(
        page,
        companion,
        picker=ft.FilePicker(),
        permission=PermissionHandler() if on_android else None,
    )
    await view.start()


def run() -> None:
    logging_setup.configure()
    ft.run(main)
