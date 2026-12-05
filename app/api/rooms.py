from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import get_current_player
from app.models.player import Player
from app.schemas.room import JoinRequest, MemberOut, RoomCreate, RoomOut
from app.services import rooms

router = APIRouter(prefix="/rooms", tags=["rooms"])


def to_out(room: rooms.Room) -> RoomOut:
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
                is_host=(m.player_id == room.host_id),
            )
            for m in room.members.values()
        ],
    )


@router.post("", response_model=RoomOut, status_code=status.HTTP_201_CREATED)
def create_room(body: RoomCreate, player: Player = Depends(get_current_player)):
    room = rooms.create_room(player.id, player.nickname, body.settings, body.language)
    return to_out(room)


@router.post("/{code}/join", response_model=RoomOut)
def join_room(code: str, body: JoinRequest, player: Player = Depends(get_current_player)):
    try:
        room = rooms.join_room(code, player.id, player.nickname, body.language)
    except rooms.RoomNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Room not found")
    except rooms.RoomFull:
        raise HTTPException(status.HTTP_409_CONFLICT, "Room is full")
    return to_out(room)


@router.get("/{code}", response_model=RoomOut)
def read_room(code: str, player: Player = Depends(get_current_player)):
    try:
        room = rooms.get_room(code, player.id)
    except rooms.RoomNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Room not found")
    except rooms.NotAMember:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You are not in this room")
    return to_out(room)