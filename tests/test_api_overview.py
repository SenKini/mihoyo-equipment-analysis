"""概览端点：按最便宜部位的体力升序。"""

from __future__ import annotations

from fastapi.testclient import TestClient

CONFIG = {
    "mains": {
        "flower": "hp_flat",
        "plume": "atk_flat",
        "sands": "atk_pct",
        "goblet": "dmg_pyro",
        "circlet": "crit_dmg",
    },
    "counted": ["crit_rate", "crit_dmg", "atk_pct", "em"],
}

GEAR = {
    "set_code": "A",
    "main_stat_id": "hp_flat",
    "substats": [{"id": "crit_rate", "value": 3.1}],
}


def test_empty_overview(client: TestClient) -> None:
    payload = client.get("/api/v1/overview", params={"game": "genshin"}).json()
    assert payload["items"] == []
    assert payload["target_runs"] == 378


def test_overview_lists_cheapest_first(client: TestClient) -> None:
    cid = int(client.post("/api/v1/characters", json={"name": "胡桃"}).json()["id"])
    client.put(f"/api/v1/characters/{cid}/config", json=CONFIG)
    client.put(f"/api/v1/characters/{cid}/gear/flower", json=GEAR)
    payload = client.get("/api/v1/overview", params={"game": "genshin"}).json()
    row = payload["items"][0]
    assert row["name"] == "胡桃"
    assert row["filled_slots"] == 1
    assert row["cheapest"]["slot_id"] == "flower"
    assert row["cheapest"]["stamina"] is not None


def test_other_game_is_not_listed(client: TestClient) -> None:
    client.post("/api/v1/characters", json={"name": "星", "game": "hsr"})
    payload = client.get("/api/v1/overview", params={"game": "genshin"}).json()
    assert payload["items"] == []


def test_overview_filters_by_account(client: TestClient) -> None:
    def account(name: str, uid: str) -> dict:
        return client.post(
            "/api/v1/accounts", json={"game": "genshin", "name": name, "uid": uid}
        ).json()

    main = account("主号", "100000001")
    alt = account("小号", "100000002")
    for name, account_id in (("胡桃", main["id"]), ("钟离", alt["id"]), ("甘雨", None)):
        client.post(
            "/api/v1/characters",
            json={"name": name, "game": "genshin", "account_id": account_id},
        )

    def names(value: str) -> list[str]:
        payload = client.get(
            "/api/v1/overview", params={"game": "genshin", "account": value}
        ).json()
        return [row["name"] for row in payload["items"]]

    assert names("all") == ["胡桃", "钟离", "甘雨"]
    assert names(str(main["id"])) == ["胡桃"]
    assert names(str(alt["id"])) == ["钟离"]
    assert names("none") == ["甘雨"]
    bad = client.get("/api/v1/overview", params={"game": "genshin", "account": "x"})
    assert bad.status_code == 422
