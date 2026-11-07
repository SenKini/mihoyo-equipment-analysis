# ADR-0003 去掉 Element Plus，界面用自带的纸质样式

- 状态：已废弃（由 [ADR-0004](0004-adopt-element-plus.md) 取代）
- 日期：2026-11-07
- 影响：`web/package.json`、`web/src/main.ts`、`web/src/components/AddCharacterDialog.vue`、`docs/plan/architecture.md`

## 背景

01–05 五页的视觉沿用设计稿（纸灰底、细线、Georgia 数字），没有一处用到 Element Plus 的组件。
唯一用过的是添加角色弹窗的 `ElDialog`，它在本地无头窗口里过渡动画不结束，overlay 会留在
`dialog-fade-leave-active`，关不掉。弹窗已改成设计稿里的 `.scrim` + `.dialog` 纯 CSS 结构。

改完后 `web/src` 里只剩 `main.ts` 还 import 整个 Element Plus，代价是构建产物 1.09 MB JS +
380 KB CSS，其中绝大部分是用不到的主题与组件样式。

## 决定

移除 Element Plus 依赖，界面组件一律用 `web/src/styles/base.css` 里的自有类。

## 后果

- 构建产物从 1.09 MB JS + 380 KB CSS 降到约 150 KB JS + 22 KB CSS（gzip 后更小），打包进单 exe 的体积随之下降。
- 弹窗、按钮、下拉、表格全部自己写，后续加控件时不再有现成的组件可套。
- 门禁不变：`vue-tsc`、eslint、depcruise、prettier、vitest 仍然照跑。
