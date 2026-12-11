"""展柜角色认领：预览与写入共用一套匹配规则，界面上的状态就是落库会发生的事。

名字只是标签，不能当身份——原神与绝区零的展柜不返回角色名。
按「用户点名 → 展柜来源 → 同游戏唯一同名」的顺序认，认不到就算新角色。
"""

from __future__ import annotations

import sqlite3

from app.db.repo import characters as characters_repo
from app.service import characters as characters_service
from app.service.errors import CharacterNotFoundError, InvalidInputError

AUTO_NAME_PREFIX = "展柜角色 "


def source_key(game_id: str, uid: str, external_id: str) -> str:
    """展柜来源：「游戏:UID:角色 ID」，同一个 UID 的同一个角色再导时靠它对上。"""
    return f"{game_id}:{uid}:{external_id}"


def auto_name(external_id: str) -> str:
    """接口没给名字时的占位名；不含 UID，换了 UID 也还认得出是哪个角色。"""
    return f"{AUTO_NAME_PREFIX}{external_id}"


def usable_name(raw: str) -> str:
    """能拿来认人的名字：空名字与工具自己起的占位名都不算。"""
    text = str(raw or "").strip()
    if not text or text.startswith(AUTO_NAME_PREFIX):
        return ""
    return text


def _claimed(
    conn: sqlite3.Connection, game_id: str, character_id: int, account_id: int | None
) -> dict:
    """用户在预览页点名的已有角色：不存在、跨游戏、跨账号都不认。"""
    try:
        row = characters_service.get(conn, int(character_id))
    except CharacterNotFoundError as exc:
        raise InvalidInputError("关联的角色已经不存在了，重新读一次展柜再试") from exc
    if row["game"] != game_id:
        raise InvalidInputError(f"「{row['name']}」不属于这个游戏")
    if account_id is not None and row["account_id"] not in (None, account_id):
        raise InvalidInputError(f"「{row['name']}」属于另一个账号，换个账号或新建角色")
    return row


def resolve(
    conn: sqlite3.Connection,
    game_id: str,
    uid: str,
    item: dict,
    account_id: int | None = None,
) -> dict | None:
    """一个展柜角色对应库里哪一行；返回 None 表示要新建。

    item 需要 external_id / name，可选 character_id（用户点名的已有角色）。
    给了账号就只在这个账号（及未归属的角色）里找同名，不抢别的账号的人。
    """
    if item.get("character_id") is not None:
        return _claimed(conn, game_id, int(item["character_id"]), account_id)
    row = characters_repo.find_by_showcase(conn, source_key(game_id, uid, str(item["external_id"])))
    if row is not None:
        return row
    name = usable_name(str(item.get("name", "")))
    if not name:
        return None
    same = characters_repo.list_by_name(conn, game_id, name, account_id)
    return same[0] if len(same) == 1 else None
