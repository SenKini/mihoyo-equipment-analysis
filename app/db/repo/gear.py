"""装备表的读写：一件装备就是一行，一个角色同一部位只有一件。"""

from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime

Columns = tuple[str, ...]
_COLUMNS: Columns = ("slot_id", "set_code", "main_stat_id", "substats")


def _row(row: sqlite3.Row) -> dict:
    return {
        "slot_id": row["slot_id"],
        "set_code": row["set_code"],
        "main_stat_id": row["main_stat_id"],
        "substats": json.loads(row["substats"]),
        "updated_at": row["updated_at"],
    }


def list_for(conn: sqlite3.Connection, character_id: int) -> list[dict]:
    rows = conn.execute(
        "SELECT * FROM gear WHERE character_id = ? ORDER BY id",
        (character_id,),
    ).fetchall()
    return [_row(r) for r in rows]


def get(conn: sqlite3.Connection, character_id: int, slot_id: str) -> dict | None:
    row = conn.execute(
        "SELECT * FROM gear WHERE character_id = ? AND slot_id = ?",
        (character_id, slot_id),
    ).fetchone()
    return _row(row) if row else None


def upsert(
    conn: sqlite3.Connection,
    character_id: int,
    slot_id: str,
    set_code: str,
    main_stat_id: str,
    substats: list[dict],
) -> None:
    """同一部位再录就是覆盖，created_at 保留第一次的。"""
    now = datetime.now(UTC).isoformat(timespec="seconds")
    payload = json.dumps(substats, ensure_ascii=False)
    with conn:
        conn.execute(
            """
            INSERT INTO gear
                (character_id, slot_id, set_code, main_stat_id, substats, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT (character_id, slot_id) DO UPDATE SET
                set_code = excluded.set_code,
                main_stat_id = excluded.main_stat_id,
                substats = excluded.substats,
                updated_at = excluded.updated_at
            """,
            (character_id, slot_id, set_code, main_stat_id, payload, now, now),
        )


def delete(conn: sqlite3.Connection, character_id: int, slot_id: str) -> None:
    with conn:
        conn.execute(
            "DELETE FROM gear WHERE character_id = ? AND slot_id = ?",
            (character_id, slot_id),
        )


def replace_for(conn: sqlite3.Connection, character_id: int, pieces: list[dict]) -> None:
    """整组覆盖：先清空该角色全部装备，再按件写入；不自己提交。"""
    now = datetime.now(UTC).isoformat(timespec="seconds")
    conn.execute("DELETE FROM gear WHERE character_id = ?", (character_id,))
    for piece in pieces:
        conn.execute(
            """
            INSERT INTO gear
                (character_id, slot_id, set_code, main_stat_id, substats, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                character_id,
                piece["slot_id"],
                piece["set_code"],
                piece["main_stat_id"],
                json.dumps(piece["substats"], ensure_ascii=False),
                now,
                now,
            ),
        )
