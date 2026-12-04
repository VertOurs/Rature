# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The Flet view: widgets only (SPECIFICATION.md §3.18).

The one module that imports Flet. What it shows comes from the
presentation modules, and every gesture goes back through them
(docs/adr/0011-android-companion.md). Its rendering is checked by a human,
on a phone: nothing here can be tested without a screen.
"""

from __future__ import annotations

import os
from gettext import gettext as _
from pathlib import Path

import flet as ft

from rature_android.companion import Blocked, Companion
from rature_android.day import DayPresenter, Row
from rature_android.language import device_language, use_language

# Where stage.py compiles the catalogues, next to the package.
_LOCALE_DIR = Path(__file__).resolve().parent.parent / "locale"


class CompanionView:
    """Draws the companion's state on the page, again after every gesture."""

    def __init__(self, page: ft.Page, companion: Companion) -> None:
        self._page = page
        self._companion = companion
        self._day = DayPresenter(companion)
        # Kept across redraws: the entry keeps its focus after an add.
        self._entry = ft.TextField(
            hint_text=_("Add a task…"),
            text_input_action=ft.TextInputAction.DONE,
            on_submit=self._on_add,
        )

    def show(self) -> None:
        """Redraw: the blocking message if there is one, the day otherwise."""
        blocked = self._companion.blocked
        if blocked is not None:
            self._page.appbar = ft.AppBar(title=_("Rature"))
            content = self._blocking_message(blocked)
        else:
            self._page.appbar = ft.AppBar(title=self._day.title)
            content = self._day_view()
        self._page.controls.clear()
        self._page.add(ft.SafeArea(expand=True, content=content))
        notice = self._companion.take_notice()
        if notice is not None:
            self._page.show_dialog(ft.SnackBar(content=ft.Text(notice)))
        self._page.update()

    def _blocking_message(self, blocked: Blocked) -> ft.Control:
        return ft.Column(
            expand=True,
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Text(
                    blocked.title,
                    theme_style=ft.TextThemeStyle.TITLE_MEDIUM,
                    text_align=ft.TextAlign.CENTER,
                ),
                ft.Text(blocked.detail, text_align=ft.TextAlign.CENTER),
                ft.FilledButton(content=_("Try Again"), on_click=self._on_try_again),
            ],
        )

    def _day_view(self) -> ft.Control:
        rows = self._day.rows
        tasks: ft.Control
        if rows:
            tasks = ft.ListView(
                expand=True, controls=[self._task_row(row) for row in rows]
            )
        else:
            tasks = ft.Container(
                expand=True,
                alignment=ft.Alignment.CENTER,
                content=ft.Text(_("The list is empty.")),
            )
        self._entry.disabled = not self._day.can_add
        controls: list[ft.Control] = [tasks, self._entry]
        if self._companion.write_failed:
            controls.insert(0, self._write_failure_banner())
        return ft.Column(
            expand=True,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=controls,
        )

    def _write_failure_banner(self) -> ft.Control:
        return ft.Container(
            bgcolor=ft.Colors.ERROR_CONTAINER,
            padding=12,
            content=ft.Text(
                _("Changes could not be saved to disk."),
                color=ft.Colors.ON_ERROR_CONTAINER,
            ),
        )

    def _task_row(self, row: Row) -> ft.Control:
        decoration = ft.TextDecoration.LINE_THROUGH if row.struck else None
        strike = None
        if not row.struck:
            strike = ft.IconButton(
                icon=ft.Icons.CHECK,
                tooltip=_("Strike through"),
                data=row.task_id,
                on_click=self._on_strike,
            )
        return ft.ListTile(
            leading=ft.Text(str(row.num)),
            title=ft.Text(row.text, style=ft.TextStyle(decoration=decoration)),
            trailing=strike,
        )

    async def _on_add(self, event: ft.Event[ft.TextField]) -> None:
        if self._day.add(event.control.value):
            self._entry.value = ""
        self.show()
        # A read that failed replaced the entry by the blocking message.
        if self._companion.blocked is None:
            await self._entry.focus()

    def _on_strike(self, event: ft.Event[ft.IconButton]) -> None:
        self._day.strike(event.control.data)
        self.show()

    def _on_try_again(self, _event: ft.Event[ft.Button]) -> None:
        self._companion.load()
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
    # Temporary: the first slice keeps its data in the application's
    # private storage, as a first launch. SPECIFICATION.md §2.10 has no
    # default folder; choosing the synced folder replaces this at step A5
    # of chantier 11 (docs/internal/ROADMAP.md).
    private = Path(os.environ["FLET_APP_STORAGE_DATA"])
    companion = Companion(data_dir=private / "data", state_dir=private / "state")
    companion.load()
    CompanionView(page, companion).show()


def run() -> None:
    ft.run(main)
