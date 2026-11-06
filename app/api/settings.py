"""设置：默认目标线与每日体力。"""

from __future__ import annotations

import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.api.deps import get_conn
from app.db.repo import settings as repo

router = APIRouter(tags=["settings"])
Conn = Annotated[sqlite3.Connection, Depends(get_conn)]


class SettingsIn(BaseModel):
    default_target: int = Field(ge=1, le=60)
    daily_stamina: int = Field(ge=0, le=10000)


@router.get("/settings")
def read_settings(conn: Conn) -> dict:
    values = repo.all_settings(conn)
    return {
        "default_target": int(values["default_target"]),
        "daily_stamina": int(values["daily_stamina"]),
    }


@router.put("/settings")
def write_settings(payload: SettingsIn, conn: Conn) -> dict:
    repo.set_many(
        conn,
        {
            "default_target": str(payload.default_target),
            "daily_stamina": str(payload.daily_stamina),
        },
    )
    return read_settings(conn)
