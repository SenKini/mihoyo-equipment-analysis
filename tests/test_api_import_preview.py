import json
from pathlib import Path

import pytest
from app.gateway.enka import GatewayError
from app.service import import_preview
from fastapi.testclient import TestClient


def _payload() -> dict:
    return json.loads(Path("tests/fixtures/enka/hsr.json").read_text(encoding="utf-8"))


def test_preview_marks_new_character_without_totals(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(import_preview, "fetch_showcase", lambda game, uid: _payload())
    payload = client.get(
        "/api/v1/import/showcase", params={"game": "hsr", "uid": "101000001"}
    ).json()
    item = payload["items"][0]
    assert item["name"] == "遐蝶"
    assert item["status"] == "new"
    assert item["current_total"] is None
    assert item["import_total"] is None
    assert item["piece_count"] == 6


def test_preview_overwrites_existing_and_shows_before_after(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    client.post("/api/v1/characters", json={"name": "遐蝶", "game": "hsr"})
    monkeypatch.setattr(import_preview, "fetch_showcase", lambda game, uid: _payload())
    payload = client.get(
        "/api/v1/import/showcase", params={"game": "hsr", "uid": "101000001"}
    ).json()
    item = payload["items"][0]
    assert item["status"] == "overwrite"
    assert item["current_total"] == 0
    assert item["import_total"] > 0


def test_preview_accepts_eight_digit_zzz_uid(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(import_preview, "fetch_showcase", lambda game, uid: _payload())
    response = client.get("/api/v1/import/showcase", params={"game": "zzz", "uid": "10015231"})
    assert response.status_code == 200


def test_preview_network_error_is_502_with_code(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    def boom(game: str, uid: str) -> dict:
        raise GatewayError("network", "timeout")

    monkeypatch.setattr(import_preview, "fetch_showcase", boom)
    response = client.get("/api/v1/import/showcase", params={"game": "genshin", "uid": "123456789"})
    assert response.status_code == 502
    assert response.json()["code"] == "network"
    assert "网络" in response.json()["detail"]


def test_preview_rejects_bad_uid(client: TestClient) -> None:
    response = client.get("/api/v1/import/showcase", params={"game": "genshin", "uid": "123"})
    assert response.status_code == 422


def _genshin_payload() -> dict:
    return json.loads(Path("tests/fixtures/enka/genshin.json").read_text(encoding="utf-8"))


def _genshin_preview(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> dict:
    monkeypatch.setattr(import_preview, "fetch_showcase", lambda game, uid: _genshin_payload())
    response = client.get("/api/v1/import/showcase", params={"game": "genshin", "uid": "100000001"})
    assert response.status_code == 200
    return response.json()["items"][0]


def _import_genshin(client: TestClient, item: dict, **over: object) -> dict:
    body = {
        "external_id": item["external_id"],
        "name": item["name"],
        "pieces": item["pieces"],
        **over,
    }
    response = client.post(
        "/api/v1/import",
        json={"game": "genshin", "uid": "100000001", "characters": [body]},
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_preview_leaves_name_empty_when_showcase_has_none(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    item = _genshin_preview(client, monkeypatch)
    assert item["name"] == ""
    assert item["status"] == "new"
    assert item["character_id"] is None
    assert item["matched_name"] is None


def test_preview_shows_overwrite_after_rename(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    item = _genshin_preview(client, monkeypatch)
    character_id = _import_genshin(client, item)["characters"][0]["id"]
    client.patch(f"/api/v1/characters/{character_id}", json={"name": "我的胡桃"})

    again = _genshin_preview(client, monkeypatch)
    assert again["status"] == "overwrite"
    assert again["character_id"] == character_id
    assert again["matched_name"] == "我的胡桃"


def test_preview_does_not_take_placeholder_name_for_identity(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    client.post("/api/v1/characters", json={"name": "展柜角色 10000021", "game": "genshin"})
    item = _genshin_preview(client, monkeypatch)
    assert item["status"] == "new"
    assert item["character_id"] is None


def test_preview_with_empty_showcase_returns_no_items(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """展柜没开不是错误：返回空清单，由界面说「展柜里没有角色」。"""
    monkeypatch.setattr(import_preview, "fetch_showcase", lambda game, uid: {"avatarInfoList": []})
    response = client.get("/api/v1/import/showcase", params={"game": "genshin", "uid": "100000001"})
    assert response.status_code == 200
    assert response.json()["items"] == []


def _hsr_account(client: TestClient, name: str, uid: str) -> dict:
    response = client.post("/api/v1/accounts", json={"game": "hsr", "name": name, "uid": uid})
    assert response.status_code == 201, response.text
    return response.json()


def test_preview_scopes_name_matching_to_account(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    main = _hsr_account(client, "主号", "101000001")
    alt = _hsr_account(client, "小号", "101000002")
    client.post(
        "/api/v1/characters", json={"name": "遐蝶", "game": "hsr", "account_id": main["id"]}
    )
    monkeypatch.setattr(import_preview, "fetch_showcase", lambda game, uid: _payload())

    def status(account_id: int) -> str:
        response = client.get(
            "/api/v1/import/showcase",
            params={"game": "hsr", "uid": "101000002", "account_id": account_id},
        )
        assert response.status_code == 200, response.text
        return response.json()["items"][0]["status"]

    assert status(main["id"]) == "overwrite"
    # 另一个账号的同名角色不是同一个人：算新建
    assert status(alt["id"]) == "new"


def test_preview_rejects_account_of_another_game(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    account = client.post(
        "/api/v1/accounts", json={"game": "genshin", "name": "原", "uid": "100000001"}
    ).json()
    monkeypatch.setattr(import_preview, "fetch_showcase", lambda game, uid: _payload())
    response = client.get(
        "/api/v1/import/showcase",
        params={"game": "hsr", "uid": "101000001", "account_id": account["id"]},
    )
    assert response.status_code == 422
    assert "不属于这个游戏" in response.json()["detail"]
