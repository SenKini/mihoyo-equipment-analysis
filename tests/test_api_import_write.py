import json
from pathlib import Path

import pytest
from app.service import import_preview
from fastapi.testclient import TestClient


def _payload() -> dict:
    return json.loads(Path("tests/fixtures/enka/hsr.json").read_text(encoding="utf-8"))


def _preview(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> dict:
    monkeypatch.setattr(import_preview, "fetch_showcase", lambda game, uid: _payload())
    response = client.get("/api/v1/import/showcase", params={"game": "hsr", "uid": "101000001"})
    assert response.status_code == 200
    return response.json()["items"][0]


def _import(client: TestClient, item: dict) -> dict:
    response = client.post(
        "/api/v1/import",
        json={
            "game": "hsr",
            "uid": "101000001",
            "characters": [
                {
                    "external_id": item["external_id"],
                    "name": item["name"],
                    "pieces": item["pieces"],
                }
            ],
        },
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_import_creates_character_and_gear(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    item = _preview(client, monkeypatch)
    result = _import(client, item)
    assert result["characters"][0]["status"] == "new"
    assert result["characters"][0]["piece_count"] == 6

    character_id = result["characters"][0]["id"]
    detail = client.get(f"/api/v1/characters/{character_id}/detail").json()
    assert detail["character"]["name"] == "遐蝶"
    assert len(detail["gear"]) == 6
    assert detail["analysis"]["total_rolls"] > 0


def test_imported_roll_count_is_used_as_given(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    item = _preview(client, monkeypatch)
    piece = next(
        piece
        for piece in item["pieces"]
        if any(row["id"] == "crit_dmg" for row in piece["substats"])
    )
    for row in piece["substats"]:
        if row["id"] == "crit_dmg":
            row["rolls"] = 5
    item["pieces"] = [piece]
    result = _import(client, item)
    character_id = result["characters"][0]["id"]
    client.put(
        f"/api/v1/characters/{character_id}/config",
        json={"mains": {}, "counted": ["crit_dmg"], "sets": {}},
    )
    detail = client.get(f"/api/v1/characters/{character_id}/detail").json()
    assert any(
        row["id"] == "crit_dmg" and row["rolls"] == 5 for row in detail["gear"][0]["substats"]
    )
    assert detail["analysis"]["total_rolls"] == 5


def test_import_twice_is_idempotent(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    item = _preview(client, monkeypatch)
    first = _import(client, item)
    character_id = first["characters"][0]["id"]
    before = client.get(f"/api/v1/characters/{character_id}/detail").json()

    second = _import(client, item)
    after = client.get(f"/api/v1/characters/{character_id}/detail").json()
    assert second["characters"][0]["status"] == "overwrite"
    assert len(after["gear"]) == len(before["gear"]) == 6
    assert after["analysis"]["total_rolls"] == before["analysis"]["total_rolls"]
    assert len(client.get("/api/v1/characters", params={"game": "hsr"}).json()["items"]) == 1


def test_import_keeps_existing_config(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    created = client.post("/api/v1/characters", json={"name": "遐蝶", "game": "hsr"}).json()
    client.put(
        f"/api/v1/characters/{created['id']}/config",
        json={"mains": {"body": "crit_rate"}, "counted": ["crit_rate"], "sets": {}},
    )
    before = client.get(f"/api/v1/characters/{created['id']}/detail").json()["config"]

    item = _preview(client, monkeypatch)
    _import(client, item)
    after = client.get(f"/api/v1/characters/{created['id']}/detail").json()
    assert after["config"] == before
    assert len(after["gear"]) == 6


def test_import_all_or_nothing_when_any_piece_invalid(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    item = _preview(client, monkeypatch)
    broken = dict(item)
    broken["name"] = "甘雨"
    broken["pieces"] = [*item["pieces"][:-1], {**item["pieces"][-1], "main_stat_id": "nope"}]
    response = client.post(
        "/api/v1/import",
        json={
            "game": "hsr",
            "uid": "101000001",
            "characters": [
                {
                    "external_id": item["external_id"],
                    "name": item["name"],
                    "pieces": item["pieces"],
                },
                {
                    "external_id": "999",
                    "name": broken["name"],
                    "pieces": broken["pieces"],
                },
            ],
        },
    )
    assert response.status_code == 422
    assert client.get("/api/v1/characters", params={"game": "hsr"}).json()["items"] == []


def test_import_rejects_empty_selection(client: TestClient) -> None:
    response = client.post(
        "/api/v1/import", json={"game": "hsr", "uid": "101000001", "characters": []}
    )
    assert response.status_code == 422


def test_reimport_matches_after_rename(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    item = _preview(client, monkeypatch)
    first = _import(client, item)
    character_id = first["characters"][0]["id"]
    client.patch(f"/api/v1/characters/{character_id}", json={"name": "我的遐蝶"})

    second = _import(client, item)
    assert second["characters"][0]["id"] == character_id
    assert second["characters"][0]["status"] == "overwrite"
    listed = client.get("/api/v1/characters", params={"game": "hsr"}).json()["items"]
    assert [row["id"] for row in listed] == [character_id]
