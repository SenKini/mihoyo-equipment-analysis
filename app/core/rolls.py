"""显示值 → 档数：一个副词条在装备上占了几档。

游戏里只显示四舍五入后的数值，所以「显示 7.0% 暴伤」可能是 1 档 6.99，也可能是别的组合。
这里把所有可达组合枚举出来，按概率取最可能的档数，并列取小；一个都凑不出来时给出最近可达值。
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from app.data.models import Substat


@dataclass(frozen=True)
class Reading:
    """一条副词条显示值的读数。"""

    rolls: int
    exact: bool
    candidates: tuple[int, ...]
    expected: float
    nearest: float | None = None
    delta: float | None = None


def display_round(value: float, decimals: int) -> float:
    """按游戏显示规则四舍五入（不是银行家舍入）。"""
    scale = 10.0**decimals
    return math.floor(value * scale + 0.5) / scale


def _sum_distribution(
    tiers: tuple[float, ...], weights: tuple[float, ...], rolls: int
) -> dict[float, float]:
    """k 档的数值和分布：{档位和: 概率}。"""
    probs: dict[float, float] = {0.0: 1.0}
    for _ in range(rolls):
        nxt: dict[float, float] = {}
        for total, p in probs.items():
            for value, w in zip(tiers, weights, strict=True):
                key = round(total + value, 6)
                nxt[key] = nxt.get(key, 0.0) + p * w
        probs = nxt
    return probs


def _matches(substat: Substat, total: float, displayed: float) -> bool:
    return abs(display_round(total, substat.decimals) - displayed) < 10.0 ** (-substat.decimals) / 2


def read_rolls(substat: Substat, displayed: float, max_rolls: int) -> Reading:
    """把显示值读成档数。displayed 用游戏里的单位（百分比直接给 7.0）。"""
    per_roll: dict[int, float] = {}
    matched: dict[int, float] = {}
    nearest_value: float | None = None
    nearest_gap: float | None = None

    for rolls in range(1, max_rolls + 1):
        distribution = _sum_distribution(substat.tiers, substat.tier_weights, rolls)
        p_hit = 0.0
        for total, p in distribution.items():
            shown = display_round(total, substat.decimals)
            gap = abs(shown - displayed)
            if nearest_gap is None or gap < nearest_gap - 1e-12:
                nearest_gap = gap
                nearest_value = shown
            if _matches(substat, total, displayed):
                p_hit += p
        per_roll[rolls] = p_hit
        if p_hit > 0:
            matched[rolls] = p_hit

    if not matched:
        return Reading(
            rolls=0,
            exact=False,
            candidates=(),
            expected=0.0,
            nearest=nearest_value,
            delta=(displayed - nearest_value) if nearest_value is not None else None,
        )

    total_p = sum(matched.values())
    best = min(matched, key=lambda k: (-matched[k] / total_p, k))
    expected = sum(k * p for k, p in matched.items()) / total_p
    candidates = tuple(sorted(matched))
    return Reading(
        rolls=best,
        exact=len(candidates) == 1,
        candidates=candidates,
        expected=expected,
    )
