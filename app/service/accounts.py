"""账号业务规则：同一游戏的多个 UID，名字只是标签，UID 才是身份。"""

from __future__ import annotations

import sqlite3

from app.db.repo import accounts as repo
from app.gateway import enka
from app.gateway.enka import GatewayError
from app.service.errors import AccountNotFoundError, InvalidInputError


def clean_name(name: str) -> str:
    cleaned = str(name or "").strip()
    if not cleaned:
        raise InvalidInputError("账号名不能为空")
    if len(cleaned) > 20:
        raise InvalidInputError("账号名最多 20 个字")
    return cleaned


def clean_uid(game_id: str, uid: str) -> str:
    """UID 位数按游戏定，规则只放在 gateway 里，不在这里再写一份。"""
    try:
        return enka.check_uid(game_id, uid)
    except GatewayError as exc:
        raise InvalidInputError(str(exc)) from exc


def list_all(conn: sqlite3.Connection, game: str | None = None) -> list[dict]:
    return repo.list_all(conn, game)


def get(conn: sqlite3.Connection, account_id: int) -> dict:
    row = repo.get(conn, account_id)
    if row is None:
        raise AccountNotFoundError("账号不存在")
    return row


def ensure(conn: sqlite3.Connection, account_id: int, game_id: str) -> dict:
    """角色/导入要挂到哪个账号上：必须存在，且属于同一个游戏。"""
    row = get(conn, account_id)
    if row["game"] != game_id:
        raise InvalidInputError(f"「{row['name']}」不属于这个游戏")
    return row


def create(conn: sqlite3.Connection, game_id: str, name: str, uid: str) -> dict:
    cleaned_uid = clean_uid(game_id, uid)
    existing = repo.find_by_uid(conn, game_id, cleaned_uid)
    if existing is not None:
        raise InvalidInputError(f"这个 UID 已经记成「{existing['name']}」了")
    return repo.insert(conn, game_id, clean_name(name), cleaned_uid)


def rename(conn: sqlite3.Connection, account_id: int, name: str) -> dict:
    get(conn, account_id)
    repo.rename(conn, account_id, clean_name(name))
    return get(conn, account_id)


def remove(conn: sqlite3.Connection, account_id: int) -> None:
    """删账号不删角色：角色留下来变成未归属，装备与配置都不动。"""
    get(conn, account_id)
    repo.delete(conn, account_id)
