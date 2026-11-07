# 架构

> 只写「后续切片必须遵守」的。教科书内容不要。

## 模块边界

| 模块 | 职责 | 不许做什么 |
|---|---|---|
| main.py（仓库根） | 入口：判断 dev / 打包态，起后端线程，开窗口，异常兜底；组装点不放在 `app/` 里（ADR-0002） | 不写业务逻辑 |
| app/paths.py | 唯一路径来源：打包态取 exe 同目录，开发态取仓库根 | 不许别处再拼路径 |
| app/desktop.py | pywebview 窗口、空闲端口分配、退出清理 | 不碰数据库 |
| app/logs.py | 滚动日志（512 KB × 3）与 sys/threading 异常钩子 | 不许吞异常，异常一律先落盘 |
| app/instance.py | Windows 命名互斥体判单实例 | 非 Windows 直接放行 |
| app/ui.py | 无控制台时的 MessageBox 与「找到已有窗口拉前台」 | 任何失败都要静默返回，不许抛 |
| app/relaunch.py | 解包目录含中文时改用纯英文 TEMP 重启自己（pythonnet 只认 ASCII 路径） | 不许无限重启：靠 EQUIPMENT_LEDGER_RELAUNCHED 标记 |
| app/api/*.py | 路由与请求校验，前缀 /api/v1（meta characters config entry games overview settings） | 不许直接写 SQL，不许写概率公式 |
| app/service/*.py | 编排：读 repo + 静态数据 → 调 core → 组装响应 DTO | 不许内含概率算法（那是 core 的） |
| app/service/imports.py | 展柜快照 → 候选装备（三游戏各自走一遍展柜、跳件原因、套装代号） | 不许自己拼 URL、不许解析 HTTP 错误文本 |
| app/service/import_fields.py | 接口字段 → 内部装备行（数值换算、精确档数、主副词条校验） | 不许读网关、不许写库 |
| app/service/import_preview.py | 候选装备 → 导入列表 DTO（新建/覆盖、导入前后条数） | 不许写库 |
| app/service/import_write.py | 用户勾选后按角色事务整组覆盖 gear（FR-07） | 不许读网关、不许新建或删除角色、不许改配置 |
| app/gateway/enka.py | 唯一对外出口：请求展柜接口、超时与 429/424/not_found 归一成错误码，返回原始 JSON | 不许写库、不许 import api/service/core、不许有业务判定 |
| app/core/*.py | 纯函数：档数反推、词条数、P_hit、N50、成本、套装判定 | 不许 import db / api / web，不许有全局状态 |
| app/db/*.py | 连接、schema 迁移、repo（按实体一个文件） | 不许 import api / service |
| app/data/*.json | 静态数据（只读），随包内置：games/*.json 与 maps/*.json（真实主词条/套装 id → 内部代号） | 不许在运行时被改写 |
| web/src/views | 页面（首版五个 + M13 的导入页）+ 添加角色弹窗 | 不许自己算词条数或概率 |
| web/src/api | 唯一 HTTP 出口，类型化封装 | 不许散落 fetch |
| scripts/ | check.ps1（门禁）、check_limits.py、degradation_report.py、build.ps1、calibrate.py、make_icon.py | 不含业务代码 |
| ledger.spec（仓库根） | PyInstaller onefile 配置；datas 已收整个 `app/data` 与 `web/dist`，maps/ 放进去即随包 | 不许把用户数据或日志目录打进包里 |

## 数据流

Vue 视图 → web/src/api（/api/v1）→ app/api 路由 → app/service 编排 →（app/db 读用户数据 + app/data 读静态数据）→ app/core 纯函数 → DTO → JSON → 视图渲染。

展柜导入多一段外部来源：app/gateway/enka.py（HTTPS 只读）→ 原始 JSON → imports 用 maps 归一化 → core 反推档数 → import_preview 返回预览；用户勾选后由 import_write 经 repo 写库。外部数据永远不直接进 core。

需要特别说明的节点：

- **计算不落库**：P_hit / N50 / 成本每次请求现算（毫秒级，状态数约 2.5 万），库里只存原始输入。
- **静态数据在首次请求时载入内存并校验 schema_version**，之后只读。
- **打包态静态资源在 _MEIPASS（只读），用户数据在 exe 同目录 data/（可写）**，两者由 app/paths.py 分开给出。
- **启动顺序固定**：可写目录 → 日志与异常钩子 → 解包目录 ASCII 检查（必要时重启）→ 单实例 → 后端 → 窗口。顺序错会让报错本身丢掉日志。

## 关键实体

| 实体 | 关键字段 | 备注 |
|---|---|---|
| character | id, name, game, created_at, showcase_id | name 是用户自由输入的标签，不校验、不唯一；showcase_id 只给导入的角色，格式 game:uid:角色ID，改名后再导靠它认人 |
| config | character_id, mains, counted, sets, updated_at | 都按部位/词条 id 存 JSON：mains 主词条、counted 计入清单、sets 配装（A/B/C/单件，空对象走默认）。部位数由游戏决定（原神 5、崩铁 6、绝区零 6）；未配置的部位可缺省 |
| expected_substat | character_id, substat, counted | 二值，覆盖该游戏副词条池全部条目 |
| gear | id, character_id, slot_id, set_code, main_stat_id, substats(JSON), updated_at | 每角色每部位至多 1 件（UNIQUE）；副词条存在 substats JSON 里，各条 tiers = 计 1~6 档、reading 记录多解时的当前读法；set_code 只是标签，导入时按出现顺序随手给（D-P） |
| setting | key, value | 体力口径、目标线天数 |

## 不变量

- I-01 词条数、评分、P_hit、成本只能由 app/core 计算；前端与 service 不得复写公式。
- I-02 计算是纯函数：同一份（装备 + 配置 + 静态数据）永远得到同一结果，不引入随机。
- I-03 静态数据只读，用户数据只经 repo 写 SQLite，两者不混。
- I-04 所有可写文件只落在 exe 同目录；_MEIPASS 内不写入。
- I-05 HTTP 只监听 127.0.0.1 随机端口，端口号由 desktop 注入前端。
- I-06 前端不得直连 SQLite，也不得绕过 /api/v1。
- I-07 删角色必须级联删装备、配置与期望词条（同一事务）。
- I-08 外部数据（展柜 JSON）只能在 service 层转成内部模型后使用；core 只收内部模型，不许认识接口字段。
- I-09 导入按角色单事务：任一部位失败整角色零写入，库里不出现半套装备。
- I-10 导入只写 `gear` 行（含 substats JSON），不新建/不删除角色，不改配置（主词条、配装、计入清单）。

## 目录结构

```
equipment-analyzer/
  docs/
    spec/            需求文档.md（唯一口径来源）+ .doc-state/
    research/        调研报告、概率数据表、强化次数推导、farming_probability.py（原型）
    design/          设计稿 html（00 新建角色、01–05、06 展柜导入、08 导入失败）+ style.css
    plan/            本套计划
  main.py            单 exe 入口（组装点，ADR-0002）
  app/               Python 包
    paths.py desktop.py instance.py logs.py ui.py relaunch.py
    api/             routers: meta characters config entry games overview settings（+ import）
    service/         编排层（+ imports.py）
    core/            rolls.py score.py distribution.py cost.py target.py
    gateway/         对外 HTTP（enka.py），只读展柜
    db/              schema.py connect.py repo/*.py
    data/            games/{genshin,hsr,zzz}.json、meta.json、models.py、loader.py、（+ maps/）
  web/               前端（Vite 工程）
    src/views/  src/components/  src/lib/  src/api/  src/stores/  src/router.ts  src/styles/
  tests/             pytest：core 单测 + api 冒烟 + 网关夹具（不打网络）
  scripts/           check.ps1 check_limits.py degradation_report.py build.ps1 calibrate.py make_icon.py
  pyproject.toml
```

运行期目录（exe 同目录，不进仓库）：

```
词条台账.exe
data/ledger.db        用户数据
logs/app.log          运行日志
```