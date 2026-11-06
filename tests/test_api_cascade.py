"""删角色要连带删掉装备与配置。"""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_delete_character_removes_children(client: TestClient) -> None:
    cid = int(client.post("/api/v1/characters", json={"name": "胡桃"}).json()["id"])
    client.put(
        f"/api/v1/characters/{cid}/config",
        json={"target_rolls": 20, "mains": {}, "counted": ["crit_rate"]},
    )
    client.put(
        f"/api/v1/characters/{cid}/gear/sands",
        json={"set_code": "A", "main_stat_id": "atk_pct", "substats": []},
    )
    assert client.delete(f"/api/v1/characters/{cid}").status_code == 204
    assert client.get(f"/api/v1/characters/{cid}/detail").status_code == 404
