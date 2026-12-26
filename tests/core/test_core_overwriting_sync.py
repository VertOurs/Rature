# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""Two devices, two folders, and a sync tool that overwrites (docs/adr/0010).

Each device is an App with its own data folder and its own state folder,
private copy included. The sync tool carries whole files, and the version
written last overwrites the other, with no conflict copy. Random gestures,
closings, nights and deliveries from fixed seeds; then both devices
exchange until nothing moves, and two properties must hold:

- they settle on the same files and the same memory, in a few exchanges;
- nothing was lost in silence: every task ever added is still somewhere,
  unless a gesture removed it for good.
"""

from __future__ import annotations

import itertools
import json
import random
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from rature.core.app import App, GestureRefusedError, LockedError
from rature.core.storage import Store

PARIS = timezone(timedelta(hours=1))
START = datetime(2026, 12, 7, 9, 0, tzinfo=PARIS)
SEEDS = range(15)
STEPS = 100
# Exchanges allowed before two open devices must have settled.
SETTLED_WITHIN = 4


def _name(text: str) -> str:
    """The name a task keeps through its renames."""
    return text.split(",")[0]


class _Device:
    """An App, its folders, and what the sync tool knows of its files."""

    def __init__(self, world: _World, root: Path) -> None:
        self.world = world
        self.data_dir = root / "data"
        self.state_home = root / "state"
        self.app: App | None = None
        # Per file: when the sync tool last saw it change, and its bytes.
        self.seen: dict[str, tuple[int, bytes]] = {}

    def open(self) -> None:
        self.world.use(self)
        self.app = App.open(self.data_dir, clock=lambda: self.world.now)
        self.look()

    def close(self) -> None:
        self.app = None

    def poll(self) -> None:
        if self.app is not None:
            self.world.use(self)
            self.app.poll()
            self.look()

    def files(self) -> dict[str, bytes]:
        paths = [self.data_dir / "data.json"]
        paths += sorted((self.data_dir / "archive").glob("*.json"))
        return {
            path.relative_to(self.data_dir).as_posix(): path.read_bytes()
            for path in paths
            if path.exists()
        }

    def look(self) -> None:
        """Let the sync tool notice what this device wrote."""
        for name, content in self.files().items():
            if name not in self.seen or self.seen[name][1] != content:
                self.seen[name] = (next(self.world.ticks), content)
                if name != "data.json":
                    self.world.archived |= _names_in(content)

    def gesture(self) -> None:
        """One random gesture, refused or not, as the interface makes them."""
        app, world = self.app, self.world
        if app is None:
            return
        world.use(self)
        rng, session = world.rng, app.session
        added: list[str] = []

        def new() -> str:
            added.append(f"task {next(world.numbers)}")
            return added[-1]

        def renamed(text: str) -> str:
            return f"{_name(text)}, renamed {next(world.numbers)}"

        def gone_for_good(text: str) -> None:
            world.removed.add(_name(text))

        gestures: list[Callable[[], object]] = [
            lambda: app.add(new()),
            lambda: app.add_struck(new()),
            lambda: app.add_to_reserve(new()),
            lambda: app.add_to_tomorrow(new()),
            app.unlock if session.day.locked else app.lock,
        ]
        if app.can_undo:
            gestures.append(app.undo_last_deletion)
        if session.day.tasks:
            task = rng.choice(session.day.tasks)
            gestures += [
                lambda: app.unstrike(task.id) if task.done else app.strike(task.id),
                lambda: app.rename(task.id, renamed(task.text)),
                lambda: app.set_priority(task.id, priority=not task.priority),
                lambda: app.delete(task.id),
                lambda: app.move_before(task.id, None),
                lambda: app.send_to_reserve(task.id),
                lambda: app.move_to_tomorrow(task.id),
            ]
        if session.reserve:
            item = rng.choice(session.reserve)
            gestures += [
                lambda: app.draw_from_reserve(item.id),
                lambda: app.rename_reserve(item.id, renamed(item.text)),
                lambda: app.move_reserve_before(item.id, None),
                lambda: app.move_reserve_to_tomorrow(item.id),
                lambda: (gone_for_good(item.text), app.delete_from_reserve(item.id)),
                # Format 6 (docs/adr/0012): the item enters a day by itself,
                # and a task made from it can give way to it at a merge.
                lambda: app.schedule_reserve(
                    item.id,
                    app.first_schedulable_day() + timedelta(days=rng.randint(0, 1)),
                ),
                lambda: app.unschedule_reserve(item.id),
            ]
        if session.tomorrow:
            prepared = rng.choice(session.tomorrow)
            gestures += [
                lambda: app.move_to_today(prepared.id),
                lambda: app.rename_tomorrow(prepared.id, renamed(prepared.text)),
                lambda: app.send_tomorrow_to_reserve(prepared.id),
                lambda: (
                    gone_for_good(prepared.text),
                    app.delete_from_tomorrow(prepared.id),
                ),
            ]
        try:
            rng.choice(gestures)()
        except (GestureRefusedError, LockedError, ValueError):
            # Refused: the other device changed the target, the day is
            # frozen, or the task cannot make that move. Nothing was added.
            pass
        else:
            world.added.update(added)
        self.look()


class _World:
    """Two devices, one clock, and the sync tool between their folders."""

    def __init__(self, seed: int, root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        self.rng = random.Random(seed)  # noqa: S311 (repeatable test data)
        self.now = START
        self.ticks = itertools.count(1)
        self.numbers = itertools.count(1)
        self.monkeypatch = monkeypatch
        self.devices = [_Device(self, root / name) for name in ("laptop", "desktop")]
        # The names of the tasks added, of those a gesture removed for
        # good, and of those that reached an archive.
        self.added: set[str] = set()
        self.removed: set[str] = set()
        self.archived: set[str] = set()

    def use(self, device: _Device) -> None:
        """Run as ``device``: its own state folder, hence its private copy."""
        self.monkeypatch.setenv("XDG_STATE_HOME", str(device.state_home))

    def wait(self) -> None:
        """A few minutes, at times a night, now and then several days."""
        chance = self.rng.random()
        if chance < 0.08:
            self.now += timedelta(hours=self.rng.randint(8, 30))
        elif chance < 0.10:
            self.now += timedelta(days=self.rng.randint(2, 6))
        else:
            self.now += timedelta(seconds=self.rng.randint(1, 900))

    def sync(self, *, archives: bool = True) -> None:
        """Deliver each file changed last over the other device's.

        Whole files, the latest writer wins, no conflict copy: what Filen
        does. ``archives=False`` delivers data.json alone, the archives
        still on their way.
        """
        first, second = self.devices
        first.look()
        second.look()
        for name in sorted(first.seen.keys() | second.seen.keys()):
            if not archives and name != "data.json":
                continue
            ours, theirs = first.seen.get(name), second.seen.get(name)
            if ours == theirs:
                continue
            if theirs is None or (ours is not None and ours[0] > theirs[0]):
                source, target = first, second
            else:
                source, target = second, first
            path = target.data_dir / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(source.seen[name][1])
            target.seen[name] = source.seen[name]

    def step(self) -> None:
        self.wait()
        device = self.rng.choice(self.devices)
        chance = self.rng.random()
        if chance < 0.50:
            device.gesture()
        elif chance < 0.65:
            self.sync(archives=self.rng.random() < 0.8)
        elif chance < 0.85:
            device.poll()
        elif device.app is None:
            device.open()
        else:
            device.close()

    def settle(self) -> int:
        """Open both devices, exchange until nothing moves; the exchanges."""
        for device in self.devices:
            if device.app is None:
                device.open()
            # A gesture each: what only lives in memory, a rollover say,
            # reaches the files.
            device.poll()
            assert device.app is not None
            if device.app.session.day.locked:
                device.app.unlock()
            device.app.add(f"last gesture of the {device.data_dir.parent.name}")
            device.look()
        for exchanges in itertools.count(1):
            before = [dict(device.seen) for device in self.devices]
            self.sync()
            for device in self.devices:
                device.poll()
            self.sync()
            if [device.seen for device in self.devices] == before:
                return exchanges
            assert exchanges < SETTLED_WITHIN, "the devices keep writing"
        raise AssertionError  # pragma: no cover (itertools.count never ends)


def _names_in(content: bytes) -> set[str]:
    """The names of the tasks a file holds, deleted ones included."""
    data = json.loads(content)
    lists = ("tasks", "deletions", "reserve", "tomorrow")
    return {_name(item["text"]) for key in lists for item in data.get(key, [])}


def _world(seed: int, root: Path, monkeypatch: pytest.MonkeyPatch) -> _World:
    """Two devices that shared one file, then ``STEPS`` random steps."""
    world = _World(seed, root, monkeypatch)
    laptop, desktop = world.devices
    laptop.open()
    world.use(laptop)
    assert laptop.app is not None
    world.added.add(laptop.app.add("task 0").text)
    world.sync()
    desktop.open()
    for _ in range(STEPS):
        world.step()
    return world


@pytest.mark.parametrize("seed", SEEDS)
def test_two_devices_settle_and_lose_nothing(
    seed: int, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    world = _world(seed, tmp_path, monkeypatch)

    world.settle()

    laptop, desktop = world.devices
    assert laptop.files() == desktop.files()
    assert laptop.app is not None
    assert desktop.app is not None
    memories = [
        Store.from_session(device.session).to_dict()
        for device in (laptop.app, desktop.app)
    ]
    assert memories[0] == memories[1]
    assert memories[0] == json.loads(laptop.files()["data.json"])
    kept = set().union(*map(_names_in, laptop.files().values()))
    # Known limit (docs/adr/0010, "Two versions at different dates"): two
    # devices that archive the same day without seeing each other keep one
    # archive, the sync tool's choice. A task that reached an archive is
    # therefore out of this check; anything else must still be there.
    assert world.added - world.removed - world.archived <= kept


def test_the_random_steps_reach_what_they_must(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A guard on the generator: the property above means something only if
    # the runs overwrite files, pass nights and start on a private copy.
    archives = added = 0
    for seed in SEEDS:
        world = _world(seed, tmp_path / str(seed), monkeypatch)
        laptop, desktop = world.devices
        archives += len(laptop.files()) + len(desktop.files()) - 2
        added += len(world.added)
        assert (laptop.state_home / "rature" / "private-copy.json").exists()
    assert archives > len(SEEDS)
    assert added > 5 * len(SEEDS)
