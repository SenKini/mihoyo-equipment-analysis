"""FastAPI 应用装配：只做路由挂载，不写业务逻辑。"""

from __future__ import annotations

import logging
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app import APP_NAME, APP_VERSION
from app.api import (
    accounts,
    characters,
    config,
    entry,
    games,
    imports,
    meta,
    overview,
    settings,
)
from app.data.loader import DataError
from app.db.connect import init_db
from app.paths import is_frozen, resource_dir
from app.service.errors import AccountNotFoundError, CharacterNotFoundError, InvalidInputError


def _register_errors(application: FastAPI) -> None:
    async def handle_not_found(_: Request, exc: Exception) -> JSONResponse:
        return JSONResponse({"detail": str(exc)}, status_code=404)

    async def handle_invalid(_: Request, exc: Exception) -> JSONResponse:
        return JSONResponse({"detail": str(exc)}, status_code=422)

    async def handle_data(_: Request, exc: Exception) -> JSONResponse:
        return JSONResponse({"detail": f"静态数据不可用：{exc}"}, status_code=500)

    async def handle_unexpected(_: Request, exc: Exception) -> JSONResponse:
        logging.getLogger("ledger.api").exception("未处理的服务端异常", exc_info=exc)
        return JSONResponse({"detail": "服务端出错了，详见 logs/app.log"}, status_code=500)

    application.add_exception_handler(CharacterNotFoundError, handle_not_found)
    application.add_exception_handler(AccountNotFoundError, handle_not_found)
    application.add_exception_handler(InvalidInputError, handle_invalid)
    application.add_exception_handler(DataError, handle_data)
    application.add_exception_handler(Exception, handle_unexpected)


def _mount_web(application: FastAPI) -> None:
    """只有打包态才挂前端静态资源；开发态由 Vite 提供，不挂（免得看到旧的 dist）。"""
    dist = resource_dir() / "web" / "dist"
    if is_frozen() and (dist / "index.html").exists():
        application.mount("/", StaticFiles(directory=dist, html=True), name="web")


def create_app(db_path: Path | None = None) -> FastAPI:
    """构造应用。db_path 为 None 时走 app/paths.py 的默认位置。"""
    application = FastAPI(title=APP_NAME, version=APP_VERSION)
    application.state.db_path = db_path
    init_db(db_path)
    _register_errors(application)
    for router in (
        meta.router,
        games.router,
        accounts.router,
        characters.router,
        entry.router,
        config.router,
        overview.router,
        settings.router,
        imports.router,
    ):
        application.include_router(router, prefix="/api/v1")
    _mount_web(application)
    return application
