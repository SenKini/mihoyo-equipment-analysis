"""路由依赖：数据库连接与静态数据。"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from pathlib import Path

from fastapi import Request

from app.data.loader import load_game
from app.data.models import GameData
from app.db.connect import open_db

GAME_PATTERN = "^(genshin|hsr|zzz)$"


def get_conn(request: Request) -> Iterator[sqlite3.Connection]:
    """每个请求一个连接，响应结束就关；结构由启动时的 init_db 保证。"""
    path: Path | None = getattr(request.app.state, "db_path", None)
    conn = open_db(path)
    try:
        yield conn
    finally:
        conn.close()


def get_game(game: str) -> GameData:
    """路径参数 game → 静态数据；未知游戏由 loader 抛 DataError（500）→ 这里转 422。"""
    from app.service.errors import InvalidInputError

    try:
        return load_game(game)
    except Exception as exc:
        raise InvalidInputError(str(exc)) from exc
