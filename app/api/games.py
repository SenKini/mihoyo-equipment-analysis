"""静态数据的只读接口：界面按这里的池子渲染下拉与开关。"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import get_game
from app.data.models import GameData, Slot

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
        "slots": [_slot(slot) for slot in game.slots],
        "substats": [{"id": s.id, "label": s.label} for s in game.substats],
    }
