"""schema v4：老库补 sets 列后，默认配装让每个部位的成本不动。"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pytest
from app.api import create_app
from app.core.cost import slot_cost
from app.data.loader import load_game
from app.db.connect import init_db
from app.db.schema import MIGRATIONS, SCHEMA_VERSION
from fastapi.testclient import TestClient


def _old_db(path: Path) -> None:
    conn = sqlite3.connect(path)
    for version in (1, 2, 3):
        for statement in MIGRATIONS[version]:
            conn.execute(statement)
    conn.execute(
        "INSERT INTO characters (id, name, game, created_at) VALUES (1, '胡桃', 'genshin', 'now')"
    )
    mains = json.dumps({"sands": "atk_pct", "goblet": "dmg_pyro"})
    counted = json.dumps(["crit_rate", "crit_dmg", "atk_pct"])
    conn.execute(
        "INSERT INTO configs (character_id, mains, counted, updated_at) VALUES (1, ?, ?, 'now')",
        (mains, counted),
    )
    substats = json.dumps([{"id": "crit_rate", "value": 6.6}])
    for slot, main in (("sands", "atk_pct"), ("goblet", "dmg_pyro")):
        conn.execute(
            """
            INSERT INTO gear
                (character_id, slot_id, set_code, main_stat_id, substats, created_at, updated_at)
            VALUES (1, ?, 'A', ?, ?, 'now', 'now')
            """,
            (slot, main, substats),
        )
    conn.execute("PRAGMA user_version = 3")
    conn.commit()
    conn.close()


def test_v3_database_migrates_with_default_composition(tmp_path: Path) -> None:
    path = tmp_path / "old.db"
    _old_db(path)
    assert init_db(path) == path

    conn = sqlite3.connect(path)
    assert conn.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
    assert conn.execute("SELECT sets FROM configs WHERE character_id = 1").fetchone()[0] == "{}"
    conn.close()

    game = load_game("genshin")
    counted = ("crit_rate", "crit_dmg", "atk_pct")
    with TestClient(create_app(db_path=path)) as client:
        detail = client.get("/api/v1/characters/1/detail").json()
    assert detail["analysis"]["composition"] == [4, 1]
    slots = {row["slot_id"]: row for row in detail["analysis"]["slots"]}
    for slot_id, main in (("sands", "atk_pct"), ("goblet", "dmg_pyro")):
        cost = slot_cost(game, game.slot(slot_id), main, counted, 2, (4, 1))
        assert slots[slot_id]["p_set"] == pytest.approx(cost.p_set)
        assert slots[slot_id]["runs"] == pytest.approx(round(cost.expected_runs, 1), rel=1e-6)
    assert slots["goblet"]["p_set"] == pytest.approx(0.6)
    assert slots["sands"]["p_set"] == pytest.approx(0.6)
