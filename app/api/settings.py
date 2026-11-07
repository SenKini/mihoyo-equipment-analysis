"""设置：目标线天数与每日体力。"""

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
    target_days: int = Field(ge=1, le=365)
    daily_stamina: int = Field(ge=1, le=10000)


@router.get("/settings")
def read_settings(conn: Conn) -> dict:
    values = repo.all_settings(conn)
    return {
        "target_days": int(values["target_days"]),
        "daily_stamina": int(values["daily_stamina"]),
    }


@router.put("/settings")
def write_settings(payload: SettingsIn, conn: Conn) -> dict:
    repo.set_many(
        conn,
        {
            "target_days": str(payload.target_days),
            "daily_stamina": str(payload.daily_stamina),
        },
    )
    return read_settings(conn)
