"""程序入口：开发态只起 API，打包态连窗口一起起。

启动顺序：可写目录 → 日志 → 单实例 → 后端 → 窗口。任何一步失败都写 logs/app.log；
没有控制台时再弹一个系统对话框，不静默退出。
"""

from __future__ import annotations

import argparse
import contextlib
import logging
import sys
import threading

from app import APP_NAME

try:
    from app.api import create_app
    from app.data.loader import DataError
    from app.desktop import DEV_PORT, free_port, open_window, start_server, wait_ready
    from app.instance import acquire
    from app.logs import install_excepthooks, setup_logging
    from app.paths import app_dir, ensure_writable_dirs, log_dir
    from app.relaunch import needs_relaunch, relaunch_with_ascii_temp
    from app.ui import focus_existing, show_error
except ModuleNotFoundError as exc:
    # 常见于用系统 python 跑：装的是依赖在 .venv 里，不是全局。
    sys.exit(
        f"缺少依赖 {exc.name}（当前解释器：{sys.executable}）。\n"
        "请用项目虚拟环境启动：.venv\\Scripts\\python.exe main.py --dev"
    )

WEBVIEW_HINT = "打不开窗口。请确认已安装 Microsoft Edge WebView2 Runtime（Win11 自带），然后重试。"
TEMP_HINT = (
    "程序解包目录里有中文（%TEMP% 路径含非英文字符），窗口组件无法加载，\n"
    "也找不到可用的纯英文临时目录可用。请把系统环境变量 TEMP 与 TMP\n"
    "改到纯英文路径（例如 C:\\Temp），再重新打开。"
)


def _parse(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="词条台账")
    parser.add_argument("--dev", action="store_true", help="只起后端（给 Vite 开发态用）")
    parser.add_argument("--port", type=int, default=None, help="指定端口，默认开发态 8731")
    return parser.parse_args(argv)


def _say(message: str) -> int:
    """记录并告知用户；没有控制台时补一个对话框。

    窗口程序（打包态）里 sys.stderr 是 None，不能再往它写，也不能问它 isatty。
    """
    logging.error(message)
    if sys.stderr is None:
        show_error(message)
        return 1
    print(f"[{APP_NAME}] {message}", file=sys.stderr)
    if not sys.stderr.isatty():
        show_error(message)
    return 1


def _bootstrap() -> int | None:
    """建目录、装日志与异常钩子；返回值非 None 表示该直接退出。"""
    try:
        ensure_writable_dirs()
    except OSError as exc:
        return _say(f"不能在 {app_dir()} 下创建 data/ 或 logs/：{exc}")
    setup_logging(log_dir())
    install_excepthooks(lambda message: show_error(message, APP_NAME))
    return None


def _claim_instance(dev: bool) -> int | None:
    """单实例：已有窗口就拉到前台并退出。"""
    if dev or acquire():
        return None
    if not focus_existing(APP_NAME):
        logging.info("已有实例在运行，但没找到窗口")
    return 0


def _ensure_ascii_runtime(dev: bool) -> int | None:
    """解包目录含中文时换纯英文 TEMP 重启；返回 0 表示已交给子进程。"""
    if dev or not needs_relaunch():
        return None
    if relaunch_with_ascii_temp() != 0:
        return _say(TEMP_HINT)
    logging.info("解包目录含中文，已换纯英文临时目录重启")
    return 0


def _serve(args: argparse.Namespace, app: object, port: int) -> int:
    server = start_server(app, port)
    if not wait_ready(port):
        return _say("后端启动超时，详见 logs/app.log")
    logging.info("listening on http://127.0.0.1:%d/", port)
    if args.dev:
        with contextlib.suppress(KeyboardInterrupt):
            threading.Event().wait()
    else:
        try:
            open_window(f"http://127.0.0.1:{port}/", APP_NAME)
        except Exception:
            logging.exception("窗口启动失败")
            return _say(WEBVIEW_HINT)
    server.should_exit = True
    return 0


def main(argv: list[str] | None = None) -> int:
    """起服务；打包态再开窗口。"""
    args = _parse(argv)
    early = _bootstrap()
    if early is not None:
        return early
    relaunched = _ensure_ascii_runtime(args.dev)
    if relaunched is not None:
        return relaunched
    early = _claim_instance(args.dev)
    if early is not None:
        return early
    try:
        app = create_app()
    except DataError as exc:
        return _say(f"静态数据不可用：{exc}")
    except Exception:
        logging.exception("初始化失败")
        return _say("初始化失败，详见 logs/app.log")
    port = args.port or (DEV_PORT if args.dev else free_port())
    return _serve(args, app, port)


if __name__ == "__main__":
    raise SystemExit(main())
