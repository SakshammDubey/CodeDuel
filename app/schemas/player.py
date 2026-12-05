from typing import Annotated

from pydantic import BaseModel, StringConstraints

Nickname = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=20)]


class GuestCreate(BaseModel):
    nickname: Nickname


class GuestSession(BaseModel):
    player_id: str
    nickname: str
    token: str


class PlayerOut(BaseModel):
    id: str
    nickname: str