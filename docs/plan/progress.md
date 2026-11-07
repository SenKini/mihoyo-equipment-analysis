# 进度

> **重写，不追加。上限 120 行。** 当次明细不落盘。
> 这里只放代码里查不到的东西：为什么这么排、试过什么不行、下一步。

## 当前

- 里程碑：M1–M5 全部交付；M6 界面重构完成；M7 体验修正完成；M8 目标线现算完成；M9 应用图标完成；M10 主副不重复补校验完成；M11 录入连续性与侧栏读数完成
- 当前切片：M12（用户 m04753、m04877）—— 展柜导入设计稿定稿（06 读取与勾选 / 08 四种读不到，07 对照步骤已删）；配装改为逐部位由用户选（套装 A/B/C/单件），p_set 从配装取（套装位 1/2、单件位 1）
- 待确认：设计稿是否通过；通过后按顺序实现 D-N（配装 + p_set）→ FR-07 导入
- 上次更新：2026-11-07

## 已完成

- M12（用户 m04753、m04877）：展柜导入设计稿（docs/design/06、08 + import.md）；侧栏新增「从展柜导入」入口（六张旧稿同步加）。识别元素是「装备条」（五/六个小方块 = 部位，字母 = 套装，虚线 = 不成套）；按用户要求删掉 07 逐件对照页，主词条不符的件直接不导、列表上写「几件对得上」。另把 04 配置页改成「配装与主词条」一张表：每个部位选套装 A/B/C/单件，p_set 由配装逐部位决定（D-N）
- M11（用户 m04447）：Next 继承的纯函数在 web/src/lib/drafts.ts（carryRows：去重、丢空、跳过下一件主词条），store 用 carry 一次性消费；save/removeGear 开头顶掉 saved，避免「上次成功、这次失败」被当成保存成功而静默跳页；saveAndNext 包 try/catch，异常与「没保存成功」都落到页内红条；「下一件」在详情未铺开时禁用。侧栏读数来自 overview 的 total_rolls，不额外请求
- M9（用户 m04175）：应用图标 scripts/make_icon.py 出 assets/icon/app.ico（9 个尺寸，小尺寸单独加重笔画）+ app-512.png + web/public/favicon.png；ledger.spec 的 EXE 加 icon=；打包后从 exe 里提图标核对过。为什么是「9」而不是齿轮/放大镜：9 是「一件装备满值 9 档」这个核心常量，Georgia 与界面数字同字体，黄条对应 h1 的高亮下划线；墨底保证在深浅任务栏都立得住。开发态窗口标题栏仍是 python.exe 图标（pywebview on Windows 不支持单独指定）
- M7（用户 m03775）：录入页加「下一件」（保存后跳到下一部位，最后一个部位回角色页）；页面去掉全局滚动条，顶栏固定、侧栏与内容区各自滚动（base.css 的 body/html overflow:hidden + .shell 高度 calc(100vh - 60px)）；42 天目标线调研：docs/research/42天目标线方案.md + target_line_42d.py + set_assignment_mc.py，结论 p50 为原神 29 / 星铁 30 / 绝区零 37
- M8（用户 m03945）：目标线改为现算 P75。核心 app/core/target.py（单部位「当前这件 vs 刷 R 次最好的那件」+ 按副本组贪心分配预算 + 卷积取分位）；预算 = 设置里的目标线天数（默认 42）× 每天体力 ÷ 20；设置项 default_target 换成 target_days；configs 表删 target_rolls（schema v3 迁移）；崩铁按副本内部位给 p_slot（外圈 1/4、内圈 1/2，app/data/games/hsr.json 的 slot_p）。零装备 42 天：原神 29 / 星铁 29 / 绝区零 39；配好主词条后 31/32 量级
- M6（用户 m03074）：界面全量改用 Element Plus。五页与弹窗换成 el-table / el-form / el-select / el-radio-group / el-switch / el-progress / el-dialog / el-popconfirm / el-empty；全局只留令牌与 EP 主题覆盖（base.css 972 行 → 429 行），自研控件类与 76 条死 CSS 全部删除；抽了 ResultPanel（右侧结论面板）、SetMark（套装记号）、SubstatEditor（副词条表）三个共用组件。入口 348→208 行、配置 328→297 行
- M6 换回 EP 的理由与代价见 ADR-0003；EP 弹窗必须加 v-if="modelValue"，否则后台窗口里遮罩关不掉
- M6 验证：五页 + 三游戏页签 + 录入选部位/加删副词条/改读法 + 配置改目标线 + 设置保存 + 添加角色弹窗全走了一遍；npm run check、scripts/check.ps1（71 条 pytest）、npm run build、PyInstaller onefile 全绿；打包产物用 --dev 起过，/api/v1/meta 与 /assets/*.js 都正常，data/ 与 logs/ 建在 exe 同目录
- M5：日志（512 KB 滚动 × 3 + sys/threading 异常钩子）、单实例互斥体（第二次启动把已有窗口拉前台）、无控制台 MessageBox、后端未捕获异常统一 500 并落盘、首屏并发建库改成一次 init_db（修掉 database is locked）；spec 只收 app/data 与 web/dist，打包态资源在 _MEIPASS、数据与日志在 exe 同目录
- M5 打包验收：空目录跑 --dev 自动建 data/ 与 logs/，建角色→录五件→detail 给出 total=5、cheapest 生之花 1.13%/61 次/1221 体力；杀进程重启后角色与装备都在。与文档基准（561/1221/2304/3246/7600）一致
- M5 的 pythonnet 坑：窗口后端只认能编成 ASCII 的 DLL 路径，%TEMP% 含中文就 RuntimeError: Failed to resolve Python.Runtime.Loader.Initialize。处理办法是解包后检测路径、换纯英文临时目录（ProgramData/Public/C:\Temp 探测）重启自己，全部失败才弹「改 TEMP」的提示
- M4：概览/角色/录入/配置/设置五页全部走 /api/v1，三游戏页签真实切换；前端只展示，不重算任何公式；添加角色弹窗、空态、错误态齐备；`npm run check` + `scripts/check.ps1` 全绿；`npm run build` 当时产出 131 KB JS + 16 KB CSS（后续 M6 重新装回 EP，见 ADR-0003）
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
| Element Plus 弹窗关不掉（overlay 残留 dialog-fade-enter-from + dialog-fade-leave-active） | 后台标签页被节流，EP 2.14 的 dialog 用 CSS animation，animationend 不触发 | el-dialog 加 v-if="modelValue"，关闭时组件直接卸载（ADR-0003）；前台窗口本来不会复现 |
| prettier 与 eslint-plugin-vue 互相打架（html-indent / closing-bracket） | 两套排版规则默认值不同 | eslint.config.js 里关掉这几条模板排版规则，排版只由 prettier 管 |
| 打包 exe 报 PYI-xxxxx Could not create temporary directory! | 本会话的沙箱只放行工作区写入，onefile 解包到 %TEMP% 被拦；换 ASCII 路径也一样 | 验证时把 TEMP/TMP 指到工作区内的 .tmp；换机器/换目录复测才可信 |
| 打包态窗口起不来，日志里 RuntimeError: Failed to resolve Python.Runtime.Loader.Initialize | pythonnet 只认 ASCII 的 DLL 路径，%TEMP% 带中文就崩；subst 盘也算不认 | app/relaunch.py 换纯英文临时目录重启；别指望改 resource_dir 的 resolve 能绕过 |
| 打包态（窗口程序）起服务直接崩：AttributeError: 'NoneType' object has no attribute 'isatty'（uvicorn logging formatter） | 无控制台时 sys.stdout 是 None，uvicorn 默认日志配置要问它 isatty | app/desktop.py 的 server_config：sys.stdout is None 时 log_config=None，日志走自己的文件；main._say 同样要给 sys.stderr 判空 |
| PS 5.1 执行 .ps1 里的中文路径变乱码 | 脚本文件必须 UTF-8 带 BOM，否则按 GBK 解码 | 临时脚本里别写中文路径，用 $PSScriptRoot 推；正式脚本存 BOM |

## 未决 / 阻塞

| 编号 | 内容 | 卡住什么 |
|---|---|---|
| Q-06 | 三游戏 p_set 是否同一套（已按结构分实现：套装位 1/2，原神自由位 1） | 无，待用户否定再改 |
| Q-07 | 崩铁内圈 2 件是否单独建模（已按独立部位实现，6 个 slot） | 无，待用户否定再改 |

## 下一步

0. 等用户确认目标线口径：42 天、P75、零装备时原神 29 / 星铁 29 / 绝区零 39
1. 用户看一眼新界面（EP 版），确认视觉与交互口径没走样
2. 用户在真实 Windows 环境双击 dist\词条台账.exe 验收（本会话沙箱下 onefile 无法解包到工作区外，只能在用户机器上做）
3. 按验收反馈决定是否补「改 TEMP」的手动说明或换 PyInstaller 的 runtime_tmpdir

## 活跃偏离

- 无
