"""桌面壳：打包态没有 stdout 时也要能起 uvicorn。"""

from __future__ import annotations

import sys
from typing import Any

import main
from app.desktop import server_config


def test_server_config_survives_missing_stdout(monkeypatch: Any) -> None:
    """窗口程序的 sys.stdout 是 None，uvicorn 默认日志配置会在这里炸。"""
    monkeypatch.setattr(sys, "stdout", None)
    config = server_config(object(), 12345)
    assert config.log_config is None
    assert config.port == 12345


def test_say_survives_missing_stderr(monkeypatch: Any) -> None:
    """窗口程序没有 stderr，_say 不能再往它写，只能弹框。"""
    seen: list[str] = []
    monkeypatch.setattr(sys, "stderr", None)
    monkeypatch.setattr(main, "show_error", lambda message, title=None: seen.append(message))
    assert main._say("后端启动超时") == 1
    assert seen == ["后端启动超时"]


def test_server_config_keeps_default_logging_on_console() -> None:
    config = server_config(object(), 12346)
    assert config.log_config is not None
