"""单实例：第二次启动不再开第二个窗口，而是把已有窗口提到前面。

Windows 用命名互斥体；其他平台直接放行（本工具只交付 Windows）。
"""

from __future__ import annotations

import sys

MUTEX_NAME = "EquipmentLedgerSingleInstance"
_ERROR_ALREADY_EXISTS = 183
_keepalive: list[int] = []


def acquire(name: str = MUTEX_NAME) -> bool:
    """拿到互斥体返回 True；已有实例在跑返回 False（句柄留在模块里防止被回收）。"""
    if sys.platform != "win32":
        return True
    import ctypes

    kernel32 = ctypes.windll.kernel32
    handle = kernel32.CreateMutexW(None, False, name)
    if kernel32.GetLastError() == _ERROR_ALREADY_EXISTS:
        if handle:
            kernel32.CloseHandle(handle)
        return False
    _keepalive.append(int(handle))
    return True
