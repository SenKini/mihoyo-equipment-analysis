"""命中概率与刷取成本：P_hit = p_set × p_slot × p_main × P_sub。"""

from __future__ import annotations

import math
from dataclasses import dataclass

from app.core.distribution import gain_probability
from app.core.sets import set_probability
from app.data.models import GameData, Slot

# 崩铁外圈/内圈、绝区零 4+2 都是两个套装各占一半；原神 4+1 的自由位不受套装限制。
SET_PROBABILITY = 0.5


@dataclass(frozen=True)
class SlotCost:
    """一个部位的刷取成本明细，界面直接展示这几项。"""

    slot_id: str
    main_stat_id: str
    current: int
    p_set: float
    p_slot: float
    p_main: float
    p_sub: float
    p_hit: float
    expected_runs: float
    stamina: float

    @property
    def half_runs(self) -> float:
        """50% 概率出货要刷几次。"""
        return self.expected_runs


def p_set(slot: Slot, set_code: str | None = None) -> float:
    """配装给了代号就按代号算；没给时退回静态数据的原生口径。"""
    if set_code is not None:
        return set_probability(set_code)
    return 1.0 if slot.set_role == "free" else SET_PROBABILITY


def slot_share(game: GameData, slot: Slot) -> float:
    """一次掉落落在这个部位上的概率：同一副本内部位均分（崩铁外圈 1/4、内圈 1/2）。"""
    return slot.slot_p if slot.slot_p is not None else game.slot_p


def half_life(p: float) -> float:
    """50% 命中所需的次数；p 为 0 时返回 inf。"""
    if p <= 0:
        return math.inf
    if p >= 1:
        return 1.0
    return math.log(0.5) / math.log(1.0 - p)


def slot_cost(
    game: GameData,
    slot: Slot,
    main_stat_id: str,
    counted_ids: tuple[str, ...],
    current: int,
    *,
    gain: int = 1,
    set_code: str | None = None,
) -> SlotCost:
    """算一个部位的完整成本；主词条不在该部位池里时抛 KeyError 由上层转 422。"""
    if not slot.has_main(main_stat_id):
        raise KeyError(f"{slot.label} 没有主词条 {main_stat_id}")

    p_main = slot.main_probability(main_stat_id)
    p_sub = gain_probability(game, slot, main_stat_id, counted_ids, current, gain)
    share = slot_share(game, slot)
    p_set_value = p_set(slot, set_code)
    p_hit = p_set_value * share * p_main * p_sub
    runs = half_life(p_hit)
    return SlotCost(
        slot_id=slot.id,
        main_stat_id=main_stat_id,
        current=current,
        p_set=p_set_value,
        p_slot=share,
        p_main=p_main,
        p_sub=p_sub,
        p_hit=p_hit,
        expected_runs=runs,
        stamina=runs * game.stamina,
    )
