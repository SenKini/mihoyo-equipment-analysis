"""当解包目录落在非 ASCII 路径时，换一个纯英文临时目录重启自己。

pythonnet（pywebview 的 Windows 后端）解析 _MEIPASS 里的 DLL 路径只认 ASCII，
一旦 %TEMP% 含中文就崩。这里挑一个可写的英文目录，把 TEMP/TMP 换掉再拉起
同一个 exe，第二个进程解包到英文路径，窗口才打得开。
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from app.paths import app_dir, is_ascii, resource_dir

MARKER = "EQUIPMENT_LEDGER_RELAUNCHED"
_BOOT_ENV_PREFIXES = ("_PYI_", "_MEIPASS")


def _candidates() -> list[Path]:
    program_data = os.environ.get("PROGRAMDATA")
    public = os.environ.get("PUBLIC")
    system_drive = os.environ.get("SYSTEMDRIVE", "C:")
    found: list[Path] = []
    if program_data:
        found.append(Path(program_data) / "EquipmentLedger" / "tmp")
    if public:
        found.append(Path(public) / "EquipmentLedger-tmp")
    found.append(Path(system_drive + os.sep) / "Temp" / "EquipmentLedger")
    return found


def pick_ascii_temp() -> Path | None:
    """返回第一个能建并且能写的纯英文临时目录。"""
    for path in _candidates():
        if not is_ascii(path):
            continue
        try:
            path.mkdir(parents=True, exist_ok=True)
            probe = path / ".write-test"
            probe.write_text("ok", encoding="utf-8")
            probe.unlink()
        except OSError:
            continue
        return path
    return None


def needs_relaunch() -> bool:
    """解包目录含非 ASCII，且还没重启过。"""
    if os.environ.get(MARKER) == "1":
        return False
    return not is_ascii(resource_dir())


def _clean_env(temp_root: Path) -> dict[str, str]:
    env = {
        key: value for key, value in os.environ.items() if not key.startswith(_BOOT_ENV_PREFIXES)
    }
    env["TEMP"] = str(temp_root)
    env["TMP"] = str(temp_root)
    env[MARKER] = "1"
    return env


def relaunch_with_ascii_temp() -> int:
    """成功拉起子进程返回 0，没有可用目录返回 -1。"""
    temp_root = pick_ascii_temp()
    if temp_root is None:
        return -1
    subprocess.Popen(
        [sys.executable, *sys.argv[1:]],
        env=_clean_env(temp_root),
        cwd=str(app_dir()),
        close_fds=True,
    )
    return 0
