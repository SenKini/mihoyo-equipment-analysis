# ADR-0003 界面用 Element Plus

- 状态：已采纳
- 日期：2026-11-07
- 影响：`web/package.json`、`web/src/main.ts`、`web/src/styles/base.css`、`web/src/components/`、`web/src/views/`、`web/src/App.vue`

## 背景

界面起初全按设计稿手写（纸灰底、细线、Georgia 数字），一度把 Element Plus 整个移除：
直接原因是 `ElDialog` 在后台窗口里遮罩关不掉，顺带省下约 1 MB 构建体积。

但手写控件的成本随控件数量上涨：下拉、表格、开关、数字输入、气泡确认、表单校验
都要自己维护键盘与无障碍细节。用户 m03074 要求"设计稿仅供参考，实际界面使用
Element Plus 替换、重构"，并指出代码里仍有自制组件的原始实现。

## 决定

1. 全量引入 Element Plus（`ElementPlus` + `zh-cn` locale + `element-plus/dist/index.css`），
   界面控件一律用 EP；`base.css` 只留色彩/字体/间距令牌、页面骨架（`.main`、`.split`、`.res`
   这类纯排版包装类）与 EP 主题覆盖。
2. 弹窗用 `ElDialog`，但**始终加 `v-if="modelValue"`**：关闭时组件直接卸载，不等 leave
   动画，绕开后台窗口 rAF 被节流导致的遮罩残留。

## 后果

- 构建体积回到约 1 MB JS + 350 KB CSS；单 exe 体积增加约 1 MB（可接受）。
- 控件行为、键盘操作、弹窗焦点由 EP 统一负责，前端代码变短
  （`EntryView.vue` 348→208 行、`ConfigView.vue` 328→297 行）。
- 用 EP 内部类名做主题覆盖，升级时要跟着 EP 的破坏性变更走；`element-plus` 锁在 ^2.14。
- **弹窗必须保留 `v-if`**，否则本地后台窗口会复现遮罩卡死。
