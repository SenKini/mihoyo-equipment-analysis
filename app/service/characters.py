"""角色业务规则：名字校验、存在性、DTO 组装。"""

from __future__ import annotations

import sqlite3

from app.db.repo import characters as repo
from app.db.repo import configs as configs_repo
from app.db.repo import settings as settings_repo
from app.service.errors import CharacterNotFoundError, InvalidInputError


def _clean_name(name: str) -> str:
    cleaned = name.strip()
    if not cleaned:
        raise InvalidInputError("角色名不能为空")
    if len(cleaned) > 20:
        raise InvalidInputError("角色名最多 20 个字")
    return cleaned


def list_all(conn: sqlite3.Connection, game: str | None = None) -> list[dict]:
    """全部角色，可按游戏过滤。"""
    rows = repo.list_all(conn)
    if game:
        return [row for row in rows if row["game"] == game]
    return rows


def get(conn: sqlite3.Connection, character_id: int) -> dict:
    row = repo.get(conn, character_id)
    if row is None:
        raise CharacterNotFoundError("角色不存在")
    return row


def create(conn: sqlite3.Connection, name: str, game: str) -> dict:
    """建角色：存名字与所属游戏，并把当前默认目标线固化进该角色的配置。

    这样以后改设置里的默认目标线，不会连带改动已有角色（R-017）。
    """
    character = repo.create(conn, _clean_name(name), game)
    default_target = int(settings_repo.all_settings(conn)["default_target"])
    configs_repo.upsert(conn, int(character["id"]), default_target, {}, [])
    return character


def rename(conn: sqlite3.Connection, character_id: int, name: str) -> dict:
    """改名，返回更新后的角色。"""
    get(conn, character_id)
    repo.rename(conn, character_id, _clean_name(name))
    return get(conn, character_id)


def remove(conn: sqlite3.Connection, character_id: int) -> None:
    """删角色，连带装备与配置由外键级联处理。"""
    get(conn, character_id)
    repo.delete(conn, character_id)
