from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_player
from app.core.security import create_access_token
from app.db import get_db
from app.models.player import Player
from app.schemas.player import GuestCreate, GuestSession, PlayerOut

router = APIRouter(prefix="/players", tags=["players"])


@router.post("/guest", response_model=GuestSession)
def create_guest(body: GuestCreate, db: Session = Depends(get_db)):
    player = Player(nickname=body.nickname)
    db.add(player)
    db.commit()
    db.refresh(player)
    return GuestSession(
        player_id=player.id,
        nickname=player.nickname,
        token=create_access_token(player.id),
    )


@router.get("/me", response_model=PlayerOut)
def read_me(player: Player = Depends(get_current_player)):
    return PlayerOut(id=player.id, nickname=player.nickname)