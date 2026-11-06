"""单件装备「计入词条数」的精确分布。

三条随机性：先抽几条副词条（加权无放回）、不够 4 条时补一条、再把 5 次强化分给 4 条。
状态数在千级，直接精确枚举，不需要蒙特卡洛。
"""

from __future__ import annotations

from functools import lru_cache
from math import factorial

from app.data.models import GameData, Slot


def _compositions(total: int, parts: int) -> list[tuple[int, ...]]:
    """把 total 拆成 parts 个非负整数（有序）。"""
    if parts == 1:
        return [(total,)]
    out: list[tuple[int, ...]] = []
    for first in range(total + 1):
        for rest in _compositions(total - first, parts - 1):
            out.append((first, *rest))
    return out


@lru_cache(maxsize=16)
def _upgrade_weights(rolls: int, parts: int) -> tuple[tuple[tuple[int, ...], float], ...]:
    """强化分配的多项分布：每次等概率落在 parts 条之一。"""
    outcomes = []
    for counts in _compositions(rolls, parts):
        ways = factorial(rolls)
        for c in counts:
            ways //= factorial(c)
        outcomes.append((counts, ways / (parts**rolls)))
    return tuple(outcomes)


def _pool_ids(game: GameData, slot: Slot, main_stat_id: str) -> tuple[str, ...]:
    """副词条池：去掉这件装备的主词条（主副不重复）。"""
    return tuple(s.id for s in game.substats if s.id != main_stat_id)


_CACHE: dict[tuple[str, str, str, tuple[str, ...]], dict[int, float]] = {}


def count_distribution(
    game: GameData, slot: Slot, main_stat_id: str, counted_ids: tuple[str, ...]
) -> dict[int, float]:
    """返回 {计入词条数: 概率}，键为 0..9 的整数。同一套入参只算一次。"""
    key = (game.game, slot.id, main_stat_id, tuple(sorted(counted_ids)))
    cached = _CACHE.get(key)
    if cached is None:
        cached = _compute(game, slot, main_stat_id, tuple(sorted(counted_ids)))
        _CACHE[key] = cached
    return cached


def _compute(
    game: GameData, slot: Slot, main_stat_id: str, counted_ids: tuple[str, ...]
) -> dict[int, float]:
    counted = set(counted_ids)
    pool = _pool_ids(game, slot, main_stat_id)
    weights = {sid: game.substat(sid).weight for sid in pool}
    dist: dict[int, float] = {}

    total_w = sum(weights.values())
    for initial in (4, 3):
        p_initial = game.initial_four_p if initial == 4 else 1.0 - game.initial_four_p
        if p_initial <= 0:
            continue
        for seq in _ordered_sequences(pool, initial):
            p_seq = _sequence_probability(seq, weights, total_w)
            if initial == 4:
                _accumulate(dist, seq, game.upgrade_rolls, counted, p_initial * p_seq, game)
                continue
            for extra in pool:
                if extra in seq:
                    continue
                p_extra = weights[extra] / (total_w - sum(weights[s] for s in seq))
                filled = (*seq, extra)
                _accumulate(
                    dist, filled, game.upgrade_rolls - 1, counted, p_initial * p_seq * p_extra, game
                )
    return dist


def _ordered_sequences(pool: tuple[str, ...], size: int) -> list[tuple[str, ...]]:
    if size == 0:
        return [()]
    out: list[tuple[str, ...]] = []
    for sid in pool:
        rest = tuple(x for x in pool if x != sid)
        for tail in _ordered_sequences(rest, size - 1):
            out.append((sid, *tail))
    return out


def _sequence_probability(seq: tuple[str, ...], weights: dict[str, float], total_w: float) -> float:
    p = 1.0
    remaining = total_w
    for sid in seq:
        p *= weights[sid] / remaining
        remaining -= weights[sid]
    return p


def _accumulate(
    dist: dict[int, float],
    substats: tuple[str, ...],
    upgrades: int,
    counted: set[str],
    prob: float,
    game: GameData,
) -> None:
    parts = len(substats)
    for counts, p in _upgrade_weights(upgrades, parts):
        total = 0
        for sid, extra in zip(substats, counts, strict=True):
            if sid in counted:
                total += 1 + extra
        dist[total] = dist.get(total, 0.0) + prob * p


def gain_probability(
    game: GameData,
    slot: Slot,
    main_stat_id: str,
    counted_ids: tuple[str, ...],
    current: int,
    gain: int = 1,
) -> float:
    """新掉一件（套装/部位/主词条都对）后，计入词条数至少涨 gain 的概率。"""
    dist = count_distribution(game, slot, main_stat_id, counted_ids)
    threshold = current + gain
    return sum(p for c, p in dist.items() if c >= threshold)
