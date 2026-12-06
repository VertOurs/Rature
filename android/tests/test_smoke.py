# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The smoke test of the APK drives an emulator through adb.

No emulator here: adb is a double that answers what the test decided.
What is checked is the script itself: what it reads of a screen, what it
waits for and for how long, and the gestures it makes, in their order.
"""

import json
import subprocess
from pathlib import Path

import pytest

import smoke
from rature.core import storage


def _node(text: str, bounds: str, kind: str = "android.view.View") -> str:
    return f'<node text="" content-desc="{text}" class="{kind}" bounds="{bounds}" />'


def _dump(*inner: str) -> str:
    return f"<hierarchy rotation='0'>{''.join(inner)}</hierarchy>"


FOLDER_SCREEN = _dump(
    _node("Choose the data folder", "[0,400][1080,460]"),
    '<node text="Folder path" content-desc="" class="android.widget.EditText" '
    'bounds="[40,900][1040,1040]" />',
    _node("Use This Folder", "[40,1200][1040,1300]", "android.widget.Button"),
)
WITH_KEYBOARD = _dump(
    _node("Use This Folder", "[40,700][1040,800]", "android.widget.Button"),
)
ENTRY = (
    '<node text="{}" content-desc="" class="android.widget.EditText" '
    'bounds="[0,1900][1080,2040]" />'
)
TASK_LINE = _node("1\ncall the plumber", "[0,200][1080,340]")
DAY = _dump(TASK_LINE)
READY = _dump(TASK_LINE, ENTRY.format(""))
TYPING = _dump(TASK_LINE, ENTRY.format("milk"))
ADDED = _dump(TASK_LINE, _node("2\nmilk", "[0,340][1080,480]"), ENTRY.format(""))
SILENT_FAILURE = "a dump that writes no file and reports no error"
FOLDER = "/storage/emulated/0/Rature"
# What the application leaves in the folder once the task is added.
WRITTEN = json.dumps(
    {"version": 5, "tasks": [{"text": "call the plumber"}, {"text": "milk"}]}
)


class _Emulator:
    """adb's double: it records the commands and shows the screens in turn."""

    def __init__(self, *screens: str | None) -> None:
        self.screens = list(screens)
        self.commands: list[tuple[str, ...]] = []
        self.pushed = ""
        # What the file of the dump holds on the device.
        self.dump: str | None = None
        # The folder on the device: the application backs the pushed file
        # up unless the test says otherwise, and the test writes the rest.
        self.files: dict[str, str] = {"data.json": WRITTEN}
        self.backs_up = True

    def __call__(self, *arguments: str) -> str:
        if arguments[:3] == ("shell", "rm", "-f"):
            self.dump = None
            return ""
        if arguments[:3] == ("shell", "uiautomator", "dump"):
            shown = self.screens[0]
            if len(self.screens) > 1:
                self.screens.pop(0)
            if shown is None:
                raise subprocess.CalledProcessError(1, "adb")
            # uiautomator can fail without an error status: no new file.
            if shown != SILENT_FAILURE:
                self.dump = shown
            return "UI hierchary dumped"
        if arguments[:2] == ("shell", "cat") and arguments[2].startswith(FOLDER):
            name = arguments[2].removeprefix(f"{FOLDER}/")
            if name not in self.files:
                raise subprocess.CalledProcessError(1, "adb")
            return self.files[name]
        if arguments[:2] == ("shell", "cat"):
            if self.dump is None:
                raise subprocess.CalledProcessError(1, "adb")
            return self.dump
        if arguments[0] == "push":
            self.pushed = Path(arguments[1]).read_text()
            if self.backs_up:
                self.files["data.json.v4.bak"] = self.pushed
        self.commands.append(arguments)
        return ""


