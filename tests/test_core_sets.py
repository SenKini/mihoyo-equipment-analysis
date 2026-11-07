"""配装：默认口径、合法组合与 p_set。"""

from __future__ import annotations

from app.core.sets import default_sets, resolve_sets, set_probability, validate_sets
from app.data.loader import load_game


def test_default_sets_follow_each_game() -> None:
    genshin = default_sets(load_game("genshin"))
    assert genshin["goblet"] == "free"
    assert {genshin[s.id] for s in load_game("genshin").slots if s.id != "goblet"} == {"A"}

    hsr = default_sets(load_game("hsr"))
    assert {hsr[s.id] for s in load_game("hsr").slots if s.set_group == "outer"} == {"A"}
    assert hsr["orb"] == hsr["rope"] == "B"

    zzz = default_sets(load_game("zzz"))
    assert [zzz[s.id] for s in load_game("zzz").slots] == ["A", "A", "A", "A", "B", "B"]


def test_resolve_fills_missing_and_ignores_unknown() -> None:
    game = load_game("genshin")
    sets = resolve_sets(game, {"goblet": "B", "nope": "A", "flower": "Z"})
    assert sets["goblet"] == "B"
    assert sets["flower"] == "A"
    assert "nope" not in sets


def test_genshin_accepts_4_plus_1_and_2_plus_2_plus_1() -> None:
    game = load_game("genshin")
    assert validate_sets(game, {"goblet": "free"}) is None
    mixed = {"flower": "A", "plume": "A", "sands": "B", "goblet": "free", "circlet": "B"}
    assert validate_sets(game, mixed) is None


def test_genshin_rejects_3_plus_2() -> None:
    game = load_game("genshin")
    problem = validate_sets(game, {"sands": "B", "goblet": "B", "circlet": "B"})
    assert problem is not None
    assert "空之杯" in problem


def test_genshin_rejects_more_than_one_single() -> None:
    game = load_game("genshin")
    problem = validate_sets(game, {"goblet": "free", "sands": "free"})
    assert problem is not None
    assert "单件" in problem
    assert "free" not in problem


def test_hsr_accepts_4_and_2_plus_2() -> None:
    game = load_game("hsr")
    assert validate_sets(game, {}) is None
    split = {"head": "A", "hands": "A", "body": "B", "feet": "B", "orb": "C", "rope": "C"}
    assert validate_sets(game, split) is None


def test_hsr_rejects_bad_outer_and_single() -> None:
    game = load_game("hsr")
    problem = validate_sets(game, {"body": "B", "feet": "C"})
    assert problem is not None
    assert "外圈" in problem
    single = validate_sets(game, {"orb": "free", "rope": "free"})
    assert single is not None
    assert "单件" in single


def test_zzz_accepts_4_plus_2_and_2_plus_2_plus_2() -> None:
    game = load_game("zzz")
    assert validate_sets(game, {}) is None
    split = {
        "slot1": "A",
        "slot2": "A",
        "slot3": "B",
        "slot4": "B",
        "slot5": "C",
        "slot6": "C",
    }
    assert validate_sets(game, split) is None


def test_zzz_rejects_single_and_3_plus_3() -> None:
    game = load_game("zzz")
    single = validate_sets(game, {"slot1": "free"})
    assert single is not None
    assert "单件" in single
    bad = validate_sets(game, {"slot4": "B", "slot5": "B", "slot6": "B"})
    assert bad is not None
    assert "4+2" in bad


def test_set_probability() -> None:
    assert set_probability("free") == 1.0
    assert set_probability("A") == 0.5
    assert set_probability(None) == 0.5
