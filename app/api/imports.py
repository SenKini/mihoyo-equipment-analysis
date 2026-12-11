"""展柜导入：预览只读，写入在后续切片。"""

from __future__ import annotations

import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.api.deps import GAME_PATTERN, get_conn
from app.service import import_preview as preview_service
from app.service import import_write
from app.service.errors import ShowcaseError

router = APIRouter(tags=["import"])
Conn = Annotated[sqlite3.Connection, Depends(get_conn)]


class SubstatIn(BaseModel):
    id: str
    value: float
    rolls: int | None = Field(default=None, ge=1, le=6)


class PieceIn(BaseModel):
    slot_id: str
    set_code: str
    main_stat_id: str
    substats: list[SubstatIn] = Field(default_factory=list)


class ImportCharacterIn(BaseModel):
    external_id: str = Field(min_length=1)
    # 展柜不给名字时留空，落库用占位名；名字不参与认人
    name: str = ""
    # 用户在预览页点名的已有角色：有值时整组覆盖它
    character_id: int | None = None
    pieces: list[PieceIn]


class ImportIn(BaseModel):
    game: str = Field(default="genshin", pattern=GAME_PATTERN)
    uid: str = Field(pattern=r"^\d{8,9}$")
    # 选了账号就把导入的角色挂到它下面，并只在它范围内认人
    account_id: int | None = Field(default=None, ge=1)
    characters: list[ImportCharacterIn] = Field(min_length=1)


@router.get("/import/showcase", response_model=None)
def showcase(
    conn: Conn,
    game: str = Query(default="genshin", pattern=GAME_PATTERN),
    uid: str = Query(pattern=r"^\d{8,9}$"),
    account_id: int | None = Query(default=None, ge=1),
) -> dict | JSONResponse:
    try:
        return preview_service.preview(conn, game, uid, account_id)
    except ShowcaseError as exc:
        return JSONResponse({"code": exc.code, "detail": str(exc)}, status_code=502)


@router.post("/import")
def import_showcase(payload: ImportIn, conn: Conn) -> dict:
    items = [item.model_dump() for item in payload.characters]
    return import_write.write(conn, payload.game, payload.uid, items, payload.account_id)
