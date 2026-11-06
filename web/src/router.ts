import { createRouter, createWebHashHistory } from "vue-router";

// 打包态用 hash 路由：file:// 下 history 模式会 404。
export const router = createRouter({
  history: createWebHashHistory(),
  routes: [{ path: "/", name: "overview", component: () => import("./views/OverviewView.vue") }],
});
