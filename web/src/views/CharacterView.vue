<script setup lang="ts">
import { computed, watch } from "vue";
import { useRouter } from "vue-router";

import type { SlotAnalysis } from "../api/types";
import ResultPanel from "../components/ResultPanel.vue";
import SetMark from "../components/SetMark.vue";
import { formatAmount, formatRate } from "../lib/format";
import { useCharactersStore } from "../stores/characters";

const props = defineProps<{ id: string }>();
const store = useCharactersStore();
const router = useRouter();

const detail = computed(() => store.detail);
const analysis = computed(() => detail.value?.analysis);
const cheapestSlot = computed(() => {
  const pick = analysis.value?.cheapest;
  if (!pick) return null;
  return analysis.value?.slots.find((s) => s.slot_id === pick.slot_id) ?? null;
});
const parts = computed(() => {
  const slot = cheapestSlot.value;
  if (!slot) return [];
  return [
    { label: "套装位 p_set", value: slot.p_set ?? 0 },
    { label: "部位 p_slot", value: slot.p_slot ?? 0 },
    { label: "主词条 p_main", value: slot.p_main ?? 0 },
    { label: "词条达标 P_sub", value: slot.p_sub ?? 0 },
  ];
});
const rows = computed(() => {
  const a = analysis.value;
  if (!a) return [];
  return [
    { label: "已录入部位", value: a.filled_slots + " / " + a.slot_count },
    { label: "配装构成", value: a.composition.join(" + ") },
    { label: "百分制评分", value: a.score },
    { label: "最便宜的一件", value: a.cheapest?.label ?? "—" },
    { label: "补 1 条体力", value: formatAmount(a.cheapest?.stamina ?? 0) },
  ];
});
const verdict = computed(() => {
  const gap = analysis.value?.gap ?? 0;
  return gap === 0 ? "已到目标线" : "还差 " + gap + " 条";
});
const confidenceText = computed(() => {
  const value = analysis.value?.target_confidence ?? 0.75;
  return Math.round(value * 100) + "%";
});
const accountText = computed(() => {
  const character = detail.value?.character;
  if (!character) return "";
  return character.account_name
    ? "账号 " + character.account_name + " · " + character.account_uid
    : "未归属账号";
});

function openSlot(slotId: string): void {
  void router.push({ path: "/entry/" + props.id, query: { slot: slotId } });
}

function rowClass({ row }: { row: SlotAnalysis }): string {
  return row.current != null && row.slot_id === analysis.value?.cheapest?.slot_id ? "pick" : "";
}

function percent(row: SlotAnalysis): number {
  if (!row.max_rolls) return 0;
  return Math.min(100, ((row.current ?? 0) / row.max_rolls) * 100);
}

watch(
  () => props.id,
  (id) => void store.loadDetail(Number(id)),
  { immediate: true },
);
</script>

