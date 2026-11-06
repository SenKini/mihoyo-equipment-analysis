"""SQLite 结构定义与迁移。"""

from __future__ import annotations

import sqlite3

SCHEMA_VERSION = 1

_STATEMENTS = (
    """
    CREATE TABLE IF NOT EXISTS characters (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      name TEXT NOT NULL,
      game TEXT NOT NULL DEFAULT 'genshin',
      created_at TEXT NOT NULL
    )
    """,
)


def migrate(conn: sqlite3.Connection) -> None:
    """按 user_version 递增建表；当前只有 v1。"""
    current = conn.execute("PRAGMA user_version").fetchone()[0]
    if current >= SCHEMA_VERSION:
        return
    with conn:
        for statement in _STATEMENTS:
            conn.execute(statement)
        conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
