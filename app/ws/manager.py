from fastapi import WebSocket


class ConnectionManager:
    def __init__(self) -> None:
        # room code -> {player_id -> websocket}
        self._rooms: dict[str, dict[str, WebSocket]] = {}

    def register(self, code: str, player_id: str, ws: WebSocket) -> None:
        self._rooms.setdefault(code, {})[player_id] = ws

    def unregister(self, code: str, player_id: str, ws: WebSocket) -> bool:
        """Return True if this was the player's current connection (they are now offline)."""
        sockets = self._rooms.get(code, {})
        if sockets.get(player_id) is not ws:
            return False  # a newer connection replaced this one
        del sockets[player_id]
        if not sockets:
            self._rooms.pop(code, None)
        return True

    async def broadcast(self, code: str, message: dict) -> None:
        for ws in list(self._rooms.get(code, {}).values()):
            try:
                await ws.send_json(message)
            except Exception:
                pass  # a dead socket is cleaned up by its own disconnect handler


manager = ConnectionManager()