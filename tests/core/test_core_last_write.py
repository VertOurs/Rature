# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""The last write before quitting (SPECIFICATION.md §3.6 situation 3).

A gesture whose write failed lives only in memory. The re-read timer does
not try it again (docs/adr/0010, step E5): quitting does, once.
"""

import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from rature.core import storage
from rature.core.app import App
from rature.core.storage import load

PARIS = timezone(timedelta(hours=2))


def _at_ten() -> datetime:
    return datetime(2026, 8, 24, 10, 0, tzinfo=PARIS)


def _refuse(*_args: object, **_kwargs: object) -> None:
    raise OSError("disk full")


def _saved(folder: Path) -> list[str]:
    return [task.text for task in load(data_dir=folder).day.tasks]


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    chosen = tmp_path / "Sync"
    chosen.mkdir()
    return chosen


@pytest.fixture
def app(folder: Path, monkeypatch: pytest.MonkeyPatch) -> App:
    """An App whose last gesture, "unsaved", did not reach the disk."""
    app = App.start_empty(folder, chosen=True, clock=_at_ten)
    app.add("saved")
    with monkeypatch.context() as patch:
        patch.setattr(storage, "save", _refuse)
        with pytest.raises(OSError, match="disk full"):
            app.add("unsaved")
    return app


def test_the_change_is_written_once_the_disk_accepts_it(app: App, folder: Path) -> None:
    app.poll()
    assert _saved(folder) == ["saved"]

    assert app.save_before_quitting()

    assert _saved(folder) == ["saved", "unsaved"]
    assert not app.write_failed


def test_with_nothing_unsaved_nothing_is_read_or_written(folder: Path) -> None:
    app = App.start_empty(folder, chosen=True, clock=_at_ten)
    shutil.rmtree(folder)

    assert app.save_before_quitting()

    assert not folder.exists()


def test_what_changed_elsewhere_meanwhile_is_merged(app: App, folder: Path) -> None:
    App.open(folder, chosen=True, clock=_at_ten).add("other device")

    assert app.save_before_quitting()

    assert set(_saved(folder)) == {"saved", "unsaved", "other device"}


def test_a_disk_still_full_leaves_the_choice_to_the_user(
    app: App, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(storage, "save", _refuse)

    assert not app.save_before_quitting()

    assert app.write_failed
    assert [task.text for task in app.session.day.tasks] == ["saved", "unsaved"]


@pytest.mark.parametrize(
    "content", ["{half delivered", '{"version": 999}', None], ids=str
)
def test_a_file_that_does_not_load_is_never_written_over(
    app: App, folder: Path, content: str | None
) -> None:
    path = folder / "data.json"
    if content is None:
        path.unlink()
    else:
        path.write_text(content)

    assert not app.save_before_quitting()

    assert app.write_failed
    assert (path.read_text() if path.exists() else None) == content


def test_a_folder_that_is_gone_is_not_created_again(app: App, folder: Path) -> None:
    shutil.rmtree(folder)

    assert not app.save_before_quitting()

    assert not folder.exists()
