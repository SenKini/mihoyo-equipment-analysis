"""角色业务规则：名字校验、存在性、DTO 组装。"""

from __future__ import annotations

import sqlite3

from app.db.repo import characters as repo


class CharacterNotFoundError(LookupError):
    """请求的角色不存在。"""


class InvalidInputError(ValueError):
    """入参不合法。"""


def _clean_name(name: str) -> str:
    cleaned = name.strip()
    if not cleaned:
        raise InvalidInputError("角色名不能为空")
    if len(cleaned) > 20:
        raise InvalidInputError("角色名最多 20 个字")
    return cleaned


def list_all(conn: sqlite3.Connection) -> list[dict]:
    """全部角色。"""
    return repo.list_all(conn)


def create(conn: sqlite3.Connection, name: str, game: str) -> dict:
    """建角色：只存名字与所属游戏。"""
    return repo.create(conn, _clean_name(name), game)


def rename(conn: sqlite3.Connection, character_id: int, name: str) -> dict:
    """改名，返回更新后的角色。"""
    if repo.get(conn, character_id) is None:
        raise CharacterNotFoundError("角色不存在")
    repo.rename(conn, character_id, _clean_name(name))
    updated = repo.get(conn, character_id)
    assert updated is not None
    return updated


def remove(conn: sqlite3.Connection, character_id: int) -> None:
    """删角色，不存在则报错。"""
    if repo.get(conn, character_id) is None:
        raise CharacterNotFoundError("角色不存在")
    repo.delete(conn, character_id)
