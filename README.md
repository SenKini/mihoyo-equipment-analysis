<div align="center">
  <img src="assets/icon/app-512.png" width="104" height="104" alt="词条台账">
  <h1>词条台账</h1>
  <p>原神 / 崩坏：星穹铁道 / 绝区零 的装备词条分析与刷取成本工具</p>
  <p>
    <img alt="Python" src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white">
    <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white">
    <img alt="Vue" src="https://img.shields.io/badge/Vue-3-42B883?logo=vue.js&logoColor=white">
    <img alt="SQLite" src="https://img.shields.io/badge/SQLite-local-003B57?logo=sqlite&logoColor=white">
    <img alt="Windows" src="https://img.shields.io/badge/Windows-10%2F11-0078D4?logo=windows&logoColor=white">
  </p>
</div>

> **本项目由 AI 生成。** 代码、测试与文档均由 AI 编写，由人工负责需求、校对与验收。

---

只录游戏里能看见的数值，剩下的都交给程序算：一件装备占了几个词条、离目标线还差几条、下一个部位刷到「有提升」有多大把握、要多少体力。

- **词条数**：一件装备在期望词条上占的档数之和；上限按当前角色配置现算（起手能落几条计入 + 强化次数，最多 9 档），百分制评分为 `词条数 / 上限 × 100`。
- **多账号**：同一游戏可记多个账号（名字 + UID），角色按账号分开看；导入页选账号就能直接读它的展柜。
- **刷取成本**：`P_hit = p_set × p_slot × p_main × P_sub`，再由 `N50 = ln0.5 / ln(1 − P_hit)` 换成次数与体力。
- **目标线**：给定天数与每天体力，算出这段时间投给一个角色、75% 把握能达到的词条总数。
- **先后顺序**：按「补一件最少体力」给所有角色排序，告诉你先刷谁、先刷哪个部位。

## 支持的三个游戏

| 游戏 | 部位 | 配装构成 | 展柜来源 |
| --- | --- | --- | --- |
| 原神 | 生之花 / 死之羽 / 时之沙 / 空之杯 / 理之冠 | 4+1、2+2+1 | Enka.Network |
| 崩坏：星穹铁道 | 头部 / 手部 / 躯干 / 脚部 / 位面球 / 连结绳 | 4+2、2+2+2 | mihomo |
| 绝区零 | 1–6 号位 | 4+2、2+2+2 | Enka.Network |

三套部位池、副词条池、主词条概率与体力口径各自独立，切页签互不串。

## 功能

| 页面 | 做什么 |
| --- | --- |
| 谁最容易提升 | 全部角色按「最便宜部位」的所需体力升序排列，可下钻到角色 |
| 角色 | 五个（或六个）部位的词条数、缺口、套装构成、最便宜的一件及其四项概率分解 |
| 录入 | 抄显示值即得档数与词条数；同一组显示值有多种读法时可切换；与旧件对比「+N 条」 |
| 配置 | 勾选计入词条、逐部位指定目标主词条、选配装构成；改动立刻重算成本、上限与目标线 |
| 从展柜导入 | 输入 UID 或选账号读公开展柜，命中的已有角色给出「现在 → 导入后」条数，勾选后整组覆盖 |
| 账号 | 同一游戏记多个账号（名字 + UID），UID 位数按游戏校验；删账号只把角色挪成未归属 |
| 设置 | 目标线天数（默认 42 天）与每天体力（默认 180），保存即生效 |

录入页的「下一件」会在切到下一个空白部位时带上这件的副词条，一路录完一套不用重复选。

## 怎么算的

**1. 显示值 → 档数。** 游戏只显示四舍五入后的数值，同一个显示值可能对应多种档数组合。程序枚举 `1..6` 档内所有能凑出该显示值的组合，按概率取最可能的档数，并列取小；一个都凑不出来时按最接近的一档推测并标出来。

**2. 一件新装备的词条数分布。** 起手 3 条副词条再补一条（有 20% 概率直接给满 4 条），随后 5 次强化等概率分给这 4 条。用精确枚举而不是蒙特卡洛，结果是一张 `{词条数: 概率}` 表，`P_sub` 就是这件新装备「至少比现在多 1 条」的概率。

