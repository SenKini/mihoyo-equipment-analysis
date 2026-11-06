"""概览端点：按最便宜部位的体力升序。"""

from __future__ import annotations

from fastapi.testclient import TestClient

CONFIG = {
    "target_rolls": 22,
    "mains": {
        "flower": "hp_flat",
        "plume": "atk_flat",
        "sands": "atk_pct",
        "goblet": "dmg_pyro",
        "circlet": "crit_dmg",
    },
    "counted": ["crit_rate", "crit_dmg", "atk_pct", "em"],
}

GEAR = {
    "set_code": "A",
    "main_stat_id": "hp_flat",
    "substats": [{"id": "crit_rate", "value": 3.1}],
}


def test_empty_overview(client: TestClient) -> None:
    payload = client.get("/api/v1/overview", params={"game": "genshin"}).json()
    assert payload["items"] == []
    assert payload["default_target"] == 22


def test_overview_lists_cheapest_first(client: TestClient) -> None:
    cid = int(client.post("/api/v1/characters", json={"name": "胡桃"}).json()["id"])
    client.put(f"/api/v1/characters/{cid}/config", json=CONFIG)
    client.put(f"/api/v1/characters/{cid}/gear/flower", json=GEAR)
    payload = client.get("/api/v1/overview", params={"game": "genshin"}).json()
    row = payload["items"][0]
    assert row["name"] == "胡桃"
    assert row["filled_slots"] == 1
    assert row["cheapest"]["slot_id"] == "flower"
    assert row["cheapest"]["stamina"] is not None


def test_other_game_is_not_listed(client: TestClient) -> None:
    client.post("/api/v1/characters", json={"name": "星", "game": "hsr"})
    payload = client.get("/api/v1/overview", params={"game": "genshin"}).json()
    assert payload["items"] == []
