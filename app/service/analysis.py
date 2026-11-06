"""盘点与成本：把库里的原始输入交给 core，算出界面要的数字。

纯函数：只接收静态数据与已读出的行，不碰数据库、不碰 FastAPI。
"""

from __future__ import annotations

import math

from app.core.cost import slot_cost
from app.core.rolls import read_rolls
from app.core.score import score_from_rolls
from app.data.models import GameData, Slot


def _finite(value: float, digits: int = 1) -> float | None:
    return None if math.isinf(value) else round(value, digits)


def _readings(
    game: GameData, substats: list[dict], counted: tuple[str, ...]
) -> tuple[list[dict], int]:
    """每条副词条的显示值读成档数；返回逐条读数与计入词条总数。"""
    readings = []
    total = 0
    for raw in substats:
        stat = game.substat(raw["id"])
        reading = read_rolls(stat, float(raw["value"]), game.max_rolls)
        counted_now = stat.id in counted
        if counted_now:
            total += reading.rolls
        readings.append(
            {
                "id": stat.id,
                "label": stat.label,
                "value": float(raw["value"]),
                "rolls": reading.rolls,
                "exact": reading.exact,
                "candidates": list(reading.candidates),
                "nearest": reading.nearest,
                "counted": counted_now,
            }
        )
    return readings, total


def _cost_fields(
    game: GameData, slot: Slot, main_stat_id: str, counted: tuple[str, ...], current: int
) -> dict:
    """主词条对得上、且配了期望词条时，才算得出这件的命中概率与成本。"""
    if not counted or not slot.has_main(main_stat_id):
        return {
            name: None
            for name in ("p_set", "p_slot", "p_main", "p_sub", "p_hit", "runs", "stamina")
        }
    cost = slot_cost(game, slot, main_stat_id, counted, current)
    return {
        "p_set": round(cost.p_set, 4),
        "p_slot": round(cost.p_slot, 4),
        "p_main": round(cost.p_main, 4),
        "p_sub": round(cost.p_sub, 4),
        "p_hit": cost.p_hit,
        "runs": _finite(cost.expected_runs),
        "stamina": _finite(cost.stamina, 0),
    }


def _slot_row(
    game: GameData,
    slot: Slot,
    gear: dict,
    main_stat_id: str,
    counted: tuple[str, ...],
    target_rolls: int,
) -> dict:
    readings, total = _readings(game, gear["substats"], counted)
    main_label = next((m.label for m in slot.main_stats if m.id == main_stat_id), "")
    row: dict = {
        "slot_id": slot.id,
        "label": slot.label,
        "set_role": slot.set_role,
        "set_code": gear["set_code"],
        "main_stat_id": main_stat_id,
        "main_label": main_label,
        "current": total,
        "score": score_from_rolls(total),
        "substats": readings,
        "target_rolls": target_rolls,
    }
    row.update(_cost_fields(game, slot, main_stat_id, counted, total))
    return row


def analyse(
    game: GameData,
    gear_rows: list[dict],
    config: dict | None,
    default_target: int,
) -> dict:
    """一个角色的五个（或六个）部位 + 汇总。没录的部位 current 为 None。"""
    config = config or {}
    counted = tuple(config.get("counted") or default_counted(game))
    target_rolls = int(config.get("target_rolls") or default_target)
    mains: dict[str, str] = config.get("mains") or {}
    by_slot = {row["slot_id"]: row for row in gear_rows}

    slots: list[dict] = []
    for slot in game.slots:
        gear = by_slot.get(slot.id)
        main_stat_id = mains.get(slot.id) or _default_main(game, slot, gear)
        if gear is None or not main_stat_id:
            slots.append(_empty_slot(slot, main_stat_id, target_rolls))
            continue
        slots.append(_slot_row(game, slot, gear, main_stat_id, counted, target_rolls))

    filled = [s for s in slots if s["current"] is not None]
    total = sum(int(s["current"]) for s in filled)
    total_score = round(sum(int(s["score"]) for s in filled) / max(len(filled), 1)) if filled else 0
    costed = [s for s in slots if s["stamina"] is not None]
    cheapest = min(costed, key=lambda s: float(s["stamina"])) if costed else None

    return {
        "target_rolls": target_rolls,
        "total_rolls": total,
        "gap": max(0, target_rolls - total),
        "filled_slots": len(filled),
        "slot_count": len(game.slots),
        "score": total_score,
        "counted": list(counted),
        "mains": {s["slot_id"]: s["main_stat_id"] for s in slots},
        "cheapest": _cheapest_view(cheapest),
        "slots": slots,
    }


def default_counted(game: GameData) -> tuple[str, ...]:
    """没配置时的期望词条：攻击% / 双暴 / 本游戏对应的第四项。"""
    by_game = {
        "genshin": ("crit_rate", "crit_dmg", "atk_pct", "em"),
        "hsr": ("crit_rate", "crit_dmg", "atk_pct", "spd"),
        "zzz": ("crit_rate", "crit_dmg", "atk_pct", "anomaly"),
    }
    wanted = by_game.get(game.game, ("crit_rate", "crit_dmg", "atk_pct"))
    return tuple(s for s in wanted if s in game.substats_by_id)


def counted_total(game: GameData, substats: list[dict], counted: tuple[str, ...]) -> int:
    """把一组副词条的显示值读成档数，只累加计入清单里的那些。"""
    return _readings(game, substats, counted)[1]


def _default_main(game: GameData, slot: Slot, gear: dict | None) -> str:
    """没配置时用装备自带的主词条；固定主词条的部位直接取唯一项。"""
    if gear is not None:
        return str(gear["main_stat_id"])
    if len(slot.main_stats) == 1:
        return slot.main_stats[0].id
    return ""


def _empty_slot(slot: Slot, main_stat_id: str, target_rolls: int) -> dict:
    return {
        "slot_id": slot.id,
        "label": slot.label,
        "set_role": slot.set_role,
        "set_code": None,
        "main_stat_id": main_stat_id,
        "main_label": next((m.label for m in slot.main_stats if m.id == main_stat_id), ""),
        "current": None,
        "score": None,
        "substats": [],
        "target_rolls": target_rolls,
        "p_set": None,
        "p_slot": None,
        "p_main": None,
        "p_sub": None,
        "p_hit": None,
        "runs": None,
        "stamina": None,
    }


def _cheapest_view(slot: dict | None) -> dict | None:
    if slot is None:
        return None
    return {
        "slot_id": slot["slot_id"],
        "label": slot["label"],
        "main_label": slot["main_label"],
        "runs": slot["runs"],
        "stamina": slot["stamina"],
        "p_hit": slot["p_hit"],
    }
