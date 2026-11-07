"""装备录入：写入、删除、以及录入时的旧新对比预览。"""

from __future__ import annotations

import sqlite3
from typing import Annotated, cast

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.api.deps import get_conn
from app.core.rolls import read_rolls
from app.core.score import score_from_rolls
from app.data.loader import load_game
from app.service import analysis as analysis_service
from app.service import configs as configs_service
from app.service import gear as gear_service

router = APIRouter(tags=["gear"])
Conn = Annotated[sqlite3.Connection, Depends(get_conn)]

SET_CODES = "^(A|B|C|free)$"


class SubstatIn(BaseModel):
    id: str = Field(min_length=1, max_length=32)
    value: float = Field(ge=0)
    rolls: int | None = Field(default=None, ge=1, le=6)


class GearIn(BaseModel):
    set_code: str = Field(pattern=SET_CODES)
    main_stat_id: str = Field(min_length=1, max_length=32)
    substats: list[SubstatIn] = Field(default_factory=list)


@router.put("/characters/{character_id}/gear/{slot_id}")
def upsert_gear(character_id: int, slot_id: str, payload: GearIn, conn: Conn) -> dict:
    character = gear_service.ensure_character(conn, character_id)
    game = load_game(character["game"])
    saved = gear_service.upsert(
        conn,
        game,
        character,
        slot_id,
        payload.set_code,
        payload.main_stat_id,
        [item.model_dump() for item in payload.substats],
    )
    return {"gear": saved}


@router.delete("/characters/{character_id}/gear/{slot_id}", status_code=204)
def delete_gear(character_id: int, slot_id: str, conn: Conn) -> None:
    character = gear_service.ensure_character(conn, character_id)
    gear_service.remove(conn, character, slot_id)


@router.post("/characters/{character_id}/preview")
def preview(character_id: int, slot_id: str, payload: GearIn, conn: Conn) -> dict:
    """把候选副词条读成档数，并和这个部位现有装备比一比。"""
    character = gear_service.ensure_character(conn, character_id)
    game = load_game(character["game"])
    substats = [item.model_dump() for item in payload.substats]
    gear_service.validate(game, slot_id, payload.set_code, payload.main_stat_id, substats)
    config = configs_service.get(conn, character_id)
    counted = tuple((config or {}).get("counted") or analysis_service.default_counted(game))
    rows = []
    total = 0
    for item in payload.substats:
        stat = game.substat(item.id)
        reading = read_rolls(stat, item.value, game.max_rolls, item.rolls)
        included = stat.id in counted
        if included:
            total += reading.rolls
        rows.append(
            {
                "id": stat.id,
                "label": stat.label,
                "value": item.value,
                "rolls": reading.rolls,
                "exact": reading.exact,
                "candidates": list(reading.candidates),
                "nearest": reading.nearest,
                "guessed": reading.guessed,
                "counted": included,
            }
        )
    gear_rows = gear_service.list_for(conn, character)
    existing = next((row for row in gear_rows if row["slot_id"] == slot_id), None)
    existing_total = (
        None
        if existing is None
        else analysis_service.counted_total(game, cast(list[dict], existing["substats"]), counted)
    )
    return {
        "slot_id": slot_id,
        "counted": list(counted),
        "total": total,
        "score": score_from_rolls(total),
        "substats": rows,
        "existing_total": existing_total,
        "delta": None if existing_total is None else total - existing_total,
        "has_existing": existing is not None,
    }
