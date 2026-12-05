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