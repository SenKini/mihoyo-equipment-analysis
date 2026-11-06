"""程序入口：开发态只起 API，打包态连窗口一起起。"""

from __future__ import annotations

import argparse
import contextlib
import sys
import threading

from app import APP_NAME
from app.api import create_app
from app.data.loader import DataError
from app.desktop import DEV_PORT, free_port, open_window, start_server, wait_ready
from app.paths import ensure_writable_dirs


def _parse(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="词条台账")
    parser.add_argument("--dev", action="store_true", help="只起后端（给 Vite 开发态用）")
    parser.add_argument("--port", type=int, default=None, help="指定端口，默认开发态 8731")
    return parser.parse_args(argv)


def _die(message: str) -> int:
    print(f"[{APP_NAME}] {message}", file=sys.stderr)
    return 1


def main(argv: list[str] | None = None) -> int:
    """起服务；打包态再开窗口。"""
    args = _parse(argv)
    ensure_writable_dirs()
    port = args.port or (DEV_PORT if args.dev else free_port())
    try:
        app = create_app()
    except DataError as exc:
        return _die(f"静态数据不可用：{exc}")

    server = start_server(app, port)
    if not wait_ready(port):
        return _die("后端启动超时，请查看 logs/ 下的日志")
    print(f"[{APP_NAME}] http://127.0.0.1:{port}/")

    if args.dev:
        with contextlib.suppress(KeyboardInterrupt):
            threading.Event().wait()
        server.should_exit = True
        return 0

    open_window(f"http://127.0.0.1:{port}/", APP_NAME)
    server.should_exit = True
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
