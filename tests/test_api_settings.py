"""设置端点：目标线天数与每日体力。"""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_defaults(client: TestClient) -> None:
    payload = client.get("/api/v1/settings").json()
    assert payload == {"target_days": 42, "daily_stamina": 180}


def test_update_and_persist(client: TestClient) -> None:
    saved = client.put("/api/v1/settings", json={"target_days": 21, "daily_stamina": 240})
    assert saved.json()["target_days"] == 21
    assert client.get("/api/v1/settings").json()["daily_stamina"] == 240


def test_target_days_follow_budget(client: TestClient) -> None:
    cid = client.post("/api/v1/characters", json={"name": "胡桃"}).json()["id"]
    client.put("/api/v1/settings", json={"target_days": 42, "daily_stamina": 180})
    long_run = client.get(f"/api/v1/characters/{cid}/detail").json()["analysis"]
    client.put("/api/v1/settings", json={"target_days": 1, "daily_stamina": 180})
    short_run = client.get(f"/api/v1/characters/{cid}/detail").json()["analysis"]
    assert short_run["target_runs"] == 9
    assert long_run["target_runs"] == 378
    assert long_run["target_rolls"] >= short_run["target_rolls"]


def test_invalid_target_days_rejected(client: TestClient) -> None:
    bad = {"target_days": 0, "daily_stamina": 180}
    assert client.put("/api/v1/settings", json=bad).status_code == 422


def test_invalid_stamina_rejected(client: TestClient) -> None:
    bad = {"target_days": 42, "daily_stamina": 0}
    assert client.put("/api/v1/settings", json=bad).status_code == 422
