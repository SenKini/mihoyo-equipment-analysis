"""配装：哪个部位算套装位、哪个算单件。

p_set 只看这份配置，不再看静态数据里的 set_role。
默认配装取各游戏的原生口径：原神 空之杯单件 + 其余 A；崩铁外圈 A、内圈 B；
绝区零前 4 件 A、后 2 件 B。配置里缺的部位按默认补。
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence

from app.data.models import GameData, Slot

CODES = ("A", "B", "C")
SINGLE = "free"
ALL_CODES = (*CODES, SINGLE)


def default_sets(game: GameData) -> dict[str, str]:
    """各游戏的原生配装；老库没有 sets 列时也用它兜底。"""
    if game.game == "genshin":
        return {s.id: SINGLE if s.set_role == "free" else "A" for s in game.slots}
    if game.game == "hsr":
        return {s.id: "A" if s.set_group == "outer" else "B" for s in game.slots}
    return {s.id: "A" if index < 4 else "B" for index, s in enumerate(game.slots)}


def resolve_sets(game: GameData, stored: dict[str, str] | None) -> dict[str, str]:
    """把用户配置补成每个部位都有代号；未知部位或非法代号忽略，回落默认。"""
    sets = default_sets(game)
    for slot_id, code in (stored or {}).items():
        if slot_id in sets and code in ALL_CODES:
            sets[slot_id] = code
    return sets


def set_probability(set_code: str | None) -> float:
    """套装位一次掉出目标套装的概率是 1/2；单件位不受套装限制。"""
    if set_code is None:
        return 0.5
    return 1.0 if set_code == SINGLE else 0.5


def _names(slots: Sequence[Slot]) -> str:
    return "、".join(s.label for s in slots)


def _describe(game: GameData, sets: dict[str, str], slots: Sequence[Slot]) -> str:
    counts = Counter(sets[s.id] for s in slots)
    return "；".join(
        f"{'单件' if code == SINGLE else code} "
        f"{'、'.join(s.label for s in slots if sets[s.id] == code)}"
        for code in sorted(counts)
    )


def _check_genshin(game: GameData, sets: dict[str, str]) -> str | None:
    singles = [s for s in game.slots if sets[s.id] == SINGLE]
    if len(singles) != 1:
        return (
            f"原神要正好 1 件单件（4+1 或 2+2+1），现在有 {len(singles)} 件；"
            f"当前 {_describe(game, sets, list(game.slots))}"
        )
    rest = [s for s in game.slots if sets[s.id] != SINGLE]
    counts = Counter(sets[s.id] for s in rest)
    if len(counts) == 1 or sorted(counts.values()) == [2, 2]:
        return None
    return f"原神只能是 4+1 或 2+2+1，现在 {_describe(game, sets, rest)}"


def _check_hsr(game: GameData, sets: dict[str, str]) -> str | None:
    singles = [s for s in game.slots if sets[s.id] == SINGLE]
    if singles:
        return f"崩铁没有单件位：{_names(singles)}"
    for group, rule in (("outer", "4 件同套或 2+2"), ("inner", "2 件必须同套")):
        slots = [s for s in game.slots if s.set_group == group]
        if not slots:
            continue
        counts = Counter(sets[s.id] for s in slots)
        if group == "outer":
            ok = len(counts) == 1 or sorted(counts.values()) == [2, 2]
        else:
            ok = len(counts) == 1
        if not ok:
            where = "外圈" if group == "outer" else "内圈"
            return f"崩铁{where}只能 {rule}，现在 {_describe(game, sets, slots)}"
    return None


def _check_zzz(game: GameData, sets: dict[str, str]) -> str | None:
    singles = [s for s in game.slots if sets[s.id] == SINGLE]
    if singles:
        return f"绝区零没有单件位：{_names(singles)}"
    counts = Counter(sets[s.id] for s in game.slots)
    if sorted(counts.values()) in ([2, 4], [2, 2, 2]):
        return None
    return f"绝区零只能是 4+2 或 2+2+2，现在 {_describe(game, sets, game.slots)}"


def validate_sets(game: GameData, stored: dict[str, str]) -> str | None:
    """返回中文错误信息；合法时返回 None。"""
    for slot_id, code in stored.items():
        if slot_id not in game.slots_by_id:
            return f"{game.label} 没有部位 {slot_id}"
        if code not in ALL_CODES:
            return f"套装代号只能是 A/B/C/free，收到 {code}"
    sets = resolve_sets(game, stored)
    if game.game == "genshin":
        return _check_genshin(game, sets)
    if game.game == "hsr":
        return _check_hsr(game, sets)
    return _check_zzz(game, sets)
