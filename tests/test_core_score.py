from app.core.rolls import read_rolls
from app.core.score import score_from_rolls
from app.data.loader import load_game


def test_score_is_percentage_of_piece_cap() -> None:
    assert score_from_rolls(9, 9) == 100
    assert score_from_rolls(4, 9) == 44
    assert score_from_rolls(0, 9) == 0
    # 上限跟着当前配置走：只勾两条词条时满值就是 7 档
    assert score_from_rolls(7, 7) == 100
    assert score_from_rolls(3, 7) == 43
    assert score_from_rolls(5, 0) == 0


def test_design_entry_sample_totals_nine_rolls() -> None:
    genshin = load_game("genshin")
    rows = [("crit_rate", 6.6), ("crit_dmg", 6.2), ("atk_pct", 5.3), ("def_pct", 32.1)]
    total = 0
    counted = 0
    for stat_id, shown in rows:
        reading = read_rolls(genshin.substat(stat_id), shown, genshin.max_rolls)
        assert reading.rolls > 0
        total += reading.rolls
        if stat_id != "def_pct":
            counted += reading.rolls
    assert total == 9
    assert counted == 4
