# ADR-0002 入口放在仓库根，不放在 app/ 包里

- 状态：已采纳
- 日期：2026-11-06
- 影响：`main.py`（仓库根）、`app/desktop.py`、`docs/plan/architecture.md`

## 背景

结构扫描在 `app` 这一层报出目录环：`app -> app/api -> app`。环不是业务分层错了，而是入口
`app/main.py` 位于 `app/` 里，它要 import `app.api` 才是程序，而 `app/api` 又要 import `app`
里的 `APP_NAME`。库包和它的组装点被放进了同一个目录，目录级依赖图上就成了一个环。

## 决定

组装点（入口）移出库包，放在仓库根 `main.py`。`app/` 里不再有任何 import 自己子包的模块，
方向只剩一种：`app.api -> app`、`app.data -> app`、`app.service -> app.db -> app`，
入口 `main.py -> app.*` 单向。

## 后果

- 启动命令由 `python -m app.main --dev` 改为 `python main.py --dev`。
- PyInstaller 的入口脚本指向根 `main.py`（打包在 M5 落地）。
- `scripts/check_limits.py` 默认扫描路径加上 `main.py`，避免这道门禁漏掉入口。
- 依赖契约不变：import-linter 的三条契约仍然只约束 `app/` 内的分层。
