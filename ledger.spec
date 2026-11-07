# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller onefile 配置：入口根 main.py，只读资源打进 _MEIPASS。

构建走 scripts/build.ps1（会先构建前端、再把 TEMP 指到工作区内）。
"""

from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules

ROOT = Path(SPECPATH)

datas = [
    (str(ROOT / "app" / "data"), "app/data"),
    (str(ROOT / "web" / "dist"), "web/dist"),
]

hiddenimports = [
    *collect_submodules("uvicorn"),
    *collect_submodules("webview"),
    "pythonnet",
    "clr_loader",
]

a = Analysis(
    [str(ROOT / "main.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=["pytest", "mypy", "ruff"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="词条台账",
    icon=str(ROOT / "assets" / "icon" / "app.ico"),
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
)
