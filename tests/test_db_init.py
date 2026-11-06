"""首屏并发：新库只迁移一次，两个请求同时进来不许 database is locked。"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from app.api import create_app
from app.db.connect import init_db
from fastapi.testclient import TestClient


def test_init_db_is_idempotent(tmp_path: Path) -> None:
    target = tmp_path / "twice.db"
    assert init_db(target) == target
    init_db(target)
    assert target.exists()


def test_two_first_screen_requests_do_not_lock(tmp_path: Path) -> None:
    app = create_app(db_path=tmp_path / "fresh.db")
    paths = ["/api/v1/overview?game=genshin", "/api/v1/characters?game=genshin"]
    with TestClient(app) as client, ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(client.get, paths))
    assert [r.status_code for r in responses] == [200, 200]
