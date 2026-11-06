<script setup lang="ts">
import { useRouter } from "vue-router";

import { useCharactersStore } from "../stores/characters";

const store = useCharactersStore();
const router = useRouter();
</script>

<template>
  <h1 class="lede">还没录角色，<em>先建一个</em></h1>
  <p class="sub">每个角色只算五件装备的词条数，越便宜的部位越先刷。</p>

  <section class="block">
    <div class="rulehead">
      <h2>{{ store.visible.length }} 个角色</h2>
      <span class="meta">按最便宜部位的成本排</span>
    </div>

    <p v-if="store.visible.length === 0" class="empty">左侧点「+ 添加角色」，只填名字就行。</p>

    <ul v-else class="char-list">
      <li v-for="item in store.visible" :key="item.id">
        <button type="button" class="row-btn" @click="router.push(`/character/${item.id}`)">
          <span>{{ item.name }}</span>
          <span class="muted">未配置</span>
        </button>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.empty {
  padding: 26px 0;
  color: var(--ink3);
  font-size: 13.5px;
}
.char-list {
  list-style: none;
}
.row-btn {
  display: flex;
  justify-content: space-between;
  width: 100%;
  padding: 14px 0;
  background: none;
  border: 0;
  border-bottom: 1px solid var(--line-soft);
  font-size: 14.5px;
  cursor: pointer;
}
.muted {
  color: var(--ink3);
  font-size: 12.5px;
}
</style>
