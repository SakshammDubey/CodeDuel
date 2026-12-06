import pytest
from pydantic import ValidationError

from app.schemas.room import Language, RoomSettings
from app.services import rooms

SETTINGS = RoomSettings(mode="open_arena", duration_minutes=30)


def test_third_player_cannot_join():
    room = rooms.create_room("p1", "Ann", SETTINGS, Language.python)
    rooms.join_room(room.code, "p2", "Ben", Language.cpp)
    with pytest.raises(rooms.RoomFull):
        rooms.join_room(room.code, "p3", "Cal", Language.python)


def test_rejoining_is_not_an_error():
    room = rooms.create_room("p1", "Ann", SETTINGS, Language.python)
    again = rooms.join_room(room.code, "p1", "Ann", Language.python)
    assert len(again.members) == 1


def test_inferno_not_allowed_for_ten_minutes():
    with pytest.raises(ValidationError):
        RoomSettings(mode="sprint", duration_minutes=10, difficulty="inferno")


def _full_lobby():
    room = rooms.create_room("p1", "Ann", SETTINGS, Language.python)
    rooms.join_room(room.code, "p2", "Ben", Language.cpp)
    for pid in ("p1", "p2"):
        rooms.set_connected(room.code, pid, True)
    return room


def test_countdown_starts_only_when_both_ready():
    room = _full_lobby()
    rooms.set_ready(room.code, "p1", True)
    assert rooms.try_start_countdown(room.code) is None
    rooms.set_ready(room.code, "p2", True)
    started = rooms.try_start_countdown(room.code)
    assert started.status == "countdown"
    assert started.ends_at > started.starts_at


def test_unready_cancels_countdown():
    room = _full_lobby()
    for pid in ("p1", "p2"):
        rooms.set_ready(room.code, pid, True)
    rooms.try_start_countdown(room.code)
    rooms.set_ready(room.code, "p2", False)
    assert rooms.cancel_countdown(room.code).status == "lobby"


def test_cancel_cannot_stop_a_running_match():
    room = _full_lobby()
    for pid in ("p1", "p2"):
        rooms.set_ready(room.code, pid, True)
    rooms.try_start_countdown(room.code)
    rooms.begin_match(room.code)
    assert rooms.cancel_countdown(room.code) is None