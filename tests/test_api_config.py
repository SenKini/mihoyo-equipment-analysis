"""配置端点：主词条、期望词条。目标线不存库，由分析现算。"""

from __future__ import annotations

from fastapi.testclient import TestClient

CONFIG = {
    "mains": {"sands": "atk_pct", "goblet": "dmg_pyro"},
    "counted": ["crit_rate", "crit_dmg", "atk_pct"],
}


def _character(client: TestClient) -> int:
    return int(client.post("/api/v1/characters", json={"name": "胡桃"}).json()["id"])


def test_save_and_read_back(client: TestClient) -> None:
    cid = _character(client)
    assert client.put(f"/api/v1/characters/{cid}/config", json=CONFIG).status_code == 200
    detail = client.get(f"/api/v1/characters/{cid}/detail").json()
    assert detail["config"]["mains"]["sands"] == "atk_pct"
    assert detail["analysis"]["target_rolls"] >= detail["analysis"]["total_rolls"]


def test_target_rolls_is_computed_not_stored(client: TestClient) -> None:
    cid = _character(client)
    client.put(f"/api/v1/characters/{cid}/config", json=CONFIG)
    detail = client.get(f"/api/v1/characters/{cid}/detail").json()
    assert "target_rolls" not in detail["config"]
    client.put("/api/v1/settings", json={"target_days": 1, "daily_stamina": 180})
    short = client.get(f"/api/v1/characters/{cid}/detail").json()["analysis"]["target_rolls"]
    client.put("/api/v1/settings", json={"target_days": 42, "daily_stamina": 180})
    long_run = client.get(f"/api/v1/characters/{cid}/detail").json()["analysis"]["target_rolls"]
    assert long_run > short


def test_main_stat_must_be_in_slot_pool(client: TestClient) -> None:
    cid = _character(client)
    bad = dict(CONFIG, mains={"flower": "atk_pct"})
    assert client.put(f"/api/v1/characters/{cid}/config", json=bad).status_code == 422


def test_empty_main_means_unset(client: TestClient) -> None:
    cid = _character(client)
    payload = dict(CONFIG, mains={"flower": "", "sands": "atk_pct"})
    response = client.put(f"/api/v1/characters/{cid}/config", json=payload)
    assert response.status_code == 200
    assert response.json()["config"]["mains"]["flower"] == ""


def test_unknown_substat_rejected(client: TestClient) -> None:
    cid = _character(client)
    bad = dict(CONFIG, counted=["crit_rate", "nope"])
    assert client.put(f"/api/v1/characters/{cid}/config", json=bad).status_code == 422
