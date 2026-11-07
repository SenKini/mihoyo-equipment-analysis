# ADR-0004 重新采用 Element Plus 做界面

- 状态：已采纳（取代 ADR-0003）
- 日期：2026-11-07
- 影响：`web/package.json`、`web/package-lock.json`、`web/src/main.ts`、`web/src/styles/base.css`、`web/src/components/`、`web/src/views/`、`web/src/App.vue`

## 背景

ADR-0003 移除 Element Plus 的直接原因，是 `ElDialog` 在本地无头/后台窗口里
`transitionend` 不触发、遮罩关不掉；顺带省掉了 1 MB 的构建体积。当时 01–05 五页
的视觉全按设计稿手写，也确实没有用到 EP 的组件。

但手写控件开始变成负担：下拉、表格、开关、数字输入、气泡确认、分页、表单校验
全部要自己维护；每加一个控件就多一份键盘与无障碍细节。用户 m03074 明确要求
"设计稿仅供参考，实际界面使用 Element Plus 替换、重构"，并指出代码里仍有自制
组件的原始实现。

## 决定

1. 全量引入 Element Plus（`ElementPlus` + `zh-cn` locale + `element-plus/dist/index.css`），
   界面控件一律用 EP 组件；只保留设计稿的色彩/字体/间距令牌与页面骨架。
2. 弹窗继续用 `ElDialog`，但**始终加 `v-if="modelValue"`**：关闭时组件直接卸载，
   不等 leave 动画，规避后台窗口 rAF 被节流导致的遮罩残留。
3. `web/src/styles/base.css` 只做全局令牌与 EP 主题覆盖（`--el-color-primary` 等），
   不再定义任何自研控件类。

## 后果

- 构建体积回到约 1 MB JS + 350 KB CSS；单 exe 体积增加约 1 MB（可接受）。
- 控件行为、键盘操作、弹窗焦点由 EP 统一负责，前端代码明显变短
  （`EntryView.vue` 348→211 行、`ConfigView.vue` 328→297 行）。
- 依赖升级时以 EP 的破坏性变更为准；`element-plus` 锁在 ^2.14。
- 弹窗必须保留 `v-if`，否则本地后台窗口会复现遮罩卡死。
