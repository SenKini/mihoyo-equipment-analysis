"""设置端点：默认目标线与体力。"""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_defaults(client: TestClient) -> None:
    payload = client.get("/api/v1/settings").json()
    assert payload == {"default_target": 22, "daily_stamina": 180}


def test_update_and_persist(client: TestClient) -> None:
    saved = client.put("/api/v1/settings", json={"default_target": 18, "daily_stamina": 240})
    assert saved.json()["default_target"] == 18
    assert client.get("/api/v1/settings").json()["daily_stamina"] == 240


def test_invalid_target_rejected(client: TestClient) -> None:
    bad = {"default_target": 0, "daily_stamina": 180}
    assert client.put("/api/v1/settings", json=bad).status_code == 422


def test_default_target_snapshotted_at_creation(client: TestClient) -> None:
    assert (
        client.put(
            "/api/v1/settings", json={"default_target": 18, "daily_stamina": 180}
        ).status_code
        == 200
    )
    cid = client.post("/api/v1/characters", json={"name": "胡桃"}).json()["id"]
    assert client.get(f"/api/v1/characters/{cid}/detail").json()["analysis"]["target_rolls"] == 18
    assert (
        client.put(
            "/api/v1/settings", json={"default_target": 22, "daily_stamina": 180}
        ).status_code
        == 200
    )
    assert client.get(f"/api/v1/characters/{cid}/detail").json()["analysis"]["target_rolls"] == 18


def test_invalid_stamina_rejected(client: TestClient) -> None:
    bad = {"default_target": 22, "daily_stamina": 0}
    assert client.put("/api/v1/settings", json=bad).status_code == 422
