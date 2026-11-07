"""装备录入：校验、覆盖、预览、删除。"""

from __future__ import annotations

from fastapi.testclient import TestClient


def _character(client: TestClient) -> int:
    return int(client.post("/api/v1/characters", json={"name": "胡桃"}).json()["id"])


def _gear(**overrides: object) -> dict:
    payload: dict = {
        "set_code": "A",
        "main_stat_id": "atk_pct",
        "substats": [
            {"id": "crit_rate", "value": 6.6},
            {"id": "crit_dmg", "value": 6.2},
        ],
    }
    payload.update(overrides)
    return payload


def test_upsert_and_overwrite(client: TestClient) -> None:
    cid = _character(client)
    first = client.put(f"/api/v1/characters/{cid}/gear/sands", json=_gear())
    assert first.status_code == 200
    second = client.put(f"/api/v1/characters/{cid}/gear/sands", json=_gear(set_code="B"))
    assert second.json()["gear"]["set_code"] == "B"
    detail = client.get(f"/api/v1/characters/{cid}/detail").json()
    assert len(detail["gear"]) == 1


def test_free_slot_accepts_free_code(client: TestClient) -> None:
    cid = _character(client)
    payload = _gear(main_stat_id="dmg_pyro", set_code="free")
    assert client.put(f"/api/v1/characters/{cid}/gear/goblet", json=payload).status_code == 200


def test_main_stat_must_belong_to_slot(client: TestClient) -> None:
    cid = _character(client)
    assert client.put(f"/api/v1/characters/{cid}/gear/flower", json=_gear()).status_code == 422


def test_duplicate_substat_rejected(client: TestClient) -> None:
    cid = _character(client)
    payload = _gear(substats=[{"id": "crit_rate", "value": 3.1}, {"id": "crit_rate", "value": 6.6}])
    assert client.put(f"/api/v1/characters/{cid}/gear/sands", json=payload).status_code == 422


def test_substat_equal_to_main_stat_rejected(client: TestClient) -> None:
    """主副不重复：时之沙主词条是攻击力%，副词条不能再录攻击力%。"""
    cid = _character(client)
    reply = client.put(
        f"/api/v1/characters/{cid}/gear/sands",
        json=_gear(substats=[{"id": "atk_pct", "value": 5.3}]),
    )
    assert reply.status_code == 422
    assert "主词条" in reply.json()["detail"]


def test_preview_rejects_substat_equal_to_main_stat(client: TestClient) -> None:
    cid = _character(client)
    reply = client.post(
        f"/api/v1/characters/{cid}/preview?slot_id=sands",
        json=_gear(substats=[{"id": "atk_pct", "value": 5.3}]),
    )
    assert reply.status_code == 422


def test_more_than_four_substats_rejected(client: TestClient) -> None:
    cid = _character(client)
    substats = [
        {"id": "crit_rate", "value": 3.1},
        {"id": "crit_dmg", "value": 6.2},
        {"id": "atk_pct", "value": 4.7},
        {"id": "em", "value": 19},
        {"id": "er", "value": 5.2},
    ]
    reply = client.put(f"/api/v1/characters/{cid}/gear/sands", json=_gear(substats=substats))
    assert reply.status_code == 422


def test_preview_reads_rolls(client: TestClient) -> None:
    cid = _character(client)
    reply = client.post(f"/api/v1/characters/{cid}/preview?slot_id=sands", json=_gear()).json()
    assert [row["rolls"] for row in reply["substats"]] == [2, 1]
    assert reply["total"] == 3
    assert reply["has_existing"] is False
    assert reply["delta"] is None


def test_preview_compares_with_current_gear(client: TestClient) -> None:
    cid = _character(client)
    client.put(f"/api/v1/characters/{cid}/gear/sands", json=_gear())
    better = _gear(
        substats=[
            {"id": "crit_rate", "value": 6.6},
            {"id": "crit_dmg", "value": 6.2},
            {"id": "em", "value": 19},
        ]
    )
    reply = client.post(f"/api/v1/characters/{cid}/preview?slot_id=sands", json=better).json()
    assert reply["existing_total"] == 3
    assert reply["delta"] == 1


def test_delete_gear(client: TestClient) -> None:
    cid = _character(client)
    client.put(f"/api/v1/characters/{cid}/gear/sands", json=_gear())
    assert client.delete(f"/api/v1/characters/{cid}/gear/sands").status_code == 204
    assert client.delete(f"/api/v1/characters/{cid}/gear/sands").status_code == 422
