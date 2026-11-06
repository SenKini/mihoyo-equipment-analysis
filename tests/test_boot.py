"""启动兜底：日志、未捕获异常、单实例、窗口提示。"""

from __future__ import annotations

import logging
import sys
import threading
from collections.abc import Iterator
from pathlib import Path

import pytest
from app import instance, logs


@pytest.fixture(autouse=True)
def _clean_root_handlers() -> Iterator[None]:
    """每个用例前后恢复根 logger，免得 handler 串到下一条。"""
    root = logging.getLogger()
    before = list(root.handlers)
    yield
    root.handlers = before


def test_setup_logging_writes_file(tmp_path: Path) -> None:
    target = logs.setup_logging(tmp_path)
    logging.getLogger("ledger.test").warning("hello")
    logging.shutdown()
    text = target.read_text(encoding="utf-8")
    assert "hello" in text


def test_setup_logging_is_idempotent(tmp_path: Path) -> None:
    target = logs.setup_logging(tmp_path)
    logs.setup_logging(tmp_path)
    ours = [
        h for h in logging.getLogger().handlers if getattr(h, "baseFilename", None) == str(target)
    ]
    assert len(ours) == 1


def test_excepthook_logs_then_restores(tmp_path: Path) -> None:
    target = logs.setup_logging(tmp_path)
    seen: list[str] = []
    old_hook = sys.excepthook
    old_thread = threading.excepthook
    try:
        logs.install_excepthooks(seen.append)
        try:
            raise RuntimeError("boom")
        except RuntimeError as exc:
            sys.excepthook(type(exc), exc, exc.__traceback__)
    finally:
        sys.excepthook = old_hook
        threading.excepthook = old_thread
    logging.shutdown()

    assert seen and "boom" in seen[0]
    assert "boom" in target.read_text(encoding="utf-8")


@pytest.mark.skipif(sys.platform != "win32", reason="命名互斥体是 Windows 特性")
def test_second_instance_is_refused() -> None:
    name = f"EquipmentLedgerTest-{id(object())}"
    assert instance.acquire(name) is True
    assert instance.acquire(name) is False
