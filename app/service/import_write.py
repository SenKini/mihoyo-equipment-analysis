"""展柜导入的写入：勾了谁就整组覆盖谁的装备，不比对、不删角色、不动配置。"""

from __future__ import annotations

import sqlite3

from app.data.loader import load_game
from app.data.models import GameData
from app.db.repo import characters as characters_repo
from app.db.repo import gear as gear_repo
from app.gateway.enka import GatewayError, check_uid
from app.service import gear as gear_service
from app.service.characters import clean_name
from app.service.errors import InvalidInputError


def _clean_piece(game: GameData, raw: dict) -> dict:
    set_code, main_stat_id, substats = gear_service.validate(
        game,
        str(raw.get("slot_id", "")),
        str(raw.get("set_code", "")),
        str(raw.get("main_stat_id", "")),
        list(raw.get("substats") or []),
    )
    return {
        "slot_id": str(raw["slot_id"]),
        "set_code": set_code,
        "main_stat_id": main_stat_id,
        "substats": substats,
    }


def _clean_character(game: GameData, raw: dict) -> dict:
    name = clean_name(str(raw.get("name", "")))
    external_id = str(raw.get("external_id", "")).strip()
    if not external_id:
        raise InvalidInputError(f"「{name}」缺少展柜角色 ID")
    pieces = [_clean_piece(game, piece) for piece in (raw.get("pieces") or [])]
    if not pieces:
        raise InvalidInputError(f"「{name}」没有可导入的装备")
    slots = [piece["slot_id"] for piece in pieces]
    if len(set(slots)) != len(slots):
        raise InvalidInputError(f"「{name}」同一个部位出现了两次")
    return {"name": name, "external_id": external_id, "pieces": pieces}


def _prepare(game: GameData, items: list[dict]) -> list[dict]:
    """先全部校验再写库：有一件不合法，整个请求都不落盘。"""
    cleaned = [_clean_character(game, raw) for raw in items]
    names = [item["name"] for item in cleaned]
    if len(set(names)) != len(names):
        raise InvalidInputError("同一批里有同名角色")
    return cleaned


def _write_one(conn: sqlite3.Connection, game_id: str, uid: str, item: dict) -> dict:
    showcase_id = f"{game_id}:{uid}:{item['external_id']}"
    existing = characters_repo.find_by_showcase(conn, showcase_id)
    if existing is None:
        existing = characters_repo.find_by_name(conn, game_id, item["name"])
        if existing is not None:
            characters_repo.set_showcase(conn, int(existing["id"]), showcase_id)
    if existing is None:
        character = characters_repo.insert(conn, item["name"], game_id, showcase_id)
        status = "new"
    else:
        character = existing
        status = "overwrite"
    gear_repo.replace_for(conn, int(character["id"]), item["pieces"])
    return {
        "id": int(character["id"]),
        "name": character["name"],
        "status": status,
        "piece_count": len(item["pieces"]),
    }


def write(conn: sqlite3.Connection, game_id: str, uid: str, items: list[dict]) -> dict:
    """每个角色一个事务：角色行与整套装备一起提交，中途失败就整角色回滚。"""
    try:
        check_uid(game_id, uid)
    except GatewayError as exc:
        raise InvalidInputError(str(exc)) from exc
    game = load_game(game_id)
    cleaned = _prepare(game, items)
    keys = [f"{game_id}:{uid}:{item['external_id']}" for item in cleaned]
    if len(set(keys)) != len(keys):
        raise InvalidInputError("同一批里有重复的展柜角色")
    written = []
    for item in cleaned:
        with conn:
            written.append(_write_one(conn, game_id, uid, item))
    return {
        "characters": written,
        "piece_count": sum(item["piece_count"] for item in written),
    }
