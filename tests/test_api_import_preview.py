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
