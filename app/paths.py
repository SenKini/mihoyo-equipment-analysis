"""运行时路径：唯一真相来源。

打包态（PyInstaller onefile）下，只读资源在 sys._MEIPASS，可写数据在 exe 同目录。
开发态下两者都在仓库根。任何模块都不得自行拼路径，一律走这里。
"""

from __future__ import annotations

import sys
from pathlib import Path

_WRITABLE_DIRS = ("data", "logs")


def is_frozen() -> bool:
    """是否运行在 PyInstaller 打出的单文件 exe 里。"""
    return getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS")


def app_dir() -> Path:
    """可写根目录：打包态是 exe 所在目录，开发态是仓库根。"""
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def resource_dir() -> Path:
    """只读资源根目录：打包态是 _MEIPASS，开发态是仓库根。

    打包态故意不做 resolve()：映射盘（subst）下 raw 路径是英文、
    解析后可能变成中文，而 pythonnet 只认能编成 ASCII 的那串字符。
    """
    if is_frozen():
        return Path(sys._MEIPASS)  # type: ignore[attr-defined]
    return Path(__file__).resolve().parent.parent


def is_ascii(path: Path | str) -> bool:
    """路径能否用 ASCII 表示。pythonnet 只认 ASCII 的 DLL 路径。"""
    try:
        str(path).encode("ascii")
    except UnicodeEncodeError:
        return False
    return True


def data_dir() -> Path:
    """静态数据目录（只读）。"""
    return resource_dir() / "app" / "data"


def user_data_dir() -> Path:
    """用户数据目录（可写）：exe 同目录下的 data/。"""
    return app_dir() / _WRITABLE_DIRS[0]


def log_dir() -> Path:
    """日志目录（可写）：exe 同目录下的 logs/。"""
    return app_dir() / _WRITABLE_DIRS[1]


def db_path() -> Path:
    """SQLite 单文件路径。"""
    return user_data_dir() / "ledger.db"


def ensure_writable_dirs() -> tuple[Path, Path]:
    """首次运行时创建 data/ 与 logs/，返回两个路径。"""
    user = user_data_dir()
    log = log_dir()
    user.mkdir(parents=True, exist_ok=True)
    log.mkdir(parents=True, exist_ok=True)
    return user, log
