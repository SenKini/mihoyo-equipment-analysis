"""展柜快照归一化：接口字段只在这里出现，输出内部 id 与显示值。

不做差异比对、不写库；未知主词条/副词条或非 5★ 满级的件跳过并记原因。
"""

from __future__ import annotations

from typing import Any

from app.core.sets import CODES as SET_CODES
from app.data.loader import load_game, load_maps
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


def _number(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _display_value(game_id: str, stat_id: str, raw: Any) -> float | None:
    """把接口数值换成游戏里显示的数字；ZZZ 的百分比常以 0~1 小数返回。"""
    text = str(raw).strip() if isinstance(raw, str) else raw
    if isinstance(text, str):
        text = text.replace("%", "")
    value = _number(text)
    if value is None or value < 0:
        return None
    if game_id == "zzz" and stat_id in PERCENT_STATS and abs(value) <= 1:
        value *= 100
    return round(value, 4)


def _skip(slot_id: str, reason: str) -> dict:
    return {"slot_id": slot_id, "reason": reason}


def _make_piece(
    *,
    slot_id: str,
    main_raw: str,
    set_id: str,
    subs_raw: list[tuple[str, Any]],
    maps: Any,
    game: GameData,
    game_id: str,
) -> tuple[dict | None, str | None]:
    main_id = maps.main_stats.get(main_raw)
    if main_id is None:
        return None, f"未知主词条 {main_raw}"
    if not game.slot(slot_id).has_main(main_id):
        return None, f"{game.slot(slot_id).label} 不应出现主词条 {main_id}"
    substats = []
    for sub_raw, value_raw in subs_raw:
        sub_id = maps.substats.get(sub_raw)
        if sub_id is None:
            return None, f"未知副词条 {sub_raw}"
        value = _display_value(game_id, sub_id, value_raw)
        if value is None:
            return None, f"副词条 {sub_id} 的数值不合法"
        if sub_id == main_id:
            return None, "副词条与主词条相同"
        substats.append({"id": sub_id, "value": value})
    return {
        "slot_id": slot_id,
        "main_stat_id": main_id,
        "set_id": set_id,
        "substats": substats,
    }, None


def _assign_codes(pieces: list[dict]) -> None:
    """同一真实套装拿同一字母；按出现顺序随手给 A/B/C。"""
    codes: dict[str, str] = {}
    for piece in pieces:
        key = piece["set_id"] or f"@{piece['slot_id']}"
        if key not in codes:
            codes[key] = SET_CODES[len(codes) % len(SET_CODES)]
        piece["set_code"] = codes[key]


def _genshin(payload: dict, game: GameData, maps: Any) -> list[dict]:
    out = []
    for avatar in payload.get("avatarInfoList") or []:
        external_id = str(avatar.get("avatarId", ""))
        pieces: list[dict] = []
        skipped: list[dict] = []
        for item in avatar.get("equipList") or []:
            flat = item.get("flat") or {}
            equip_type = flat.get("equipType")
            slot_id = maps.slots.get(str(equip_type))
            if slot_id is None or "reliquaryMainstat" not in flat:
                continue
            if int(flat.get("rankLevel") or 0) != 5:
                skipped.append(_skip(slot_id, "不是 5★"))
                continue
            reliquary = item.get("reliquary") or {}
            if int(reliquary.get("level") or 0) != 21:
                skipped.append(_skip(slot_id, "不是满级"))
                continue
            main = flat.get("reliquaryMainstat") or {}
            subs = [
                (str(s.get("appendPropId", "")), s.get("statValue"))
                for s in flat.get("reliquarySubstats") or []
            ]
            piece, reason = _make_piece(
                slot_id=slot_id,
                main_raw=str(main.get("mainPropId", "")),
                set_id=str(flat.get("setId", "")),
                subs_raw=subs,
                maps=maps,
                game=game,
                game_id="genshin",
            )
            if piece is None:
                skipped.append(_skip(slot_id, reason or "无法解析"))
            else:
                pieces.append(piece)
        _assign_codes(pieces)
        out.append(
            {
                "external_id": external_id,
                "name": f"角色 {external_id}",
                "level": _genshin_level(avatar),
                "pieces": pieces,
                "skipped": skipped,
            }
        )
    return out


def _genshin_level(avatar: dict) -> int | None:
    prop = (avatar.get("propMap") or {}).get("4001") or {}
    return int(prop.get("val") or prop.get("ival") or 0) or None


def _hsr(payload: dict, game: GameData, maps: Any) -> list[dict]:
    out = []
    for character in payload.get("characters") or []:
        external_id = str(character.get("id", ""))
        pieces: list[dict] = []
        skipped: list[dict] = []
        for relic in character.get("relics") or []:
            slot_id = maps.slots.get(str(relic.get("type", "")))
            if slot_id is None:
                continue
            if int(relic.get("rarity") or 0) != 5:
                skipped.append(_skip(slot_id, "不是 5★"))
                continue
            if int(relic.get("level") or 0) != 15:
                skipped.append(_skip(slot_id, "不是满级"))
                continue
            main = relic.get("main_affix") or {}
            subs = [
                (str(s.get("type", "")), s.get("display")) for s in relic.get("sub_affix") or []
            ]
            piece, reason = _make_piece(
                slot_id=slot_id,
                main_raw=str(main.get("type", "")),
                set_id=str(relic.get("set_id", "")),
                subs_raw=subs,
                maps=maps,
                game=game,
                game_id="hsr",
            )
            if piece is None:
                skipped.append(_skip(slot_id, reason or "无法解析"))
            else:
                pieces.append(piece)
        _assign_codes(pieces)
        out.append(
            {
                "external_id": external_id,
                "name": str(character.get("name") or f"角色 {external_id}"),
                "level": int(character.get("level") or 0) or None,
                "pieces": pieces,
                "skipped": skipped,
            }
        )
    return out


def _zzz(payload: dict, game: GameData, maps: Any) -> list[dict]:
    showcase = (payload.get("PlayerInfo") or {}).get("ShowcaseDetail") or {}
    out = []
    for avatar in showcase.get("AvatarList") or []:
        external_id = str(avatar.get("Id", ""))
        pieces: list[dict] = []
        skipped: list[dict] = []
        for item in avatar.get("EquippedList") or []:
            equipment = item.get("Equipment") or {}
            disc_id = str(equipment.get("Id", ""))
            slot_id = maps.slots_by_id_suffix.get(disc_id[-1:])
            if slot_id is None:
                continue
            if not disc_id.startswith("3"):
                skipped.append(_skip(slot_id, "不是 5★"))
                continue
            if int(equipment.get("Level") or 0) != 15:
                skipped.append(_skip(slot_id, "不是满级"))
                continue
            mains = equipment.get("MainStatList") or []
            main_id_raw = str((mains[0] if mains else {}).get("PropertyId", ""))
            subs = [
                (str(s.get("PropertyId", "")), s.get("PropertyValue"))
                for s in equipment.get("RandomPropertyList") or []
            ]
            suit_id = str(int(disc_id) // 100 * 100) if disc_id.isdigit() else ""
            piece, reason = _make_piece(
                slot_id=slot_id,
                main_raw=main_id_raw,
                set_id=suit_id,
                subs_raw=subs,
                maps=maps,
                game=game,
                game_id="zzz",
            )
            if piece is None:
                skipped.append(_skip(slot_id, reason or "无法解析"))
            else:
                pieces.append(piece)
        _assign_codes(pieces)
        out.append(
            {
                "external_id": external_id,
                "name": f"角色 {external_id}",
                "level": int(avatar.get("Level") or 0) or None,
                "pieces": pieces,
                "skipped": skipped,
            }
        )
    return out


def normalize(game_id: str, payload: dict[str, Any]) -> list[dict]:
    """把一份展柜快照变成内部候选：角色 → 件 → 部位/主词条/套装代号/副词条显示值。"""
    game = load_game(game_id)
    maps = load_maps(game_id)
    if game_id == "genshin":
        return _genshin(payload, game, maps)
    if game_id == "hsr":
        return _hsr(payload, game, maps)
    if game_id == "zzz":
        return _zzz(payload, game, maps)
    raise ValueError(f"未知游戏：{game_id}")
