from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.security import decode_access_token
from app.db import SessionLocal
from app.models.player import Player
from app.services import rooms
from app.ws.manager import manager
from app.ws import timers
from app.ws.events import push_state

router = APIRouter()

POLICY_VIOLATION = 1008


async def push_state(code: str, room: rooms.Room) -> None:
    snapshot = rooms.to_out(room).model_dump(mode="json")
    await manager.broadcast(code, {"type": "room_state", "room": snapshot})


@router.websocket("/ws/rooms/{code}")
async def room_socket(websocket: WebSocket, code: str, token: str = ""):
    code = code.upper()

    player_id = decode_access_token(token)
    with SessionLocal() as db:
        player = db.get(Player, player_id) if player_id else None
    if player is None:
        await websocket.close(code=POLICY_VIOLATION)
        return

    try:
        rooms.get_room(code, player.id)
    except rooms.RoomError:
        await websocket.close(code=POLICY_VIOLATION)
        return

    await websocket.accept()
    manager.register(code, player.id, websocket)
    await push_state(code, rooms.set_connected(code, player.id, True))

    try:
        while True:
            message = await websocket.receive_json()
            kind = message.get("type") if isinstance(message, dict) else None
            if kind == "ready":
                ready = bool(message.get("value"))
                room = rooms.set_ready(code, player.id, ready)
                if ready:
                    started = rooms.try_start_countdown(code)
                    if started is not None:
                        timers.start_match_timer(started)
                        room = started
                else:
                    room = await timers.cancel_countdown(code) or room
                await push_state(code, room)
    except WebSocketDisconnect:
        pass
    finally:
        if manager.unregister(code, player.id, websocket):
            try:
                room = rooms.set_connected(code, player.id, False)
                room = await timers.cancel_countdown(code) or room
                await push_state(code, room)
            except rooms.RoomError:
                pass
