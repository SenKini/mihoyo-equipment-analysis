from app.core.rolls import display_round, read_rolls
from app.data.loader import load_game

GENSHIN = load_game("genshin")


def test_display_round_uses_half_up() -> None:
    assert display_round(18.65, 1) == 18.7
    assert display_round(6.99, 1) == 7.0
    assert display_round(19.45, 0) == 19


def test_reads_single_roll() -> None:
    em = GENSHIN.substat("em")
    reading = read_rolls(em, 18.7, GENSHIN.max_rolls)
    assert reading.rolls == 1
    assert reading.exact


def test_ambiguous_value_takes_smaller_rolls_on_tie() -> None:
    # 百分比攻击力 5.8% 可以是 1 档 5.83，也可以是多档凑出来；1 档概率最高
    atk = GENSHIN.substat("atk_pct")
    reading = read_rolls(atk, 5.8, GENSHIN.max_rolls)
    assert reading.rolls == 1
    assert reading.candidates == (1,)


def test_unreachable_value_guesses_nearest_rolls() -> None:
    # 攻击力百分比 5.0% 凑不出来：档位是 4.08 / 4.66 / 5.25 / 5.83
    atk = GENSHIN.substat("atk_pct")
    reading = read_rolls(atk, 5.0, GENSHIN.max_rolls)
    assert reading.rolls == 1
    assert reading.guessed
    assert not reading.exact
    assert reading.candidates == ()
    assert reading.nearest == 4.7
    assert reading.delta is not None and abs(reading.delta - 0.3) < 1e-6


def test_given_rolls_win_over_inference() -> None:
    atk = GENSHIN.substat("atk_pct")
    reading = read_rolls(atk, 5.0, GENSHIN.max_rolls, given=3)
    assert reading.rolls == 3
    assert reading.exact
    assert reading.candidates == (3,)
    assert not reading.guessed


def test_integer_display_substat_reads_exactly() -> None:
    # 元素精通显示为整数：18.65 会显示成 19，就是 1 档
    em = GENSHIN.substat("em")
    reading = read_rolls(em, 19, GENSHIN.max_rolls)
    assert reading.rolls == 1
    assert reading.exact


def test_zzz_fixed_tier_reads_rolls_by_value() -> None:
    zzz = load_game("zzz")
    crit = zzz.substat("crit_rate")
    reading = read_rolls(crit, 9.6, zzz.max_rolls)
    assert reading.rolls == 4
    assert reading.exact
