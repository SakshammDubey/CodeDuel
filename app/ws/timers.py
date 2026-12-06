import asyncio
from datetime import datetime, timezone

from app.services import rooms
from app.ws.events import push_state

# Keeping a reference stops the task from being garbage-collected mid-sleep
_tasks: dict[str, asyncio.Task] = {}


def _seconds_until(moment: datetime) -> float:
    return max(0.0, (moment - datetime.now(timezone.utc)).total_seconds())


async def _run_match(code: str, starts_at: datetime, ends_at: datetime) -> None:
    try:
        await asyncio.sleep(_seconds_until(starts_at))
        room = rooms.begin_match(code)
        if room is None:
            return
        await push_state(code, room)

        await asyncio.sleep(_seconds_until(ends_at))
        room = rooms.finish_match(code, "time_up")
        if room is not None:
            await push_state(code, room)
    finally:
        # only remove our own entry, not a newer task for the same room
        if _tasks.get(code) is asyncio.current_task():
            del _tasks[code]


def start_match_timer(room: rooms.Room) -> None:
    task = asyncio.create_task(_run_match(room.code, room.starts_at, room.ends_at))
    _tasks[room.code] = task


async def cancel_countdown(code: str) -> rooms.Room | None:
    """Cancel only if the room is still counting down; never kills a running match."""
    room = rooms.cancel_countdown(code)
    if room is not None:
        task = _tasks.pop(code, None)
        if task:
            task.cancel()
    return room