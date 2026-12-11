"""概览：所有角色按「最便宜的部位」的体力升序。"""

from __future__ import annotations

import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.deps import GAME_PATTERN, get_conn
from app.data.loader import load_game
from app.db.repo import settings as settings_repo
from app.service import analysis as analysis_service
from app.service import characters as characters_service
from app.service import configs as configs_service
from app.service import gear as gear_service

router = APIRouter(tags=["overview"])
Conn = Annotated[sqlite3.Connection, Depends(get_conn)]


@router.get("/overview")
def overview(
    conn: Conn,
    game: str = Query(default="genshin", pattern=GAME_PATTERN),
    account: str = Query(default="all", pattern=r"^(all|none|\d+)$"),
) -> dict:
    data = load_game(game)
    settings = settings_repo.all_settings(conn)
    runs = analysis_service.budget_runs(
        data, int(settings["target_days"]), int(settings["daily_stamina"])
    )
    rows = []
    for character in characters_service.list_all(conn, game, account):
        gear_rows = gear_service.list_for(conn, character)
        config = configs_service.get(conn, character["id"])
        report = analysis_service.analyse(data, gear_rows, config, runs)
        rows.append(
            {
                "id": character["id"],
                "name": character["name"],
                "account_id": character["account_id"],
                "account_name": character["account_name"],
                "account_uid": character["account_uid"],
                "total_rolls": report["total_rolls"],
                "target_rolls": report["target_rolls"],
                "gap": report["gap"],
                "filled_slots": report["filled_slots"],
                "slot_count": report["slot_count"],
                "cheapest": report["cheapest"],
            }
        )

    rows.sort(key=lambda r: (r["cheapest"] is None, (r["cheapest"] or {}).get("stamina") or 0))
    return {
        "game": data.game,
        "label": data.label,
        "target_runs": runs,
        "items": rows,
    }