class _Time:
    """A clock that only the pauses of the script move."""

    def __init__(self) -> None:
        self.now = 0.0
        self.pauses: list[float] = []

    def clock(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.pauses.append(seconds)
        self.now += seconds


def _screen(emulator: _Emulator, time: _Time | None = None) -> smoke.Screen:
    time = time or _Time()
    return smoke.Screen(emulator, clock=time.clock, sleep=time.sleep)


def test_a_dump_gives_the_texts_and_where_to_tap() -> None:
    assert smoke.nodes(FOLDER_SCREEN) == [
        smoke.Node(
            text="Choose the data folder", kind="android.view.View", centre=(540, 430)
        ),
        smoke.Node(
            text="Folder path", kind="android.widget.EditText", centre=(540, 970)
        ),
        smoke.Node(
            text="Use This Folder", kind="android.widget.Button", centre=(540, 1250)
        ),
    ]


def test_a_dump_keeps_an_empty_field_and_drops_what_says_nothing() -> None:
    dump = _dump(
        _node("", "[0,0][1080,2400]"),
        _node("", "[40,900][1040,1040]", "android.widget.EditText"),
        '<node text="without a place" class="android.view.View" />',
    )

    assert smoke.nodes(dump) == [
        smoke.Node(text="", kind="android.widget.EditText", centre=(540, 970))
    ]


@pytest.mark.parametrize("unreadable", [None, "<hierarchy", ""])
def test_a_screen_that_cannot_be_read_yet_shows_nothing(
    unreadable: str | None,
) -> None:
    assert _screen(_Emulator(unreadable, DAY)).read() == []


def test_a_dump_that_fails_in_silence_does_not_show_the_previous_screen() -> None:
    screen = _screen(_Emulator(FOLDER_SCREEN, SILENT_FAILURE, DAY))

    assert [node.text for node in screen.read()][-1] == "Use This Folder"
    assert screen.read() == []
    assert [node.centre for node in screen.read()] == [(540, 270)]


def test_the_button_waited_for_is_the_one_the_view_shows() -> None:
    view = Path(smoke.__file__).parent / "src" / "rature_android" / "view.py"

    assert f'_("{smoke.BUTTON}")' in view.read_text(encoding="utf-8")


def test_waiting_reads_again_until_the_text_is_there() -> None:
    time = _Time()
    screen = _screen(_Emulator(None, FOLDER_SCREEN, DAY), time)

    node = screen.wait_for(smoke.says("call the plumber"), what="task", seconds=60)

    assert node.centre == (540, 270)
    assert time.pauses == [2, 2]


def test_waiting_gives_up_when_the_time_is_up_and_says_what_the_screen_shows() -> None:
    time = _Time()
    screen = _screen(_Emulator(FOLDER_SCREEN), time)

    with pytest.raises(smoke.SmokeError) as failure:
        screen.wait_for(smoke.says("call the plumber"), what="task", seconds=6)

    assert str(failure.value) == (
        "no task after 6 seconds; the screen shows: "
        "['Choose the data folder', 'Folder path', 'Use This Folder']"
    )
    assert time.pauses == [2, 2, 2]


def test_the_last_screen_read_is_the_one_reported() -> None:
    screen = _screen(_Emulator(FOLDER_SCREEN, None, None, None, None))

    with pytest.raises(smoke.SmokeError, match="Use This Folder"):
        screen.wait_for(smoke.says("call the plumber"), what="task", seconds=4)


def test_the_example_is_a_data_file_of_the_previous_format_with_one_task(
    tmp_path: Path,
) -> None:
    example = smoke.write_example(tmp_path / "Rature")

    assert example == tmp_path / "Rature" / "data.json"
    original = example.read_bytes()
    assert json.loads(original)["version"] == 4
    # core reads it as a file an older version wrote: strictly, and after
    # the backup that only a migration makes.
    tasks = storage.load(data_dir=tmp_path / "Rature").day.tasks
    assert [task.text for task in tasks] == ["call the plumber"]
    assert (tmp_path / "Rature" / "data.json.v4.bak").read_bytes() == original


def test_a_line_of_a_list_is_not_the_entry_being_typed() -> None:
    typing = smoke.nodes(TYPING)
    added = smoke.nodes(ADDED)

    assert not any(smoke.lists("milk")(node) for node in typing)
    assert [node.centre for node in added if smoke.lists("milk")(node)] == [(540, 410)]


def _run_to_the_end() -> _Emulator:
    return _Emulator(FOLDER_SCREEN, FOLDER_SCREEN, WITH_KEYBOARD, DAY, READY, ADDED)


def test_the_run_chooses_the_folder_finds_the_task_and_adds_one() -> None:
    emulator = _Emulator(
        None, FOLDER_SCREEN, FOLDER_SCREEN, WITH_KEYBOARD, DAY, READY, TYPING, ADDED
    )
    said: list[str] = []

    smoke.run(_screen(emulator), emulator, report=said.append)

    folder = FOLDER
    push = emulator.commands[1]
    assert emulator.commands == [
        ("shell", "mkdir", "-p", folder),
        ("push", push[1], f"{folder}/data.json"),
        (
            "shell",
            "appops",
            "set",
            "--uid",
            "io.github.vertours.rature",
            "MANAGE_EXTERNAL_STORAGE",
            "allow",
        ),
        (
            "shell",
            "monkey",
            "-p",
            "io.github.vertours.rature",
            "-c",
            "android.intent.category.LAUNCHER",
            "1",
        ),
        ("shell", "input", "tap", "540", "970"),
        ("shell", "input", "text", folder),
        ("shell", "input", "tap", "540", "750"),
        ("shell", "input", "tap", "540", "1970"),
        ("shell", "input", "text", "milk"),
        ("shell", "input", "keyevent", "66"),
    ]
    assert '"call the plumber"' in emulator.pushed
    assert json.loads(emulator.pushed)["version"] == 4
    assert said[-3:] == [
        "the Day view shows 'call the plumber': core read the data file",
        "the format 4 file is kept beside it, byte for byte",
        "'milk' is in the data file, written in format 5",
    ]


def _failure(emulator: _Emulator) -> str:
    with pytest.raises(smoke.SmokeError) as raised:
        smoke.run(_screen(emulator), emulator, report=lambda line: None)
    return str(raised.value)


def test_a_run_without_the_backup_before_migration_fails() -> None:
    emulator = _run_to_the_end()
    emulator.backs_up = False

    assert _failure(emulator) == (
        "no backup before migration: "
        "/storage/emulated/0/Rature/data.json.v4.bak cannot be read"
    )
    # It stopped there: nothing was typed in the entry of the day.
    assert ("shell", "input", "text", "milk") not in emulator.commands


def test_a_run_whose_backup_is_not_the_pushed_file_fails() -> None:
    emulator = _run_to_the_end()
    emulator.backs_up = False
    emulator.files["data.json.v4.bak"] = ""

    assert _failure(emulator) == (
        "data.json.v4.bak is not the data file as it was pushed"
    )


def test_a_run_whose_gesture_is_not_written_fails() -> None:
    # The task shows, but the file is still the one that was pushed: the
    # write failed, which the application says in a banner only.
    emulator = _run_to_the_end()
    emulator.files["data.json"] = json.dumps(
        {"version": 4, "tasks": [{"text": "call the plumber"}]}
    )

    assert _failure(emulator) == (
        "the gesture was not written: format 4, tasks ['call the plumber']"
    )


@pytest.mark.parametrize("content", ["", "[]", '{"version": 5}', '{"tasks": [1]}'])
def test_a_run_that_leaves_something_else_than_a_data_file_fails(
    content: str,
) -> None:
    emulator = _run_to_the_end()
    emulator.files["data.json"] = content

    assert _failure(emulator) == "the data file is not one Rature wrote"


def test_a_run_whose_data_file_is_gone_fails() -> None:
    emulator = _run_to_the_end()
    del emulator.files["data.json"]

    assert _failure(emulator) == (
        "no data file: /storage/emulated/0/Rature/data.json cannot be read"
    )


def test_a_run_that_never_shows_the_task_fails(
    capsys: pytest.CaptureFixture[str],
) -> None:
    emulator = _Emulator(FOLDER_SCREEN)

    assert smoke.main(_screen(emulator), emulator) == 1

    assert capsys.readouterr().err.startswith(
        "smoke test failed: no task 'call the plumber' after 60 seconds"
    )


def test_a_run_that_shows_the_task_and_writes_the_added_one_succeeds() -> None:
    emulator = _run_to_the_end()

    assert smoke.main(run_adb=emulator) == 0


def test_adb_gives_the_output_of_the_command(monkeypatch: pytest.MonkeyPatch) -> None:
    ran: list[list[str]] = []

    def fake(command: list[str], **options: object) -> subprocess.CompletedProcess[str]:
        ran.append(command)
        # A command that fails raises, and one that hangs does not last.
        assert options == {
            "check": True,
            "capture_output": True,
            "text": True,
            "timeout": 120,
        }
        return subprocess.CompletedProcess(command, 0, stdout="device\n")

    monkeypatch.setattr(subprocess, "run", fake)

    assert smoke.adb("get-state") == "device\n"
    assert ran == [["adb", "get-state"]]
