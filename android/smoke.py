# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""Smoke test of the APK on an emulator, from the outside, through adb.

Run by .github/workflows/android.yml once the test APK is installed on a
booted emulator: the application starts, takes the folder a user would
choose, and shows a task that `core` read from a data file written by the
desktop's own code (docs/ARCHITECTURE.md, section `android/`).

The data file is in the previous format, and the test then adds a task:
on Android's shared storage, which makes no hard link, the application
has to back the file up before migrating it, then write it
(docs/adr/0011-android-companion.md, addendum).

A black box: no test code in the APK, no root. The screen is read with
`uiautomator dump`, which sees the texts Flutter exposes to accessibility.
"""

from __future__ import annotations

import json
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
from rature.core.migrations import CURRENT_VERSION

PACKAGE = "io.github.vertours.rature"
# The shared storage of the emulator, by its real path: what a sync tool
# would keep up to date on a phone.
FOLDER = "/storage/emulated/0/Rature"
TASK = "call the plumber"
# The task the test adds itself: one word, which `input text` types as it is.
ADDED = "milk"
# The button of the folder screen, as the view names it.
BUTTON = "Use This Folder"

_DUMP = "/data/local/tmp/rature-smoke.xml"
_BOUNDS = re.compile(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]")
_TEXT_FIELD = "android.widget.EditText"
_ENTER = "66"

# The example goes to the emulator in format 4, as a computer not yet
# updated leaves it. What format 5 added (rature.core.migrations): a time
# on every item, and these keys. A later format has to be taken off the
# example here first.
_OLDER_FORMAT = 4
_ADDED_KEYS = (
    "removed",
    "order_modified",
    "locked_modified",
    "reserve_order_modified",
    "tomorrow_order_modified",
)
_ITEM_LISTS = ("tasks", "reserve", "tomorrow", "recurring")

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
        run: Adb,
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

    def enter(self) -> None:
        """The key that ends an entry."""
        self._run("shell", "input", "keyevent", _ENTER)


def write_example(folder: Path) -> Path:
    """A data file as the desktop wrote it one format ago, with one task."""
    with tempfile.TemporaryDirectory() as state:
        App.open(folder, state_dir=Path(state)).add(TASK)
    example = folder / "data.json"
    data = json.loads(example.read_text(encoding="utf-8"))
    older = {key: value for key, value in data.items() if key not in _ADDED_KEYS}
    older["version"] = _OLDER_FORMAT
    for name in _ITEM_LISTS:
        older[name] = [
            {key: value for key, value in item.items() if key != "modified"}
            for item in data[name]
        ]
    example.write_text(json.dumps(older, indent=2), encoding="utf-8")
    return example


def says(text: str) -> Callable[[Node], bool]:
    return lambda node: text in node.text


def lists(text: str) -> Callable[[Node], bool]:
    """A line of a list: the entry also says the text while it is typed."""
    return lambda node: text in node.text and node.kind != _TEXT_FIELD


def read_file(run_adb: Adb, name: str, *, what: str) -> str:
    """A file of the folder, as the emulator's shared storage holds it."""
    try:
        return run_adb("shell", "cat", f"{FOLDER}/{name}")
    except subprocess.SubprocessError as error:
        raise SmokeError(f"no {what}: {FOLDER}/{name} cannot be read") from error


def check_backup(run_adb: Adb, original: str) -> None:
    """The file as it was before migration, kept byte for byte beside it."""
    name = f"data.json.v{_OLDER_FORMAT}.bak"
    if read_file(run_adb, name, what="backup before migration") != original:
        raise SmokeError(f"{name} is not the data file as it was pushed")


def check_written(run_adb: Adb) -> None:
    """The data file, rewritten in the current format with both tasks."""
    try:
        data = json.loads(read_file(run_adb, "data.json", what="data file"))
        texts = [task["text"] for task in data["tasks"]]
    except (ValueError, KeyError, TypeError) as error:
        raise SmokeError("the data file is not one Rature wrote") from error
    if data.get("version") != CURRENT_VERSION or texts != [TASK, ADDED]:
        raise SmokeError(
            f"the gesture was not written: format {data.get('version')}, tasks {texts}"
        )


def run(screen: Screen, run_adb: Adb, *, report: Callable[[str], None] = print) -> None:
    """Start the application on the example data; SmokeError if it fails."""
    with tempfile.TemporaryDirectory() as desktop:
        example = write_example(Path(desktop) / "Rature")
        original = example.read_text(encoding="utf-8")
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
    check_backup(run_adb, original)
    report(f"the format {_OLDER_FORMAT} file is kept beside it, byte for byte")
    entry = screen.wait_for(
        lambda node: node.kind == _TEXT_FIELD,
        what="entry of the day",
        seconds=_ANSWER_SECONDS,
    )
    screen.tap(entry)
    screen.type(ADDED)
    screen.enter()
    screen.wait_for(lists(ADDED), what=f"task {ADDED!r}", seconds=_ANSWER_SECONDS)
    check_written(run_adb)
    report(f"{ADDED!r} is in the data file, written in format {CURRENT_VERSION}")


def main(screen: Screen | None = None, run_adb: Adb = adb) -> int:
    try:
        run(screen or Screen(run_adb), run_adb)
    except SmokeError as error:
        print(f"smoke test failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
