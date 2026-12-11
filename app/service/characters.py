"""角色业务规则：名字校验、存在性、账号归属、DTO 组装。"""

from __future__ import annotations

import sqlite3
from typing import Any

from app.db.repo import characters as repo
from app.db.repo import configs as configs_repo
from app.service import accounts as accounts_service
from app.service.errors import CharacterNotFoundError, InvalidInputError


def clean_name(name: str) -> str:
    cleaned = name.strip()
    if not cleaned:
        raise InvalidInputError("角色名不能为空")
    if len(cleaned) > 20:
        raise InvalidInputError("角色名最多 20 个字")
    return cleaned


def _match_account(row: dict, account: str) -> bool:
    if account == "all":
        return True
    if account == "none":
        return row["account_id"] is None
    return row["account_id"] == int(account)


def list_all(
    conn: sqlite3.Connection, game: str | None = None, account: str = "all"
) -> list[dict]:
    """全部角色，可按游戏与账号过滤（account：all / none / 账号 id）。"""
    rows = repo.list_all(conn)
    if game:
        rows = [row for row in rows if row["game"] == game]
    return [row for row in rows if _match_account(row, account)]


def get(conn: sqlite3.Connection, character_id: int) -> dict:
    row = repo.get(conn, character_id)
    if row is None:
        raise CharacterNotFoundError("角色不存在")
    return row


def create(
    conn: sqlite3.Connection, name: str, game: str, account_id: int | None = None
) -> dict:
    """建角色：存名字、所属游戏与账号，并建一份空配置（主词条、期望词条都等用户填）。"""
    if account_id is not None:
        accounts_service.ensure(conn, account_id, game)
    character = repo.create(conn, clean_name(name), game, account_id)
    configs_repo.upsert(conn, int(character["id"]), {}, [], [])
    return character


def update(conn: sqlite3.Connection, character_id: int, payload: dict[str, Any]) -> dict:
    """改名字 / 改归属账号；没传的字段不动，account_id 传 null 表示挪到未归属。

    先校验完再一起提交，不要只改了一半。
    """
    character = get(conn, character_id)
    name: str | None = None
    if "name" in payload:
        if payload["name"] is None:
            raise InvalidInputError("角色名不能为空")
        name = clean_name(str(payload["name"]))
    move = "account_id" in payload
    account_id: int | None = None
    if move and payload["account_id"] is not None:
        account_id = int(payload["account_id"])
        accounts_service.ensure(conn, account_id, character["game"])
    with conn:
        if name is not None:
            repo.rename(conn, character_id, name)
        if move:
            repo.set_account(conn, character_id, account_id)
    return get(conn, character_id)


def rename(conn: sqlite3.Connection, character_id: int, name: str) -> dict:
    """改名，返回更新后的角色。"""
    return update(conn, character_id, {"name": name})


def remove(conn: sqlite3.Connection, character_id: int) -> None:
    """删角色，连带装备与配置由外键级联处理。"""
    get(conn, character_id)
    repo.delete(conn, character_id)
