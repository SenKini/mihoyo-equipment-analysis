"""展柜预览：读一次展柜，算清每个角色现在是几条、导入后几条。

预览只读：不写库、不建角色。写入在下一张切片。
"""

from __future__ import annotations

import sqlite3
from typing import Any

from app.data.loader import load_game
from app.gateway.enka import GatewayError, fetch_showcase
from app.service import analysis as analysis_service
from app.service import characters as characters_service
from app.service import configs as configs_service
from app.service import gear as gear_service
from app.service.errors import ShowcaseError
from app.service.imports import normalize


def _counted(game_id: str, config: dict | None) -> tuple[str, ...]:
    game = load_game(game_id)
    if config and config.get("counted"):
        return tuple(config["counted"])
    return analysis_service.default_counted(game)


def _total(game_id: str, pieces: list[dict], counted: tuple[str, ...]) -> int:
    game = load_game(game_id)
    return sum(analysis_service.counted_total(game, piece["substats"], counted) for piece in pieces)


def _existing_by_name(conn: sqlite3.Connection, game_id: str) -> dict[str, dict]:
    return {row["name"]: row for row in characters_service.list_all(conn, game_id)}


def _preview_one(
    conn: sqlite3.Connection,
    game_id: str,
    character: dict,
    existing: dict[str, dict],
) -> dict:
    row = existing.get(character["name"])
    pieces = character["pieces"]
    if row is None:
        current_total = None
        import_total = None
        status = "new"
    else:
        config = configs_service.get(conn, int(row["id"]))
        counted = _counted(game_id, config)
        current_gear = gear_service.list_for(conn, row)
        current_total = _total(game_id, current_gear, counted)
        import_total = _total(game_id, pieces, counted)
        status = "overwrite"
    return {
        "external_id": character["external_id"],
        "name": character["name"],
        "level": character["level"],
        "status": status,
        "current_total": current_total,
        "import_total": import_total,
        "piece_count": len(pieces),
        "pieces": pieces,
        "skipped": character["skipped"],
    }


def _message(code: str) -> str:
    return {
        "not_found": "没找到这个 UID 的公开角色详情，确认 UID 与服务器是否对应。",
        "maintenance": "游戏接口在维护，过几小时再试；已录入的装备不受影响。",
        "network": "网络不通或请求超时，检查网络后再试。",
        "bad_json": "接口返回的内容看不懂，稍后再试。",
        "rate_limited": "请求太频繁，等几分钟再试。",
        "bad_uid": "UID 位数不对：绝区零 8 位，原神/星铁 9 位。",
    }.get(code, "读取展柜失败，稍后再试。")


def preview(conn: sqlite3.Connection, game_id: str, uid: str) -> dict[str, Any]:
    """读展柜并返回候选；网络/接口错误统一变成 ShowcaseError。"""
    try:
        payload = fetch_showcase(game_id, uid)
    except GatewayError as exc:
        raise ShowcaseError(exc.code, _message(exc.code)) from exc
    normalized = normalize(game_id, payload)
    existing = _existing_by_name(conn, game_id)
    items = [_preview_one(conn, game_id, character, existing) for character in normalized]
    return {"game": game_id, "uid": uid, "items": items}
