<script setup lang="ts">
import { computed, watch } from "vue";
import { useRouter } from "vue-router";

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
    { label: "套装位 p_set", value: slot.p_set },
    { label: "部位 p_slot", value: slot.p_slot },
    { label: "主词条 p_main", value: slot.p_main },
    { label: "词条达标 P_sub", value: slot.p_sub },
  ];
});

function setMark(slot: { set_code: string | null }): string {
  return slot.set_code ?? "·";
}

function openSlot(slotId: string): void {
  void router.push({ path: `/entry/${props.id}`, query: { slot: slotId } });
}

watch(
  () => props.id,
  (id) => void store.loadDetail(Number(id)),
  { immediate: true },
);
</script>

<template>
  <p v-if="store.detailLoading && !detail" class="hint">正在读这个角色…</p>
  <p v-else-if="store.detailError" class="hint">{{ store.detailError }}</p>

  <template v-else-if="detail && analysis">
    <h1 class="lede">
      {{ detail.character.name }}的 {{ analysis.slot_count }} 个部位，<em
        >{{ analysis.gap }} 条待补</em
      >
    </h1>
    <p class="sub">
      词条数是部位上计入清单的副词条档数之和，满值 9；目标线是全部
      {{ analysis.slot_count }} 个部位之和，{{ analysis.target_rolls }} 条。
    </p>

    <div class="split">
      <section>
        <div class="rulehead">
          <h2>部位明细</h2>
          <span class="meta"
            >总计 {{ analysis.total_rolls }} / {{ analysis.target_rolls }} 条 · 已录
            {{ analysis.filled_slots }} / {{ analysis.slot_count }}</span
          >
        </div>

        <div class="chead">
          <span>部位</span>
          <span>主词条</span>
          <span>词条数</span>
          <span>单次命中</span>
          <span>期望次数</span>
          <span>期望体力</span>
        </div>

        <div
          v-for="slot in analysis.slots"
          :key="slot.slot_id"
          class="crow"
          :class="{ pick: slot.current != null && slot.slot_id === analysis.cheapest?.slot_id }"
          role="button"
          tabindex="0"
          @click="openSlot(slot.slot_id)"
          @keyup.enter="openSlot(slot.slot_id)"
          @keyup.space.prevent="openSlot(slot.slot_id)"
        >
          <span class="part">
            <span
              class="setmark"
              :class="{ free: slot.set_role === 'free', none: !slot.set_code }"
              >{{ setMark(slot) }}</span
            >
            {{ slot.label }}
            <span class="pm">{{ slot.main_label || "未设" }}</span>
          </span>
          <span class="prog">
            <span class="track">
              <span class="f" :style="{ width: ((slot.current ?? 0) / 9) * 100 + '%' }" />
            </span>
            <span class="figs">
              <b>{{ slot.current ?? 0 }}</b> 条
              <span v-if="slot.current == null">· 未录入</span>
            </span>
          </span>
          <span class="num">{{ formatRate(slot.p_hit ?? 0) }}</span>
          <span class="num">
            {{ slot.runs == null ? "—" : Math.round(slot.runs) }}
            <small v-if="slot.runs != null">次</small>
          </span>
          <span class="num">
            {{ formatAmount(slot.stamina ?? 0) }}
            <small v-if="slot.stamina != null">体力</small>
          </span>
        </div>

        <p class="foot">
          <span>算不出成本的部位：主词条没配，或这件还没录入。</span>
        </p>
      </section>

      <aside class="res">
        <span class="lab">当前练度</span>
        <p class="big">
          {{ analysis.total_rolls }}<small>/ 目标 {{ analysis.target_rolls }} 条</small>
        </p>
        <p class="verdict">
          {{ analysis.gap === 0 ? "已到目标线" : `还差 ${analysis.gap} 条` }}
        </p>

        <div class="rrow">
          <span>已录入部位</span><b>{{ analysis.filled_slots }} / {{ analysis.slot_count }}</b>
        </div>
        <div class="rrow">
          <span>百分制评分</span><b>{{ analysis.score }}</b>
        </div>
        <div class="rrow">
          <span>最便宜的一件</span><b>{{ analysis.cheapest?.label ?? "—" }}</b>
        </div>
        <div class="rrow">
          <span>期望体力</span>
          <b>{{ formatAmount(analysis.cheapest?.stamina ?? 0) }}</b>
        </div>

        <div v-if="cheapestSlot" class="fml">
          <span class="lab">单次命中怎么来的</span>
          <div v-for="part in parts" :key="part.label" class="fbar">
            <span>{{ part.label }}</span>
            <i><b :style="{ width: (part.value ?? 0) * 100 + '%' }" /></i>
            <em>{{ formatRate(part.value) }}</em>
          </div>
          <div class="ftot">
            <span>四项相乘</span>
            <b>{{ formatRate(cheapestSlot.p_hit) }}</b>
          </div>
        </div>

        <div class="actions">
          <button type="button" class="btn" @click="router.push(`/entry/${props.id}`)">
            录入装备
          </button>
          <button type="button" class="btn ghost" @click="router.push(`/config/${props.id}`)">
            角色配置
          </button>
        </div>
      </aside>
    </div>
  </template>

  <p v-else class="hint">这个角色不存在，可能已经被删了。</p>
</template>

<style scoped>
.chead {
  grid-template-columns: 96px 132px minmax(170px, 1fr) 78px 78px 96px;
}
.crow {
  background: none;
  border: 0;
  border-bottom: 1px solid var(--line-soft);
  text-align: left;
  font: inherit;
  color: inherit;
  cursor: pointer;
}
.crow:hover .part {
  text-decoration: underline;
  text-underline-offset: 3px;
}
.crow .part .pm {
  display: block;
}
.crow .pm {
  font-size: 11.5px;
  color: var(--ink3);
}
.foot {
  display: block;
  margin-top: 18px;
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
.fbar i {
  display: block;
  height: 3px;
  background: var(--line-soft);
}
.fbar i b {
  display: block;
  height: 3px;
  background: var(--ink);
}
.fbar em {
  font-style: normal;
  text-align: right;
  font-family: var(--num);
  font-variant-numeric: tabular-nums;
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
  font-family: var(--num);
  font-size: 16px;
  font-variant-numeric: tabular-nums;
}
</style>
