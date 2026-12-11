<script setup lang="ts">
import { computed, onMounted } from "vue";
import { RouterView, useRoute, useRouter } from "vue-router";

import type { AccountFilter, Character, GameId } from "./api/types";
import AddCharacterDialog from "./components/AddCharacterDialog.vue";
import { useCharactersStore } from "./stores/characters";
import { useUiStore } from "./stores/ui";

const games: { id: GameId; label: string }[] = [
  { id: "genshin", label: "原神" },
  { id: "hsr", label: "星穹铁道" },
  { id: "zzz", label: "绝区零" },
];

const store = useCharactersStore();
const ui = useUiStore();
const route = useRoute();
const router = useRouter();

const activePath = computed(() => (route.path.startsWith("/character/") ? route.path : "/"));

onMounted(() => {
  void store.load();
});

async function switchGame(game: GameId): Promise<void> {
  if (store.game === game) return;
  await store.setGame(game);
  await router.push("/");
}

function onGameChange(value: string | number | boolean): void {
  void switchGame(value as GameId);
}

function targetOf(id: number): number {
  return store.rowFor(id)?.target_rolls ?? 0;
}

function rollsOf(id: number): number {
  return store.rowFor(id)?.total_rolls ?? 0;
}

function metaOf(item: Character): string {
  const progress = `当前 ${rollsOf(item.id)} / 目标 ${targetOf(item.id)} 条`;
  // 看全部账号时才把账号名写进第二行，免得侧栏又多一行
  return store.account === "all" && item.account_name
    ? `${item.account_name} · ${progress}`
    : progress;
}

function onAccountChange(value: string | number | boolean): void {
  const text = String(value);
  const filter: AccountFilter = text === "all" || text === "none" ? text : Number(text);
  void store.setAccount(filter);
}
</script>

<template>
  <header class="top">
    <div class="brand"><b>词条台账</b></div>
    <el-radio-group class="gametabs" :model-value="store.game" @change="onGameChange">
      <el-radio-button v-for="game in games" :key="game.id" :value="game.id">
        {{ game.label }}
      </el-radio-button>
    </el-radio-group>
  </header>

  <div class="shell">
    <aside class="rail">
      <div class="rail-head">
        <h2>角色</h2>
        <div v-if="store.accounts.length > 0" class="acctpick">
          <el-select
            :model-value="String(store.account)"
            size="small"
            aria-label="账号"
            @change="onAccountChange"
          >
            <el-option label="全部账号" value="all" />
            <el-option
              v-for="item in store.accounts"
              :key="item.id"
              :label="item.name"
              :value="String(item.id)"
            >
              <span class="opt-row">
                <span>{{ item.name }}</span>
                <span class="opt-uid mono">{{ item.uid }}</span>
              </span>
            </el-option>
            <el-option label="未归属" value="none" />
          </el-select>
        </div>
      </div>

      <div class="rail-scroll">
        <el-menu class="railmenu" :default-active="activePath" router>
          <el-menu-item
            v-for="item in store.visible"
            :key="item.id"
            :index="'/character/' + item.id"
          >
            <span class="who-name">{{ item.name }}</span>
            <span class="who-meta">{{ metaOf(item) }}</span>
          </el-menu-item>
        </el-menu>

        <p v-if="store.loading" class="rail-empty">正在读角色…</p>
        <p v-else-if="store.visible.length === 0" class="rail-empty">
          {{ store.account === "all" ? "还没有角色" : "这个账号下还没有角色" }}
        </p>
      </div>

      <div class="add">
        <el-button link type="primary" @click="ui.addCharacterOpen = true">+ 添加角色</el-button>
      </div>

      <el-menu class="railmenu rail-nav" :default-active="route.path" router>
        <el-menu-item index="/">谁最容易提升</el-menu-item>
        <el-menu-item index="/import">从展柜导入</el-menu-item>
        <el-menu-item index="/accounts">账号</el-menu-item>
        <el-menu-item index="/settings">设置</el-menu-item>
      </el-menu>
    </aside>

    <main class="main">
      <el-alert
        v-if="store.error"
        :title="store.error"
        type="error"
        :closable="false"
        show-icon
        class="page-alert"
      />
      <RouterView />
    </main>
  </div>

  <AddCharacterDialog v-model="ui.addCharacterOpen" />
</template>

<style scoped>
.page-alert {
  margin-bottom: 18px;
}
.acctpick {
  padding: 0 24px 10px;
}
.acctpick :deep(.el-select) {
  width: 100%;
}
.opt-row {
  display: flex;
  justify-content: space-between;
  gap: 10px;
}
.opt-uid {
  color: var(--ink3);
  font-size: 12px;
}
</style>
