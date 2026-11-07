import math

from app.core.cost import half_life, slot_cost
from app.core.distribution import count_distribution, gain_probability
from app.data.loader import load_game

GENSHIN = load_game("genshin")
HUTAO = ("crit_rate", "crit_dmg", "atk_pct", "em")


def test_distribution_sums_to_one() -> None:
    dist = count_distribution(GENSHIN, GENSHIN.slot("sands"), "atk_pct", HUTAO)
    assert math.isclose(sum(dist.values()), 1.0, abs_tol=1e-9)


def test_count_never_exceeds_nine() -> None:
    dist = count_distribution(GENSHIN, GENSHIN.slot("flower"), "hp_flat", HUTAO)
    assert max(dist) == 9


def test_main_stat_is_excluded_from_substat_pool() -> None:
    """主副不重复：空之杯主词条是生命值%时，副词条里不可能再出生命值%。"""
    dist = count_distribution(GENSHIN, GENSHIN.slot("goblet"), "hp_pct", ("hp_pct",))
    assert set(dist) == {0}
    assert math.isclose(dist[0], 1.0, abs_tol=1e-9)


def test_flower_is_cheaper_than_goblet() -> None:
    flower = slot_cost(GENSHIN, GENSHIN.slot("flower"), "hp_flat", HUTAO, 4)
    goblet = slot_cost(GENSHIN, GENSHIN.slot("goblet"), "dmg_pyro", HUTAO, 4)
    assert flower.stamina < goblet.stamina


def test_free_slot_ignores_set_probability() -> None:
    goblet = GENSHIN.slot("goblet")
    assert goblet.set_role == "free"
    cost = slot_cost(GENSHIN, goblet, "dmg_pyro", HUTAO, 4)
    assert cost.p_set == 1.0


def test_documented_baseline_for_hutao() -> None:
    cases = [
        ("flower", "hp_flat", 4, 560),
        ("plume", "atk_flat", 5, 1220),
        ("sands", "atk_pct", 3, 2300),
        ("circlet", "crit_dmg", 2, 3240),
        ("goblet", "dmg_pyro", 4, 7600),
    ]
    for slot_id, main, current, expected in cases:
        cost = slot_cost(GENSHIN, GENSHIN.slot(slot_id), main, HUTAO, current)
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
