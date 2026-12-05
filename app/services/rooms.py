import secrets
import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone

from app.schemas.room import Language, RoomSettings
from app.schemas.room import Language, MemberOut, RoomOut, RoomSettings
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
    connected: bool = False


@dataclass
class Room:
    code: str
    host_id: str
    settings: RoomSettings
    # waiting -> lobby (2 players) -> later: countdown, active, finished
    status: str = "waiting"
    members: dict[str, Member] = field(default_factory=dict)
    created_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc))


_rooms: dict[str, Room] = {}
_lock = threading.Lock()


def _new_code() -> str:
    while True:
        code = "".join(secrets.choice(CODE_ALPHABET)
                       for _ in range(CODE_LENGTH))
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

def _member(code: str, player_id: str) -> tuple[Room, Member]:
    """Caller must hold the lock."""
    room = _rooms.get(code.upper())
    if room is None:
        raise RoomNotFound(code)
    member = room.members.get(player_id)
    if member is None:
        raise NotAMember(code)
    return room, member


def set_connected(code: str, player_id: str, connected: bool) -> Room:
    with _lock:
        room, member = _member(code, player_id)
        member.connected = connected
        if not connected:
            member.ready = False  # leaving the lobby cancels your Ready
        return room


def set_ready(code: str, player_id: str, ready: bool) -> Room:
    with _lock:
        room, member = _member(code, player_id)
        member.ready = ready
        return room


def to_out(room: Room) -> RoomOut:
    return RoomOut(
        code=room.code,
        status=room.status,
        settings=room.settings,
        members=[
            MemberOut(
                player_id=m.player_id,
                nickname=m.nickname,
                language=m.language,
                ready=m.ready,
                connected=m.connected,
                is_host=(m.player_id == room.host_id),
            )
            for m in list(room.members.values())  # copy: another thread may be joining
        ],
    )