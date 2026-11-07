# 工程健康

四层约束现在落地在哪、怎么复核。改动任一层都要同步这张表。

## L0 门禁（不绿不许提交）

| 项 | 位置 | 复核命令 |
|---|---|---|
| 全量：ruff → format → mypy → 体量 → pytest → import-linter → 前端 | scripts/check.ps1 | `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check.ps1` |
| 提交前快检（跳过 mypy 与前端） | .githooks/pre-commit | `... -File scripts\check.ps1 -Fast` |
| 后端规则 | pyproject.toml | `.venv\Scripts\python.exe -m ruff check app tests scripts` |
| 前端规则 | web/eslint.config.js、web/.dependency-cruiser.cjs、web/.prettierrc | `npm run check`（在 web/） |
| CI | .github/workflows/ci.yml | push / PR 自动跑 check.ps1 |

## L1 结构约束（机器可判）

| 约束 | 谁在拦 | 当前状态 |
|---|---|---|
| core 不许 import api/db/service | import-linter 契约 1 | 3 契约全 KEPT；已反证：故意 import 会 BROKEN |
| db 不许 import api/service | import-linter 契约 2 | 同上 |
| service 不许 import api | import-linter 契约 3 | 同上 |
| views 不许直接 fetch / import axios | dependency-cruiser views-go-through-api | 29 模块 / 64 依赖，0 违规 |
| lib 层不许依赖 UI 框架 | dependency-cruiser lib-must-stay-framework-free | 同上 |
| 无循环依赖 | dependency-cruiser no-circular | 同上 |
| 单文件 ≤300 行、单函数 ≤50 行 | scripts/check_limits.py（只扫 app/ tests/） | 55 文件通过；已反证：60 行函数 exit 1 |
| 复杂度 ≤10 | ruff C901 / eslint complexity | 通过 |

## L2 契约

- AGENTS.md（工程约定、命令、硬禁止、坑）——放仓库根，所有 agent 与人共用
- docs/adr/0001-tech-stack-and-layers.md——栈与分层边界，改结构前先加 ADR

## L3 规格

- docs/spec/需求文档.md v0.8（唯一口径）+ .doc-state/ 记录变更单
- docs/design/ 六张设计稿（视觉与交互基准）
- docs/plan/ 计划七件套（约束、需求条目、架构、里程碑与切片、进度、待确认）

## 退化基线

- docs/health/baseline.md：改完代码或加完模块后重跑
  `.venv\Scripts\python.exe scripts\degradation_report.py . --check`
- 当前：80 文件 / 3561 SLOC / 单文件 p90 93 / 最大 285 / 重复率 1.5%
- 超过阈值时先看是不是又长出新的大文件，别急着调阈值

## 自检（本轮落地时逐条验过）

| 检查项 | 结论 |
|---|---|
| 一条命令能跑完所有门禁 | 是，check.ps1 全绿（含前端） |
| 门禁失败时真的会拦住 | 是，import-linter 与体量门禁都做过反证 |
| pre-commit 真的会触发 | 是，commit 时输出 6 步结果 |
| 规则不靠人记 | 是，规则都在 pyproject / eslint / depcruise / check_limits，文档只做索引 |
| 新成员能上手 | 是，README + AGENTS.md 写了命令与禁止项 |
| 中文不乱码 | 是，PS 5.1 下脚本存 BOM 并设 PYTHONIOENCODING |
| 跨平台 | check.ps1 自动选 .venv/Scripts 或 .venv/bin，CI 在 ubuntu 也能跑 |
