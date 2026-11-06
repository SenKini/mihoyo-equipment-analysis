"""SQLite 连接：WAL、外键、按需建库。"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from app.db.schema import migrate
from app.paths import db_path, ensure_writable_dirs


def connect(path: Path | None = None) -> sqlite3.Connection:
    """打开连接并保证结构就绪。默认路径走 app/paths.py。"""
    target = path
    if target is None:
        ensure_writable_dirs()
        target = db_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(target, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA foreign_keys = ON")
    migrate(conn)
    return conn
