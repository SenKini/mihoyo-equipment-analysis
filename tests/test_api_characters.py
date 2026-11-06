"""角色端点：建、列、改名、删除与三种错误。"""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_create_then_list(client: TestClient) -> None:
    created = client.post("/api/v1/characters", json={"name": "胡桃"})
    assert created.status_code == 201
    assert created.json()["game"] == "genshin"
    listed = client.get("/api/v1/characters").json()
    assert [row["name"] for row in listed["items"]] == ["胡桃"]


def test_create_can_pick_game(client: TestClient) -> None:
    client.post("/api/v1/characters", json={"name": "星", "game": "hsr"})
    genshin_only = client.get("/api/v1/characters", params={"game": "hsr"}).json()["items"]
    assert [row["name"] for row in genshin_only] == ["星"]


def test_rename_and_delete(client: TestClient) -> None:
    cid = client.post("/api/v1/characters", json={"name": "胡桃"}).json()["id"]
    renamed = client.patch(f"/api/v1/characters/{cid}", json={"name": "胡桃·暴击"})
    assert renamed.json()["name"] == "胡桃·暴击"
    assert client.delete(f"/api/v1/characters/{cid}").status_code == 204
    assert client.get("/api/v1/characters").json()["items"] == []


def test_blank_name_rejected(client: TestClient) -> None:
    assert client.post("/api/v1/characters", json={"name": "   "}).status_code == 422


def test_unknown_game_rejected(client: TestClient) -> None:
    assert client.post("/api/v1/characters", json={"name": "x", "game": "lol"}).status_code == 422


def test_missing_character_is_404(client: TestClient) -> None:
    assert client.delete("/api/v1/characters/999").status_code == 404
