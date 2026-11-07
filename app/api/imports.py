"""展柜导入：预览只读，写入在后续切片。"""

from __future__ import annotations

import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse

from app.api.deps import GAME_PATTERN, get_conn
from app.service import import_preview as preview_service
from app.service.errors import ShowcaseError

router = APIRouter(tags=["import"])
Conn = Annotated[sqlite3.Connection, Depends(get_conn)]


@router.get("/import/showcase", response_model=None)
def showcase(
    conn: Conn,
    game: str = Query(default="genshin", pattern=GAME_PATTERN),
    uid: str = Query(pattern=r"^\d{9}$"),
) -> dict | JSONResponse:
    try:
        return preview_service.preview(conn, game, uid)
    except ShowcaseError as exc:
        return JSONResponse({"code": exc.code, "detail": str(exc)}, status_code=502)
