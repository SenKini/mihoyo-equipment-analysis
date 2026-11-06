"""系统对话框与窗口聚焦：Windows 上用 user32，其他平台退回 stderr。"""

from __future__ import annotations

import sys

from app import APP_NAME

_MB_ICONERROR = 0x10
_SW_RESTORE = 9


def show_error(message: str, title: str = APP_NAME) -> None:
    """弹一个阻塞的错误框；没有图形环境时写 stderr，绝不抛异常。"""
    if sys.platform != "win32":
        print(f"[{title}] {message}", file=sys.stderr)
        return
    import ctypes

    try:
        ctypes.windll.user32.MessageBoxW(None, message, title, _MB_ICONERROR)
    except Exception:
        print(f"[{title}] {message}", file=sys.stderr)


def focus_existing(title: str = APP_NAME) -> bool:
    """按窗口标题找已有实例并提到前面；找不到返回 False。"""
    if sys.platform != "win32":
        return False
    import ctypes

    user32 = ctypes.windll.user32
    handle = user32.FindWindowW(None, title)
    if not handle:
        return False
    user32.ShowWindow(handle, _SW_RESTORE)
    user32.SetForegroundWindow(handle)
    return True
