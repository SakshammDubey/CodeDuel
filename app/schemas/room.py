from enum import Enum
from typing import Literal
from pydantic import BaseModel, model_validator
from datetime import datetime



class DuelMode(str, Enum):
    open_arena = "open_arena"
    hardcore = "hardcore"
    sprint = "sprint"


class Difficulty(str, Enum):
    spark = "spark"
    blaze = "blaze"
    inferno = "inferno"
    mixed = "mixed"


class Language(str, Enum):
    python = "python"
    cpp = "cpp"


class Topic(str, Enum):
    random = "random"
    arrays = "arrays"
    strings = "strings"
    recursion = "recursion"
    dp = "dp"
    graphs = "graphs"


class RoastLevel(str, Enum):
    off = "off"
    mild = "mild"
    spicy = "spicy"


class RoomSettings(BaseModel):
    mode: DuelMode
    duration_minutes: Literal[10, 30, 60]
    difficulty: Difficulty = Difficulty.mixed
    topic: Topic = Topic.random
    roast_level: RoastLevel = RoastLevel.mild

    @model_validator(mode="after")
    def check_combination(self):
       
        if self.difficulty == Difficulty.inferno and self.duration_minutes == 10:
            raise ValueError("Inferno is not available for 10-minute duels")
        return self


class RoomCreate(BaseModel):
    settings: RoomSettings
    language: Language


class JoinRequest(BaseModel):
    language: Language


class MemberOut(BaseModel):
    player_id: str
    nickname: str
    language: Language
    ready: bool
    connected: bool
    is_host: bool


class RoomOut(BaseModel):
    code: str
    status: str
    settings: RoomSettings
    members: list[MemberOut]
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    end_reason: str | None = None
    server_time: datetime