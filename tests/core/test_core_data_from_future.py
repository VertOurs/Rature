# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""Data dated after this device's clock (docs/adr/0010, "Data from the future").

Two devices, each with its own clock and state folder. "Ahead" is the one
whose clock is wrong: its file reaches the laptop as a sync tool would
deliver it.
"""

from __future__ import annotations

import json
import logging
import shutil
from collections.abc import Callable
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

from rature.core import storage
from rature.core.app import (
    App,
    DataFileMissingError,
    DataFromFutureError,
    FolderChangedError,
    JoinRefusal,
    JoinRefusedError,
    confirm_folder,
    examine_folder,
)
from rature.core.storage import load

PARIS = timezone(timedelta(hours=1))
START = datetime(2026, 12, 7, 9, 0, tzinfo=PARIS)
TODAY = START.date()
AHEAD = START + timedelta(days=40)


def _at(moment: datetime) -> Callable[[], datetime]:
    return lambda: moment


def _texts(app: App) -> list[str]:
    return sorted(task.text for task in app.session.day.tasks)


@pytest.fixture
def laptop(data_dir: Path) -> App:
    app = App.open(data_dir, clock=_at(START))
    app.add("on the laptop")
    return app


@pytest.fixture
def deliver(
    data_dir: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Callable[..., None]:
    """The other device takes the file, changes it, and the change arrives."""

    def run(moment: datetime, gesture: Callable[[App], object]) -> None:
        other = tmp_path / "other"
        other.mkdir(exist_ok=True)
        shutil.copyfile(data_dir / "data.json", other / "data.json")
        with monkeypatch.context() as patch:
            patch.setenv("XDG_STATE_HOME", str(tmp_path / "other state"))
            gesture(App.open(other, clock=_at(moment)))
        shutil.copyfile(other / "data.json", data_dir / "data.json")

    return run


def _add(app: App) -> None:
    app.add("from the future")


def _date_a_task(data_dir: Path, moment: datetime, text: str) -> None:
    """Rewrite the first task as changed at ``moment``, the day unchanged."""
    path = data_dir / "data.json"
    raw = json.loads(path.read_text())
    raw["tasks"][0] |= {"modified": moment.isoformat(), "text": text}
    path.write_text(json.dumps(raw))


def test_a_file_from_the_future_is_not_merged(
    laptop: App, data_dir: Path, deliver: Callable[..., None]
) -> None:
    deliver(AHEAD, _add)
    delivered = (data_dir / "data.json").read_bytes()

    with pytest.raises(DataFromFutureError) as refused:
        laptop.poll()

    assert refused.value.latest_day == AHEAD.date()
    assert refused.value.today == TODAY
    assert laptop.session.day.date == TODAY
    assert _texts(laptop) == ["on the laptop"]
    assert (data_dir / "data.json").read_bytes() == delivered
    assert laptop.archives() == []


def test_a_gesture_on_a_file_from_the_future_is_not_written(
    laptop: App, data_dir: Path, deliver: Callable[..., None]
) -> None:
    deliver(AHEAD, _add)
    delivered = (data_dir / "data.json").read_bytes()

    for _ in range(2):
        with pytest.raises(DataFromFutureError):
            laptop.add("never written")

    assert _texts(laptop) == ["on the laptop"]
    assert (data_dir / "data.json").read_bytes() == delivered


def test_a_file_from_the_future_does_not_open(
    laptop: App, data_dir: Path, deliver: Callable[..., None], state_dir: Path
) -> None:
    deliver(AHEAD, _add)
    delivered = (data_dir / "data.json").read_bytes()
    copy = (state_dir / "private-copy.json").read_bytes()

    with pytest.raises(DataFromFutureError):
        App.open(data_dir, clock=_at(START))

    assert (data_dir / "data.json").read_bytes() == delivered
    assert (state_dir / "private-copy.json").read_bytes() == copy


@pytest.mark.parametrize(("days", "merged"), [(1, True), (2, False)])
def test_a_day_of_difference_still_merges(
    laptop: App, deliver: Callable[..., None], *, days: int, merged: bool
) -> None:
    # Time zones, and a day that has rolled over there and not here.
    deliver(START + timedelta(days=days), lambda app: app.lock())

    if merged:
        laptop.poll()
    else:
        with pytest.raises(DataFromFutureError):
            laptop.poll()

    assert laptop.session.day.date == TODAY + timedelta(days=days if merged else 0)


@pytest.mark.parametrize(
    ("ahead", "merged"),
    [(timedelta(days=1), True), (timedelta(days=1, seconds=1), False)],
)
def test_an_item_changed_in_the_future_is_not_merged(
    laptop: App, data_dir: Path, *, ahead: timedelta, merged: bool
) -> None:
    # The day is today's: only the time of the change gives it away.
    _date_a_task(data_dir, START + ahead, "wins over everything")

    if merged:
        laptop.poll()
        assert _texts(laptop) == ["wins over everything"]
        return
    with pytest.raises(DataFromFutureError) as refused:
        laptop.poll()
    assert refused.value.latest_day == TODAY + timedelta(days=1)
    assert _texts(laptop) == ["on the laptop"]


def test_a_deletion_in_the_future_is_not_merged(laptop: App, data_dir: Path) -> None:
    laptop.add("deleted")
    laptop.delete(laptop.session.day.tasks[1].id)
    path = data_dir / "data.json"
    raw = json.loads(path.read_text())
    raw["deletions"][0]["deleted_at"] = AHEAD.isoformat()
    path.write_text(json.dumps(raw))

    with pytest.raises(DataFromFutureError):
        laptop.poll()


def test_plans_for_later_are_not_the_future(
    laptop: App, data_dir: Path, deliver: Callable[..., None]
) -> None:
    # docs/adr/0012: a scheduled date and a skipped day are ahead by nature.
    far = TODAY + timedelta(days=400)

    def plan(app: App) -> None:
        item = app.add_to_reserve("renew the passport")
        app.schedule_reserve(item.id, far)
        template = app.add_recurring("bins", [0])
        app.skip_tomorrow(template.id, TODAY + timedelta(days=7))

    deliver(START + timedelta(minutes=1), plan)

    laptop.poll()

    assert laptop.session.reserve[0].scheduled == far
    assert App.open(data_dir, clock=_at(START)).session.reserve[0].scheduled == far


def test_setting_the_file_aside_keeps_this_devices_data(
    laptop: App, data_dir: Path, deliver: Callable[..., None]
) -> None:
    deliver(AHEAD, _add)
    delivered = (data_dir / "data.json").read_bytes()
    with pytest.raises(DataFromFutureError):
        laptop.poll()

    laptop.save_device_data(from_future=True)

    written = load(data_dir=data_dir)
    assert written.day.date == TODAY
    assert [task.text for task in written.day.tasks] == ["on the laptop"]
    (aside,) = data_dir.glob("data.json.*.bak")
    assert aside.read_bytes() == delivered
    laptop.poll()


def test_starting_without_the_file_brings_back_the_private_copy(
    laptop: App, data_dir: Path, deliver: Callable[..., None]
) -> None:
    deliver(AHEAD, _add)

    app = App.start_empty(data_dir, clock=_at(START), from_future=True)

    assert app.session.day.date == TODAY
    assert _texts(app) == ["on the laptop"]
    assert len(list(data_dir.glob("data.json.*.bak"))) == 1


def test_using_the_file_anyway_merges_it_once_and_for_all(
    laptop: App, data_dir: Path, deliver: Callable[..., None]
) -> None:
    deliver(AHEAD, _add)
    with pytest.raises(DataFromFutureError) as refused:
        laptop.poll()

    laptop.use_data_from_future(refused.value.reach)

    assert laptop.session.day.date == AHEAD.date()
    assert "from the future" in _texts(laptop)
    laptop.add("next gesture")
    assert "next gesture" in [task.text for task in load(data_dir=data_dir).day.tasks]
    assert laptop.archives() == [TODAY]


def test_what_was_accepted_goes_no_further_than_what_was_shown(
    laptop: App, deliver: Callable[..., None]
) -> None:
    deliver(AHEAD, _add)
    with pytest.raises(DataFromFutureError) as shown:
        laptop.poll()
    deliver(AHEAD + timedelta(days=1), _add)

    with pytest.raises(DataFromFutureError) as again:
        laptop.use_data_from_future(shown.value.reach)

    assert again.value.latest_day == AHEAD.date() + timedelta(days=1)
    assert laptop.session.day.date == TODAY


def test_a_file_that_vanished_before_the_answer_is_missing(
    laptop: App, data_dir: Path, deliver: Callable[..., None]
) -> None:
    deliver(AHEAD, _add)
    with pytest.raises(DataFromFutureError) as shown:
        laptop.poll()
    (data_dir / "data.json").unlink()

    with pytest.raises(DataFileMissingError):
        laptop.use_data_from_future(shown.value.reach)


def test_opening_the_file_anyway_asks_again_at_the_next_start(
    laptop: App, data_dir: Path, deliver: Callable[..., None]
) -> None:
    # The laptop's own task is in the file: the other device rolled it over.
    deliver(AHEAD, _add)
    with pytest.raises(DataFromFutureError) as refused:
        App.open(data_dir, clock=_at(START))

    app = App.open(data_dir, clock=_at(START), accepted=refused.value.reach)

    assert _texts(app) == ["from the future"]
    assert [item.text for item in app.session.reserve] == ["on the laptop"]
    app.add("next gesture")
    with pytest.raises(DataFromFutureError):
        App.open(data_dir, clock=_at(START))
    # Once the day comes, nothing is asked any more.
    assert App.open(data_dir, clock=_at(AHEAD)).session.day.date == AHEAD.date()


def test_a_private_copy_from_the_future_is_kept_aside(
    data_dir: Path, state_dir: Path, caplog: pytest.LogCaptureFixture
) -> None:
    App.open(data_dir, clock=_at(START)).add("before the clock went wrong")
    good = (data_dir / "data.json").read_bytes()
    App.open(data_dir, clock=_at(AHEAD)).add("private words")
    ahead = (state_dir / "private-copy.json").read_bytes()
    (data_dir / "data.json").write_bytes(good)

    with caplog.at_level(logging.WARNING, logger="rature.core.app"):
        app = App.open(data_dir, clock=_at(START))

    assert app.session.day.date == TODAY
    assert _texts(app) == ["before the clock went wrong"]
    (aside,) = state_dir.glob("private-copy.json.*.bak")
    assert aside.read_bytes() == ahead
    assert "set aside a private copy from the future" in caplog.text
    assert "private words" not in caplog.text


def test_a_private_copy_that_cannot_be_set_aside_stays(
    data_dir: Path,
    state_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    App.open(data_dir, clock=_at(START)).add("before the clock went wrong")
    good = (data_dir / "data.json").read_bytes()
    App.open(data_dir, clock=_at(AHEAD)).add("ahead")
    (data_dir / "data.json").write_bytes(good)

    def refuse(_now: datetime) -> Path:
        raise PermissionError(13, "no access")

    monkeypatch.setattr(storage, "set_private_copy_aside", refuse)
    app = App.open(data_dir, clock=_at(START))

    assert _texts(app) == ["before the clock went wrong"]
    ahead = (state_dir / "private-copy.json").read_bytes()
    assert "could not set aside a private copy" in caplog.text

    app.add("while it stays")
    assert (state_dir / "private-copy.json").read_bytes() == ahead

    monkeypatch.undo()
    monkeypatch.setenv("XDG_STATE_HOME", str(state_dir.parent))
    app.add("once it can be renamed")
    (aside,) = state_dir.glob("private-copy.json.*.bak")
    assert aside.read_bytes() == ahead
    assert "once it can be renamed" in (state_dir / "private-copy.json").read_text()


@pytest.fixture
def folder_ahead(tmp_path: Path) -> Path:
    folder = tmp_path / "Sync"
    folder.mkdir()
    App.start_empty(folder, chosen=True, clock=_at(AHEAD)).add("from the future")
    return folder


def test_a_folder_from_the_future_cannot_be_joined(
    laptop: App, folder_ahead: Path
) -> None:
    with pytest.raises(JoinRefusedError) as refused:
        laptop.examine(folder_ahead)

    assert refused.value.reason is JoinRefusal.FROM_FUTURE
    assert refused.value.dated == AHEAD.date()


def test_a_folder_that_went_to_the_future_is_refused_on_confirming(
    tmp_path: Path, folder_ahead: Path
) -> None:
    current = tmp_path / "gone"
    content = (folder_ahead / "data.json").read_bytes()
    (folder_ahead / "data.json").unlink()
    shown = examine_folder(folder_ahead, current=current, clock=_at(START))
    (folder_ahead / "data.json").write_bytes(content)

    with pytest.raises(FolderChangedError) as changed:
        confirm_folder(shown, current=current)

    assert changed.value.refusal is JoinRefusal.FROM_FUTURE
    assert changed.value.dated == AHEAD.date()


def test_the_day_named_follows_this_devices_time_zone(
    laptop: App, data_dir: Path
) -> None:
    # 02:00 in Paris still belongs to the day before (§2.5).
    _date_a_task(data_dir, datetime(2026, 12, 20, 2, 0, tzinfo=PARIS), "ahead")

    with pytest.raises(DataFromFutureError) as refused:
        laptop.poll()

    assert refused.value.latest_day == date(2026, 12, 19)


def test_a_change_not_synced_yet_is_there_when_the_file_is_used_anyway(
    laptop: App, data_dir: Path, deliver: Callable[..., None]
) -> None:
    # The private copy is of today: the file's date must not make it too old.
    deliver(AHEAD, _add)
    delivered = (data_dir / "data.json").read_bytes()
    laptop.save_device_data(from_future=True)
    laptop.add_to_reserve("only on the laptop")
    (data_dir / "data.json").write_bytes(delivered)
    with pytest.raises(DataFromFutureError) as refused:
        App.open(data_dir, clock=_at(START))

    app = App.open(data_dir, clock=_at(START), accepted=refused.value.reach)

    assert "only on the laptop" in [item.text for item in app.session.reserve]


def test_the_other_device_keeps_working_once_its_date_is_accepted(
    laptop: App, deliver: Callable[..., None]
) -> None:
    deliver(AHEAD, _add)
    with pytest.raises(DataFromFutureError) as refused:
        laptop.poll()
    laptop.use_data_from_future(refused.value.reach)

    for minutes in (1, 2, 3):
        deliver(AHEAD + timedelta(minutes=minutes), _add)
        laptop.poll()

    assert _texts(laptop).count("from the future") == 4


@pytest.mark.parametrize("way_out", ["start_empty", "save_device_data"])
def test_a_file_that_turns_out_to_be_from_the_future_is_not_set_aside(
    laptop: App, data_dir: Path, deliver: Callable[..., None], way_out: str
) -> None:
    # The user confirmed the message of a missing file, then this one came.
    deliver(AHEAD, _add)
    delivered = (data_dir / "data.json").read_bytes()

    with pytest.raises(DataFromFutureError):
        if way_out == "start_empty":
            App.start_empty(data_dir, clock=_at(START))
        else:
            laptop.save_device_data()

    assert (data_dir / "data.json").read_bytes() == delivered
    assert list(data_dir.glob("data.json.*.bak")) == []


# This device's own clock was the wrong one, and is set right.


class _Clock:
    def __init__(self, now: datetime) -> None:
        self.now = now

    def __call__(self) -> datetime:
        return self.now


def test_a_day_rolled_over_by_a_wrong_clock_alone_is_forgotten(
    laptop: App, data_dir: Path
) -> None:
    clock = _Clock(AHEAD)
    app = App.open(data_dir, clock=clock)
    assert app.session.day.date == AHEAD.date()

    clock.now = START
    app.poll()

    assert app.session.day.date == TODAY
    assert _texts(app) == ["on the laptop"]
    assert app.take_reloaded()
    app.add("next")
    assert load(data_dir=data_dir).day.date == TODAY
    assert app.archives() == []


def test_a_first_launch_with_a_wrong_clock_writes_the_right_day(data_dir: Path) -> None:
    clock = _Clock(AHEAD)
    app = App.open(data_dir, clock=clock)

    clock.now = START
    app.add("first")

    assert load(data_dir=data_dir).day.date == TODAY


def test_memory_from_the_future_does_not_come_back_over_a_good_file(
    laptop: App, data_dir: Path, state_dir: Path
) -> None:
    good = (data_dir / "data.json").read_bytes()
    clock = _Clock(AHEAD)
    app = App.open(data_dir, clock=clock)
    app.add("dated ahead")
    # The laptop set that file aside, and its own arrives.
    (data_dir / "data.json").write_bytes(good)

    clock.now = START
    app.poll()

    assert _texts(app) == ["on the laptop"]
    assert (data_dir / "data.json").read_bytes() == good
    (aside,) = state_dir.glob("private-copy.json.*.bak")
    assert "dated ahead" in aside.read_text()


def test_a_change_not_written_stays_in_the_copy_kept_aside(
    data_dir: Path, state_dir: Path, laptop: App, monkeypatch: pytest.MonkeyPatch
) -> None:
    clock = _Clock(AHEAD)
    app = App.open(data_dir, clock=clock)

    def refuse(*_args: object, **_kwargs: object) -> None:
        raise OSError("disk full")

    with monkeypatch.context() as patch:
        patch.setattr(storage, "save", refuse)
        with pytest.raises(OSError, match="disk full"):
            app.add("never written")

    clock.now = START
    app.poll()

    assert not app.write_failed
    assert app.session.day.date == TODAY
    (aside,) = state_dir.glob("private-copy.json.*.bak")
    assert "never written" in aside.read_text()


def test_alone_with_data_from_the_future_the_user_is_told(data_dir: Path) -> None:
    # Memory and the file are both ahead: nothing healthy to go back to.
    clock = _Clock(AHEAD)
    app = App.open(data_dir, clock=clock)
    app.add("dated ahead")
    clock.now = START

    with pytest.raises(DataFromFutureError) as running:
        app.poll()
    with pytest.raises(DataFromFutureError) as at_startup:
        App.open(data_dir, clock=clock)

    assert not running.value.has_other_data
    assert not at_startup.value.has_other_data

    app.save_device_data(from_future=True)

    assert app.session.day.date == TODAY
    assert _texts(app) == []
    (aside,) = data_dir.glob("data.json.*.bak")
    assert "dated ahead" in aside.read_text()
    app.add("next")
    assert load(data_dir=data_dir).day.date == TODAY


def test_a_device_with_its_own_data_says_so(
    laptop: App, data_dir: Path, deliver: Callable[..., None]
) -> None:
    deliver(AHEAD, _add)

    with pytest.raises(DataFromFutureError) as running:
        laptop.poll()
    with pytest.raises(DataFromFutureError) as at_startup:
        App.open(data_dir, clock=_at(START))

    assert running.value.has_other_data
    assert at_startup.value.has_other_data


def test_the_last_day_there_is_does_not_overflow(laptop: App, data_dir: Path) -> None:
    last = datetime(9999, 12, 31, 23, 30, tzinfo=timezone(timedelta()))
    _date_a_task(data_dir, last, "very far ahead")
    with pytest.raises(DataFromFutureError) as refused:
        laptop.poll()
    assert refused.value.latest_day == date(9999, 12, 31)

    laptop.use_data_from_future(refused.value.reach)
    laptop.poll()

    assert _texts(laptop) == ["very far ahead"]
