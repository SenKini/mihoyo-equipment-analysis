# 工程健康

四层约束的落点，以及门禁的组织方式。**规则本体只在工具配置里**，这张表只做索引——所以它不会和代码打架。

## 一条命令

| 项 | 入口 | 跑什么 |
|---|---|---|
| 全量（CI、交付前） | `scripts/check.ps1` | 后端 7 步 + 前端 6 步，见下表 |
| 只后端（`.githooks/pre-commit`） | `scripts/check.ps1 -BackendOnly` | 后端 7 步，不跳过任何后端检查 |
| CI | `.github/workflows/ci.yml` | push / PR 跑全量，与本地同一份脚本 |

新克隆要接线一次（hooks 不随克隆生效）：

```powershell
git config core.hooksPath .githooks
```

## 谁的语言谁负责

同一件事不写两遍。关注点各自只在一个地方定义、只由一个工具拦：

| 关注点 | 后端 | 前端 |
|---|---|---|
| 格式 | ruff format --check | prettier --check |
| 静态检查 | ruff check | eslint |
| 类型 | mypy | vue-tsc --noEmit |
| 体量 | `scripts/check_limits.py`（ast 取精确跨度） | eslint `max-lines` / `max-lines-per-function` |
| 复杂度 | ruff `C901` | eslint `complexity` |
| 死代码 / 未用导出 | vulture（`[tool.vulture]` 在 pyproject） | knip |
| 依赖方向 | import-linter（4 条契约，在 pyproject） | dependency-cruiser（`.dependency-cruiser.cjs`） |
| 行为 | pytest | vitest run |
| 产品不变量 | `tests/test_invariants.py` | — |

逐条"不许"以及它由谁拦，写在 `AGENTS.md` 的硬禁止段（带【机检】/【评审】标记）。本文件不抄一份，免得两边对不上。

## L2 契约

- `AGENTS.md`（工程约定、命令、硬禁止、坑）——放仓库根，所有 agent 与人共用
- `docs/adr/`——0001 栈与分层边界、0002 组合根放在仓库根、0003 界面用 Element Plus；改结构前先加 ADR

## L3 规格

- `docs/spec/需求文档.md` v0.8（唯一口径）+ `.doc-state/` 记录变更单
- `docs/design/` 六张设计稿（视觉与交互基准）
- `docs/plan/` 计划七件套（约束、需求条目、架构、里程碑与切片、进度、待确认）

## 复核

复核一条门禁分两步：先在干净状态下跑绿，再故意制造一次违规确认它真的红。第二种才是证据。

| 想确认 | 怎么造违规 |
|---|---|
| import-linter | 在 `app/gateway/enka.py` 加一行 `from app.core.score import ...`，契约应 BROKEN |
| 体量（Python） | `python scripts/check_limits.py --max-file 50` |
| 体量 / 复杂度（前端） | 临时把 eslint 配置里的 `max` 调小，或塞一个超长函数 |
| 死代码 | 在 `app/` 放一个没人调用的函数，vulture 应 exit 3 |
| 未用导出 / 孤儿 | 在 `web/src/lib/` 放一个没人引用的文件，knip 与 depcruise `no-orphans` 都应报 |
| 产品不变量 | 给任一库表加一列 `p_hit`，`tests/test_invariants.py` 应红 |
| 格式 | 故意多留一个空行，ruff format / prettier 应红 |

## 自检

| 检查项 | 结论 |
|---|---|
| 一条命令能跑完所有门禁 | 是，`check.ps1` 全绿；Windows 本地与 CI 跑同一份脚本 |
| 门禁失败时真的会拦住 | 上表每条都做过反证（2026-12 结构重构时逐条验过） |
| pre-commit 真的会触发 | 需先 `git config core.hooksPath .githooks`（见上） |
| 规则不靠人记 | 是，规则都在 pyproject / eslint / depcruise / knip / vulture / import-linter / check_limits.py / test_invariants.py |
| 中文不乱码 | 是，PS 5.1 下 `check.ps1` 存 BOM 并设 PYTHONIOENCODING |
| 跨平台 | `check.ps1` 自动选 .venv/Scripts 或 .venv/bin，CI 在 ubuntu 也能跑 |
