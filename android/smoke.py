# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""Smoke test of the APK on an emulator, from the outside, through adb.

Run by .github/workflows/android.yml once the test APK is installed on a
booted emulator: the application starts, takes the folder a user would
choose, and shows a task that `core` read from a data file written by the
desktop's own code (docs/adr/0011-android-companion.md).

A black box: no test code in the APK, no root. The screen is read with
`uiautomator dump`, which sees the texts Flutter exposes to accessibility.
"""

from __future__ import annotations

import re
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree

from rature.core.app import App

PACKAGE = "io.github.vertours.rature"
# The shared storage of the emulator, by its real path: what a sync tool
# would keep up to date on a phone.
FOLDER = "/storage/emulated/0/Rature"
TASK = "call the plumber"
# The button of the folder screen, as the view names it.
BUTTON = "Use This Folder"

_DUMP = "/data/local/tmp/rature-smoke.xml"
_BOUNDS = re.compile(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]")
_TEXT_FIELD = "android.widget.EditText"

# A cold start unpacks Python on an emulator without a graphics card.
_START_SECONDS = 300
_ANSWER_SECONDS = 60
_PAUSE_SECONDS = 2

Adb = Callable[..., str]


class SmokeError(Exception):
    """The application did not show what the test waits for."""


@dataclass(frozen=True, kw_only=True)
class Node:
    """One element of the screen, as accessibility describes it."""

    text: str
    kind: str
    centre: tuple[int, int]


def adb(*arguments: str) -> str:
    """Run adb on the one connected device and give its output."""
    done = subprocess.run(
        ["adb", *arguments], check=True, capture_output=True, text=True, timeout=120
    )
    return done.stdout


def nodes(dump: str) -> list[Node]:
    """The elements of a `uiautomator dump` that carry a text or take one."""
    found = []
    for element in ElementTree.fromstring(dump).iter("node"):
        text = element.get("text") or element.get("content-desc") or ""
        kind = element.get("class", "")
        bounds = _BOUNDS.fullmatch(element.get("bounds", ""))
        if bounds is None or not (text or kind == _TEXT_FIELD):
            continue
        left, top, right, bottom = map(int, bounds.groups())
        centre = ((left + right) // 2, (top + bottom) // 2)
        found.append(Node(text=text, kind=kind, centre=centre))
    return found


class Screen:
    """What the emulator shows, and the gestures of a finger on it."""

    def __init__(
        self,
        run: Adb = adb,
        *,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._run = run
        self._clock = clock
        self._sleep = sleep

    def read(self) -> list[Node]:
        """The screen now; nothing while it cannot be read, as during a start."""
        try:
            # A dump that fails can leave the file of the previous one.
            self._run("shell", "rm", "-f", _DUMP)
            self._run("shell", "uiautomator", "dump", _DUMP)
            return nodes(self._run("shell", "cat", _DUMP))
        except (subprocess.SubprocessError, ElementTree.ParseError):
            return []

    def wait_for(
        self, wanted: Callable[[Node], bool], *, what: str, seconds: int
    ) -> Node:
        """The first element that matches, read again until the time is up."""
        deadline = self._clock() + seconds
        seen: list[Node] = []
        while True:
            seen = self.read() or seen
            for node in seen:
                if wanted(node):
                    return node
            if self._clock() >= deadline:
                texts = [node.text for node in seen if node.text]
                raise SmokeError(
                    f"no {what} after {seconds} seconds; the screen shows: {texts}"
                )
            self._sleep(_PAUSE_SECONDS)

    def tap(self, node: Node) -> None:
        x, y = node.centre
        self._run("shell", "input", "tap", str(x), str(y))

    def type(self, text: str) -> None:
        self._run("shell", "input", "text", text)


def write_example(folder: Path) -> Path:
    """A data file as the desktop writes it, with one task; its path."""
    with tempfile.TemporaryDirectory() as state:
        App.open(folder, state_dir=Path(state)).add(TASK)
    return folder / "data.json"


def says(text: str) -> Callable[[Node], bool]:
    return lambda node: text in node.text


def run(
    screen: Screen, run_adb: Adb = adb, *, report: Callable[[str], None] = print
) -> None:
    """Start the application on the example data; SmokeError if it fails."""
    with tempfile.TemporaryDirectory() as desktop:
        example = write_example(Path(desktop) / "Rature")
        run_adb("shell", "mkdir", "-p", FOLDER)
        run_adb("push", str(example), f"{FOLDER}/data.json")
    # What the user grants on the "All files access" screen of Android.
    run_adb(
        "shell", "appops", "set", "--uid", PACKAGE, "MANAGE_EXTERNAL_STORAGE", "allow"
    )
    run_adb(
        "shell", "monkey", "-p", PACKAGE, "-c", "android.intent.category.LAUNCHER", "1"
    )
    report("started; waiting for the folder screen")
    screen.wait_for(says(BUTTON), what="folder screen", seconds=_START_SECONDS)
    field = screen.wait_for(
        lambda node: node.kind == _TEXT_FIELD,
        what="field for the path",
        seconds=_ANSWER_SECONDS,
    )
    screen.tap(field)
    screen.type(FOLDER)
    # Read again: the keyboard moved the button.
    button = screen.wait_for(
        says(BUTTON), what="button of the folder", seconds=_ANSWER_SECONDS
    )
    screen.tap(button)
    report("folder chosen; waiting for the task of the example")
    screen.wait_for(says(TASK), what=f"task {TASK!r}", seconds=_ANSWER_SECONDS)
    report(f"the Day view shows {TASK!r}: core read the data file")


def main(screen: Screen | None = None, run_adb: Adb = adb) -> int:
    try:
        run(screen or Screen(run_adb), run_adb)
    except SmokeError as error:
        print(f"smoke test failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
