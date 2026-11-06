# 进度

> **重写，不追加。上限 120 行。** 当次明细不落盘。
> 这里只放代码里查不到的东西：为什么这么排、试过什么不行、下一步。

## 当前

- 里程碑：M1（骨架）开工前；计划与规范已就位
- 当前切片：无（下一步 M1-S1）
- 上次更新：2026-11-06

## 已完成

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

## 未决 / 阻塞

| 编号 | 内容 | 卡住什么 |
|---|---|---|
| Q-06 | 三游戏 p_set 是否同一套（假设：按结构分，见 open-questions） | M2-S3, M2-S7 |
| Q-07 | 崩铁内圈 2 件是否单独建模 | M2-S3 |

## 下一步

1. M1-S1：app/main.py 起 uvicorn + pywebview（开发态 8731 / 打包态随机端口）
2. 沿 M1-S2 … S7 推进，每完成一个切片跑一次 check.ps1 -Fast
3. M2 前先确认 Q-06（p_set 口径），否则 S7 的基准数会漂

## 活跃偏离

- 无
