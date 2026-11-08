"""角色配置：部位主词条、整体配装构成、期望词条清单。目标线每次现算，不存库。"""

from __future__ import annotations

import sqlite3

from app.core.sets import resolve_composition, validate_composition
from app.data.models import GameData
from app.db.repo import configs as repo
from app.service.errors import InvalidInputError


def validate(
    game: GameData,
    mains: dict[str, str],
    counted: list[str],
    composition: object,
) -> None:
    for slot_id, main_id in mains.items():
        if not main_id:
            continue
        slot = game.slots_by_id.get(slot_id)
        if slot is None:
            raise InvalidInputError(f"{game.label} 没有部位 {slot_id}")
        if not slot.has_main(main_id):
            raise InvalidInputError(f"{slot.label} 没有主词条 {main_id}")
    for stat_id in counted:
        if stat_id not in game.substats_by_id:
            raise InvalidInputError(f"{game.label} 没有副词条 {stat_id}")
    if len(set(counted)) != len(counted):
        raise InvalidInputError("期望词条有重复")
    problem = validate_composition(game, composition)
    if problem:
        raise InvalidInputError(problem)


def get(conn: sqlite3.Connection, character_id: int) -> dict | None:
    return repo.get(conn, character_id)


def save(
    conn: sqlite3.Connection,
    game: GameData,
    character_id: int,
    mains: dict[str, str],
    counted: list[str],
    composition: object,
) -> dict:
    validate(game, mains, counted, composition)
    resolved = resolve_composition(game, composition)
    repo.upsert(conn, character_id, mains, counted, resolved)
    saved = repo.get(conn, character_id)
    assert saved is not None
    return saved
