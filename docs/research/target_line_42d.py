"""42 天目标线的可行性原型：预算内「最可能达到的最高词条总数」。

模型（与 docs/spec 需求文档 §5 一致）：
- 42 天自然体力 = 42 × 每日体力；除以单次体力得到总次数 R。
- 一次掉落只算「能装备的候选件」：套装对上的概率 p_set，主词条对上的概率 p_main，
  落到该部位的概率 1 / 副本内包含的部位数，所以候选件到达率
  q = p_set × (1 / 副本内部位数) × p_main。
- 单件计入词条数 X 的分布由 app.core.distribution 精确枚举给出。
- 刷 r 次，候选件数 N ~ Binomial(r, q)；最好那件 best 满足
  P(best <= c) = E[F(c)^N] = (1 - q + q·F(c))^r，
  于是 E[best | r] = Σ_{c=0..max-1} [1 - (1 - q + q·F(c))^r]。
- 副本之间可以分配次数：原神/绝区零只有 1 个副本，星铁外圈 4 + 内圈 2 两个副本；
  枚举分配，最大化 Σ E[best]。
- 目标线取最优分配下「词条总数」分布的 50% 分位（有一半把握达到的最高总数）。

两种口径：
- grouped：按实际副本分组（星铁外圈 1/4、内圈 1/2），推荐口径；
- uniform：沿用现有成本模块的单一 slot_p（星铁 1/6），用于看差多少。

简化：同副本内各部位候选件数实际是多项分布，这里按独立二项处理（期望不变）；
只算从零开始；主词条取标准输出向；4+1 的自由位按 p_set=1 计入。

运行：.venv\\Scripts\\python.exe docs/research/target_line_42d.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.core.cost import p_set  # noqa: E402
from app.core.distribution import count_distribution  # noqa: E402
from app.data.loader import load_game  # noqa: E402
from app.service.analysis import default_counted  # noqa: E402

DAILY_STAMINA = 180
DAYS = 42
PLAN = {
    "genshin": {
        "domains": [["flower", "plume", "sands", "goblet", "circlet"]],
        "mains": {
            "flower": "hp_flat",
            "plume": "atk_flat",
            "sands": "atk_pct",
            "goblet": "dmg_pyro",
            "circlet": "crit_dmg",
        },
    },
    "hsr": {
        "domains": [["head", "hands", "body", "feet"], ["orb", "rope"]],
        "mains": {
            "head": "hp_flat",
            "hands": "atk_flat",
            "body": "crit_dmg",
            "feet": "atk_pct",
            "orb": "dmg_fire",
            "rope": "atk_pct",
        },
    },
    "zzz": {
        "domains": [["slot1", "slot2", "slot3", "slot4", "slot5", "slot6"]],
        "mains": {
            "slot1": "hp_flat",
            "slot2": "atk_flat",
            "slot3": "def_flat",
            "slot4": "crit_dmg",
            "slot5": "dmg_fire",
            "slot6": "atk_pct",
        },
    },
}


def cdf(dist: dict[int, float]) -> list[float]:
    top = max(dist)
    out: list[float] = []
    acc = 0.0
    for c in range(top + 1):
        acc += dist.get(c, 0.0)
        out.append(min(acc, 1.0))
    return out


def expected_best(f: list[float], q: float, runs: int) -> float:
    return sum(1.0 - (1.0 - q + q * value) ** runs for value in f[:-1])


def best_pmf(f: list[float], q: float, runs: int) -> list[float]:
    out = [0.0] * len(f)
    for n in range(runs + 1):
        pn = math.comb(runs, n) * q**n * (1 - q) ** (runs - n)
        if pn < 1e-14:
            continue
        prev = 0.0
        for c, value in enumerate(f):
            cur = value**n
            out[c] += pn * (cur - prev)
            prev = cur
    return out


def convolve(a: list[float], b: list[float]) -> list[float]:
    out = [0.0] * (len(a) + len(b) - 1)
    for i, pa in enumerate(a):
        if pa == 0.0:
            continue
        for j, pb in enumerate(b):
            out[i + j] += pa * pb
    return out


def quantile(pmf: list[float], p: float) -> int:
    acc = 0.0
    for value, prob in enumerate(pmf):
        acc += prob
        if acc >= p:
            return value
    return len(pmf) - 1


class Model:
    """一个游戏 + 一种口径下的全部单件分布。"""

    def __init__(self, game_id: str, grouped: bool) -> None:
        self.game = load_game(game_id)
        plan = PLAN[game_id]
        self.mains = plan["mains"]
        if grouped:
            self.domains = plan["domains"]
        else:
            self.domains = [[slot.id for slot in self.game.slots]]
        counted = default_counted(self.game)
        self.slots = {slot.id: slot for slot in self.game.slots}
        self.stats: dict[str, tuple[list[float], float]] = {}
        for domain in self.domains:
            for slot_id in domain:
                slot = self.slots[slot_id]
                main_id = self.mains[slot_id]
                dist = count_distribution(self.game, slot, main_id, counted)
                q = p_set(slot) * (1.0 / len(domain)) * slot.main_probability(main_id)
                self.stats[slot_id] = (cdf(dist), q)

    def domain_expectation(self, domain: list[str], runs: int) -> float:
        return sum(expected_best(*self.stats[slot_id], runs) for slot_id in domain)

    def split(self, budget: int) -> list[int]:
        if len(self.domains) == 1:
            return [budget]
        best = max(
            range(budget + 1),
            key=lambda r: self.domain_expectation(self.domains[0], r)
            + self.domain_expectation(self.domains[1], budget - r),
        )
        return [best, budget - best]

    def total_pmf(self, split: list[int]) -> list[float]:
        out = [1.0]
        for index, domain in enumerate(self.domains):
            for slot_id in domain:
                f, q = self.stats[slot_id]
                out = convolve(out, best_pmf(f, q, split[index]))
        return out

    def report(self, budget: int, label: str) -> list[float]:
        split = self.split(budget)
        pmf = self.total_pmf(split)
        expected = sum(i * p for i, p in enumerate(pmf))
        print(f"  [{label}] 预算 {budget} 次，分配 {split}")
        for index, domain in enumerate(self.domains):
            parts = []
            for slot_id in domain:
                f, q = self.stats[slot_id]
                parts.append(f"{self.slots[slot_id].label} {expected_best(f, q, split[index]):.2f}")
            print(f"    副本 {index + 1}: " + " / ".join(parts))
        print(
            f"    期望 {expected:.2f} 条；"
            f"p25 {quantile(pmf, 0.25)} / p50 {quantile(pmf, 0.5)} / "
            f"p75 {quantile(pmf, 0.75)} / p90 {quantile(pmf, 0.9)}"
        )
        return pmf


def main() -> None:
    for game_id in ("genshin", "hsr", "zzz"):
        game = load_game(game_id)
        budget = int(DAYS * DAILY_STAMINA / game.stamina)
        print(f"== {game.label}")
        grouped = Model(game_id, grouped=True)
        grouped.report(budget, "按副本分组")
        uniform = Model(game_id, grouped=False)
        uniform.report(budget, "沿用 slot_p 统一")
        print()

    print("== 天数敏感性（按副本分组，p50 目标线）")
    for game_id in ("genshin", "hsr", "zzz"):
        game = load_game(game_id)
        model = Model(game_id, grouped=True)
        row = []
        for days in (14, 21, 42, 63):
            budget = int(days * DAILY_STAMINA / game.stamina)
            row.append(f"{days}天 {quantile(model.total_pmf(model.split(budget)), 0.5)} 条")
        print(f"  {game.label}: " + " / ".join(row))


if __name__ == "__main__":
    main()
