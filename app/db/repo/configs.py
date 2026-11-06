"""角色配置：目标线、五部位主词条、期望词条清单。"""

from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime

DEFAULT_TARGET_ROLLS = 22


def _row(row: sqlite3.Row) -> dict:
    return {
        "character_id": row["character_id"],
        "target_rolls": row["target_rolls"],
        "mains": json.loads(row["mains"]),
        "counted": json.loads(row["counted"]),
        "updated_at": row["updated_at"],
    }


def get(conn: sqlite3.Connection, character_id: int) -> dict | None:
    row = conn.execute("SELECT * FROM configs WHERE character_id = ?", (character_id,)).fetchone()
    return _row(row) if row else None


def upsert(
    conn: sqlite3.Connection,
    character_id: int,
    target_rolls: int,
    mains: dict[str, str],
    counted: list[str],
) -> None:
    now = datetime.now(UTC).isoformat(timespec="seconds")
    with conn:
        conn.execute(
            """
            INSERT INTO configs (character_id, target_rolls, mains, counted, updated_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT (character_id) DO UPDATE SET
                target_rolls = excluded.target_rolls,
                mains = excluded.mains,
                counted = excluded.counted,
                updated_at = excluded.updated_at
            """,
            (
                character_id,
                target_rolls,
                json.dumps(mains, ensure_ascii=False),
                json.dumps(counted, ensure_ascii=False),
                now,
            ),
        )
