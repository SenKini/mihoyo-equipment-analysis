<script setup lang="ts">
import { computed, onMounted } from "vue";
import { useRouter } from "vue-router";

import type { OverviewRow } from "../api/types";
import { formatAmount, formatRate } from "../lib/format";
import { useCharactersStore } from "../stores/characters";
import { useSettingsStore } from "../stores/settings";
import { useUiStore } from "../stores/ui";

const store = useCharactersStore();
const settings = useSettingsStore();
const ui = useUiStore();
const router = useRouter();

onMounted(() => {
  // 角色与概览由 App.vue 在挂载时统一拉一次，这里只补设置（页面上要按天换算）
  if (!settings.loading) void settings.load();
});

const loading = computed(() => store.loading);
const top = computed(() => store.overview[0]);
const picked = computed(() => store.overview.find((row) => row.cheapest) ?? null);
const axisMax = computed(() => {
  const worst = Math.max(0, ...store.overview.map((row) => row.cheapest?.stamina ?? 0));
  return Math.max(100, Math.ceil(worst / 100) * 100);
});

function percent(stamina: number | null | undefined): number {
  if (!stamina) return 0;
  return Math.min(100, (stamina / axisMax.value) * 100);
}

function runsText(row: OverviewRow): string {
  if (!row.cheapest?.runs) return "—";
  return Math.round(row.cheapest.runs) + " 次";
}

function daysFor(stamina: number | null | undefined): string {
  const daily = settings.values.daily_stamina;
  if (!stamina || daily <= 0) return "—";
  return Math.ceil(stamina / daily) + " 天";
}

function openRow(row: OverviewRow): void {
  void router.push("/character/" + row.id);
}

function rowClass({ row }: { row: OverviewRow }): string {
  return row === picked.value ? "pick" : "";
}
</script>

<template>
  <h1 v-if="loading" class="lede">正在算<em>谁最容易提升</em></h1>
  <h1 v-else-if="!top" class="lede">还没录角色，<em>先建一个</em></h1>
  <h1 v-else-if="picked" class="lede">
    {{ picked.name }} 最好补，<em>{{ picked.cheapest?.label }}</em>
  </h1>
  <h1 v-else class="lede">{{ top.name }} 还没录装备，<em>先录一件</em></h1>
  <p v-if="loading" class="sub">每个角色的概率与成本都是现算的，角色多了要稍等一下。</p>
  <p v-else-if="picked" class="sub">
    按「补一件最少体力」排序。同样的 {{ picked.cheapest?.main_label }}，越靠前越值得刷。
  </p>
  <p v-else-if="top" class="sub">每个角色只算已装备的那几件，录完才会排出先后。</p>
  <p v-else class="sub">每个角色只算已装备的那几件，越便宜的部位越先刷。</p>

  <section class="block">
    <div class="rulehead">
      <h2>待补部位</h2>
      <span class="meta">横向为补 1 条体力</span>
    </div>

    <el-skeleton v-if="loading" :rows="4" animated class="loading" />

    <el-empty v-else-if="store.overview.length === 0" description="还没有角色">
      <el-button type="primary" @click="ui.addCharacterOpen = true">+ 添加角色</el-button>
    </el-empty>

    <el-table v-else :data="store.overview" :row-class-name="rowClass" @row-click="openRow">
      <el-table-column type="index" label="#" width="60" />
      <el-table-column label="角色 · 最便宜部位" min-width="260">
        <template #default="{ row }">
          <div class="who-line">
            <b>{{ row.name }}</b>
            <el-tag v-if="row === picked" size="small" effect="dark" disable-transitions>
              建议先补
            </el-tag>
            <span class="acct">{{ row.account_name ?? "未归属" }}</span>
          </div>
          <div v-if="row.cheapest" class="where">
            {{ row.cheapest.label }} · {{ row.cheapest.main_label }}
          </div>
          <div v-else class="where">还没录装备，点进去录一件</div>
        </template>
      </el-table-column>
      <el-table-column label="补 1 条体力" min-width="240">
        <template #default="{ row }">
          <el-progress
            :percentage="percent(row.cheapest?.stamina)"
            :show-text="false"
            :stroke-width="6"
            color="#121a17"
          />
          <div v-if="row.cheapest" class="bar-note">
            <span>{{ formatAmount(row.cheapest.stamina) }} 体力</span>
            <span>{{ runsText(row) }} · {{ daysFor(row.cheapest.stamina) }}</span>
          </div>
          <div v-else class="bar-note"><span>还没录装备</span></div>
        </template>
      </el-table-column>
      <el-table-column label="单次命中" width="110" align="right">
        <template #default="{ row }">
          <span class="mono">{{ formatRate(row.cheapest?.p_hit) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="词条进度" width="130" align="right">
        <template #default="{ row }">
          <span class="mono">{{ row.total_rolls }} / {{ row.target_rolls }}</span>
          <div class="bar-note">缺 {{ Math.max(0, row.target_rolls - row.total_rolls) }} 条</div>
        </template>
      </el-table-column>
    </el-table>
  </section>

  <div class="note">
    <h3>名词</h3>
    <div class="body">
      <p><b>词条数</b>：计入清单里的副词条各占几档，加起来是整数；每件的上限按角色配置算（最多 9）。</p>
      <p><b>单次命中</b>：一次副本掉落正好是你想要的那件的概率。</p>
      <p><b>补 1 条体力</b>：这一件再涨 1 条所需的体力，一半概率能出（按每次 20 体力算）。</p>
      <p><b>目标线</b>：按设置的天数折算成次数，全投给这个角色，75% 把握至少能达到的总条数；不是保底。</p>
    </div>
  </div>
</template>

<style scoped>
.loading {
  margin-top: 20px;
}
.who-line {
  display: flex;
  align-items: center;
  gap: 10px;
}
.who-line b {
  font-size: 15.5px;
  font-weight: 600;
}
.who-line .acct {
  margin-left: auto;
  font-size: 11.5px;
  color: var(--ink3);
}
.where {
  font-size: 11.5px;
  color: var(--ink3);
  margin-top: 3px;
}
.bar-note {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  margin-top: 6px;
  font-size: 11px;
  color: var(--ink3);
}
</style>
