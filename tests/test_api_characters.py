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


def _account(client: TestClient, name: str, uid: str, game: str = "genshin") -> dict:
    response = client.post("/api/v1/accounts", json={"game": game, "name": name, "uid": uid})
    assert response.status_code == 201, response.text
    return response.json()


def test_create_character_in_account(client: TestClient) -> None:
    account = _account(client, "主号", "100000001")
    created = client.post(
        "/api/v1/characters",
        json={"name": "胡桃", "game": "genshin", "account_id": account["id"]},
    ).json()
    assert created["account_id"] == account["id"]
    assert created["account_name"] == "主号"
    assert created["account_uid"] == "100000001"
    assert client.get("/api/v1/accounts").json()["items"][0]["character_count"] == 1


def test_move_character_between_accounts(client: TestClient) -> None:
    main = _account(client, "主号", "100000001")
    alt = _account(client, "小号", "100000002")
    cid = int(
        client.post(
            "/api/v1/characters", json={"name": "胡桃", "account_id": main["id"]}
        ).json()["id"]
    )
    moved = client.patch(
        f"/api/v1/characters/{cid}", json={"account_id": alt["id"]}
    ).json()
    assert moved["account_id"] == alt["id"]
    assert moved["name"] == "胡桃"

    detached = client.patch(f"/api/v1/characters/{cid}", json={"account_id": None}).json()
    assert detached["account_id"] is None
    assert detached["account_name"] is None


def test_account_must_exist_and_match_game(client: TestClient) -> None:
    hsr = _account(client, "星", "101000001", game="hsr")
    missing = client.post(
        "/api/v1/characters", json={"name": "胡桃", "account_id": 999}
    )
    assert missing.status_code == 404
    cross = client.post(
        "/api/v1/characters", json={"name": "胡桃", "account_id": hsr["id"]}
    )
    assert cross.status_code == 422
    assert "不属于这个游戏" in cross.json()["detail"]
