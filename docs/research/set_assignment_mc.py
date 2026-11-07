"""42 天目标线的对照模拟：直接抽掉落，再暴力选最优 4+1 / 4+2 搭配。

解析原型 target_line_42d.py 用的是「每件独立、自由位固定」的口径，会低估约 2 条：
原神 4+1 的自由位其实可以放在任意部位，星铁要外圈 4 件同套、内圈 2 件同套，
绝区零要 4+2。这里直接模拟掉落，再枚举所有合法搭配取最大，验证目标线的量级。

运行：.venv\\Scripts\\python.exe docs/research/set_assignment_mc.py [模拟次数]
"""

from __future__ import annotations

import random
import sys
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.core.distribution import count_distribution  # noqa: E402
from app.data.loader import load_game  # noqa: E402
from app.service.analysis import default_counted  # noqa: E402
from docs.research.target_line_42d import DAILY_STAMINA, DAYS, PLAN  # noqa: E402

SIM = int(sys.argv[1]) if len(sys.argv) > 1 else 3000

# 星铁两个副本的分配：按解析原型的期望最优（外圈 230 / 内圈 148）。
HSR_SPLIT = [230, 148]


def sampler(dist: dict[int, float], rng: random.Random):
    """按分布抽一个整数词条数。"""
    values = sorted(dist)
    cum = []
    acc = 0.0
    for value in values:
        acc += dist[value]
        cum.append((acc, value))

    def draw() -> int:
        u = rng.random()
        for p, value in cum:
            if u <= p:
                return value
        return values[-1]

    return draw


def totals_for(game_id: str, runs_by_domain: list[int]) -> list[int]:
    game = load_game(game_id)
    counted = default_counted(game)
    mains = PLAN[game_id]["mains"]
    domains = PLAN[game_id]["domains"]
    rng = random.Random(20261107)

    draws = {}
    for slot in game.slots:
        draws[slot.id] = (
            sampler(count_distribution(game, slot, mains[slot.id], counted), rng),
            slot.main_probability(mains[slot.id]),
        )
    slots = [slot.id for slot in game.slots]

    def best_config(best_any: dict[str, int], best_set: dict[tuple[str, int], int]) -> int:
        if game_id == "genshin":
            best = 0
            for free in slots:
                for s in (0, 1):
                    total = best_any[free] + sum(best_set[(x, s)] for x in slots if x != free)
                    best = max(best, total)
            return best
        if game_id == "hsr":
            outer, inner = domains
            return sum(
                max(sum(best_set[(x, s)] for x in domain) for s in (0, 1)) for domain in (outer, inner)
            )
        # 绝区零 4+2：6 个部位里挑 4 个放同一套，另外 2 个放另一套
        best = 0
        for four in combinations(slots, 4):
            rest = [x for x in slots if x not in four]
            for s1 in (0, 1):
                for s2 in (0, 1):
                    total = sum(best_set[(x, s1)] for x in four) + sum(
                        best_set[(x, s2)] for x in rest
                    )
                    best = max(best, total)
        return best

    totals = []
    for _ in range(SIM):
        best_any = dict.fromkeys(slots, 0)
        best_set = {(s, i): 0 for s in slots for i in (0, 1)}
        for domain, runs in zip(domains, runs_by_domain):
            for _run in range(runs):
                slot = rng.choice(domain)
                set_index = rng.randrange(2)
                draw, p_main = draws[slot]
                if rng.random() < p_main:
                    value = draw()
                    best_set[(slot, set_index)] = max(best_set[(slot, set_index)], value)
                    best_any[slot] = max(best_any[slot], value)
        totals.append(best_config(best_any, best_set))
    return totals


def main() -> None:
    print(f"模拟 {SIM} 次；42 天 × {DAILY_STAMINA} 体力/天")
    for game_id in ("genshin", "hsr", "zzz"):
        game = load_game(game_id)
        budget = int(DAYS * DAILY_STAMINA / game.stamina)
        runs = HSR_SPLIT if game_id == "hsr" else [budget]
        totals = sorted(totals_for(game_id, runs))
        q = lambda p: totals[min(len(totals) - 1, int(p * len(totals)))]  # noqa: E731
        print(
            f"{game.label}: 均值 {sum(totals) / len(totals):.1f}  "
            f"p25 {q(0.25)} / p50 {q(0.5)} / p75 {q(0.75)} / p90 {q(0.9)} 条"
        )


if __name__ == "__main__":
    main()
