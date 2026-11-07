"""静态数据加载：只读、进程内校验 schema_version。"""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

from app.data.models import GameData, GameMaps, MainStat, Slot, Substat, build_game
from app.paths import data_dir

SCHEMA_VERSION = 1
GAME_IDS = ("genshin", "hsr", "zzz")
_MAIN_STAT_SUM_TOLERANCE = 0.06


class DataError(RuntimeError):
    """静态数据缺失、版本不符或字段不合法。"""


@lru_cache(maxsize=16)
def _read(path_text: str) -> dict[str, Any]:
    path = data_dir() / path_text
    if not path.exists():
        raise DataError(f"静态数据缺失：{path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        raise DataError(f"{path_text} 不是合法 JSON：第 {exc.lineno} 行 {exc.msg}") from exc
    found = data.get("schema_version")
    if found != SCHEMA_VERSION:
        raise DataError(f"{path_text} 的 schema_version 是 {found}，程序要求 {SCHEMA_VERSION}")
    return data


def load_meta() -> dict[str, Any]:
    """版本与支持的游戏列表。"""
    return _read("meta.json")


def _require(data: dict[str, Any], key: str, where: str) -> Any:
    if key not in data:
        raise DataError(f"{where} 缺少字段 {key}")
    return data[key]


def _substat(raw: dict[str, Any], where: str) -> Substat:
    tiers = tuple(float(v) for v in _require(raw, "tiers", where))
    weights = tuple(float(v) for v in _require(raw, "tier_weights", where))
    if not tiers or len(tiers) != len(weights):
        raise DataError(f"{where} 的 tiers 与 tier_weights 长度不一致")
    if any(t <= 0 for t in tiers):
        raise DataError(f"{where} 的档位值必须为正")
    return Substat(
        id=str(_require(raw, "id", where)),
        label=str(_require(raw, "label", where)),
        weight=float(_require(raw, "weight", where)),
        tiers=tiers,
        tier_weights=weights,
        decimals=int(_require(raw, "decimals", where)),
    )


def _slot(raw: dict[str, Any], where: str) -> Slot:
    mains = tuple(
        MainStat(
            id=str(_require(m, "id", f"{where}.main_stats")),
            label=str(_require(m, "label", f"{where}.main_stats")),
            p=float(_require(m, "p", f"{where}.main_stats")),
        )
        for m in _require(raw, "main_stats", where)
    )
    total = sum(m.p for m in mains)
    if abs(total - 100.0) > _MAIN_STAT_SUM_TOLERANCE:
        raise DataError(f"{where} 的主词条概率合计 {total:.2f}%，应为 100%")
    return Slot(
        id=str(_require(raw, "id", where)),
        label=str(_require(raw, "label", where)),
        set_role=str(raw.get("set_role", "set")),
        set_group=str(raw.get("set_group", "")),
        main_stats=mains,
        slot_p=float(raw["slot_p"]) if "slot_p" in raw else None,
    )


@lru_cache(maxsize=8)
def load_game(game: str) -> GameData:
    """按游戏加载全部静态数据，返回带索引的只读对象。"""
    if game not in GAME_IDS:
        raise DataError(f"未知游戏：{game}")
    raw = _read(f"games/{game}.json")
    where = f"games/{game}.json"
    if raw.get("game") != game:
        raise DataError(f"{where} 的 game 字段与文件名不一致")

    drop = _require(raw, "drop", where)
    rules = _require(raw, "rules", where)
    slots = tuple(_slot(s, f"{where}#slot") for s in _require(raw, "slots", where))
    subs = tuple(_substat(s, f"{where}#substat") for s in _require(raw, "substats", where))
    if len({s.id for s in subs}) != len(subs):
        raise DataError(f"{where} 的副词条 id 有重复")
    if "free" in {s.set_role for s in slots} and game != "genshin":
        raise DataError(f"{where} 只有原神允许自由位")

    return build_game(
        game=game,
        label=str(_require(raw, "label", where)),
        slots=slots,
        substats=subs,
        slot_p=float(_require(drop, "slot_p", where)),
        stamina=float(_require(drop, "stamina", where)),
        initial_four_p=float(_require(rules, "initial_four_p", where)),
        upgrade_rolls=int(_require(rules, "upgrade_rolls", where)),
        max_rolls=int(_require(rules, "max_rolls_per_substat", where)),
    )


def _string_map(raw: dict[str, Any], key: str, where: str) -> dict[str, str]:
    """把 JSON 里的 {接口字段: 内部 id} 读成字符串字典。"""
    value = raw.get(key, {})
    if not isinstance(value, dict):
        raise DataError(f"{where} 的 {key} 必须是对象")
    return {str(k): str(v) for k, v in value.items()}


def _check_map(
    mapping: dict[str, str],
    allowed: set[str],
    where: str,
    key: str,
) -> None:
    bad = sorted({target for target in mapping.values() if target not in allowed})
    if bad:
        raise DataError(f"{where} 的 {key} 指向未知 id：{', '.join(bad)}")


@lru_cache(maxsize=8)
def load_maps(game: str) -> GameMaps:
    """加载展柜导入用的字段映射：真实 id / 部位字段 → 内部 id。"""
    if game not in GAME_IDS:
        raise DataError(f"未知游戏：{game}")
    data = load_game(game)
    where = f"maps/{game}.json"
    raw = _read(where)
    if raw.get("game") != game:
        raise DataError(f"{where} 的 game 字段与文件名不一致")

    slots = _string_map(raw, "slots", where)
    suffix_slots = _string_map(raw, "slots_by_id_suffix", where)
    mains = _string_map(raw, "main_stats", where)
    subs = _string_map(raw, "substats", where)
    append = _string_map(raw, "append_stats", where)
    slot_ids = set(data.slots_by_id)
    _check_map(slots, slot_ids, where, "slots")
    _check_map(suffix_slots, slot_ids, where, "slots_by_id_suffix")
    _check_map(mains, {m.id for slot in data.slots for m in slot.main_stats}, where, "main_stats")
    _check_map(subs, set(data.substats_by_id), where, "substats")
    _check_map(append, set(data.substats_by_id), where, "append_stats")
    if not slots and not suffix_slots:
        raise DataError(f"{where} 没有可用的部位映射")
    return GameMaps(
        slots=slots,
        slots_by_id_suffix=suffix_slots,
        main_stats=mains,
        substats=subs,
        append_stats=append,
    )
