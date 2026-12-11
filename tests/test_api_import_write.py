import json
from pathlib import Path

import httpx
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


def _genshin_payload() -> dict:
    return json.loads(Path("tests/fixtures/enka/genshin.json").read_text(encoding="utf-8"))


def _genshin_preview(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> dict:
    monkeypatch.setattr(import_preview, "fetch_showcase", lambda game, uid: _genshin_payload())
    response = client.get("/api/v1/import/showcase", params={"game": "genshin", "uid": "100000001"})
    assert response.status_code == 200
    return response.json()["items"][0]


def _row(item: dict, **over: object) -> dict:
    return {
        "external_id": item["external_id"],
        "name": item["name"],
        "pieces": item["pieces"],
        **over,
    }


def _post(client: TestClient, rows: list[dict]) -> httpx.Response:
    return client.post(
        "/api/v1/import",
        json={"game": "genshin", "uid": "100000001", "characters": rows},
    )


def test_import_without_name_uses_placeholder(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    item = _genshin_preview(client, monkeypatch)
    response = _post(client, [_row(item)])
    assert response.status_code == 200, response.text
    written = response.json()["characters"][0]
    assert written["status"] == "new"
    assert written["name"] == f"展柜角色 {item['external_id']}"


def test_import_claims_existing_character(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    created = client.post("/api/v1/characters", json={"name": "胡桃", "game": "genshin"}).json()
    item = _genshin_preview(client, monkeypatch)
    assert item["status"] == "new"

    response = _post(client, [_row(item, character_id=created["id"])])
    assert response.status_code == 200, response.text
    written = response.json()["characters"][0]
    assert written["id"] == created["id"]
    assert written["status"] == "overwrite"
    assert written["name"] == "胡桃"

    detail = client.get(f"/api/v1/characters/{created['id']}/detail").json()
    assert len(detail["gear"]) == 5
    listed = client.get("/api/v1/characters", params={"game": "genshin"}).json()["items"]
    assert [row["id"] for row in listed] == [created["id"]]

    again = _genshin_preview(client, monkeypatch)
    assert again["status"] == "overwrite"
    assert again["character_id"] == created["id"]
    assert again["matched_name"] == "胡桃"


def test_import_rejects_two_rows_claiming_one_character(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    created = client.post("/api/v1/characters", json={"name": "胡桃", "game": "genshin"}).json()
    item = _genshin_preview(client, monkeypatch)
    response = _post(
        client,
        [
            _row(item, character_id=created["id"]),
            _row(item, external_id="10000099", character_id=created["id"]),
        ],
    )
    assert response.status_code == 422
    assert "同一个角色" in response.json()["detail"]
    detail = client.get(f"/api/v1/characters/{created['id']}/detail").json()
    assert detail["gear"] == []


def test_import_rejects_claiming_missing_character(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    item = _genshin_preview(client, monkeypatch)
    response = _post(client, [_row(item, character_id=999)])
    assert response.status_code == 422
    assert client.get("/api/v1/characters", params={"game": "genshin"}).json()["items"] == []


def _account(client: TestClient, name: str, uid: str, game: str = "genshin") -> dict:
    response = client.post("/api/v1/accounts", json={"game": game, "name": name, "uid": uid})
    assert response.status_code == 201, response.text
    return response.json()


def test_import_binds_new_character_to_account(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    account = _account(client, "主号", "100000001")
    item = _genshin_preview(client, monkeypatch)
    response = client.post(
        "/api/v1/import",
        json={
            "game": "genshin",
            "uid": "100000001",
            "account_id": account["id"],
            "characters": [_row(item)],
        },
    )
    assert response.status_code == 200, response.text
    character_id = response.json()["characters"][0]["id"]
    detail = client.get(f"/api/v1/characters/{character_id}/detail").json()
    assert detail["character"]["account_id"] == account["id"]


def test_same_showcase_character_in_two_accounts_is_two_characters(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    main = _account(client, "主号", "100000001")
    alt = _account(client, "小号", "100000002")
    item = _genshin_preview(client, monkeypatch)

    def run(uid: str, account_id: int) -> int:
        response = client.post(
            "/api/v1/import",
            json={
                "game": "genshin",
                "uid": uid,
                "account_id": account_id,
                "characters": [_row(item)],
            },
        )
        assert response.status_code == 200, response.text
        return int(response.json()["characters"][0]["id"])

    first = run("100000001", main["id"])
    second = run("100000002", alt["id"])
    assert first != second


def test_import_rejects_claiming_another_accounts_character(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    main = _account(client, "主号", "100000001")
    alt = _account(client, "小号", "100000002")
    created = client.post(
        "/api/v1/characters", json={"name": "胡桃", "account_id": main["id"]}
    ).json()
    item = _genshin_preview(client, monkeypatch)
    response = client.post(
        "/api/v1/import",
        json={
            "game": "genshin",
            "uid": "100000002",
            "account_id": alt["id"],
            "characters": [_row(item, character_id=created["id"])],
        },
    )
    assert response.status_code == 422
    assert "另一个账号" in response.json()["detail"]


def test_import_rejects_account_of_another_game(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    hsr = _account(client, "星", "101000001", game="hsr")
    item = _genshin_preview(client, monkeypatch)
    response = client.post(
        "/api/v1/import",
        json={
            "game": "genshin",
            "uid": "100000001",
            "account_id": hsr["id"],
            "characters": [_row(item)],
        },
    )
    assert response.status_code == 422


def test_import_claims_unassigned_character_into_account(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    account = _account(client, "主号", "101000001", game="hsr")
    item = _preview(client, monkeypatch)  # 遐蝶，接口给了名字
    created = client.post(
        "/api/v1/characters", json={"name": item["name"], "game": "hsr"}
    ).json()
    assert created["account_id"] is None

    response = client.post(
        "/api/v1/import",
        json={
            "game": "hsr",
            "uid": "101000001",
            "account_id": account["id"],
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
    assert response.json()["characters"][0]["id"] == created["id"]
    detail = client.get(f"/api/v1/characters/{created['id']}/detail").json()
    assert detail["character"]["account_id"] == account["id"]
