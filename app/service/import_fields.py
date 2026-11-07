"""接口字段 → 内部装备行：数值换算、档数、主副词条校验。"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from app.data.models import GameData

PERCENT_STATS = {
    "hp_pct",
    "atk_pct",
    "def_pct",
    "crit_rate",
    "crit_dmg",
    "pen_rate",
    "energy_regen",
    "anomaly_control",
    "impact",
    "heal",
    "dmg_physical",
    "dmg_pyro",
    "dmg_hydro",
    "dmg_electro",
    "dmg_dendro",
    "dmg_anemo",
    "dmg_cryo",
    "dmg_geo",
    "dmg_fire",
    "dmg_ice",
    "dmg_lightning",
    "dmg_wind",
    "dmg_quantum",
    "dmg_imaginary",
    "dmg_ether",
    "dmg_electric",
}


def number(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def int_or_none(value: Any) -> int | None:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return None
    return parsed or None


def display_value(game_id: str, stat_id: str, raw: Any, rolls: int | None = None) -> float | None:
    """把接口数值换成游戏里显示的数字。

    绝区零的 PropertyValue 是单档基础值，PropertyLevel 是档数；百分比按万分数存。
    """
    text = str(raw).strip() if isinstance(raw, str) else raw
    if isinstance(text, str):
        text = text.replace("%", "")
    value = number(text)
    if value is None or value < 0:
        return None
    if game_id == "zzz":
        value *= rolls or 1
        if stat_id in PERCENT_STATS:
            value /= 100
    return round(value, 4)


def make_piece(
    *,
    slot_id: str,
    main_raw: str,
    set_id: str,
    subs_raw: Sequence[tuple[str, Any, int | None]],
    maps: Any,
    game: GameData,
    game_id: str,
    rolls_by_stat: dict[str, int] | None = None,
) -> tuple[dict | None, str | None]:
    main_id = maps.main_stats.get(main_raw)
    if main_id is None:
        return None, f"未知主词条 {main_raw}"
    if not game.slot(slot_id).has_main(main_id):
        return None, f"{game.slot(slot_id).label} 不应出现主词条 {main_id}"
    substats = []
    for sub_raw, value_raw, rolls_raw in subs_raw:
        sub_id = maps.substats.get(sub_raw)
        if sub_id is None:
            return None, f"未知副词条 {sub_raw}"
        rolls = rolls_raw if rolls_raw is not None else (rolls_by_stat or {}).get(sub_id)
        value = display_value(game_id, sub_id, value_raw, rolls)
        if value is None:
            return None, f"副词条 {sub_id} 的数值不合法"
        if sub_id == main_id:
            return None, "副词条与主词条相同"
        entry = {"id": sub_id, "value": value}
        if rolls is not None and 1 <= rolls <= game.max_rolls:
            entry["rolls"] = int(rolls)
        substats.append(entry)
    return {
        "slot_id": slot_id,
        "main_stat_id": main_id,
        "set_id": set_id,
        "substats": substats,
    }, None
