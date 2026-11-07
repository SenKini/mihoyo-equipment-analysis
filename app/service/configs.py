"""角色配置：目标线、部位主词条、期望词条清单。"""

from __future__ import annotations

import sqlite3

from app.data.models import GameData
from app.db.repo import configs as repo
from app.service.errors import InvalidInputError

MAX_TARGET = 60


def validate(game: GameData, target_rolls: int, mains: dict[str, str], counted: list[str]) -> None:
    if not 1 <= target_rolls <= MAX_TARGET:
        raise InvalidInputError(f"目标线要在 1~{MAX_TARGET} 条之间")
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


def get(conn: sqlite3.Connection, character_id: int) -> dict | None:
    return repo.get(conn, character_id)


def save(
    conn: sqlite3.Connection,
    game: GameData,
    character_id: int,
    target_rolls: int,
    mains: dict[str, str],
    counted: list[str],
) -> dict:
    validate(game, target_rolls, mains, counted)
    repo.upsert(conn, character_id, target_rolls, mains, counted)
    saved = repo.get(conn, character_id)
    assert saved is not None
    return saved
