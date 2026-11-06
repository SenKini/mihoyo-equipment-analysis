# 进度

> **重写，不追加。上限 120 行。** 当次明细不落盘。
> 这里只放代码里查不到的东西：为什么这么排、试过什么不行、下一步。

## 当前

- 里程碑：M4（前端五页接真实接口）完成；M1–M3 也已完成
- 当前切片：下一步 M5-S1（打包收尾，spec 资源清单）
- 上次更新：2026-11-07

## 已完成

- M4：概览/角色/录入/配置/设置五页全部走 /api/v1，三游戏页签真实切换；前端只展示，不重算任何公式；添加角色弹窗、空态、错误态齐备；`npm run check` + `scripts/check.ps1` 全绿；`npm run build` 产出 131 KB JS + 16 KB CSS（去掉 Element Plus 后，见 ADR-0003）
- M4 期间的三处修正：角色页表头 6 列对 7 个单元格导致「套装位」错行（删掉多余单元格）；成本单位错位（次数标「次」、体力标「体力」）；概览页没装备的角色显示「— 次」，改为只显示「—」
- M4 补的实现：角色页右侧加「单次命中怎么来的」四段分解（p_set / p_slot / p_main / P_sub → 四项相乘），对应需求 R-016 的「每个数字可下钻」
- M3：schema v2、gear/configs/settings 三 repo、service 层、7 组路由；analysis.analyse 纯函数出部位成本；pytest 54 条；实算胡桃时之沙 P_hit 与基准一致
- M2：三游戏静态数据、显示值→档数反推（凑不出来给最近可达值）、计入词条数精确分布（单次 0.12s）、P_hit/N50/成本；calibrate 实算 562/1221/2304/3246/7613，与文档基准差 <0.5%
- M1：FastAPI + SQLite、桌面壳、Vue 骨架、门禁全绿、结构扫描 0 循环、onefile 打包跑通
- 需求 v0.8 + 六张设计稿 → docs/spec/、docs/design/；计划七件套 → docs/plan/
- 规范落地：pyproject、scripts/check.ps1、check_limits.py、.githooks、.github/workflows/ci.yml、AGENTS.md、ADR-0001~0003

## 环境（踩过的坑）

| 现象 | 原因 | 正确做法 |
|---|---|---|
| pip 装包几分钟无输出、最终无任何包 | tuna 镜像在该网络下卡住 + 并发 pip 残留进程 | 用 aliyun 镜像，必要时 --no-cache-dir |
| pip 报 WinError 5 写 cache 失败 | 用户级 pip cache 目录被占 | 加 --no-cache-dir |
| 脚本无法运行（未签名） | 机器没有 pwsh 7，Windows PowerShell 默认 Restricted | powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check.ps1 |
| 中文输出乱码 | PS 5.1 按 GBK 解码子进程输出 + .ps1 无 BOM | 脚本存 UTF-8 BOM，并设 PYTHONIOENCODING / Console.OutputEncoding |
| `npm run build` 报 esbuild Access is denied | esbuild 删不掉系统 TEMP 下的临时文件 | 构建前把 TEMP/TMP 指到工作区 .tmp |
| Vite 里改了 .vue，浏览器刷新还是旧模板 | 页面所在标签页 visibilityState=hidden，watcher/HMR 与过渡都不跑 | 新开一个标签页再刷新；改完样式类文件后必要时重启 vite |
| dsh_browser_click 点了没反应（window.__clicks 为 0） | 同上：标签页隐藏时 CDP 输入注入被丢弃 | 新开标签页恢复可见，或改用 execute 里 element.click() |
| Element Plus 弹窗关不掉（overlay 残留 dialog-fade-leave-active） | 后台窗口下 transitionend/rAF 被节流，Vue transition 不结束 | 已弃用 EP，改 .scrim/.dialog 纯 CSS（ADR-0003） |
| prettier 与 eslint-plugin-vue 互相打架（html-indent / closing-bracket） | 两套排版规则默认值不同 | eslint.config.js 里关掉这几条模板排版规则，排版只由 prettier 管 |

## 未决 / 阻塞

| 编号 | 内容 | 卡住什么 |
|---|---|---|
| Q-06 | 三游戏 p_set 是否同一套（已按结构分实现：套装位 1/2，原神自由位 1） | 无，待用户否定再改 |
| Q-07 | 崩铁内圈 2 件是否单独建模（已按独立部位实现，6 个 slot） | 无，待用户否定再改 |

## 下一步

1. M5-S1/S2：spec 资源清单与首次运行目录（data/、logs/、WebView2 提示）
2. M5-S3：随机端口 + 单实例
3. M5-S4/S5：日志兜底与空目录端到端验收

## 活跃偏离

- 无
