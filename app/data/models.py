"""静态数据的只读对象：加载后不再变，索引在内存里。"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Substat:
    id: str
    label: str
    weight: float
    tiers: tuple[float, ...]
    tier_weights: tuple[float, ...]
    decimals: int


@dataclass(frozen=True)
class MainStat:
    id: str
    label: str
    p: float


@dataclass(frozen=True)
class Slot:
    id: str
    label: str
    set_role: str
    set_group: str
    main_stats: tuple[MainStat, ...]
    # 同一副本内部位均分一次掉落；不给就用游戏级的 slot_p（崩铁外圈 1/4、内圈 1/2）。
    slot_p: float | None = None

    def main_probability(self, stat_id: str) -> float:
        """主词条命中概率（百分比转成 0~1）；不在池里返回 0。"""
        for stat in self.main_stats:
            if stat.id == stat_id:
                return stat.p / 100.0
        return 0.0

    def has_main(self, stat_id: str) -> bool:
        return any(stat.id == stat_id for stat in self.main_stats)


@dataclass(frozen=True)
class GameMaps:
    """展柜接口字段到内部 id 的映射。套装不建表，导入时随手给代号。"""

    slots: dict[str, str]
    slots_by_id_suffix: dict[str, str]
    main_stats: dict[str, str]
    substats: dict[str, str]
    # 原神的强化记录 appendPropIdList 用数字前缀表示词条；其它游戏为空。
    append_stats: dict[str, str]


@dataclass(frozen=True)
class GameData:
    game: str
    label: str
    slots: tuple[Slot, ...]
    substats: tuple[Substat, ...]
    slot_p: float
    stamina: float
    initial_four_p: float
    upgrade_rolls: int
    max_rolls: int
    substats_by_id: dict[str, Substat]
    slots_by_id: dict[str, Slot]

    def slot(self, slot_id: str) -> Slot:
        try:
            return self.slots_by_id[slot_id]
        except KeyError as exc:
            raise KeyError(f"{self.game} 没有部位 {slot_id}") from exc

    def substat(self, substat_id: str) -> Substat:
        try:
            return self.substats_by_id[substat_id]
        except KeyError as exc:
            raise KeyError(f"{self.game} 没有副词条 {substat_id}") from exc


def build_game(
    *,
    game: str,
    label: str,
    slots: tuple[Slot, ...],
    substats: tuple[Substat, ...],
    slot_p: float,
    stamina: float,
    initial_four_p: float,
    upgrade_rolls: int,
    max_rolls: int,
) -> GameData:
    return GameData(
        game=game,
        label=label,
        slots=slots,
        substats=substats,
        slot_p=slot_p,
        stamina=stamina,
        initial_four_p=initial_four_p,
        upgrade_rolls=upgrade_rolls,
        max_rolls=max_rolls,
        substats_by_id={s.id: s for s in substats},
        slots_by_id={s.id: s for s in slots},
    )
