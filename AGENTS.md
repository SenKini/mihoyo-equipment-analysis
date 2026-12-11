# AGENTS.md

原神 / 崩坏：星穹铁道 / 绝区零 的装备词条分析与刷取成本工具（Windows 单 exe）。
后端 Python + FastAPI，前端 Vue 3 + Vite + Element Plus，SQLite，pywebview 窗口，PyInstaller onefile。

## 命令

- 开发态后端（8731，前端 `npm run dev` 代理到此）：`.venv\Scripts\python.exe main.py --dev`
- 后端单测：`... -m pytest`（单文件 `tests/test_paths.py`，单用例 `-k "frozen"`）
- 前端（在 web/ 下）：`npm run dev`（5173）；`npm test`（vitest）
- 建环境：`uv venv .venv --python 3.12` → `uv pip install --python .venv\Scripts\python.exe -e ".[dev]"`
- 打包：`powershell -NoProfile -ExecutionPolicy Bypass -File scripts\build.ps1`（产物 `dist\词条台账.exe`）
- 图标：`python scripts\make_icon.py`（产物 `assets/icon/`、`web/public/favicon.png`）
- 提交信息用中文一句话（例：`feat: 录入页"下一件"继承上一件的副词条`）

## 坑

- onefile 下 `__file__` 在临时解包目录，拿它拼路径会把库写进 `_MEIPASS`，退出即丢 → 一律走 `app/paths.py`。
- 打包态用 hash 路由（`createWebHashHistory`），history 模式在本地 file 上下文 404。
- 开发态固定 8731 供 Vite 代理；打包态必须随机空闲端口，否则第二次启动撞端口。
- 本机 `python` 是 Store 别名桩（9009、无输出），起后端一律显式写 `.venv\Scripts\python.exe`。
- 仓库 `core.autocrlf=true`，文本文件新增时注意别把行尾混进同一个文件。
- `app/relaunch.py` 读 `PROGRAMDATA` / `PUBLIC` 是挑纯英文解包临时目录，不是用户数据目录。
