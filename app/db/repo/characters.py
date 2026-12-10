"""角色表的读写：只做 SQL，校验在上层。"""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime

Columns = tuple[int, str, str, str]


def _row(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "name": row["name"],
        "game": row["game"],
        "created_at": row["created_at"],
        "showcase_id": row["showcase_id"],
    }


def list_all(conn: sqlite3.Connection) -> list[dict]:
    """全部角色，按 id 升序。"""
    rows = conn.execute("SELECT * FROM characters ORDER BY id").fetchall()
    return [_row(r) for r in rows]


def get(conn: sqlite3.Connection, character_id: int) -> dict | None:
    """单个角色，不存在返回 None。"""
    row = conn.execute("SELECT * FROM characters WHERE id = ?", (character_id,)).fetchone()
    return _row(row) if row else None


def insert(conn: sqlite3.Connection, name: str, game: str, showcase_id: str | None = None) -> dict:
    """插入一行，不自己提交；调用方负责事务。"""
    created_at = datetime.now(UTC).isoformat(timespec="seconds")
    cur = conn.execute(
        "INSERT INTO characters (name, game, created_at, showcase_id) VALUES (?, ?, ?, ?)",
        (name, game, created_at, showcase_id),
    )
    new_id = cur.lastrowid or 0
    return {
        "id": int(new_id),
        "name": name,
        "game": game,
        "created_at": created_at,
        "showcase_id": showcase_id,
    }


def create(conn: sqlite3.Connection, name: str, game: str) -> dict:
    """插入一行并提交。"""
    with conn:
        return insert(conn, name, game)


def list_by_name(conn: sqlite3.Connection, game: str, name: str) -> list[dict]:
    """按游戏 + 精确名字找角色；重名时返回多行，由调用方决定要不要自动认领。"""
    rows = conn.execute(
        "SELECT * FROM characters WHERE game = ? AND name = ? ORDER BY id", (game, name)
    ).fetchall()
    return [_row(row) for row in rows]


def rename(conn: sqlite3.Connection, character_id: int, name: str) -> None:
    """改名字。"""
    with conn:
        conn.execute("UPDATE characters SET name = ? WHERE id = ?", (name, character_id))


def delete(conn: sqlite3.Connection, character_id: int) -> None:
    """删角色；子表由外键 ON DELETE CASCADE 处理。"""
    with conn:
        conn.execute("DELETE FROM characters WHERE id = ?", (character_id,))


def find_by_showcase(conn: sqlite3.Connection, showcase_id: str) -> dict | None:
    """按展柜来源找角色；用户改过名字也还能对上。"""
    row = conn.execute("SELECT * FROM characters WHERE showcase_id = ?", (showcase_id,)).fetchone()
    return _row(row) if row else None


def set_showcase(conn: sqlite3.Connection, character_id: int, showcase_id: str) -> None:
    """给已有角色补上来源；不自己提交。"""
    conn.execute("UPDATE characters SET showcase_id = ? WHERE id = ?", (showcase_id, character_id))
