"""角色接口：增删改查 + 一屏取全（装备、配置、盘点）。"""

from __future__ import annotations

import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from app.api.deps import GAME_PATTERN, get_conn
from app.data.loader import load_game
from app.db.repo import settings as settings_repo
from app.service import analysis as analysis_service
from app.service import characters as service
from app.service import configs as configs_service
from app.service import gear as gear_service

router = APIRouter(tags=["characters"])
Conn = Annotated[sqlite3.Connection, Depends(get_conn)]


class CharacterIn(BaseModel):
    name: str = Field(min_length=1, max_length=20)
    game: str = Field(default="genshin", pattern=GAME_PATTERN)
    account_id: int | None = Field(default=None, ge=1)


class CharacterPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=20)
    # 传 null（而不是不传）表示挪到未归属
    account_id: int | None = Field(default=None, ge=1)


@router.get("/characters")
def list_characters(
    conn: Conn, game: str | None = Query(default=None, pattern=GAME_PATTERN)
) -> dict:
    return {"items": service.list_all(conn, game)}


@router.post("/characters", status_code=201)
def create_character(payload: CharacterIn, conn: Conn) -> dict:
    return service.create(conn, payload.name, payload.game, payload.account_id)


@router.patch("/characters/{character_id}")
def update_character(character_id: int, payload: CharacterPatch, conn: Conn) -> dict:
    return service.update(conn, character_id, payload.model_dump(exclude_unset=True))


@router.delete("/characters/{character_id}", status_code=204)
def delete_character(character_id: int, conn: Conn) -> None:
    service.remove(conn, character_id)


@router.get("/characters/{character_id}/detail")
def character_detail(character_id: int, conn: Conn) -> dict:
    character = gear_service.ensure_character(conn, character_id)
    game = load_game(character["game"])
    gear_rows = gear_service.list_for(conn, character)
    config = configs_service.get(conn, character_id)
    values = settings_repo.all_settings(conn)
    runs = analysis_service.budget_runs(
        game, int(values["target_days"]), int(values["daily_stamina"])
    )
    return {
        "character": character,
        "game": {"game": game.game, "label": game.label},
        "gear": gear_rows,
        "config": config,
        "analysis": analysis_service.analyse(game, gear_rows, config, runs),
    }
