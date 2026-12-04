# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The smoke test of the APK drives an emulator through adb.

No emulator here: adb is a double that answers what the test decided.
What is checked is the script itself: what it reads of a screen, what it
waits for and for how long, and the gestures it makes, in their order.
"""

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
DAY = _dump(_node("1\ncall the plumber", "[0,200][1080,340]"))
SILENT_FAILURE = "a dump that writes no file and reports no error"


class _Emulator:
    """adb's double: it records the commands and shows the screens in turn."""

    def __init__(self, *screens: str | None) -> None:
        self.screens = list(screens)
        self.commands: list[tuple[str, ...]] = []
        self.pushed = ""
        # What the file of the dump holds on the device.
        self.dump: str | None = None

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
        if arguments[:2] == ("shell", "cat"):
            if self.dump is None:
                raise subprocess.CalledProcessError(1, "adb")
            return self.dump
        if arguments[0] == "push":
            self.pushed = Path(arguments[1]).read_text()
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


def test_the_example_is_a_data_file_of_the_desktop_with_one_task(
    tmp_path: Path,
) -> None:
    example = smoke.write_example(tmp_path / "Rature")

    assert example == tmp_path / "Rature" / "data.json"
    tasks = storage.load(data_dir=tmp_path / "Rature").day.tasks
    assert [task.text for task in tasks] == ["call the plumber"]


def test_the_run_grants_the_access_chooses_the_folder_and_finds_the_task() -> None:
    emulator = _Emulator(None, FOLDER_SCREEN, FOLDER_SCREEN, WITH_KEYBOARD, DAY)
    said: list[str] = []

    smoke.run(_screen(emulator), emulator, report=said.append)

    folder = "/storage/emulated/0/Rature"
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
    ]
    assert '"call the plumber"' in emulator.pushed
    assert said[-1] == "the Day view shows 'call the plumber': core read the data file"


def test_a_run_that_never_shows_the_task_fails(
    capsys: pytest.CaptureFixture[str],
) -> None:
    emulator = _Emulator(FOLDER_SCREEN)

    assert smoke.main(_screen(emulator), emulator) == 1

    assert capsys.readouterr().err.startswith(
        "smoke test failed: no task 'call the plumber' after 60 seconds"
    )


def test_a_run_that_shows_the_task_succeeds() -> None:
    emulator = _Emulator(FOLDER_SCREEN, FOLDER_SCREEN, WITH_KEYBOARD, DAY)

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
