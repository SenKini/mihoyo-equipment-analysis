"""桌面壳：挑端口、起后端线程、开 pywebview 窗口。"""

from __future__ import annotations

import socket
import sys
import threading
import time
from typing import Any

import uvicorn
from uvicorn.config import LOGGING_CONFIG

DEV_PORT = 8731


def free_port() -> int:
    """向系统要一个空闲端口，避免第二次启动撞端口。"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def server_config(app: Any, port: int) -> uvicorn.Config:
    """uvicorn 配置；无控制台（打包态窗口程序）时不装它那套彩色日志。

    默认日志配置里的格式化器会调 sys.stdout.isatty()，而窗口程序没有 stdout，
    uvicorn 起服务时会直接抛 AttributeError。关掉它，日志走我们自己的文件。
    """
    log_config = None if sys.stdout is None else LOGGING_CONFIG
    return uvicorn.Config(
        app,
        host="127.0.0.1",
        port=port,
        log_level="warning",
        log_config=log_config,
    )


def start_server(app: Any, port: int) -> uvicorn.Server:
    """后台线程跑 uvicorn；返回 server 以便退出时优雅关闭。"""
    server = uvicorn.Server(server_config(app, port))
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
