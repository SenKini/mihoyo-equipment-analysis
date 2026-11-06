"""日志与未捕获异常：写 logs/app.log，按大小滚转。

打包态没有控制台，所有兜底信息只能落文件；界面起不来时再弹一个系统对话框。
"""

from __future__ import annotations

import logging
import sys
import threading
from collections.abc import Callable
from logging.handlers import RotatingFileHandler
from pathlib import Path
from types import TracebackType

LOG_NAME = "app.log"
MAX_BYTES = 512 * 1024
BACKUPS = 3
FORMAT = "%(asctime)s %(levelname)-7s %(name)s %(message)s"


def setup_logging(log_dir: Path) -> Path:
    """把根 logger 指到 log_dir/app.log；重复调用不会叠加 handler。"""
    log_dir.mkdir(parents=True, exist_ok=True)
    target = log_dir / LOG_NAME
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    for handler in root.handlers:
        if getattr(handler, "baseFilename", None) == str(target):
            return target
    handler = RotatingFileHandler(target, maxBytes=MAX_BYTES, backupCount=BACKUPS, encoding="utf-8")
    handler.setFormatter(logging.Formatter(FORMAT))
    root.addHandler(handler)
    return target


def install_excepthooks(on_error: Callable[[str], None] | None = None) -> None:
    """主线程与子线程的未捕获异常都落日志；给了回调再交给界面层提示。"""
    logger = logging.getLogger("ledger")
    previous = sys.excepthook

    def handle(exc_type: type[BaseException], exc: BaseException, tb: TracebackType | None) -> None:
        if issubclass(exc_type, KeyboardInterrupt):
            previous(exc_type, exc, tb)
            return
        logger.exception("未捕获异常", exc_info=(exc_type, exc, tb))
        if on_error is not None:
            on_error(f"{exc_type.__name__}: {exc}")

    def handle_thread(args: threading.ExceptHookArgs) -> None:
        name = args.thread.name if args.thread else "?"
        if args.exc_type is None or args.exc_value is None:
            logger.error("线程异常（%s）：没有异常对象", name)
            return
        logger.exception(
            "线程异常（%s）",
            name,
            exc_info=(args.exc_type, args.exc_value, args.exc_traceback),
        )

    sys.excepthook = handle
    threading.excepthook = handle_thread
