# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 VertOurs
"""Reserve operations and the draw from reserve."""

from datetime import date, datetime, timedelta, timezone

import pytest

from rature.core.models import Origin
from rature.core.session import Day, LockedError, Session

PARIS = timezone(timedelta(hours=2))
STAMP = datetime(2026, 8, 24, 14, 32, 7, tzinfo=PARIS)
TODAY = date(2026, 8, 24)


def make_session() -> Session:
    return Session(Day(date=TODAY))


def test_a_bare_session_has_an_empty_reserve_and_recurring() -> None:
    session = Session(Day(date=TODAY))
    assert session.reserve == []
    assert session.recurring == []


def test_add_to_reserve_appends_with_the_given_date() -> None:
    session = make_session()
    item = session.add_to_reserve("someday", today=date(2026, 8, 20), now=STAMP)
    assert session.reserve == [item]
    assert item.created == date(2026, 8, 20)


def test_add_to_reserve_never_de_duplicates() -> None:
    session = make_session()
    session.add_to_reserve("same", today=TODAY, now=STAMP)
    session.add_to_reserve("same", today=TODAY, now=STAMP)
    assert [item.text for item in session.reserve] == ["same", "same"]
    assert session.reserve[0].id != session.reserve[1].id


def test_reserve_edits_work_while_the_day_is_frozen() -> None:
    session = make_session()
    item = session.add_to_reserve("draft", today=TODAY, now=STAMP)
    session.lock(now=STAMP)
    session.rename_reserve(item.id, "final", now=STAMP)
    assert session._reserve_item(item.id).text == "final"
    session.delete_from_reserve(item.id, now=STAMP)
    assert session.reserve == []


def test_reserve_lookup_skips_past_a_non_matching_item() -> None:
    session = make_session()
    session.add_to_reserve("first", today=TODAY, now=STAMP)
    second = session.add_to_reserve("second", today=TODAY, now=STAMP)
    session.rename_reserve(second.id, "second, renamed", now=STAMP)
    assert session._reserve_item(second.id).text == "second, renamed"


def test_an_unknown_reserve_id_is_a_key_error() -> None:
    session = make_session()
    with pytest.raises(KeyError):
        session.rename_reserve("no-such-id", "x", now=STAMP)


def test_draw_moves_the_item_into_the_day() -> None:
    session = make_session()
    item = session.add_to_reserve("do this", today=TODAY, now=STAMP)
    task = session.draw_from_reserve(item.id, now=STAMP)
    assert session.reserve == []
    assert session.day.tasks == [task]
    assert task.text == "do this"
    assert task.origin == Origin.RESERVE
    assert task.source.id == item.id
    assert task.source.created == item.created


def test_draw_assigns_the_next_number() -> None:
    session = make_session()
    session.add("first day task", now=STAMP)
    item = session.add_to_reserve("from reserve", today=TODAY, now=STAMP)
    assert session.draw_from_reserve(item.id, now=STAMP).num == 2
    assert session.day.counter == 3


def test_draw_is_refused_while_the_day_is_frozen() -> None:
    session = make_session()
    item = session.add_to_reserve("later", today=TODAY, now=STAMP)
    session.lock(now=STAMP)
    with pytest.raises(LockedError):
        session.draw_from_reserve(item.id, now=STAMP)
    assert session.reserve == [item]


def test_a_drawn_then_deleted_task_journals_its_source() -> None:
    session = make_session()
    item = session.add_to_reserve("regret", today=TODAY, now=STAMP)
    task = session.draw_from_reserve(item.id, now=STAMP)
    session.delete(task.id, now=STAMP)
    assert session.day.deletions[0].source.id == item.id


def test_send_to_reserve_returns_a_drawn_task_as_its_original_item() -> None:
    session = make_session()
    item = session.add_to_reserve("original", today=date(2026, 8, 1), now=STAMP)
    task = session.draw_from_reserve(item.id, now=STAMP)
    session.rename(task.id, "renamed", now=STAMP)
    back = session.send_to_reserve(task.id, today=TODAY, now=STAMP)
    assert session.day.tasks == []
    assert session.reserve == [back]
    assert back.id == item.id
    assert back.created == date(2026, 8, 1)
    assert back.text == "renamed"


def test_send_to_reserve_turns_a_day_task_into_a_new_item() -> None:
    session = make_session()
    task = session.add("made today", now=STAMP)
    back = session.send_to_reserve(task.id, today=TODAY, now=STAMP)
    assert session.day.tasks == []
    assert back.text == "made today"
    assert back.created == TODAY
    assert back.id != task.id


