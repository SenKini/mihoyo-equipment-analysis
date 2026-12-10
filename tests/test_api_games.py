"""静态数据端点：池子要跟游戏走。"""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_genshin_has_five_slots_and_free_goblet(client: TestClient) -> None:
    payload = client.get("/api/v1/games/genshin").json()
    assert [slot["id"] for slot in payload["slots"]] == [
        "flower",
        "plume",
        "sands",
        "goblet",
        "circlet",
    ]
    assert payload["slots"][3]["set_role"] == "free"
    assert payload["stamina"] == 20


def test_hsr_has_six_slots_with_two_groups(client: TestClient) -> None:
    payload = client.get("/api/v1/games/hsr").json()
    assert len(payload["slots"]) == 6
    groups = {slot["set_group"] for slot in payload["slots"]}
    assert groups == {"outer", "inner"}


def test_zzz_has_six_slots(client: TestClient) -> None:
    assert len(client.get("/api/v1/games/zzz").json()["slots"]) == 6


def test_uid_length_follows_game(client: TestClient) -> None:
    assert client.get("/api/v1/games/genshin").json()["uid_length"] == 9
    assert client.get("/api/v1/games/hsr").json()["uid_length"] == 9
    assert client.get("/api/v1/games/zzz").json()["uid_length"] == 8


def test_unknown_game_is_422(client: TestClient) -> None:
    assert client.get("/api/v1/games/wuthering").status_code == 422
