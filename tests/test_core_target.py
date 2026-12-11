"""目标线：按装备与期望词条现算「75% 把握至少能达到」的下分位。"""

from __future__ import annotations

from app.core.target import _quantile, target_line
from app.data.loader import load_game
from app.service.analysis import default_counted


def _from_zero(game_id: str, runs: int) -> dict:
    game = load_game(game_id)
    slots = [(slot, slot.main_stats[0].id, 0) for slot in game.slots]
    return target_line(game, slots, default_counted(game), runs)


def test_no_budget_means_no_gain() -> None:
    game = load_game("genshin")
    slots = [(slot, slot.main_stats[0].id, 2) for slot in game.slots]
    result = target_line(game, slots, default_counted(game), 0)
    assert result["target"] == 10


def test_target_never_below_current() -> None:
    game = load_game("genshin")
    slots = [(slot, slot.main_stats[0].id, 5) for slot in game.slots]
    result = target_line(game, slots, default_counted(game), 60)
    assert result["target"] >= 25


def test_more_runs_never_lower() -> None:
    short = _from_zero("zzz", 60)
    long = _from_zero("zzz", 378)
    assert long["target"] >= short["target"] > 0
    assert long["expected"] >= short["expected"]


def test_quantile_is_reach_probability() -> None:
    """75% 把握 = P(总条数 ≥ target) ≥ 0.75，所以取分布的下分位（P25）。"""
    dist = {0: 0.1, 1: 0.3, 2: 0.4, 3: 0.2}
    # P(≥1) = 0.9，P(≥2) = 0.6：75% 把握只能承诺 1
    assert _quantile(dist, 0.25) == 1


def test_higher_confidence_never_raises_target() -> None:
    """把握越高目标越低；用上分位就会反过来。"""
    game = load_game("genshin")
    slots = [(slot, slot.main_stats[0].id, 0) for slot in game.slots]
    counted = default_counted(game)
    loose = target_line(game, slots, counted, 378, confidence=0.5)["target"]
    strict = target_line(game, slots, counted, 378, confidence=0.95)["target"]
    assert strict < loose


def test_quantile_ordering() -> None:
    game = load_game("genshin")
    slots = [(slot, slot.main_stats[0].id, 0) for slot in game.slots]
    counted = default_counted(game)
    low = target_line(game, slots, counted, 378, confidence=0.9)["target"]
    mid = target_line(game, slots, counted, 378, confidence=0.75)["target"]
    high = target_line(game, slots, counted, 378, confidence=0.5)["target"]
    assert low <= mid <= high


def test_unset_main_falls_back_to_pool_average() -> None:
    game = load_game("genshin")
    counted = default_counted(game)
    result = target_line(game, [(game.slot("sands"), None, 0)], counted, 378)
    assert result["skipped"] == []
    assert result["target"] > 0


def test_main_outside_pool_is_skipped() -> None:
    game = load_game("genshin")
    result = target_line(game, [(game.slot("flower"), "atk_pct", 0)], (), 378)
    assert result["target"] == 0
    assert result["skipped"] == ["flower"]


def test_composition_is_used_by_target_line() -> None:
    game = load_game("genshin")
    counted = default_counted(game)
    slots = [(game.slot("sands"), "atk_pct", 0)]
    result = target_line(game, slots, counted, 60, composition=(4, 1))
    assert result["target"] >= 0
    assert result["slots"][0]["q"] > 0


def test_hsr_groups_split_budget() -> None:
    game = load_game("hsr")
    slots = [(slot, slot.main_stats[0].id, 0) for slot in game.slots]
    result = target_line(game, slots, default_counted(game), 378)
    runs = {row["slot_id"]: row["group_runs"] for row in result["slots"]}
    assert runs["head"] + runs["orb"] == 378
    assert runs["head"] == runs["hands"] == runs["body"] == runs["feet"]
    assert runs["orb"] == runs["rope"]


def test_piece_cap_comes_from_configured_counted() -> None:
    """上限不是写死的 9：只勾双暴时一件最多 7 档，目标线也不会超过 5 × 7。"""
    game = load_game("genshin")
    counted = ("crit_rate", "crit_dmg")
    mains = {
        "flower": "hp_flat",
        "plume": "atk_flat",
        "sands": "atk_pct",
        "goblet": "dmg_pyro",
        "circlet": "atk_pct",
    }
    slots = [(game.slot(slot_id), main, 0) for slot_id, main in mains.items()]
    result = target_line(game, slots, counted, 100000)
    assert {row["max_rolls"] for row in result["slots"]} == {7}
    assert 0 < result["target"] <= 7 * len(slots)


def test_current_above_cap_is_clamped() -> None:
    """录进来的条数超过理论上限时，目标线不跟着飞。"""
    game = load_game("genshin")
    result = target_line(game, [(game.slot("sands"), "atk_pct", 99)], ("crit_rate",), 10)
    assert result["slots"][0]["max_rolls"] == 6
    assert result["target"] == 6