<template>
  <p v-if="store.detailLoading && !detail" class="hint">正在读这个角色…</p>
  <el-alert
    v-else-if="store.detailError"
    :title="store.detailError"
    type="error"
    :closable="false"
    show-icon
  />

  <template v-else-if="detail && analysis">
    <h1 class="lede">
      {{ detail.character.name }}的 {{ analysis.slot_count }} 个部位，<em
        >{{ analysis.gap }} 条待补</em
      >
    </h1>
    <p class="sub">
      词条数是部位上计入清单的副词条档数之和，上限按当前配置算（起手能落几条计入 +
      强化次数）；目标线是全部 {{ analysis.slot_count }} 个部位之和，{{ analysis.target_rolls }} 条——
      把设置折算成的 {{ analysis.target_runs }} 次全投给它，{{ confidenceText }} 把握至少能达到。
    </p>
    <p class="acct">{{ accountText }}</p>

    <div class="split">
      <section>
        <div class="rulehead">
          <h2>部位明细</h2>
          <span class="meta"
            >总计 {{ analysis.total_rolls }} / {{ analysis.target_rolls }} 条 · 已录
            {{ analysis.filled_slots }} / {{ analysis.slot_count }}</span
          >
        </div>

        <el-table
          :data="analysis.slots"
          :row-class-name="rowClass"
          @row-click="openSlot($event.slot_id)"
        >
          <el-table-column label="部位" min-width="200">
            <template #default="{ row }">
              <div class="part">
                <SetMark :code="row.gear_set_code" />
                <b>{{ row.label }}</b>
              </div>
              <div class="pm">{{ row.main_label || "未设" }}</div>
            </template>
          </el-table-column>
          <el-table-column label="词条数" min-width="170">
            <template #default="{ row }">
              <el-progress
                :percentage="percent(row)"
                :show-text="false"
                :stroke-width="6"
                color="#121a17"
              />
              <div class="figs">
                <b>{{ row.current ?? 0 }}</b> / {{ row.max_rolls }} 条
                <span v-if="row.current == null">· 未录入</span>
              </div>
            </template>
          </el-table-column>
          <el-table-column label="单次命中" width="100" align="right">
            <template #default="{ row }">
              <span class="mono">{{ formatRate(row.p_hit ?? 0) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="补 1 条次数" width="100" align="right">
            <template #default="{ row }">
              <span class="mono">{{ row.runs == null ? "—" : Math.round(row.runs) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="补 1 条体力" width="110" align="right">
            <template #default="{ row }">
              <span class="mono">{{ formatAmount(row.stamina ?? 0) }}</span>
            </template>
          </el-table-column>
        </el-table>

        <p class="foot">
          算不出成本的部位：主词条没配，或这件还没录入。补 1 条次数/体力是这一件再涨 1
          条的成本；目标线按整队预算算，两者口径不同。
        </p>
      </section>

      <ResultPanel
        label="当前练度"
        :value="analysis.total_rolls"
        :suffix="'/ 目标 ' + analysis.target_rolls + ' 条'"
        :verdict="verdict"
        :rows="rows"
      >
        <div v-if="cheapestSlot" class="fml">
          <span class="lab">单次命中怎么来的</span>
          <div v-for="part in parts" :key="part.label" class="fbar">
            <span>{{ part.label }}</span>
            <el-progress
              :percentage="part.value * 100"
              :show-text="false"
              :stroke-width="3"
              color="#121a17"
            />
            <em class="mono">{{ formatRate(part.value) }}</em>
          </div>
          <div class="ftot">
            <span>四项相乘</span>
            <b class="mono">{{ formatRate(cheapestSlot.p_hit) }}</b>
          </div>
        </div>

        <div class="actions">
          <el-button type="primary" @click="router.push('/entry/' + props.id)">录入装备</el-button>
          <el-button @click="router.push('/config/' + props.id)">角色配置</el-button>
        </div>
      </ResultPanel>
    </div>
  </template>

  <el-empty v-else description="这个角色不存在，可能已经被删了" />
</template>

<style scoped>
.hint {
  font-size: 13px;
  color: var(--ink2);
}
.acct {
  margin-top: 6px;
  font-size: 12px;
  color: var(--ink3);
}
.part {
  display: flex;
  align-items: center;
}
.part b {
  font-size: 14.5px;
  font-weight: 600;
}
.pm {
  font-size: 11.5px;
  color: var(--ink3);
  margin-top: 3px;
}
.figs {
  margin-top: 6px;
  font-family: var(--num);
  font-size: 12.5px;
  color: var(--ink3);
}
.figs b {
  color: var(--ink);
  font-weight: 400;
}
.foot {
  margin-top: 16px;
  font-size: 11.5px;
  color: var(--ink3);
}
.fml {
  margin-top: 22px;
  padding-top: 16px;
  border-top: 1px solid var(--line-soft);
}
.fml .lab {
  display: block;
  margin-bottom: 10px;
}
.fbar {
  display: grid;
  grid-template-columns: 96px minmax(0, 1fr) 52px;
  gap: 10px;
  align-items: center;
  margin-bottom: 6px;
  font-size: 11.5px;
  color: var(--ink3);
}
.fbar em {
  font-style: normal;
  text-align: right;
}
.ftot {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px dashed var(--line-soft);
  font-size: 12.5px;
}
.ftot b {
  font-size: 16px;
  font-weight: 400;
}
</style>