def test_send_to_reserve_appends_and_never_de_duplicates() -> None:
    session = make_session()
    first = session.add_to_reserve("same", today=TODAY, now=STAMP)
    task = session.add("same", now=STAMP)
    back = session.send_to_reserve(task.id, today=TODAY, now=STAMP)
    assert session.reserve == [first, back]


def test_send_to_reserve_never_reuses_the_number() -> None:
    session = make_session()
    task = session.add("first", now=STAMP)
    session.send_to_reserve(task.id, today=TODAY, now=STAMP)
    assert session.add("second", now=STAMP).num == 2
    assert session.day.deletions == []


def test_send_to_reserve_works_while_the_day_is_frozen() -> None:
    session = make_session()
    task = session.add("still movable", now=STAMP)
    session.lock(now=STAMP)
    session.send_to_reserve(task.id, today=TODAY, now=STAMP)
    assert session.day.tasks == []
    assert [item.text for item in session.reserve] == ["still movable"]


def test_send_to_reserve_refuses_a_struck_task() -> None:
    session = make_session()
    task = session.add("done", now=STAMP)
    session.strike(task.id, now=STAMP)
    with pytest.raises(ValueError, match="reserve"):
        session.send_to_reserve(task.id, today=TODAY, now=STAMP)
    assert session.day.tasks == [task]
    assert session.reserve == []


def test_send_to_reserve_refuses_a_recurring_task() -> None:
    session = make_session()
    session.add_recurring("water plants", [TODAY.weekday()], now=STAMP)
    (task,) = session.inject_recurring(TODAY)
    assert task.origin == Origin.RECURRING
    with pytest.raises(ValueError, match="reserve"):
        session.send_to_reserve(task.id, today=TODAY, now=STAMP)
    assert session.day.tasks == [task]
    assert session.reserve == []


def test_send_to_reserve_with_an_unknown_id_is_a_key_error() -> None:
    session = make_session()
    with pytest.raises(KeyError):
        session.send_to_reserve("no-such-id", today=TODAY, now=STAMP)


def _texts(session: Session) -> list[str]:
    return [item.text for item in session.reserve]


def _reserve_of(*texts: str) -> tuple[Session, list[str]]:
    session = make_session()
    ids = [session.add_to_reserve(text, today=TODAY, now=STAMP).id for text in texts]
    return session, ids


def test_move_reserve_before_places_the_item_ahead_of_the_target() -> None:
    session, (_a, b, c) = _reserve_of("a", "b", "c")
    session.move_reserve_before(c, b, now=STAMP)
    assert _texts(session) == ["a", "c", "b"]


def test_move_reserve_before_moves_an_item_down() -> None:
    session, (a, _b, c) = _reserve_of("a", "b", "c")
    session.move_reserve_before(a, c, now=STAMP)
    assert _texts(session) == ["b", "a", "c"]


def test_move_reserve_before_none_moves_the_item_to_the_end() -> None:
    session, (a, _b, _c) = _reserve_of("a", "b", "c")
    session.move_reserve_before(a, None, now=STAMP)
    assert _texts(session) == ["b", "c", "a"]


def test_move_reserve_before_itself_is_a_no_op() -> None:
    session, (a, _b) = _reserve_of("a", "b")
    session.move_reserve_before(a, a, now=STAMP)
    assert _texts(session) == ["a", "b"]


def test_move_reserve_before_rejects_an_unknown_item_id() -> None:
    session, (a,) = _reserve_of("a")
    with pytest.raises(KeyError):
        session.move_reserve_before("no-such-id", a, now=STAMP)


def test_move_reserve_before_rejects_an_unknown_target_id() -> None:
    session, (a, _b) = _reserve_of("a", "b")
    with pytest.raises(KeyError):
        session.move_reserve_before(a, "no-such-id", now=STAMP)
    assert _texts(session) == ["a", "b"]


def test_move_reserve_before_works_while_the_day_is_frozen() -> None:
    session, (a, b) = _reserve_of("a", "b")
    session.lock(now=STAMP)
    session.move_reserve_before(b, a, now=STAMP)
    assert _texts(session) == ["b", "a"]


def test_move_reserve_before_keeps_every_item_intact() -> None:
    session, (a, b) = _reserve_of("a", "b")
    before = {item.id: item for item in session.reserve}
    session.move_reserve_before(b, a, now=STAMP)
    assert {item.id: item for item in session.reserve} == before
    assert [item.id for item in session.reserve] == [b, a]
