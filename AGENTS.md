# AGENTS.md

单品：原神 / 崩坏：星穹铁道 / 绝区零 的装备词条分析与刷取成本工具（Windows 单 exe）。
后端 Python + FastAPI，前端 Vue 3 + Vite + Element Plus（主题令牌与覆盖在 `web/src/styles/base.css`），数据 SQLite，窗口 pywebview，打包 PyInstaller onefile。

## 命令

- 全量门禁（提交前必须跑）：`powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check.ps1`
- 只跑后端（pre-commit 用，快）：同上加 `-Fast`
- 起开发态后端（固定 8731，前端 `npm run dev` 代理到这里）：`.venv\Scripts\python.exe main.py --dev`
- 后端单测：`.venv\Scripts\python.exe -m pytest`；只跑一个文件：`... -m pytest tests/test_paths.py`
- 只跑一个用例：`... -m pytest -k "frozen"`
- 退化看板：`.venv\Scripts\python.exe scripts\degradation_report.py . --check`（基线 docs/health/baseline.md）
- 后端 lint / 格式化：`... -m ruff check app tests scripts` / `... -m ruff format app tests scripts`
- 新建环境：`python -m venv .venv` → `.venv\Scripts\python -m pip install -i https://mirrors.aliyun.com/pypi/simple/ -e ".[dev]"`（镜像慢就别用 tuna）
- 前端（在 web/ 下）：`npm run dev` 起 5173，代理 /api 到 127.0.0.1:8731；`npm run check` = vue-tsc + eslint + depcruise + prettier + vitest
- 重新生成应用图标（改设计只动这个脚本，需 Pillow）：`python scripts\make_icon.py`，产物 `assets/icon/` 与 `web/public/favicon.png`（见 docs/design/icon.md）
- git 提交信息用中文，一句话说清改了什么（例：`feat: 录入页"下一件"继承上一件的副词条`）

## 反默认约定

- 词条数是**整数**，等于"计入清单里的副词条各占几档"之和；没有权重、没有流派、没有 0~1 的小数。（用户 m00710、docs/spec §5.1）
- 只存用户原始输入，概率与成本每次现算，不落库。状态数约 2.5 万，枚举是毫秒级。（docs/research/调研报告）
- 静态数据只读、进程内校验 schema_version；用户数据只经 repo 写 SQLite。两者不混。architecture.md I-03
- 桌面壳用 pywebview 不开 Electron/Tauri；打包必须 onefile 单 exe。（用户 m01053）
- 打包态的只读资源在 `sys._MEIPASS`，**一切可写文件在 exe 同目录**（`data/`、`logs/`），不写 AppData、不写注册表。（用户 m01053）
- 界面里套装只显示 A / B / C 与"自由位"，不出现任何真实套装名。（用户 m00598、docs/spec §5.2）
- 配装只选整体件数（4+1 / 2+2+1 / 4+2 / 2+2+2），不指定哪个部位穿哪套；p_set 按件数摊到每个部位。装备上的 A / B / C 只展示，不参与成本。（用户 m06904、docs/spec §5.3）
- 概率计算只在 Python 端（`app/core`），前端只展示；前端也禁止自己按显示值反推档数。（architecture.md I-01）
- 目标线是**现算的 P75**（当前装备 + 期望词条 + 目标线天数 → 再刷 N 次后总词条数的 75% 分位），不存库、不给手填；改装备/期望词条/天数就重算。（用户 m03945、docs/spec §5.6）
- 导入时接口给的精确档数优先于反推；手动改过显示值就丢掉精确档数，回到反推。（用户 m06212、docs/spec §5.1）
- 用户说“去掉”就是真删：代码、界面、文档、测试、兜底分支一起删，不保留“以后可能用”的背景；没要求的不加。（用户 m06212）

## 硬禁止

- 不许在 `app/core` 里 import `app.api` / `app.db` / `app.service`，也不许在 `app/db` 里 import 上层。import-linter 会拦。
- 不许在 `web/src/views` 里直接 fetch 或 import axios；一律走 `web/src/api`。dependency-cruiser 会拦。
- 不许在前端代码里复写词条数、评分、P_hit、N50 的公式。
- 不许编辑 `.venv/`、`web/node_modules/`、`package-lock.json`、`web/dist/`、`dist/`。
- 不许把用户数据、日志、SQLite 写进 `sys._MEIPASS`（打包后那是一次性只读目录，写进去即丢）。
- 不许引入 OCR / 截图识别 / 账号导入 / 联网上报；这些在需求里被显式排除。（docs/spec §1.3）
- 数据包里不许出现角色名单或角色元数据；角色名由用户自由输入。（用户 m00986、docs/spec §6）

## 坑

- PyInstaller onefile 下 `__file__` 在临时解包目录里，直接拿它拼路径会把库写进 `_MEIPASS`，退出即丢 → 一律走 `app/paths.py`。
- 打包态页面用 hash 路由（`createWebHashHistory`），history 模式在本地 file 上下文会 404。
- 开发态后端固定 8731 供 Vite 代理；打包态必须改用随机空闲端口，否则第二次启动会撞端口。
- 本机 `python` 是 WindowsApps 的 Store 别名桩（退出码 9009、无输出），系统解释器 `py -3.15` 没装项目依赖；起后端一律显式写 `.venv\Scripts\python.exe`。
- `web/src/lib` 是纯函数层，import 任何 UI 框架都会被 depcruise 判错——这也是它能在 node 环境直接跑 vitest 的原因。

## 边界

- 单文件 ≤300 行、单函数 ≤50 行、复杂度 ≤10：已由 `scripts/check.ps1` 强制，不要提议"这次先破例"。
- 改模块结构或依赖方向，先写一条 ADR（`docs/adr/`）再动代码。