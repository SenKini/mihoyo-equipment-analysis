"""盘点与成本：把库里的原始输入交给 core，算出界面要的数字。

纯函数：只接收静态数据与已读出的行，不碰数据库、不碰 FastAPI。
"""

from __future__ import annotations

import math

from app.core.cost import slot_cost
from app.core.distribution import piece_max_rolls
from app.core.rolls import read_rolls
from app.core.score import score_from_rolls
from app.core.sets import resolve_composition
from app.core.target import target_line
from app.data.models import GameData, Slot

DEFAULT_CONFIDENCE = 0.75


def budget_runs(game: GameData, target_days: int, daily_stamina: int) -> int:
    """目标线预算：天数 × 每天体力 ÷ 每次体力，向下取整。"""
    if game.stamina <= 0:
        return 0
    return max(0, int(target_days * daily_stamina // game.stamina))


def _finite(value: float, digits: int = 1) -> float | None:
    return None if math.isinf(value) else round(value, digits)


def readings(
    game: GameData, substats: list[dict], counted: tuple[str, ...]
) -> tuple[list[dict], int]:
    """每条副词条的显示值读成档数；返回逐条读数与计入词条总数。"""
    rows: list[dict] = []
    total = 0
    for raw in substats:
        stat = game.substat(raw["id"])
        given = raw.get("rolls")
        reading = read_rolls(
            stat,
            float(raw["value"]),
            game.max_rolls,
            given if isinstance(given, int) else None,
        )
        counted_now = stat.id in counted
        if counted_now:
            total += reading.rolls
        rows.append(
            {
                "id": stat.id,
                "label": stat.label,
                "value": float(raw["value"]),
                "rolls": reading.rolls,
                "exact": reading.exact,
                "candidates": list(reading.candidates),
                "nearest": reading.nearest,
                "guessed": reading.guessed,
                "counted": counted_now,
            }
        )
    return rows, total


def _cost_fields(
    game: GameData,
    slot: Slot,
    main_stat_id: str,
    counted: tuple[str, ...],
    current: int,
    composition: tuple[int, ...],
) -> dict:
    """主词条对得上、且配了期望词条时，才算得出这件的命中概率与成本。"""
    if not counted or not slot.has_main(main_stat_id):
        return {
            name: None
            for name in ("p_set", "p_slot", "p_main", "p_sub", "p_hit", "runs", "stamina")
        }
    cost = slot_cost(game, slot, main_stat_id, counted, current, composition)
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
    composition: tuple[int, ...],
    cap: int,
) -> dict:
    rows, total = readings(game, gear["substats"], counted)
    main_label = next((m.label for m in slot.main_stats if m.id == main_stat_id), "")
    row: dict = {
        "slot_id": slot.id,
        "label": slot.label,
        "set_role": slot.set_role,
        "gear_set_code": gear["set_code"],
        "main_stat_id": main_stat_id,
        "main_label": main_label,
        "current": total,
        "max_rolls": cap,
        "score": score_from_rolls(total, cap),
        "substats": rows,
        "target_rolls": 0,
    }
    row.update(_cost_fields(game, slot, main_stat_id, counted, total, composition))
    return row


def _build_rows(
    game: GameData,
    gear_rows: list[dict],
    mains: dict[str, str],
    counted: tuple[str, ...],
    composition: tuple[int, ...],
) -> list[dict]:
    """每个部位一行：有装备就读数，没录就留空；主词条优先用配置。"""
    by_slot = {row["slot_id"]: row for row in gear_rows}
    slots: list[dict] = []
    for slot in game.slots:
        gear = by_slot.get(slot.id)
        main_stat_id = mains.get(slot.id) or _default_main(game, slot, gear)
        cap = piece_max_rolls(game, slot, main_stat_id, counted)
        if gear is None or not main_stat_id:
            slots.append(_empty_slot(slot, main_stat_id, 0, cap))
            continue
        slots.append(_slot_row(game, slot, gear, main_stat_id, counted, composition, cap))
    return slots


def analyse(
    game: GameData,
    gear_rows: list[dict],
    config: dict | None,
    runs: int,
    confidence: float = DEFAULT_CONFIDENCE,
) -> dict:
    """一个角色的五个（或六个）部位 + 汇总。没录的部位 current 为 None。

    目标线不存库：每次按当前装备 + 期望词条 + 预算次数现算，取「confidence 把握至少能达到」的下分位。
    """
    config = config or {}
    counted = tuple(config.get("counted") or default_counted(game))
    mains: dict[str, str] = config.get("mains") or {}
    composition = resolve_composition(game, config.get("composition", config.get("sets")))
    slots = _build_rows(game, gear_rows, mains, counted, composition)

    tally = target_line(
        game,
        [(game.slot(s["slot_id"]), s["main_stat_id"], int(s["current"] or 0)) for s in slots],
        counted,
        runs,
        confidence,
        composition=composition,
    )
    target_rolls = int(tally["target"])
    for row in slots:
        row["target_rolls"] = target_rolls

    filled = [s for s in slots if s["current"] is not None]
    total = sum(int(s["current"]) for s in filled)
    total_score = round(sum(int(s["score"]) for s in filled) / max(len(filled), 1)) if filled else 0
    costed = [s for s in slots if s["stamina"] is not None]
    cheapest = min(costed, key=lambda s: float(s["stamina"])) if costed else None

    return {
        "target_rolls": target_rolls,
        "target_runs": runs,
        "target_confidence": confidence,
        "total_rolls": total,
        "gap": max(0, target_rolls - total),
        "filled_slots": len(filled),
        "slot_count": len(game.slots),
        "score": total_score,
        "counted": list(counted),
        "mains": {s["slot_id"]: s["main_stat_id"] for s in slots},
        "composition": list(composition),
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
    return readings(game, substats, counted)[1]


def _default_main(game: GameData, slot: Slot, gear: dict | None) -> str:
    """没配置时用装备自带的主词条；固定主词条的部位直接取唯一项。"""
    if gear is not None:
        return str(gear["main_stat_id"])
    if len(slot.main_stats) == 1:
        return slot.main_stats[0].id
    return ""


def _empty_slot(slot: Slot, main_stat_id: str, target_rolls: int, max_rolls: int) -> dict:
    return {
        "slot_id": slot.id,
        "label": slot.label,
        "set_role": slot.set_role,
        "gear_set_code": None,
        "main_stat_id": main_stat_id,
        "main_label": next((m.label for m in slot.main_stats if m.id == main_stat_id), ""),
        "current": None,
        "max_rolls": max_rolls,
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