单件的上限不是写死的：起手能落几条计入词条，再加全部强化次数（最多 9）。所以只勾双暴时一件最多 7 档；主词条本身在勾选清单里时，它当不了副词条，起手少一位。评分与进度条都按这个上限折算。

**3. 命中概率与成本。**

```
P_hit  = p_set × p_slot × p_main × P_sub
N50    = ln 0.5 / ln (1 − P_hit)        50% 命中所需的次数
体力    = N50 × 每次体力
```

`p_set` 由整体配装构成摊到每件（非单件组 1/2，原神自由位 1），`p_slot` 是副本内部位均分，`p_main` 取该部位主词条池里的概率。

**4. 目标线。** 预算次数 `⌊天数 × 每天体力 ÷ 每次体力⌋`；每个部位按「当前这件或刷到的候选里最好的那件」求最优值分布，预算在组之间按边际期望贪心分配（原神/绝区零一个组，星穹铁道外圈与内圈两个组），各部位分布卷积后取分位数（默认 P75）。

## 快速开始

### 直接用 exe

打包产物是单个 `词条台账.exe`，不需要装 Python。首次运行会在 exe 同级目录建 `data/`（SQLite 数据）与 `logs/`（日志）。

需要 Windows 10/11 与 Microsoft Edge WebView2 Runtime（Win11 自带，Win10 一般已随 Edge 安装）。

### 从源码运行

需要 Python 3.12 与 Node.js 20+。

```powershell
# 后端依赖
uv venv .venv --python 3.12
uv pip install --python .venv\Scripts\python.exe -e ".[dev]"

# 开发态后端（固定 8731，给 Vite 代理）
.venv\Scripts\python.exe main.py --dev
```

```powershell
# 另开一个终端：前端 5173
cd web
npm install
npm run dev
```

浏览器打开 http://localhost:5173 即可使用，接口经 Vite 代理到 8731。

### 打包单文件 exe

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\build.ps1
```

先构建前端，再用 PyInstaller onefile 打包，产物在 `dist\词条台账.exe`。

## 测试

```powershell
.venv\Scripts\python.exe -m pytest     # 后端 172 个用例
cd web; npm test                       # 前端 29 个用例
```

后端测试覆盖概率模型、静态数据校验、数据库迁移、账号、展柜导入与全部 API；前端测试覆盖草稿展开、导入归一、账号筛选与格式化。

## 项目结构

```
main.py                 入口：目录 → 日志 → 单实例 → 后端 → 窗口
app/
  api/                  FastAPI 路由，统一挂在 /api/v1
  core/                 概率与成本模型（纯函数，不做 IO）
  data/                 三游戏静态数据与展柜字段映射（JSON）
  db/                   SQLite 建表、迁移、仓储
  gateway/              展柜接口客户端
  service/              业务编排（盘点、成本、导入）
  paths.py              运行时路径的唯一来源
  desktop.py            pywebview 窗口
web/src/
  views/                七个页面
  components/           词条编辑器、结果面板等
  stores/               Pinia 状态
  api/                  后端调用与类型
tests/                  pytest
scripts/                build.ps1、make_icon.py
```

## 数据与版本

- 静态数据内置在 `app/data/`，启动时校验 `schema_version`，并检查每个部位的主词条概率合计为 100%。
- 数据版本与规则版本显示在设置页，当前为 `2026.11 / v3`；概率参数取自米游社与 bwiki 的公开统计。
- 用户数据只有本机 SQLite：`data/ledger.db`。删掉这个文件即清空重来。
- 除「从展柜导入」外全程离线；导入读取的是第三方公开接口，展柜需设为公开。

## 边界

- 只做记账与规划，不模拟套装重排与散件位切换：每个部位只按「自己换一件」评估。
- 目标线是概率分位数（默认 75% 把握），不是保底，也不是模拟。
- 词条数、上限、成本与目标线都按当前装备与设置现算、不落库，角色多了概览页需要稍等一下。
- 账号只是本地区分多个 UID 的标签，不做登录；展柜仍只读公开数据。

---

非官方工具，与米哈游无关；所有游戏名称、数值与图标版权归其权利人所有。
