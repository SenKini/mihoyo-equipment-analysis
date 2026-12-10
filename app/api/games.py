"""只读接口：池子给界面渲染下拉与开关，展柜取数要的 UID 位数也在这里。"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import get_game
from app.data.models import GameData, Slot
from app.gateway import enka

router = APIRouter(tags=["games"])


def _slot(slot: Slot) -> dict:
    return {
        "id": slot.id,
        "label": slot.label,
        "set_role": slot.set_role,
        "set_group": slot.set_group,
        "main_stats": [{"id": m.id, "label": m.label} for m in slot.main_stats],
    }


@router.get("/games/{game}")
def read_game(game: Annotated[GameData, Depends(get_game)]) -> dict:
    return {
        "game": game.game,
        "label": game.label,
        "slot_p": game.slot_p,
        "stamina": game.stamina,
        "max_rolls": game.max_rolls,
        # 展柜 UID 位数：原神/星铁 9 位、绝区零 8 位；前端不再自己写一份
        "uid_length": enka.uid_length(game.game),
        "slots": [_slot(slot) for slot in game.slots],
        "substats": [{"id": s.id, "label": s.label} for s in game.substats],
    }
