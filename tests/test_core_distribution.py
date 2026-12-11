import math

import pytest
from app.core.cost import half_life, slot_cost
from app.core.distribution import count_distribution, gain_probability, piece_max_rolls
from app.core.sets import set_probability
from app.data.loader import load_game

GENSHIN = load_game("genshin")
HUTAO = ("crit_rate", "crit_dmg", "atk_pct", "em")


def test_distribution_sums_to_one() -> None:
    dist = count_distribution(GENSHIN, GENSHIN.slot("sands"), "atk_pct", HUTAO)
    assert math.isclose(sum(dist.values()), 1.0, abs_tol=1e-9)


def test_count_never_exceeds_nine() -> None:
    dist = count_distribution(GENSHIN, GENSHIN.slot("flower"), "hp_flat", HUTAO)
    assert max(dist) == 9


def test_piece_cap_follows_configured_counted() -> None:
    """上限 = 起手能落几条计入 + 5 次强化，不再写死 9。"""
    sands = GENSHIN.slot("sands")
    flower = GENSHIN.slot("flower")
    goblet = GENSHIN.slot("goblet")
    # 主词条也在清单里：它当不了副词条，起手少一位
    assert piece_max_rolls(GENSHIN, sands, "atk_pct", HUTAO) == 8
    assert piece_max_rolls(GENSHIN, flower, "hp_flat", HUTAO) == 9
    assert piece_max_rolls(GENSHIN, sands, "atk_pct", ("crit_rate", "crit_dmg")) == 7
    assert piece_max_rolls(GENSHIN, flower, "hp_flat", ("crit_rate",)) == 6
    # 勾的词条正好是主词条：一件也计不了
    assert piece_max_rolls(GENSHIN, goblet, "hp_pct", ("hp_pct",)) == 0
    # 主词条没定：按全部副词条算
    assert piece_max_rolls(GENSHIN, sands, "", HUTAO) == 9


def test_main_stat_is_excluded_from_substat_pool() -> None:
    """主副不重复：空之杯主词条是生命值%时，副词条里不可能再出生命值%。"""
    dist = count_distribution(GENSHIN, GENSHIN.slot("goblet"), "hp_pct", ("hp_pct",))
    assert set(dist) == {0}
    assert math.isclose(dist[0], 1.0, abs_tol=1e-9)


def test_flower_is_cheaper_than_goblet() -> None:
    flower = slot_cost(GENSHIN, GENSHIN.slot("flower"), "hp_flat", HUTAO, 4, (4, 1))
    goblet = slot_cost(GENSHIN, GENSHIN.slot("goblet"), "dmg_pyro", HUTAO, 4, (4, 1))
    assert flower.stamina < goblet.stamina


def test_composition_spreads_single_slot() -> None:
    assert set_probability([4, 1]) == pytest.approx(0.6)
    cost = slot_cost(GENSHIN, GENSHIN.slot("goblet"), "dmg_pyro", HUTAO, 4, (4, 1))
    assert cost.p_set == pytest.approx(0.6)


def test_documented_baseline_for_hutao() -> None:
    cases = [
        ("flower", "hp_flat", 4, 467),
        ("plume", "atk_flat", 5, 1017),
        ("sands", "atk_pct", 3, 1917),
        ("circlet", "crit_dmg", 2, 2700),
        ("goblet", "dmg_pyro", 4, 12667),
    ]
    for slot_id, main, current, expected in cases:
        cost = slot_cost(GENSHIN, GENSHIN.slot(slot_id), main, HUTAO, current, (4, 1))
        assert abs(cost.stamina - expected) <= expected * 0.01


def test_half_life_is_monotone() -> None:
    assert half_life(0.5) == 1.0
    assert math.isinf(half_life(0.0))
    assert half_life(0.01) > half_life(0.1)


def test_gain_probability_drops_with_higher_bar() -> None:
    slot = GENSHIN.slot("sands")
    low = gain_probability(GENSHIN, slot, "atk_pct", HUTAO, 2)
    high = gain_probability(GENSHIN, slot, "atk_pct", HUTAO, 6)
    assert low > high
