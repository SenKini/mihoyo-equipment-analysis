"""schema v6：老库补 accounts 表与 characters.account_id，老角色保持未归属。"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from app.api import create_app
from app.db.connect import init_db
from app.db.schema import MIGRATIONS, SCHEMA_VERSION
from fastapi.testclient import TestClient


def _old_db(path: Path) -> None:
    conn = sqlite3.connect(path)
    for version in (1, 2, 3, 4, 5):
        for statement in MIGRATIONS[version]:
            conn.execute(statement)
    conn.execute(
        "INSERT INTO characters (id, name, game, created_at) VALUES (1, '胡桃', 'genshin', 'now')"
    )
    conn.execute("PRAGMA user_version = 5")
    conn.commit()
    conn.close()


def test_v5_database_migrates_without_account(tmp_path: Path) -> None:
    path = tmp_path / "old.db"
    _old_db(path)
    assert init_db(path) == path

    conn = sqlite3.connect(path)
    assert conn.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
    assert conn.execute("SELECT COUNT(*) FROM accounts").fetchone()[0] == 0
    assert conn.execute("SELECT account_id FROM characters WHERE id = 1").fetchone()[0] is None
    conn.close()

    with TestClient(create_app(db_path=path)) as client:
        items = client.get("/api/v1/characters").json()["items"]
        assert [(row["name"], row["account_id"]) for row in items] == [("胡桃", None)]
        detail = client.get("/api/v1/characters/1/detail").json()
        assert detail["character"]["account_id"] is None
        assert len(detail["analysis"]["slots"]) == 5
