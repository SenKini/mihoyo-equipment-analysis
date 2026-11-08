"""角色配置写入口。"""

from __future__ import annotations

import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.api.deps import get_conn
from app.data.loader import load_game
from app.service import configs as configs_service
from app.service import gear as gear_service

router = APIRouter(tags=["config"])
Conn = Annotated[sqlite3.Connection, Depends(get_conn)]


class ConfigIn(BaseModel):
    mains: dict[str, str] = Field(default_factory=dict)
    counted: list[str] = Field(default_factory=list)
    composition: list[int] = Field(default_factory=list)


@router.put("/characters/{character_id}/config")
def save_config(character_id: int, payload: ConfigIn, conn: Conn) -> dict:
    character = gear_service.ensure_character(conn, character_id)
    game = load_game(character["game"])
    saved = configs_service.save(
        conn, game, character_id, payload.mains, payload.counted, payload.composition
    )
    return {"config": saved}
