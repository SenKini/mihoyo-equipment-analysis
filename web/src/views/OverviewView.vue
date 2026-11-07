<script setup lang="ts">
import { computed, onMounted } from "vue";
import { useRouter } from "vue-router";

import { formatAmount, formatRate } from "../lib/format";
import { useCharactersStore } from "../stores/characters";
import { useSettingsStore } from "../stores/settings";
import { useUiStore } from "../stores/ui";

const store = useCharactersStore();
const settings = useSettingsStore();
const ui = useUiStore();
const router = useRouter();

onMounted(() => {
  void store.load();
  void settings.load();
});

const top = computed(() => store.overview[0]);
const picked = computed(() => store.overview.find((row) => row.cheapest) ?? null);
const axisMax = computed(() => {
  const worst = Math.max(0, ...store.overview.map((row) => row.cheapest?.stamina ?? 0));
  return Math.max(100, Math.ceil(worst / 100) * 100);
});
const ticks = computed(() =>
  [0, 0.25, 0.5, 0.75, 1].map((part) => Math.round(axisMax.value * part)),
);
function width(stamina: number | null): number {
  if (!stamina) return 0;
  return Math.min(100, (stamina / axisMax.value) * 100);
}
function daysFor(stamina: number | null): string {
  const daily = settings.values.daily_stamina;
  if (!stamina || daily <= 0) return "—";
  return `${Math.ceil(stamina / daily)} 天`;
}
</script>

<template>
  <h1 v-if="!top" class="lede">还没录角色，<em>先建一个</em></h1>
  <h1 v-else-if="picked" class="lede">
    {{ picked.name }} 最好补，<em>{{ picked.cheapest?.label }}</em>
  </h1>
  <h1 v-else class="lede">{{ top.name }} 还没录装备，<em>先录一件</em></h1>
  <p v-if="picked" class="sub">
    按「补一件最少体力」排序。同样的 {{ picked.cheapest?.main_label }}，越靠前越值得刷。
  </p>
  <p v-else-if="top" class="sub">每个角色只算已装备的那几件，录完才会排出先后。</p>
  <p v-else class="sub">每个角色只算已装备的那几件，越便宜的部位越先刷。</p>

  <section class="block">
    <div class="rulehead">
      <h2>待补部位</h2>
      <span class="meta">横向为期望体力</span>
    </div>

    <div v-if="store.overview.length === 0" class="empty">
      <p>左侧点「+ 添加角色」，只填名字；再录入装备，这里就会排出先后。</p>
      <button type="button" class="btn" @click="ui.addCharacterOpen = true">+ 添加角色</button>
    </div>

    <div v-else class="chart">
      <div class="axis">
        <span class="cap">#</span>
        <span class="cap">角色 · 最便宜部位</span>
        <span class="scale">
          <i v-for="(tick, index) in ticks" :key="tick" :style="{ left: index * 25 + '%' }">{{
            tick
          }}</i>
        </span>
        <span class="cap hit">单次命中</span>
        <span class="cap cost">期望体力</span>
      </div>

      <button
        v-for="(row, index) in store.overview"
        :key="row.id"
        type="button"
        class="row"
        :class="{ pick: row === picked }"
        @click="router.push(`/character/${row.id}`)"
      >
        <span class="rank">{{ index + 1 }}</span>
        <span class="target">
          <span class="t">
            <b>{{ row.name }}</b>
            <span v-if="row === picked" class="tag">建议先补</span>
          </span>
          <span v-if="row.cheapest" class="d">
            {{ row.cheapest.label }} · {{ row.cheapest.main_label }}
          </span>
          <span v-else class="d">还没录装备，点进去录一件</span>
        </span>
        <span class="bar">
          <span class="fill" :style="{ width: width(row.cheapest?.stamina ?? null) + '%' }" />
          <span class="cap" :style="{ left: width(row.cheapest?.stamina ?? null) + '%' }" />
        </span>
        <span class="hit">
          {{ formatRate(row.cheapest?.p_hit) }}
          <small>{{ row.total_rolls }} / {{ row.target_rolls }} 条</small>
        </span>
        <span class="cost">
          {{ formatAmount(row.cheapest?.stamina) }}
          <small v-if="row.cheapest"
            >{{ Math.round(row.cheapest.runs ?? 0) || "—" }} 次 ·
            {{ daysFor(row.cheapest.stamina) }}</small
          >
        </span>
      </button>
    </div>
  </section>

  <div class="note">
    <h3>名词</h3>
    <div class="body">
      <p><b>词条数</b>：计入清单里的副词条各占几档，加起来是整数。满值 9。</p>
      <p><b>单次命中</b>：一次副本掉落正好是你想要的那件的概率。</p>
      <p><b>期望体力</b>：一半概率能出货所需的体力，次数按每次 20 体力算。</p>
    </div>
  </div>
</template>

<style scoped>
.empty {
  padding: 26px 0;
  color: var(--ink3);
  font-size: 13.5px;
}
.empty p {
  margin: 0 0 14px;
}
.row {
  width: 100%;
  background: none;
  border: 0;
  border-bottom: 1px solid var(--line-soft);
  text-align: left;
  font: inherit;
  color: inherit;
  cursor: pointer;
}
.row:hover .rank {
  color: var(--ink);
}
</style>
