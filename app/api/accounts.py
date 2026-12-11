"""账号接口：同一游戏下按 UID 记多个账号，导入页直接选账号读展柜。"""

from __future__ import annotations

import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from app.api.deps import GAME_PATTERN, get_conn
from app.service import accounts as service

router = APIRouter(tags=["accounts"])
Conn = Annotated[sqlite3.Connection, Depends(get_conn)]


class AccountIn(BaseModel):
    game: str = Field(default="genshin", pattern=GAME_PATTERN)
    name: str = Field(min_length=1, max_length=20)
    # 位数按游戏定（原神/星铁 9 位、绝区零 8 位），这里只挡明显不对的
    uid: str = Field(pattern=r"^\d{8,9}$")


class AccountPatch(BaseModel):
    name: str = Field(min_length=1, max_length=20)


@router.get("/accounts")
def list_accounts(
    conn: Conn, game: str | None = Query(default=None, pattern=GAME_PATTERN)
) -> dict:
    return {"items": service.list_all(conn, game)}


@router.post("/accounts", status_code=201)
def create_account(payload: AccountIn, conn: Conn) -> dict:
    return service.create(conn, payload.game, payload.name, payload.uid)


@router.patch("/accounts/{account_id}")
def rename_account(account_id: int, payload: AccountPatch, conn: Conn) -> dict:
    return service.rename(conn, account_id, payload.name)


@router.delete("/accounts/{account_id}", status_code=204)
def delete_account(account_id: int, conn: Conn) -> None:
    service.remove(conn, account_id)
