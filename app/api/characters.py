"""角色路由：列表 / 新建 / 改名 / 删除。"""

from __future__ import annotations

import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.api.deps import get_conn
from app.service import characters as service

router = APIRouter(prefix="/characters", tags=["characters"])

Conn = Annotated[sqlite3.Connection, Depends(get_conn)]


class CharacterIn(BaseModel):
    """新建 / 改名入参。"""

    name: str = Field(min_length=1, max_length=20)
    game: str = Field(default="genshin", pattern="^(genshin|hsr|zzz)$")


@router.get("")
def list_characters(conn: Conn) -> list[dict]:
    """全部角色，按创建顺序。"""
    return service.list_all(conn)


@router.post("", status_code=201)
def create_character(body: CharacterIn, conn: Conn) -> dict:
    """建一个空角色：名字是自由输入，不校验名单。"""
    return service.create(conn, body.name, body.game)


@router.patch("/{character_id}")
def rename_character(character_id: int, body: CharacterIn, conn: Conn) -> dict:
    """改名；游戏不可改。"""
    return service.rename(conn, character_id, body.name)


@router.delete("/{character_id}", status_code=204)
def delete_character(character_id: int, conn: Conn) -> None:
    """删角色，级联删配置与装备（同一事务）。"""
    service.remove(conn, character_id)
