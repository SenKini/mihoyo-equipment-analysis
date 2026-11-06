# 0001 技术栈与分层边界

- 日期：2026-11-06　状态：接受
- 背景：单人自用的 Windows 桌面工具，要求交付单个 exe，产出文件放 exe 同目录，同时要能在浏览器里开发调试；计算是纯概率枚举，需要 Python 生态验证过的算法。
- 决定：后端 Python 3.12 + FastAPI（只监听 127.0.0.1），前端 Vue 3 + Vite + Element Plus，SQLite 存用户数据，pywebview 5 作为窗口壳，PyInstaller onefile 出单 exe；后端分 api / service / core / db 四层，core 为纯函数层，依赖方向由 import-linter 在 CI 强制。
- 代价：放弃 Electron（体积与启动速度）与 Tauri（要 Rust 工具链，与"后端用 Python"冲突）；onefile 每次启动要解包，冷启动比目录模式慢一到两秒。
- 影响面：app/**（四层边界）、web/**（views 只能经 api 取数）、scripts/check.ps1（门禁）、docs/plan/architecture.md。
