"""配置端点：目标线、主词条、期望词条。"""

from __future__ import annotations

from fastapi.testclient import TestClient

CONFIG = {
    "target_rolls": 22,
    "mains": {"sands": "atk_pct", "goblet": "dmg_pyro"},
    "counted": ["crit_rate", "crit_dmg", "atk_pct"],
}


def _character(client: TestClient) -> int:
    return int(client.post("/api/v1/characters", json={"name": "胡桃"}).json()["id"])


def test_save_and_read_back(client: TestClient) -> None:
    cid = _character(client)
    assert client.put(f"/api/v1/characters/{cid}/config", json=CONFIG).status_code == 200
    detail = client.get(f"/api/v1/characters/{cid}/detail").json()
    assert detail["config"]["target_rolls"] == 22
    assert detail["analysis"]["gap"] == 22


def test_target_rejected_when_out_of_range(client: TestClient) -> None:
    cid = _character(client)
    bad = dict(CONFIG, target_rolls=0)
    assert client.put(f"/api/v1/characters/{cid}/config", json=bad).status_code == 422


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
