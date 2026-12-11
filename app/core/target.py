"""目标线：按当前装备与期望词条，实时算再刷 N 次后「75% 把握至少能达到」的词条总数。

模型：同一副本里的部位共享预算——每次 20 体力按 p_slot 掉该副本里的任意部位，
目标部位掉到「套装 + 主词条」都对的那件概率 q = p_set × p_slot × p_main；
每件候选的计入词条数服从 count_distribution。该部位最终取当前这件与候选里最好的那件。
预算是玩家分配的：按组的边际期望贪心分配（原神/绝区零一个组，崩铁外圈与内圈两个组），
再把各部位分布卷积起来取「至少达到」的下分位（目标线 = P(总数 ≥ target) ≥ 75% 的最大值）。

不建模：套装重排、散件位切换（每部位只看自己是否换件）。
"""

from __future__ import annotations

from collections.abc import Sequence

from app.core.cost import slot_share
from app.core.distribution import count_distribution, piece_max_rolls
from app.core.sets import default_composition, set_probability
from app.data.models import GameData, Slot

DEFAULT_GROUP = "all"


def _cdf(dist: dict[int, float], cap: int) -> list[float]:
    """把 {词条数: 概率} 变成 F[k]=P(单件 ≤ k)，k 取 0..cap。"""
    out: list[float] = []
    acc = 0.0
    for k in range(cap + 1):
        acc += dist.get(k, 0.0)
        out.append(min(1.0, acc))
    return out


def _expected_best(current: int, cdf: list[float], q: float, runs: int) -> float:
    """刷 runs 次后该部位最好一件的期望词条数＝E[max(当前这件, 候选里最好的)]。"""
    value = float(current)
    for k in range(current, len(cdf) - 1):
        miss = 1.0 - q + q * cdf[k]
        value += 1.0 - miss**runs
    return value


def _best_pmf(current: int, cdf: list[float], q: float, runs: int) -> dict[int, float]:
    """刷 runs 次后该部位最好一件的词条数分布，含当前这件兜底。"""
    pmf: dict[int, float] = {}
    prev = 0.0
    for k in range(current, len(cdf)):
        p_le = (1.0 - q + q * cdf[k]) ** runs
        pmf[k] = max(0.0, p_le - prev)
        prev = p_le
    return pmf


def _group_expected(parts: list[dict], runs: int) -> float:
    return sum(_expected_best(p["current"], p["cdf"], p["q"], runs) for p in parts)


def _allocate(groups: list[list[dict]], runs: int) -> list[int]:
    """按组的边际期望贪心分预算；组内各部位共享这份预算。

    每一步只算「再多给一次」的期望，上一轮算出的结果留着比，
    不必把同一份预算算两遍。
    """
    alloc = [0 for _ in groups]
    base = [_group_expected(parts, 0) for parts in groups]
    for _ in range(runs):
        nxt = [_group_expected(parts, alloc[i] + 1) for i, parts in enumerate(groups)]
        best_index = max(range(len(groups)), key=lambda i: nxt[i] - base[i])
        alloc[best_index] += 1
        base[best_index] = nxt[best_index]
    return alloc


def _convolve(left: dict[int, float], right: dict[int, float]) -> dict[int, float]:
    out: dict[int, float] = {}
    for a, pa in left.items():
        for b, pb in right.items():
            out[a + b] = out.get(a + b, 0.0) + pa * pb
    return out


def _quantile(dist: dict[int, float], quantile: float) -> int:
    """分布的下分位：返回使 P(总条数 ≤ k) ≥ quantile 的最小 k。

    「75% 把握能达到」要的正是这个：P(总条数 ≥ k) ≥ 1 − quantile。
    上分位只是「可能达到」，不能拿来当把握。
    """
    acc = 0.0
    for value in sorted(dist):
        acc += dist[value]
        if acc >= quantile - 1e-12:
            return value
    return max(dist) if dist else 0


def _build_parts(
    game: GameData,
    slots: Sequence[tuple[Slot, str | None, int]],
    counted: tuple[str, ...],
    composition: tuple[int, ...],
) -> tuple[list[dict], list[str]]:
    """主词条对得上、词条池可算的部位才参与；其余记进 skipped。"""
    parts: list[dict] = []
    skipped: list[str] = []
    for slot, main_stat_id, current in slots:
        if main_stat_id and not slot.has_main(main_stat_id):
            skipped.append(slot.id)
            continue
        if main_stat_id:
            pool_main = main_stat_id
            p_main = slot.main_probability(main_stat_id)
        else:
            # 主词条还没定：拿池子里最可能的那个当代表（分布只差一个副词条的位置），
            # 命中率按池子均分，避免"没配置"被算成刷不到。
            pool_main = max(slot.main_stats, key=lambda m: m.p).id
            p_main = 1.0 / max(len(slot.main_stats), 1)
        dist = count_distribution(game, slot, pool_main, counted)
        cap = piece_max_rolls(game, slot, pool_main, counted)
        parts.append(
            {
                "slot_id": slot.id,
                "current": min(current, cap),
                "cap": cap,
                "q": set_probability(composition) * slot_share(game, slot) * p_main,
                "cdf": _cdf(dist, cap),
            }
        )
    return parts, skipped


def _combine(groups: list[list[dict]], alloc: list[int]) -> tuple[dict[int, float], list[dict]]:
    """按分配到的次数算各部位分布，卷积成总分布，并攒出明细。"""
    total_dist: dict[int, float] = {0: 1.0}
    detail: list[dict] = []
    for group, group_runs in zip(groups, alloc, strict=True):
        for part in group:
            pmf = _best_pmf(part["current"], part["cdf"], part["q"], group_runs)
            total_dist = _convolve(total_dist, pmf)
            detail.append(
                {
                    "slot_id": part["slot_id"],
                    "current": part["current"],
                    "max_rolls": part["cap"],
                    "group_runs": group_runs,
                    "q": round(part["q"], 6),
                    "expected": round(
                        _expected_best(part["current"], part["cdf"], part["q"], group_runs), 3
                    ),
                }
            )
    return total_dist, detail


def target_line(
    game: GameData,
    slots: Sequence[tuple[Slot, str | None, int]],
    counted: tuple[str, ...],
    runs: int,
    confidence: float = 0.75,
    composition: tuple[int, ...] | None = None,
) -> dict:
    """返回 {target, expected, runs, confidence, slots[], skipped[]}。current 为 0 表示没录。

    target 是「这些次数全投进去，以 confidence 的把握至少能达到」的条数，
    所以取总条数分布的下分位 1 − confidence，不是上分位。
    每件的上限按当前期望词条现算（piece_max_rolls），不再是固定的 9 档。
    """
    parts, skipped = _build_parts(game, slots, counted, composition or default_composition(game))
    if not parts:
        empty = {"target": 0, "expected": 0.0, "runs": runs, "confidence": confidence}
        return {**empty, "slots": [], "skipped": skipped}

    by_group: dict[str, list[dict]] = {}
    for part in parts:
        slot = game.slots_by_id[part["slot_id"]]
        by_group.setdefault(slot.set_group or DEFAULT_GROUP, []).append(part)
    groups = list(by_group.values())
    alloc = _allocate(groups, runs) if counted else [0 for _ in groups]
    total_dist, detail = _combine(groups, alloc)
    return {
        "target": _quantile(total_dist, 1.0 - confidence),
        "expected": round(sum(d["expected"] for d in detail), 2),
        "runs": runs,
        "confidence": confidence,
        "slots": detail,
        "skipped": skipped,
    }
