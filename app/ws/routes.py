from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.security import decode_access_token
from app.db import SessionLocal
from app.models.player import Player
from app.services import rooms
from app.ws.manager import manager

router = APIRouter()

POLICY_VIOLATION = 1008  


async def push_state(code: str, room: rooms.Room) -> None:
    snapshot = rooms.to_out(room).model_dump(mode="json")
    await manager.broadcast(code, {"type": "room_state", "room": snapshot})


@router.websocket("/ws/rooms/{code}")
async def room_socket(websocket: WebSocket, code: str, token: str = ""):
    code = code.upper()

    # 1. Who is this?
    player_id = decode_access_token(token)
    with SessionLocal() as db:
        player = db.get(Player, player_id) if player_id else None
    if player is None:
        await websocket.close(code=POLICY_VIOLATION)
        return

    # 2. Are they a member of this room?
    try:
        rooms.get_room(code, player.id)
    except rooms.RoomError:
        await websocket.close(code=POLICY_VIOLATION)
        return

    # 3. Connect, then tell everyone in the room
    await websocket.accept()
    manager.register(code, player.id, websocket)
    await push_state(code, rooms.set_connected(code, player.id, True))

    try:
        while True:
            message = await websocket.receive_json()
            kind = message.get("type") if isinstance(message, dict) else None
            if kind == "ready":
                room = rooms.set_ready(code, player.id, bool(message.get("value")))
                await push_state(code, room)
            elif kind == "ping":
                await websocket.send_json({"type": "pong"})
            else:
                await websocket.send_json({"type": "error", "detail": "unknown message type"})
    except WebSocketDisconnect:
        pass
    finally:
        if manager.unregister(code, player.id, websocket):
            try:
                await push_state(code, rooms.set_connected(code, player.id, False))
            except rooms.RoomError:
                pass