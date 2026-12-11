"""单件装备「计入词条数」的精确分布。

三条随机性：先抽几条副词条（加权无放回）、不够 4 条时补一条、再把 5 次强化分给 4 条。
状态数在千级，直接精确枚举，不需要蒙特卡洛。

枚举时不必逐条记强化落到哪个词条上：计入词条总数 = 起手里落了几条计入 + 落到这几条上的
强化次数。所以先按「落了几条」记账，再单独把强化落点铺开，同一种情况只算一次。
"""

from __future__ import annotations

from functools import lru_cache
from math import factorial

from app.data.models import GameData, Slot

PARTS = 4  # 一件装备永远 4 条副词条：起手抽 4 条，或抽 3 条再补一条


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


@lru_cache(maxsize=64)
def _counted_rolls(parts: int, upgrades: int, counted_parts: int) -> tuple[float, ...]:
    """upgrades 次强化里落到计入词条上的次数分布（下标就是次数）。

    多项分布对位置是对称的，所以「哪 counted_parts 条计入」不影响分布，取前几条即可。
    """
    out = [0.0] * (upgrades + 1)
    for counts, p in _upgrade_weights(upgrades, parts):
        out[sum(counts[:counted_parts])] += p
    return tuple(out)


def _pool_ids(game: GameData, slot: Slot, main_stat_id: str) -> tuple[str, ...]:
    """副词条池：去掉这件装备的主词条（主副不重复）。"""
    return tuple(s.id for s in game.substats if s.id != main_stat_id)


def piece_max_rolls(
    game: GameData, slot: Slot, main_stat_id: str, counted_ids: tuple[str, ...]
) -> int:
    """这一件的上限：起手能落几条计入词条，再加上全部强化都落在这几条上。

    上限取决于当前配置：只勾两种词条时凑不出 9 档；主词条也算在清单里时，
    它当不了副词条，起手就少一位。没有能计入的词条时是 0。
    """
    pool = set(_pool_ids(game, slot, main_stat_id))
    hits = min(PARTS, len({stat_id for stat_id in counted_ids if stat_id in pool}))
    if not hits:
        return 0
    # 每条副词条自身也有档数上限：强化次数再多也堆不上去
    return min(hits + game.upgrade_rolls, hits * game.max_rolls)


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
    total_w = sum(weights.values())
    dist: dict[int, float] = {}
    if game.initial_four_p > 0:
        bucket = _initial_bucket(pool, weights, total_w, counted, PARTS, game.initial_four_p)
        _spread(dist, bucket, game.upgrade_rolls)
    if game.initial_four_p < 1:
        bucket = _initial_bucket(
            pool, weights, total_w, counted, PARTS - 1, 1.0 - game.initial_four_p
        )
        _spread(dist, bucket, game.upgrade_rolls - 1)
    return dist


def _initial_bucket(
    pool: tuple[str, ...],
    weights: dict[str, float],
    total_w: float,
    counted: set[str],
    draws: int,
    p_draws: float,
) -> list[float]:
    """起手抽 draws 条（不满 PARTS 条时补一条）后，凑齐的 PARTS 条里有几条是计入词条。"""
    bucket = [0.0] * (PARTS + 1)
    for seq in _ordered_sequences(pool, draws):
        p_seq = p_draws * _sequence_probability(seq, weights, total_w)
        hits = sum(1 for sid in seq if sid in counted)
        if draws == PARTS:
            bucket[hits] += p_seq
            continue
        rest_w = total_w - sum(weights[s] for s in seq)
        for extra in pool:
            if extra in seq:
                continue
            bucket[hits + (extra in counted)] += p_seq * weights[extra] / rest_w
    return bucket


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


def _spread(dist: dict[int, float], bucket: list[float], upgrades: int) -> None:
    """把「落了几条计入」与「强化落在计入上的次数」拼成最终分布。"""
    for hits, prob in enumerate(bucket):
        if prob <= 0:
            continue
        for extra, p in enumerate(_counted_rolls(PARTS, upgrades, hits)):
            if p > 0:
                dist[hits + extra] = dist.get(hits + extra, 0.0) + prob * p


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
