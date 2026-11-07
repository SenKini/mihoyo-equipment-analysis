<script setup lang="ts">
import { computed, onMounted } from "vue";
import { RouterLink, RouterView, useRoute, useRouter } from "vue-router";

import AddCharacterDialog from "./components/AddCharacterDialog.vue";
import type { GameId } from "./api/types";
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

const activeId = computed(() => Number(route.params.id ?? 0));

onMounted(() => {
  void store.load();
});

async function switchGame(game: GameId): Promise<void> {
  if (store.game === game) return;
  await store.setGame(game);
  await router.push("/");
}
</script>

<template>
  <header class="top">
    <div class="brand"><b>词条台账</b></div>
    <nav class="tabs">
      <button
        v-for="game in games"
        :key="game.id"
        class="tab"
        :aria-current="store.game === game.id ? 'page' : undefined"
        @click="switchGame(game.id)"
      >
        {{ game.label }}
      </button>
    </nav>
  </header>

  <div class="shell">
    <aside class="rail">
      <h2>角色</h2>
      <RouterLink
        v-for="item in store.visible"
        :key="item.id"
        :to="`/character/${item.id}`"
        class="who"
        :aria-current="activeId === item.id ? 'page' : undefined"
      >
        <span class="n">{{ item.name }}</span>
        <span class="m"
          >目标 {{ store.rowFor(item.id)?.target_rolls ?? store.defaultTarget }} 条</span
        >
      </RouterLink>

      <p v-if="!store.loading && store.visible.length === 0" class="rail-empty">还没有角色</p>

      <div class="add">
        <button type="button" class="link" @click="ui.addCharacterOpen = true">+ 添加角色</button>
      </div>

      <nav class="railnav">
        <RouterLink to="/">谁最容易提升</RouterLink>
        <RouterLink to="/settings">设置</RouterLink>
      </nav>
    </aside>

    <main class="main">
      <p v-if="store.error" class="hint">{{ store.error }}</p>
      <RouterView />
    </main>
  </div>

  <AddCharacterDialog v-model="ui.addCharacterOpen" />
</template>

<style scoped>
.tab {
  position: relative;
  padding: 18px 0 16px;
  background: none;
  border: 0;
  color: var(--ink3);
  font-size: 13.5px;
  cursor: pointer;
}
.tab[aria-current] {
  color: var(--ink);
}
.tab[aria-current]::after {
  content: "";
  position: absolute;
  left: 0;
  right: 0;
  bottom: -1px;
  height: 2px;
  background: var(--ink);
}
.rail-empty {
  padding: 0 24px;
  font-size: 12.5px;
  color: var(--ink3);
}
.link {
  background: none;
  border: 0;
  color: var(--ink2);
  cursor: pointer;
  font-size: 13.5px;
}
</style>
