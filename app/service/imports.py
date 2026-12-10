"""展柜快照归一化：接口字段只在这里出现，输出内部 id 与显示值。

不做差异比对、不写库；未知主词条/副词条或非 5★ 满级的件跳过并记原因。
"""

from __future__ import annotations

from collections import Counter
from typing import Any

from app.core.sets import CODES as SET_CODES
from app.data.loader import load_game, load_maps
from app.data.models import GameData
from app.service.import_fields import int_or_none, make_piece


def skip(slot_id: str, reason: str) -> dict:
    return {"slot_id": slot_id, "reason": reason}


def assign_codes(pieces: list[dict]) -> None:
    """同一真实套装拿同一字母；按出现顺序随手给 A/B/C。"""
    codes: dict[str, str] = {}
    for piece in pieces:
        key = piece["set_id"] or f"@{piece['slot_id']}"
        if key not in codes:
            codes[key] = SET_CODES[len(codes) % len(SET_CODES)]
        piece["set_code"] = codes[key]


def genshin_rolls(maps: Any, reliquary: dict) -> dict[str, int]:
    """appendPropIdList 每一项去掉末位档号，前缀就是词条；数出现次数得精确档数。"""
    counts = Counter(str(code)[:-1] for code in reliquary.get("appendPropIdList") or [])
    rolls: dict[str, int] = {}
    for prefix, count in counts.items():
        stat_id = maps.append_stats.get(prefix)
        if stat_id is not None:
            rolls[stat_id] = count
    return rolls


def genshin_level(avatar: dict) -> int | None:
    prop = (avatar.get("propMap") or {}).get("4001") or {}
    return int(prop.get("val") or prop.get("ival") or 0) or None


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
                skipped.append(skip(slot_id, "不是 5★"))
                continue
            reliquary = item.get("reliquary") or {}
            if int(reliquary.get("level") or 0) != 21:
                skipped.append(skip(slot_id, "不是满级"))
                continue
            main = flat.get("reliquaryMainstat") or {}
            subs = [
                (str(s.get("appendPropId", "")), s.get("statValue"), None)
                for s in flat.get("reliquarySubstats") or []
            ]
            piece, reason = make_piece(
                slot_id=slot_id,
                main_raw=str(main.get("mainPropId", "")),
                set_id=str(flat.get("setId", "")),
                subs_raw=subs,
                maps=maps,
                game=game,
                game_id="genshin",
                rolls_by_stat=genshin_rolls(maps, reliquary),
            )
            if piece is None:
                skipped.append(skip(slot_id, reason or "无法解析"))
            else:
                pieces.append(piece)
        assign_codes(pieces)
        out.append(
            {
                "external_id": external_id,
                # 接口不返回角色名：留空，由导入页起名或认领已有角色，不拿占位名当身份
                "name": "",
                "level": genshin_level(avatar),
                "pieces": pieces,
                "skipped": skipped,
            }
        )
    return out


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
                skipped.append(skip(slot_id, "不是 5★"))
                continue
            if int(relic.get("level") or 0) != 15:
                skipped.append(skip(slot_id, "不是满级"))
                continue
            main = relic.get("main_affix") or {}
            subs = [
                (str(s.get("type", "")), s.get("display"), int_or_none(s.get("count")))
                for s in relic.get("sub_affix") or []
            ]
            piece, reason = make_piece(
                slot_id=slot_id,
                main_raw=str(main.get("type", "")),
                set_id=str(relic.get("set_id", "")),
                subs_raw=subs,
                maps=maps,
                game=game,
                game_id="hsr",
            )
            if piece is None:
                skipped.append(skip(slot_id, reason or "无法解析"))
            else:
                pieces.append(piece)
        assign_codes(pieces)
        out.append(
            {
                "external_id": external_id,
                "name": str(character.get("name") or ""),
                "level": int(character.get("level") or 0) or None,
                "pieces": pieces,
                "skipped": skipped,
            }
        )
    return out


def zzz_substats(equipment: dict) -> list[tuple[str, Any, int | None]]:
    return [
        (
            str(s.get("PropertyId", "")),
            s.get("PropertyValue"),
            int_or_none(s.get("PropertyLevel")),
        )
        for s in equipment.get("RandomPropertyList") or []
    ]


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
                skipped.append(skip(slot_id, "不是 5★"))
                continue
            if int(equipment.get("Level") or 0) != 15:
                skipped.append(skip(slot_id, "不是满级"))
                continue
            mains = equipment.get("MainPropertyList") or []
            main_id_raw = str((mains[0] if mains else {}).get("PropertyId", ""))
            suit_id = str(int(disc_id) // 100 * 100) if disc_id.isdigit() else ""
            piece, reason = make_piece(
                slot_id=slot_id,
                main_raw=main_id_raw,
                set_id=suit_id,
                subs_raw=zzz_substats(equipment),
                maps=maps,
                game=game,
                game_id="zzz",
            )
            if piece is None:
                skipped.append(skip(slot_id, reason or "无法解析"))
            else:
                pieces.append(piece)
        assign_codes(pieces)
        out.append(
            {
                "external_id": external_id,
                # 接口不返回角色名：留空，由导入页起名或认领已有角色
                "name": "",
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
