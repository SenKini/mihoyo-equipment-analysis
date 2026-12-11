"""账号表的读写：只做 SQL，UID 规则与重名在上层判。"""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime

_SELECT = """
    SELECT a.*,
           (SELECT COUNT(*) FROM characters c WHERE c.account_id = a.id) AS character_count
    FROM accounts a
"""


def _row(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "game": row["game"],
        "name": row["name"],
        "uid": row["uid"],
        "created_at": row["created_at"],
        "character_count": row["character_count"],
    }


def list_all(conn: sqlite3.Connection, game: str | None = None) -> list[dict]:
    """全部账号（可按游戏过滤），按 id 升序，带角色数。"""
    sql = _SELECT
    args: tuple[str, ...] = ()
    if game:
        sql += " WHERE a.game = ?"
        args = (game,)
    sql += " ORDER BY a.id"
    return [_row(row) for row in conn.execute(sql, args).fetchall()]


def get(conn: sqlite3.Connection, account_id: int) -> dict | None:
    row = conn.execute(_SELECT + " WHERE a.id = ?", (account_id,)).fetchone()
    return _row(row) if row else None


def find_by_uid(conn: sqlite3.Connection, game: str, uid: str) -> dict | None:
    row = conn.execute(_SELECT + " WHERE a.game = ? AND a.uid = ?", (game, uid)).fetchone()
    return _row(row) if row else None


def insert(conn: sqlite3.Connection, game: str, name: str, uid: str) -> dict:
    """插入一行并提交。"""
    created_at = datetime.now(UTC).isoformat(timespec="seconds")
    with conn:
        cur = conn.execute(
            "INSERT INTO accounts (game, name, uid, created_at) VALUES (?, ?, ?, ?)",
            (game, name, uid, created_at),
        )
    created = get(conn, int(cur.lastrowid or 0))
    assert created is not None
    return created


def rename(conn: sqlite3.Connection, account_id: int, name: str) -> None:
    with conn:
        conn.execute("UPDATE accounts SET name = ? WHERE id = ?", (name, account_id))


def delete(conn: sqlite3.Connection, account_id: int) -> None:
    """删账号；角色由外键 ON DELETE SET NULL 留在库里，变成未归属。"""
    with conn:
        conn.execute("DELETE FROM accounts WHERE id = ?", (account_id,))
