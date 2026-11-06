"""校准脚本：打印三游戏代表性部位的刷取成本，用来和文档基准对数。

用法：python scripts/calibrate.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.cost import slot_cost
from app.data.loader import load_game

# 每个游戏挑一个「暴击流」式配置：计入双暴 + 攻击% + 精通（崩铁为速度，绝区零为异常精通）
CASES: dict[str, tuple[tuple[str, ...], list[tuple[str, str, int]]]] = {
    "genshin": (
        ("crit_rate", "crit_dmg", "atk_pct", "em"),
        [
            ("flower", "hp_flat", 4),
            ("plume", "atk_flat", 5),
            ("sands", "atk_pct", 3),
            ("goblet", "dmg_pyro", 4),
            ("circlet", "crit_dmg", 2),
        ],
    ),
    "hsr": (
        ("crit_rate", "crit_dmg", "atk_pct", "spd"),
        [
            ("head", "hp_flat", 3),
            ("hands", "atk_flat", 4),
            ("body", "crit_rate", 2),
            ("feet", "atk_pct", 3),
            ("orb", "dmg_fire", 4),
            ("rope", "atk_pct", 2),
        ],
    ),
    "zzz": (
        ("crit_rate", "crit_dmg", "atk_pct", "anomaly"),
        [
            ("slot1", "hp_flat", 3),
            ("slot2", "atk_flat", 4),
            ("slot3", "def_flat", 2),
            ("slot4", "crit_rate", 2),
            ("slot5", "dmg_fire", 3),
            ("slot6", "atk_pct", 3),
        ],
    ),
}


def main() -> int:
    for game_id, (counted, slots) in CASES.items():
        game = load_game(game_id)
        print(f"\n== {game.label} · 计入 {', '.join(game.substat(s).label for s in counted)} ==")
        print(f"{'部位':<10}{'主词条':<16}{'当前':>4}{'单次命中':>10}{'次数':>10}{'体力':>10}")
        for slot_id, main_id, current in slots:
            slot = game.slot(slot_id)
            main = next(m.label for m in slot.main_stats if m.id == main_id)
            cost = slot_cost(game, slot, main_id, counted, current)
            print(
                f"{slot.label:<10}{main:<16}{current:>4}{cost.p_hit * 100:>9.2f}%"
                f"{cost.expected_runs:>10.0f}{cost.stamina:>10.0f}"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
