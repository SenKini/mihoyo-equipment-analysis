"""展柜导入的写入：勾了谁就整组覆盖谁的装备，不比对、不删角色、不动配置。"""

from __future__ import annotations

import sqlite3
from typing import Any

from app.data.loader import load_game
from app.data.models import GameData
from app.db.repo import characters as characters_repo
from app.db.repo import gear as gear_repo
from app.gateway.enka import GatewayError, check_uid
from app.service import accounts as accounts_service
from app.service import gear as gear_service
from app.service import import_match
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


def _label(item: dict) -> str:
    """给人看的叫法：用户起的名字，没有就用占位名。"""
    return item["name"] or import_match.auto_name(item["external_id"])


def _clean_character(game: GameData, raw: dict) -> dict:
    external_id = str(raw.get("external_id", "")).strip()
    if not external_id:
        raise InvalidInputError("有展柜角色缺少角色 ID，重新读一次展柜再试")
    raw_name = str(raw.get("name") or "").strip()
    item: dict[str, Any] = {
        "name": clean_name(raw_name) if raw_name else "",
        "external_id": external_id,
        "character_id": raw.get("character_id"),
        "pieces": [_clean_piece(game, piece) for piece in (raw.get("pieces") or [])],
    }
    if not item["pieces"]:
        raise InvalidInputError(f"「{_label(item)}」没有可导入的装备")
    slots = [piece["slot_id"] for piece in item["pieces"]]
    if len(set(slots)) != len(slots):
        raise InvalidInputError(f"「{_label(item)}」同一个部位出现了两次")
    return item


def _prepare(
    conn: sqlite3.Connection,
    game: GameData,
    game_id: str,
    uid: str,
    items: list[dict],
    account_id: int | None,
) -> list[tuple[dict, dict | None]]:
    """先全部校验再写库：有一件不合法，整个请求都不落盘。"""
    cleaned = [_clean_character(game, raw) for raw in items]
    keys = [import_match.source_key(game_id, uid, item["external_id"]) for item in cleaned]
    if len(set(keys)) != len(keys):
        raise InvalidInputError("同一批里有重复的展柜角色")
    names = [item["name"] for item in cleaned if item["name"]]
    if len(set(names)) != len(names):
        raise InvalidInputError("同一批里有同名角色")
    pairs: list[tuple[dict, dict | None]] = []
    taken: dict[int, str] = {}
    for item in cleaned:
        existing = import_match.resolve(conn, game_id, uid, item, account_id)
        if existing is not None:
            target = int(existing["id"])
            if target in taken:
                raise InvalidInputError(f"「{taken[target]}」与「{_label(item)}」是同一个角色")
            taken[target] = _label(item)
        pairs.append((item, existing))
    return pairs


def _write_one(
    conn: sqlite3.Connection,
    game_id: str,
    uid: str,
    item: dict,
    existing: dict | None,
    account_id: int | None,
) -> dict:
    key = import_match.source_key(game_id, uid, item["external_id"])
    if existing is None:
        character = characters_repo.insert(conn, _label(item), game_id, key, account_id)
        status = "new"
    else:
        character = existing
        status = "overwrite"
        if character["showcase_id"] != key:
            # 用户点名的已有角色：把这次来源记下来，下次再导就自动对上
            characters_repo.set_showcase(conn, int(character["id"]), key)
        if account_id is not None and character["account_id"] is None:
            # 未归属的老角色被这个账号导入时顺手认领
            characters_repo.set_account(conn, int(character["id"]), account_id)
    gear_repo.replace_for(conn, int(character["id"]), item["pieces"])
    return {
        "id": int(character["id"]),
        "name": character["name"],
        "status": status,
        "piece_count": len(item["pieces"]),
    }


def write(
    conn: sqlite3.Connection,
    game_id: str,
    uid: str,
    items: list[dict],
    account_id: int | None = None,
) -> dict:
    """每个角色一个事务：角色行与整套装备一起提交，中途失败就整角色回滚。"""
    try:
        check_uid(game_id, uid)
    except GatewayError as exc:
        raise InvalidInputError(str(exc)) from exc
    game = load_game(game_id)
    if account_id is not None:
        accounts_service.ensure(conn, account_id, game_id)
    prepared = _prepare(conn, game, game_id, uid, items, account_id)
    written = []
    for item, existing in prepared:
        with conn:
            written.append(_write_one(conn, game_id, uid, item, existing, account_id))
    return {
        "characters": written,
        "piece_count": sum(row["piece_count"] for row in written),
    }
