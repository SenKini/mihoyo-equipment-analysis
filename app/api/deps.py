"""路由公共依赖：每个请求一条 SQLite 连接。"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator

from fastapi import Request

from app.db.connect import connect


def get_conn(request: Request) -> Iterator[sqlite3.Connection]:
    """按请求取连接；连接的生命周期与请求一致。"""
    conn = connect(request.app.state.db_path)
    try:
        yield conn
    finally:
        conn.close()
