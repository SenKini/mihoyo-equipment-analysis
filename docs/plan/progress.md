# 进度

> **重写，不追加。上限 120 行。** 当次明细不落盘。
> 这里只放代码里查不到的东西：为什么这么排、试过什么不行、下一步。

## 当前

- 里程碑：M3（数据层与业务 API）完成；M1、M2 也已完成
- 当前切片：下一步 M4-S1（概览与角色页接真实接口）
- 上次更新：2026-11-06

## 已完成

- M3：schema v2（gear/configs/settings 三表 + 级联删除）、gear/configs/settings 三个 repo、service 层（errors/gear/configs/analysis）、7 组路由（games/characters/entry/config/overview/settings/meta）；analysis.analyse 纯函数出部位成本；pytest 54 条；实算胡桃时之沙 P_hit 与基准一致
- M2：三游戏静态数据（app/data/games/*.json，主词条池合计 100%、副词条档位/权重齐全）、显示值→档数反推（凑不出来给最近可达值）、计入词条数精确分布（状态数 9~12 个整数键，单次 0.12s）、P_hit/N50/成本、scripts/calibrate.py；calibrate 实算 562/1221/2304/3246/7613，与文档基准 560/1220/2300/3240/7600 差 <0.5%（文档是四舍五入后的 mock 值）
- M1：FastAPI + SQLite 角色 CRUD（`/api/v1/characters`）、静态资源挂载、pywebview 壳、Vue 五页骨架（概览真实列表 + 四页占位）、门禁全绿、结构扫描 0 循环、`npm run build` 通过
- 需求文档 v0.8 + 六张设计稿定稿 → docs/spec/、docs/design/
- 目录重整：docs/spec、docs/research、docs/design、docs/plan、app/、web/、tests/、scripts/
- 计划七件套 → docs/plan/（L0 五里程碑 + L1 二十三切片 + 覆盖矩阵 + 自检）
- 代码规范落地：pyproject（ruff/mypy/pytest/import-linter）、scripts/check.ps1、check_limits.py、.githooks/pre-commit、.github/workflows/ci.yml、AGENTS.md、docs/adr/0001
- web/ 脚手架：Vite + Vue 3 + Element Plus + Pinia + Router，npm run check 全绿（vue-tsc / eslint / depcruise / prettier / vitest 4 条）
- 后端门禁全绿：ruff、ruff format、mypy（6 文件 0 issue）、体量（7 文件）、pytest 3 条、import-linter 3 契约
- 反证做过：故意 import app.api → import-linter BROKEN；故意写 60 行函数 → 体量门禁 exit 1
- 退化基线：docs/health/baseline.md（17 文件 / 653 SLOC / p90 55 / 最大 285 / 重复率 0%）

## 环境（踩过的坑）

| 现象 | 原因 | 正确做法 |
|---|---|---|
| pip 装包几分钟无输出、最终无任何包 | tuna 镜像在该网络下卡住 + 并发 pip 残留进程 | 用 aliyun 镜像，必要时 --no-cache-dir；装完清掉仓库根下的 pip-unpack-* |
| pip 报 WinError 5 写 cache 失败 | 用户级 pip cache 目录被占 | 加 --no-cache-dir |
| 脚本无法运行（未签名） | 机器没有 pwsh 7，Windows PowerShell 默认 Restricted | powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check.ps1 |
| 中文输出乱码 | PS 5.1 按 GBK 解码子进程输出 + .ps1 无 BOM | 脚本存 UTF-8 BOM，并设 PYTHONIOENCODING / Console.OutputEncoding |
| `npm run build` 报 `[vite:esbuild-transpile] remove ...\Temp\esbuild-xxx: Access is denied` | esbuild 删不掉系统 TEMP 下的临时文件（被占用/被杀软锁） | 构建前把 `$env:TEMP`/`$env:TMP` 指到工作区内目录（如 `.tmp`）再跑 |
| `pytest` 在仓库根留下 `pytest-of-<user>/` | TMP 落在工作区时的 pytest 临时根 | 已加进 .gitignore，可随时删 |

## 未决 / 阻塞

| 编号 | 内容 | 卡住什么 |
|---|---|---|
| Q-06 | 三游戏 p_set 是否同一套（按结构分已实现：套装位 1/2，原神自由位 1） | 无，待用户否定再改 |
| Q-07 | 崩铁内圈 2 件是否单独建模（已按独立部位实现，6 个 slot） | 无，待用户否定再改 |

## 下一步

1. M4：把概览页/角色页/录入页/配置页接到真实接口（前端只管展示）
2. M5：报告导出与打包回归（onefile 里再验一遍 /api）

## 活跃偏离

- 无
