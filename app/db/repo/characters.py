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
    }


def list_all(conn: sqlite3.Connection) -> list[dict]:
    """全部角色，按 id 升序。"""
    rows = conn.execute("SELECT * FROM characters ORDER BY id").fetchall()
    return [_row(r) for r in rows]


def get(conn: sqlite3.Connection, character_id: int) -> dict | None:
    """单个角色，不存在返回 None。"""
    row = conn.execute("SELECT * FROM characters WHERE id = ?", (character_id,)).fetchone()
    return _row(row) if row else None


def create(conn: sqlite3.Connection, name: str, game: str) -> dict:
    """插入一行并返回它。"""
    created_at = datetime.now(UTC).isoformat(timespec="seconds")
    with conn:
        cur = conn.execute(
            "INSERT INTO characters (name, game, created_at) VALUES (?, ?, ?)",
            (name, game, created_at),
        )
    new_id = cur.lastrowid or 0
    return {"id": int(new_id), "name": name, "game": game, "created_at": created_at}


def rename(conn: sqlite3.Connection, character_id: int, name: str) -> None:
    """改名字。"""
    with conn:
        conn.execute("UPDATE characters SET name = ? WHERE id = ?", (name, character_id))


def delete(conn: sqlite3.Connection, character_id: int) -> None:
    """删角色；子表由外键 ON DELETE CASCADE 处理。"""
    with conn:
        conn.execute("DELETE FROM characters WHERE id = ?", (character_id,))
