import json
from copy import deepcopy
from pathlib import Path

import pytest
from app.data.loader import DataError
from app.service.imports import normalize


def _payload(name: str) -> dict:
    return json.loads((Path("tests/fixtures/enka") / name).read_text(encoding="utf-8"))


def test_genshin_normalizes_five_pieces() -> None:
    character = normalize("genshin", _payload("genshin.json"))[0]
    assert character["level"] == 90
    assert len(character["pieces"]) == 5
    assert {p["slot_id"] for p in character["pieces"]} == {
        "flower",
        "plume",
        "sands",
        "goblet",
        "circlet",
    }
    assert all(len(p["substats"]) == 4 for p in character["pieces"])


def test_genshin_uses_append_list_for_exact_rolls() -> None:
    character = normalize("genshin", _payload("genshin.json"))[0]
    for piece in character["pieces"]:
        assert all("rolls" in row for row in piece["substats"])
        assert sum(row["rolls"] for row in piece["substats"]) in {8, 9}
    first = {row["id"]: row["rolls"] for row in character["pieces"][0]["substats"]}
    assert first["crit_dmg"] == 3


def test_same_real_set_gets_same_letter() -> None:
    character = normalize("genshin", _payload("genshin.json"))[0]
    by_set: dict[str, set[str]] = {}
    for piece in character["pieces"]:
        by_set.setdefault(piece["set_id"], set()).add(piece["set_code"])
    assert all(len(codes) == 1 for codes in by_set.values())


def test_different_real_sets_get_different_letters() -> None:
    character = normalize("genshin", _payload("genshin.json"))[0]
    by_set: dict[str, str] = {}
    for piece in character["pieces"]:
        by_set.setdefault(piece["set_id"], piece["set_code"])
    assert len(set(by_set.values())) == len(by_set)


def test_hsr_uses_character_name_and_six_slots() -> None:
    character = normalize("hsr", _payload("hsr.json"))[0]
    assert character["name"] == "遐蝶"
    assert character["level"] == 80
    assert len(character["pieces"]) == 6
    assert all(1 <= row["rolls"] <= 6 for piece in character["pieces"] for row in piece["substats"])
    assert {p["slot_id"] for p in character["pieces"]} == {
        "head",
        "hands",
        "body",
        "feet",
        "orb",
        "rope",
    }


def test_zzz_converts_percent_values_and_splits_sets() -> None:
    character = normalize("zzz", _payload("zzz.json"))[0]
    assert character["level"] == 60
    assert len(character["pieces"]) == 6
    first = character["pieces"][0]
    stats = {row["id"]: row["value"] for row in first["substats"]}
    assert stats["crit_rate"] == 2.4
    assert stats["crit_dmg"] == 4.8
    assert stats["anomaly"] == 9.0
    assert [row["rolls"] for row in first["substats"]] == [1, 1, 1, 1]
    codes = {p["slot_id"]: p["set_code"] for p in character["pieces"]}
    assert codes["slot4"] != codes["slot5"]


def test_non_five_star_piece_is_skipped_with_reason() -> None:
    payload = _payload("genshin.json")
    payload["avatarInfoList"][0]["equipList"][0]["flat"]["rankLevel"] = 4
    character = normalize("genshin", payload)[0]
    assert len(character["pieces"]) == 4
    assert character["skipped"] == [{"slot_id": "flower", "reason": "不是 5★"}]


def test_unknown_main_stat_skips_only_that_piece() -> None:
    payload = deepcopy(_payload("genshin.json"))
    payload["avatarInfoList"][0]["equipList"][0]["flat"]["reliquaryMainstat"]["mainPropId"] = (
        "UNKNOWN"
    )
    character = normalize("genshin", payload)[0]
    assert len(character["pieces"]) == 4
    assert character["skipped"][0]["slot_id"] == "flower"
    assert "未知主词条" in character["skipped"][0]["reason"]


def test_normalize_rejects_unknown_game() -> None:
    with pytest.raises(DataError, match="未知游戏"):
        normalize("wuthering", {})


def test_every_game_gives_the_same_character_shape() -> None:
    """三个游戏进入同一套导入流程，字段与类型得一模一样。"""
    for game, fixture in (
        ("genshin", "genshin.json"),
        ("hsr", "hsr.json"),
        ("zzz", "zzz.json"),
    ):
        characters = normalize(game, _payload(fixture))
        assert characters, game
        for character in characters:
            assert set(character) == {"external_id", "name", "level", "pieces", "skipped"}, game
            assert isinstance(character["name"], str), game
            assert character["external_id"].isdigit(), game
            slots = {"slot_id", "main_stat_id", "set_id", "set_code"}
            assert all(slots <= set(piece) for piece in character["pieces"]), game


def test_name_is_empty_when_the_showcase_has_none() -> None:
    """接口不给名字就留空，不编一个假名字去认人。"""
    assert normalize("genshin", _payload("genshin.json"))[0]["name"] == ""
    assert normalize("zzz", _payload("zzz.json"))[0]["name"] == ""
    assert normalize("hsr", _payload("hsr.json"))[0]["name"] != ""
