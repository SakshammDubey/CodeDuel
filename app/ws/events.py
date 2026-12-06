from app.services import rooms
from app.ws.manager import manager


async def push_state(code: str, room: rooms.Room) -> None:
    snapshot = rooms.to_out(room).model_dump(mode="json")
    await manager.broadcast(code, {"type": "room_state", "room": snapshot})