"""配装构成：只记整体是几件套，不记哪个部位穿哪套。

用户只关心"4+2""2+2+2"这种整体件数；具体哪件是 A、哪件是 B 由游戏里实际掉落决定，
录入时照实写，但不参与成本计算。套装系数按整体构成摊到每个部位：

- 非单件组：一次掉到目标套装的概率 1/2
- 单件组（只有原神有 1 件组）：不受套装限制，概率 1

5 件 4+1 的平均套装系数 = (4×0.5 + 1×1) / 5 = 0.6。
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Sequence

from app.data.models import GameData

CODES = ("A", "B", "C")
SINGLE = "free"
ALL_CODES = (*CODES, SINGLE)

# 各游戏能凑出的整体件数；顺序即界面里的选项顺序。
LEGAL: dict[str, tuple[tuple[int, ...], ...]] = {
    "genshin": ((4, 1), (2, 2, 1)),
    "hsr": ((4, 2), (2, 2, 2)),
    "zzz": ((4, 2), (2, 2, 2)),
}


def legal_compositions(game: GameData) -> tuple[tuple[int, ...], ...]:
    return LEGAL.get(game.game, ((len(game.slots),),))


def default_composition(game: GameData) -> tuple[int, ...]:
    return legal_compositions(game)[0]


def _clean(composition: Iterable[int], game: GameData) -> tuple[int, ...] | None:
    counts = tuple(int(value) for value in composition)
    if any(value <= 0 for value in counts):
        return None
    if sum(counts) != len(game.slots):
        return None
    return counts


def _from_legacy(game: GameData, stored: dict) -> tuple[int, ...] | None:
    """老库的 {部位: 代号} 只保留整体件数，丢掉部位映射。"""
    counts = Counter(code for code in stored.values() if code in ALL_CODES)
    if not counts:
        return None
    return _clean(sorted(counts.values(), reverse=True), game)


def resolve_composition(game: GameData, stored: object) -> tuple[int, ...]:
    """把配置读成合法整体件数；空值、老格式、坏值都回落到该游戏默认。"""
    if isinstance(stored, dict):
        composition = _from_legacy(game, stored)
    elif isinstance(stored, Sequence) and not isinstance(stored, (str, bytes)):
        composition = _clean(stored, game)
    else:
        composition = None
    if composition is None or composition not in legal_compositions(game):
        return default_composition(game)
    return composition


def validate_composition(game: GameData, stored: object) -> str | None:
    """返回中文错误信息；空值表示按默认，合法时返回 None。"""
    if stored is None or stored == [] or stored == {}:
        return None
    if isinstance(stored, dict):
        composition = _from_legacy(game, stored)
    elif isinstance(stored, Sequence) and not isinstance(stored, (str, bytes)):
        composition = _clean(stored, game)
    else:
        return f"配装构成必须是件数列表，收到 {stored!r}"
    if composition is None:
        return f"配装件数加起来要等于 {len(game.slots)} 件"
    if composition not in legal_compositions(game):
        allowed = " 或 ".join("+".join(str(n) for n in item) for item in legal_compositions(game))
        return f"{game.label} 只能配 {allowed}，收到 {'+'.join(str(n) for n in composition)}"
    return None


def set_probability(composition: Sequence[int]) -> float:
    """整体构成下，单个部位平均一次掉到目标套装的概率。"""
    total = sum(composition)
    if total <= 0:
        return 0.5
    singles = sum(count for count in composition if count == 1)
    return (total - singles) * 0.5 / total + singles / total
