"""桌面壳：挑端口、起后端线程、开 pywebview 窗口。"""

from __future__ import annotations

import socket
import threading
import time
from collections.abc import Callable
from typing import Any

import uvicorn

DEV_PORT = 8731


def free_port() -> int:
    """向系统要一个空闲端口，避免第二次启动撞端口。"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def start_server(app: Callable[..., Any], port: int) -> uvicorn.Server:
    """后台线程跑 uvicorn；返回 server 以便退出时优雅关闭。"""
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    threading.Thread(target=server.run, daemon=True, name="uvicorn").start()
    return server


def wait_ready(port: int, timeout: float = 15.0) -> bool:
    """轮询端口，直到后端开始监听。"""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(0.3)
            if sock.connect_ex(("127.0.0.1", port)) == 0:
                return True
        time.sleep(0.1)
    return False


def open_window(url: str, title: str) -> None:
    """开窗口并阻塞到用户关闭。"""
    import webview

    webview.create_window(title, url, width=1440, height=900, min_size=(1200, 760))
    webview.start()
