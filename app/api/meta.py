"""元信息路由：版本、数据版本、规则版本。"""

from __future__ import annotations

from fastapi import APIRouter

from app import APP_NAME, APP_VERSION
from app.data.loader import load_meta

router = APIRouter(tags=["meta"])


@router.get("/meta")
def read_meta() -> dict[str, str]:
    """前端启动时拉一次，用来显示数据版本。"""
    meta = load_meta()
    return {
        "app": APP_NAME,
        "app_version": APP_VERSION,
        "data_version": meta["data_version"],
        "rules_version": meta["rules_version"],
        "games": ",".join(meta["games"]),
    }
