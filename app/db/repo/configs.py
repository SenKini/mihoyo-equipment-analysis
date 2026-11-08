"""角色配置：各部位主词条与期望词条清单。目标线不存库，每次现算。"""

from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime


def _row(row: sqlite3.Row) -> dict:
    return {
        "character_id": row["character_id"],
        "mains": json.loads(row["mains"]),
        "counted": json.loads(row["counted"]),
        # 沿用 v4 的 sets 列存整体件数列表（如 [4, 2]），列名不改以免迁移。
        "composition": json.loads(row["sets"]),
        "updated_at": row["updated_at"],
    }


def get(conn: sqlite3.Connection, character_id: int) -> dict | None:
    row = conn.execute("SELECT * FROM configs WHERE character_id = ?", (character_id,)).fetchone()
    return _row(row) if row else None


def upsert(
    conn: sqlite3.Connection,
    character_id: int,
    mains: dict[str, str],
    counted: list[str],
    composition: tuple[int, ...] | list[int],
) -> None:
    now = datetime.now(UTC).isoformat(timespec="seconds")
    with conn:
        conn.execute(
            """
            INSERT INTO configs (character_id, mains, counted, sets, updated_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT (character_id) DO UPDATE SET
                mains = excluded.mains,
                counted = excluded.counted,
                sets = excluded.sets,
                updated_at = excluded.updated_at
            """,
            (
                character_id,
                json.dumps(mains, ensure_ascii=False),
                json.dumps(counted, ensure_ascii=False),
                json.dumps(list(composition), ensure_ascii=False),
                now,
            ),
        )
