import secrets
import threading

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from app.schemas.room import Language, RoomSettings
from app.schemas.room import Language, MemberOut, RoomOut, RoomSettings
from app.core.config import settings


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
    status: str = "waiting"  # waiting -> lobby -> countdown -> active -> finished
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    end_reason: str | None = None
    members: dict[str, Member] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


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
        if player_id in room.members: 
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
            member.ready = False  
        return room


def set_ready(code: str, player_id: str, ready: bool) -> Room:
    with _lock:
        room, member = _member(code, player_id)
        if room.status in ("waiting", "lobby", "countdown"):
            member.ready = ready
        return room


def to_out(room: Room) -> RoomOut:
    return RoomOut(
        code=room.code,
        status=room.status,
        settings=room.settings,
        starts_at=room.starts_at,
        ends_at=room.ends_at,
        end_reason=room.end_reason,
        server_time=datetime.now(timezone.utc),
        members=[
            MemberOut(
                player_id=m.player_id,
                nickname=m.nickname,
                language=m.language,
                ready=m.ready,
                connected=m.connected,
                is_host=(m.player_id == room.host_id),
            )
            for m in list(room.members.values())  
        ],
    )


COUNTDOWN_SECONDS = 3


def try_start_countdown(code: str) -> Room | None:
    """Begin the countdown if both players are connected and ready."""
    with _lock:
        room = _rooms.get(code.upper())
        if room is None or room.status != "lobby":
            return None
        everyone_ready = len(room.members) == MAX_PLAYERS and all(
            m.ready and m.connected for m in room.members.values()
        )
        if not everyone_ready:
            return None
        if settings.match_seconds_override:
            duration = timedelta(seconds=settings.match_seconds_override)
        else:
            duration = timedelta(minutes=room.settings.duration_minutes)
        room.status = "countdown"
        room.starts_at = datetime.now(timezone.utc) + timedelta(seconds=COUNTDOWN_SECONDS)
        room.ends_at = room.starts_at + duration
        return room


def cancel_countdown(code: str) -> Room | None:
    with _lock:
        room = _rooms.get(code.upper())
        if room is None or room.status != "countdown":
            return None
        room.status = "lobby"
        room.starts_at = None
        room.ends_at = None
        return room


def begin_match(code: str) -> Room | None:
    with _lock:
        room = _rooms.get(code.upper())
        if room is None or room.status != "countdown":
            return None
        room.status = "active"
        return room


def finish_match(code: str, reason: str) -> Room | None:
    with _lock:
        room = _rooms.get(code.upper())
        if room is None or room.status != "active":
            return None
        room.status = "finished"
        room.end_reason = reason
        return room