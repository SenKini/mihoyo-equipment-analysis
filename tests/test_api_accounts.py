"""账号端点：同一游戏多个 UID、UID 去重、删账号不删角色。"""

from __future__ import annotations

from fastapi.testclient import TestClient


def _add(
    client: TestClient, name: str = "主号", uid: str = "100000001", game: str = "genshin"
) -> dict:
    response = client.post("/api/v1/accounts", json={"game": game, "name": name, "uid": uid})
    assert response.status_code == 201, response.text
    return response.json()


def test_create_and_list_by_game(client: TestClient) -> None:
    account = _add(client)
    assert account["game"] == "genshin"
    assert account["uid"] == "100000001"
    assert account["character_count"] == 0
    _add(client, name="小号", uid="100000002")
    _add(client, name="星", uid="101000001", game="hsr")

    genshin = client.get("/api/v1/accounts", params={"game": "genshin"}).json()["items"]
    assert [row["name"] for row in genshin] == ["主号", "小号"]
    assert len(client.get("/api/v1/accounts").json()["items"]) == 3


def test_duplicate_uid_in_same_game_rejected(client: TestClient) -> None:
    _add(client)
    reply = client.post(
        "/api/v1/accounts", json={"game": "genshin", "name": "小号", "uid": "100000001"}
    )
    assert reply.status_code == 422
    assert "主号" in reply.json()["detail"]


def test_same_uid_in_another_game_is_fine(client: TestClient) -> None:
    _add(client)
    assert (
        client.post(
            "/api/v1/accounts", json={"game": "hsr", "name": "星", "uid": "100000001"}
        ).status_code
        == 201
    )


def test_uid_length_follows_game(client: TestClient) -> None:
    zzz = client.post("/api/v1/accounts", json={"game": "zzz", "name": "绝", "uid": "100000001"})
    assert zzz.status_code == 422
    genshin = client.post(
        "/api/v1/accounts", json={"game": "genshin", "name": "原", "uid": "10000000"}
    )
    assert genshin.status_code == 422
    assert (
        client.post(
            "/api/v1/accounts", json={"game": "zzz", "name": "绝", "uid": "10000001"}
        ).status_code
        == 201
    )


def test_blank_name_rejected(client: TestClient) -> None:
    reply = client.post(
        "/api/v1/accounts", json={"game": "genshin", "name": "   ", "uid": "100000001"}
    )
    assert reply.status_code == 422


def test_rename(client: TestClient) -> None:
    account = _add(client)
    reply = client.patch(f"/api/v1/accounts/{account['id']}", json={"name": "大号"})
    assert reply.status_code == 200
    assert reply.json()["name"] == "大号"
    listed = client.get("/api/v1/accounts").json()["items"]
    assert listed[0]["name"] == "大号"


def test_delete_keeps_characters(client: TestClient) -> None:
    account = _add(client)
    created = client.post(
        "/api/v1/characters",
        json={"name": "胡桃", "game": "genshin", "account_id": account["id"]},
    ).json()
    assert client.delete(f"/api/v1/accounts/{account['id']}").status_code == 204
    assert client.get("/api/v1/accounts").json()["items"] == []

    detail = client.get(f"/api/v1/characters/{created['id']}/detail").json()
    assert detail["character"]["account_id"] is None
    assert detail["character"]["account_name"] is None


def test_missing_account_is_404(client: TestClient) -> None:
    assert client.delete("/api/v1/accounts/999").status_code == 404
    assert client.patch("/api/v1/accounts/999", json={"name": "x"}).status_code == 404
