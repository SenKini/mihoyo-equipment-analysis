"""装备录入规则：主词条要在部位池里、副词条最多 4 条且不重复。"""

from __future__ import annotations

import sqlite3

from app.data.models import GameData
from app.db.repo import gear as repo
from app.service import characters as characters_service
from app.service.errors import CharacterNotFoundError, InvalidInputError

MAX_SUBSTAS = 4
VALID_SET_CODES = ("A", "B", "C")


def validate(
    game: GameData,
    slot_id: str,
    set_code: str,
    main_stat_id: str,
    substats: list[dict],
) -> tuple[str, str, list[dict]]:
    """返回规范化后的 (set_code, main_stat_id, substats)。"""
    slot = game.slots_by_id.get(slot_id)
    if slot is None:
        raise InvalidInputError(f"{game.label} 没有部位 {slot_id}")
    if not slot.has_main(main_stat_id):
        raise InvalidInputError(f"{slot.label} 没有主词条 {main_stat_id}")
    allowed = (*VALID_SET_CODES, "free") if slot.set_role == "free" else VALID_SET_CODES
    if set_code not in allowed:
        raise InvalidInputError(f"套装代号只能是 {'/'.join(allowed)}")
    return set_code, main_stat_id, _clean_substats(game, main_stat_id, substats)


def _rolls_of(game: GameData, stat_id: str, raw: dict) -> int | None:
    """导入时接口给的精确档数；手动录入没有这一项。"""
    if raw.get("rolls") is None:
        return None
    try:
        rolls = int(raw["rolls"])
    except (TypeError, ValueError) as exc:
        raise InvalidInputError(f"副词条 {stat_id} 的档数不是整数") from exc
    if not 1 <= rolls <= game.max_rolls:
        raise InvalidInputError(f"副词条 {stat_id} 的档数超出 1~{game.max_rolls}")
    return rolls


def _clean_substats(game: GameData, main_stat_id: str, substats: list[dict]) -> list[dict]:
    """副词条：最多 4 条、互不重复、且不能等于这件装备的主词条（游戏规则：主副不重复）。"""
    if len(substats) > MAX_SUBSTAS:
        raise InvalidInputError("一件装备最多 4 条副词条")

    seen: set[str] = set()
    cleaned: list[dict] = []
    for raw in substats:
        stat_id = str(raw.get("id", ""))
        if stat_id not in game.substats_by_id:
            raise InvalidInputError(f"{game.label} 没有副词条 {stat_id}")
        if stat_id == main_stat_id:
            raise InvalidInputError(f"副词条不能和主词条相同：{game.substat(stat_id).label}")
        if stat_id in seen:
            raise InvalidInputError(f"副词条重复：{stat_id}")
        seen.add(stat_id)
        try:
            value = float(raw.get("value", 0))
        except (TypeError, ValueError) as exc:
            raise InvalidInputError(f"副词条 {stat_id} 的数值不是数字") from exc
        if value < 0:
            raise InvalidInputError(f"副词条 {stat_id} 的数值不能为负")
        entry = {"id": stat_id, "value": value}
        rolls = _rolls_of(game, stat_id, raw)
        if rolls is not None:
            entry["rolls"] = rolls
        cleaned.append(entry)
    return cleaned


def upsert(
    conn: sqlite3.Connection,
    game: GameData,
    character: dict,
    slot_id: str,
    set_code: str,
    main_stat_id: str,
    substats: list[dict],
) -> dict:
    if character["game"] != game.game:
        raise InvalidInputError("角色所属游戏与数据包不一致")
    set_code, main_stat_id, cleaned = validate(game, slot_id, set_code, main_stat_id, substats)
    repo.upsert(conn, character["id"], slot_id, set_code, main_stat_id, cleaned)
    saved = repo.get(conn, character["id"], slot_id)
    assert saved is not None
    return saved


def list_for(conn: sqlite3.Connection, character: dict) -> list[dict]:
    return repo.list_for(conn, character["id"])


def remove(conn: sqlite3.Connection, character: dict, slot_id: str) -> None:
    if repo.get(conn, character["id"], slot_id) is None:
        raise InvalidInputError(f"这个部位还没有录入：{slot_id}")
    repo.delete(conn, character["id"], slot_id)


def ensure_character(conn: sqlite3.Connection, character_id: int) -> dict:
    if character_id <= 0:
        raise CharacterNotFoundError("角色不存在")
    return characters_service.get(conn, character_id)
