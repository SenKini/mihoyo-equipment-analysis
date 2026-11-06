"""SQLite 连接：WAL、外键、按需建库。

结构只在启动时迁移一次（init_db）。每个请求只开连接、不建表——否则并发首屏会
两个请求同时切 journal_mode / 建表，SQLite 直接报 database is locked。
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from app.db.schema import migrate
from app.paths import db_path, ensure_writable_dirs

BUSY_TIMEOUT_MS = 5000


def _resolve(path: Path | None) -> Path:
    if path is not None:
        return path
    ensure_writable_dirs()
    return db_path()


def open_db(path: Path | None = None) -> sqlite3.Connection:
    """打开一个连接；外键与忙等待都开，结构假定已由 init_db 建好。"""
    target = _resolve(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(target, check_same_thread=False, timeout=BUSY_TIMEOUT_MS / 1000)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute(f"PRAGMA busy_timeout = {BUSY_TIMEOUT_MS}")
    return conn


def init_db(path: Path | None = None) -> Path:
    """切 WAL 并升到当前 schema；重复调用无副作用。返回库文件路径。"""
    target = _resolve(path)
    conn = open_db(target)
    try:
        conn.execute("PRAGMA journal_mode = WAL")
        migrate(conn)
    finally:
        conn.close()
    return target
