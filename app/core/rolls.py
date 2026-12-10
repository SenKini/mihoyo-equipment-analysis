"""显示值 → 档数：一个副词条在装备上占了几档。

游戏里只显示四舍五入后的数值，所以「显示 7.0% 暴伤」可能是 1 档 6.99，也可能是别的组合。
这里把所有可达组合枚举出来，按概率取最可能的档数，并列取小；一个都凑不出来时，
按显示值最接近的那一档猜一个整数，仍然参与词条数计算。
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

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
    guessed: bool = False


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


@lru_cache(maxsize=4096)
def _scan(
    substat: Substat, displayed: float, max_rolls: int
) -> tuple[tuple[tuple[int, float], ...], tuple[tuple[int, tuple[float, float]], ...]]:
    """每个档数命中的概率，以及每个档数离显示值最近的组合。

    结果只取决于（副词条口径、显示值、档数上限），同一套入参算一次就够：
    概览页要把每个角色的副词条都反推一遍，重复读数占了大头。
    返回元组而不是字典，免得缓存里的东西被调用方改坏。
    """
    matched: list[tuple[int, float]] = []
    nearest_by_roll: list[tuple[int, tuple[float, float]]] = []
    for rolls in range(1, max_rolls + 1):
        distribution = _sum_distribution(substat.tiers, substat.tier_weights, rolls)
        p_hit = 0.0
        nearest_gap: float | None = None
        nearest_value: float | None = None
        for total, p in distribution.items():
            shown = display_round(total, substat.decimals)
            gap = abs(shown - displayed)
            if nearest_gap is None or gap < nearest_gap - 1e-12:
                nearest_gap = gap
                nearest_value = shown
            if _matches(substat, total, displayed):
                p_hit += p
        if p_hit > 0:
            matched.append((rolls, p_hit))
        if nearest_gap is not None and nearest_value is not None:
            nearest_by_roll.append((rolls, (nearest_gap, nearest_value)))
    return tuple(matched), tuple(nearest_by_roll)


def read_rolls(
    substat: Substat, displayed: float, max_rolls: int, given: int | None = None
) -> Reading:
    """把显示值读成档数。displayed 用游戏里的单位（百分比直接给 7.0）。

    given 是接口直接给出的档数（导入时用），有就照用，不再反推。
    """
    if given is not None and 1 <= given <= max_rolls:
        return Reading(rolls=given, exact=True, candidates=(given,), expected=float(given))

    matched, nearest_by_roll = _scan(substat, displayed, max_rolls)
    if not matched:
        guess, (_, nearest_value) = min(nearest_by_roll, key=lambda item: (item[1][0], item[0]))
        return Reading(
            rolls=guess,
            exact=False,
            candidates=(),
            expected=float(guess),
            nearest=nearest_value,
            delta=displayed - nearest_value,
            guessed=True,
        )

    total_p = sum(p for _, p in matched)
    best = min(matched, key=lambda item: (-item[1] / total_p, item[0]))[0]
    expected = sum(k * p for k, p in matched) / total_p
    candidates = tuple(k for k, _ in matched)
    return Reading(
        rolls=best,
        exact=len(candidates) == 1,
        candidates=candidates,
        expected=expected,
    )
