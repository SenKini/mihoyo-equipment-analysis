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


def test_sets_are_saved_and_resolved(client: TestClient) -> None:
    cid = _character(client)
    mixed = {"flower": "A", "plume": "A", "sands": "B", "goblet": "free", "circlet": "B"}
    reply = client.put(f"/api/v1/characters/{cid}/config", json={**CONFIG, "sets": mixed})
    assert reply.status_code == 200
    assert reply.json()["config"]["sets"] == mixed
    detail = client.get(f"/api/v1/characters/{cid}/detail").json()
    assert detail["analysis"]["sets"] == mixed


def test_partial_sets_fill_the_default(client: TestClient) -> None:
    cid = _character(client)
    reply = client.put(f"/api/v1/characters/{cid}/config", json={**CONFIG, "sets": {}})
    assert reply.status_code == 200
    sets = reply.json()["config"]["sets"]
    assert sets["goblet"] == "free"
    assert sets["flower"] == "A"


def test_invalid_set_combinations_rejected(client: TestClient) -> None:
    cid = _character(client)
    three_two = {"goblet": "B", "sands": "B", "circlet": "B", "flower": "A", "plume": "A"}
    reply = client.put(f"/api/v1/characters/{cid}/config", json={**CONFIG, "sets": three_two})
    assert reply.status_code == 422
    assert "空之杯" in reply.json()["detail"]

    hsr = int(client.post("/api/v1/characters", json={"name": "姬子", "game": "hsr"}).json()["id"])
    bad = {"head": "A", "hands": "A", "body": "B", "feet": "C", "orb": "B", "rope": "B"}
    assert client.put(f"/api/v1/characters/{hsr}/config", json={"sets": bad}).status_code == 422

    zzz = int(client.post("/api/v1/characters", json={"name": "安比", "game": "zzz"}).json()["id"])
    single = {"slot1": "free"}
    reply = client.put(f"/api/v1/characters/{zzz}/config", json={"sets": single})
    assert reply.status_code == 422
    assert "单件" in reply.json()["detail"]


def _gear_for(client: TestClient, cid: int, slot: str, main: str) -> None:
    payload = {
        "set_code": "A",
        "main_stat_id": main,
        "substats": [{"id": "crit_rate", "value": 6.6}],
    }
    assert client.put(f"/api/v1/characters/{cid}/gear/{slot}", json=payload).status_code == 200


def test_p_set_comes_from_config_sets(client: TestClient) -> None:
    cid = _character(client)
    _gear_for(client, cid, "sands", "atk_pct")
    _gear_for(client, cid, "goblet", "dmg_pyro")
    payload = {
        "mains": {"sands": "atk_pct", "goblet": "dmg_pyro"},
        "counted": ["crit_rate", "crit_dmg", "atk_pct"],
    }
    assert client.put(f"/api/v1/characters/{cid}/config", json=payload).status_code == 200
    before = _slot_map(client, cid)
    assert before["goblet"]["p_set"] == 1.0
    assert before["sands"]["p_set"] == 0.5

    moved = {"flower": "A", "plume": "A", "sands": "free", "goblet": "B", "circlet": "B"}
    assert (
        client.put(f"/api/v1/characters/{cid}/config", json={**payload, "sets": moved}).status_code
        == 200
    )
    after = _slot_map(client, cid)
    assert after["sands"]["p_set"] == 1.0
    assert after["goblet"]["p_set"] == 0.5
    assert after["goblet"]["runs"] == pytest.approx(before["goblet"]["runs"] * 2, rel=0.01)
    assert after["sands"]["runs"] == pytest.approx(before["sands"]["runs"] / 2, rel=0.01)


def _slot_map(client: TestClient, cid: int) -> dict[str, dict]:
    detail = client.get(f"/api/v1/characters/{cid}/detail").json()
    return {row["slot_id"]: row for row in detail["analysis"]["slots"]}
