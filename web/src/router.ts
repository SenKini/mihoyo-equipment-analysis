import { createRouter, createWebHashHistory } from "vue-router";

import AccountsView from "./views/AccountsView.vue";
import CharacterView from "./views/CharacterView.vue";
import ConfigView from "./views/ConfigView.vue";
import EntryView from "./views/EntryView.vue";
import ImportView from "./views/ImportView.vue";
import OverviewView from "./views/OverviewView.vue";
import SettingsView from "./views/SettingsView.vue";

// 打包态用 hash 路由：file:// 下 history 模式会 404。
export const router = createRouter({
  history: createWebHashHistory(),
  routes: [
    { path: "/", name: "overview", component: OverviewView },
    { path: "/character/:id", name: "character", component: CharacterView, props: true },
    { path: "/entry/:id", name: "entry", component: EntryView, props: true },
    { path: "/config/:id", name: "config", component: ConfigView, props: true },
    { path: "/import", name: "import", component: ImportView },
    { path: "/accounts", name: "accounts", component: AccountsView },
    { path: "/settings", name: "settings", component: SettingsView },
    { path: "/:pathMatch(.*)*", redirect: "/" },
  ],
});
