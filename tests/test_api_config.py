"""配置端点：主词条、期望词条。目标线不存库，由分析现算。"""

from __future__ import annotations

import pytest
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


def test_composition_is_saved_and_returned(client: TestClient) -> None:
    cid = _character(client)
    reply = client.put(
        f"/api/v1/characters/{cid}/config", json={**CONFIG, "composition": [2, 2, 1]}
    )
    assert reply.status_code == 200
    assert reply.json()["config"]["composition"] == [2, 2, 1]
    detail = client.get(f"/api/v1/characters/{cid}/detail").json()
    assert detail["analysis"]["composition"] == [2, 2, 1]


def test_empty_composition_falls_back_to_default(client: TestClient) -> None:
    cid = _character(client)
    reply = client.put(f"/api/v1/characters/{cid}/config", json={**CONFIG, "composition": []})
    assert reply.status_code == 200
    assert reply.json()["config"]["composition"] == [4, 1]


def test_invalid_compositions_rejected(client: TestClient) -> None:
    cid = _character(client)
    reply = client.put(f"/api/v1/characters/{cid}/config", json={**CONFIG, "composition": [3, 2]})
    assert reply.status_code == 422
    assert "只能配" in reply.json()["detail"]

    hsr = int(client.post("/api/v1/characters", json={"name": "姬子", "game": "hsr"}).json()["id"])
    bad = client.put(f"/api/v1/characters/{hsr}/config", json={"composition": [4, 1, 1]})
    assert bad.status_code == 422

    zzz = int(client.post("/api/v1/characters", json={"name": "安比", "game": "zzz"}).json()["id"])
    reply = client.put(f"/api/v1/characters/{zzz}/config", json={"composition": [3, 3]})
    assert reply.status_code == 422


def _gear_for(client: TestClient, cid: int, slot: str, main: str) -> None:
    payload = {
        "set_code": "A",
        "main_stat_id": main,
        "substats": [{"id": "crit_rate", "value": 6.6}],
    }
    assert client.put(f"/api/v1/characters/{cid}/gear/{slot}", json=payload).status_code == 200


def test_p_set_comes_from_composition(client: TestClient) -> None:
    cid = _character(client)
    _gear_for(client, cid, "sands", "atk_pct")
    _gear_for(client, cid, "goblet", "dmg_pyro")
    payload = {
        "mains": {"sands": "atk_pct", "goblet": "dmg_pyro"},
        "counted": ["crit_rate", "crit_dmg", "atk_pct"],
        "composition": [4, 1],
    }
    assert client.put(f"/api/v1/characters/{cid}/config", json=payload).status_code == 200
    rows = _slot_map(client, cid)
    assert rows["goblet"]["p_set"] == pytest.approx(0.6)
    assert rows["sands"]["p_set"] == pytest.approx(0.6)

    assert (
        client.put(
            f"/api/v1/characters/{cid}/config", json={**payload, "composition": [2, 2, 1]}
        ).status_code
        == 200
    )
    rows = _slot_map(client, cid)
    assert rows["goblet"]["p_set"] == pytest.approx(0.6)
    assert rows["sands"]["p_set"] == pytest.approx(0.6)


def _slot_map(client: TestClient, cid: int) -> dict[str, dict]:
    detail = client.get(f"/api/v1/characters/{cid}/detail").json()
    return {row["slot_id"]: row for row in detail["analysis"]["slots"]}
