"""目标线：按装备与期望词条现算分位数。"""

from __future__ import annotations

from app.core.target import target_line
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


def test_quantile_ordering() -> None:
    game = load_game("genshin")
    slots = [(slot, slot.main_stats[0].id, 0) for slot in game.slots]
    counted = default_counted(game)
    low = target_line(game, slots, counted, 378, quantile=0.25)["target"]
    mid = target_line(game, slots, counted, 378, quantile=0.5)["target"]
    high = target_line(game, slots, counted, 378, quantile=0.75)["target"]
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


def test_single_slot_has_higher_q_than_set_slot() -> None:
    game = load_game("genshin")
    counted = default_counted(game)
    slots = [(game.slot("sands"), "atk_pct", 0)]
    single = target_line(game, slots, counted, 60, sets={"sands": "free"})
    normal = target_line(game, slots, counted, 60, sets={"sands": "A"})
    assert single["expected"] > normal["expected"]


def test_hsr_groups_split_budget() -> None:
    game = load_game("hsr")
    slots = [(slot, slot.main_stats[0].id, 0) for slot in game.slots]
    result = target_line(game, slots, default_counted(game), 378)
    runs = {row["slot_id"]: row["group_runs"] for row in result["slots"]}
    assert runs["head"] + runs["orb"] == 378
    assert runs["head"] == runs["hands"] == runs["body"] == runs["feet"]
    assert runs["orb"] == runs["rope"]
