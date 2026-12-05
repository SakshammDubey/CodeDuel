import secrets
import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.schemas.room import Language, RoomSettings

# No 0/O or 1/I/L: easier to read aloud and type
CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
CODE_LENGTH = 6
MAX_PLAYERS = 2


class RoomError(Exception):
    """Base class for room rule violations."""


class RoomNotFound(RoomError):
    pass


class RoomFull(RoomError):
    pass


class NotAMember(RoomError):
    pass


@dataclass
class Member:
    player_id: str
    nickname: str
    language: Language
    ready: bool = False


@dataclass
class Room:
    code: str
    host_id: str
    settings: RoomSettings
    status: str = "waiting"  # waiting -> lobby (2 players) -> later: countdown, active, finished
    members: dict[str, Member] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


_rooms: dict[str, Room] = {}
_lock = threading.Lock()


def _new_code() -> str:
    while True:
        code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))
        if code not in _rooms:
            return code


def create_room(host_id: str, nickname: str, settings: RoomSettings, language: Language) -> Room:
    with _lock:
        room = Room(code=_new_code(), host_id=host_id, settings=settings)
        room.members[host_id] = Member(host_id, nickname, language)
        _rooms[room.code] = room
        return room


def join_room(code: str, player_id: str, nickname: str, language: Language) -> Room:
    with _lock:
        room = _rooms.get(code.upper())
        if room is None:
            raise RoomNotFound(code)
        if player_id in room.members:  # refreshed the page or re-clicked: not an error
            return room
        if len(room.members) >= MAX_PLAYERS:
            raise RoomFull(code)
        room.members[player_id] = Member(player_id, nickname, language)
        if len(room.members) == MAX_PLAYERS:
            room.status = "lobby"
        return room


def get_room(code: str, player_id: str) -> Room:
    with _lock:
        room = _rooms.get(code.upper())
        if room is None:
            raise RoomNotFound(code)
        if player_id not in room.members:
            raise NotAMember(code)
        return room