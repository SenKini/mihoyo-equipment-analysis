<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";

import type { Reading } from "../api/types";
import { useCharactersStore } from "../stores/characters";
import { useEntryStore } from "../stores/entry";

const props = defineProps<{ id: string }>();
const store = useEntryStore();
const characters = useCharactersStore();
const route = useRoute();
const router = useRouter();

const detail = computed(() => store.detail);
const confirming = ref(false);
const mark = (slot: { set_code: string | null }): string => slot.set_code ?? "·";

function readingFor(index: number): Reading | null {
  const draft = store.substats[index];
  return store.preview?.substats.find((row) => row.id === draft?.id) ?? null;
}

function pick(slotId: string): void {
  store.selectSlot(slotId);
  void store.refreshPreview();
}

function readingHint(row: Reading): string {
  if (row.exact || row.nearest == null) return "";
  return `凑不出来，最近 ${row.nearest}`;
}

let timer: number | undefined;
watch(
  () => [store.slotId, store.mainStatId, store.setCode, JSON.stringify(store.substats)],
  () => {
    window.clearTimeout(timer);
    timer = window.setTimeout(() => void store.refreshPreview(), 220);
  },
);
onBeforeUnmount(() => window.clearTimeout(timer));

watch(
  () => [props.id, route.query.slot],
  async () => {
    await characters.loadDetail(Number(props.id));
    const loaded = characters.detail;
    if (!loaded) {
      store.reset();
      return;
    }
    const wanted = String(route.query.slot ?? "");
    const fallback = loaded.analysis.slots[0]?.slot_id ?? "";
    await store.open(loaded, wanted || fallback);
    await store.refreshPreview();
  },
  { immediate: true },
);

async function save(): Promise<void> {
  await store.save();
  if (store.saved) {
    await characters.loadDetail(Number(props.id));
    await characters.load();
    router.push(`/character/${props.id}`);
  }
}

async function remove(): Promise<void> {
  confirming.value = false;
  await store.removeGear();
  if (store.saved) {
    await characters.loadDetail(Number(props.id));
    await characters.load();
    router.push(`/character/${props.id}`);
  }
}
</script>

<template>
  <h1 class="lede">照着游戏里抄<em>一遍</em>就行</h1>
  <p class="sub">只填看得见的数字；档数、词条数、能不能替换，由工具算。</p>

  <p v-if="!detail && characters.detailError" class="hint">{{ characters.detailError }}</p>
  <div v-else-if="!detail" class="hint">正在读这个角色…</div>

  <div v-else class="split">
    <section>
      <div class="frow">
        <label>部位</label>
        <div class="chips">
          <button
            v-for="slot in detail.analysis.slots"
            :key="slot.slot_id"
            type="button"
            class="chip"
            :aria-pressed="store.slotId === slot.slot_id"
            @click="pick(slot.slot_id)"
          >
            <span
              class="setmark"
              :class="{ free: slot.set_role === 'free', none: !slot.set_code }"
              >{{ mark(slot) }}</span
            >
            {{ slot.label }}
          </button>
        </div>
      </div>

      <div class="frow">
        <label>主词条</label>
        <span class="selbox">
          <select
            :value="store.mainStatId"
            :disabled="store.mainOptions.length < 2"
            @change="store.setMain(($event.target as HTMLSelectElement).value)"
          >
            <option v-for="stat in store.mainOptions" :key="stat.id" :value="stat.id">
              {{ stat.label }}
            </option>
          </select>
        </span>
      </div>

      <div class="frow">
        <label>套装</label>
        <div class="chips">
          <button
            v-for="code in store.slotPool?.set_role === 'free'
              ? ['A', 'B', 'C', 'free']
              : ['A', 'B', 'C']"
            :key="code"
            type="button"
            class="chip"
            :aria-pressed="store.setCode === code"
            @click="store.setSet(code)"
          >
            <span class="setmark" :class="{ free: code === 'free' }">{{
              code === "free" ? "·" : code
            }}</span>
            {{ code === "free" ? "自由位" : `套装 ${code}` }}
          </button>
        </div>
      </div>

      <div class="frow">
        <label>副词条</label>
        <div class="subs">
          <div class="shead"><span>副词条</span><span>显示值</span><span>词条数</span></div>
          <div
            v-for="(draft, index) in store.substats"
            :key="index"
            class="srow"
            :class="{ flag: readingFor(index) && !readingFor(index)?.exact }"
          >
            <select
              class="name"
              :value="draft.id"
              @change="store.setRowId(index, ($event.target as HTMLSelectElement).value)"
            >
              <option
                v-for="stat in store.gameData?.substats ?? []"
                :key="stat.id"
                :value="stat.id"
                :disabled="draft.id !== stat.id && store.substats.some((row) => row.id === stat.id)"
              >
                {{ stat.label }}
              </option>
            </select>
            <span class="val">
              <input
                class="inp"
                :value="draft.raw"
                inputmode="decimal"
                @input="store.setRowValue(index, ($event.target as HTMLInputElement).value)"
              />
            </span>
            <span class="cnt">
              <template v-if="readingFor(index)">
                <b
                  v-if="(readingFor(index)?.candidates.length ?? 0) > 1"
                  title="点它换一种读法"
                  @click="store.toggleReading(draft.id)"
                >
                  {{ store.rows.find((row) => row.id === draft.id)?.picked }}
                </b>
                <template v-else>{{ readingFor(index)?.rolls }}</template>
                <em>条</em>
              </template>
              <template v-else>—</template>
            </span>
            <p v-if="readingFor(index) && readingHint(readingFor(index) as Reading)" class="hint">
              {{ readingHint(readingFor(index) as Reading) }}
            </p>
          </div>

          <p v-if="store.substats.length === 0" class="hint">这件还没录副词条，先加一条。</p>

          <div class="actions">
            <button
              type="button"
              class="btn ghost sm"
              :disabled="!store.canAdd"
              @click="store.addRow"
            >
              + 加一条
            </button>
            <button
              v-if="store.substats.length > 0"
              type="button"
              class="btn ghost sm"
              @click="store.removeRow(store.substats.length - 1)"
            >
              删最后一条
            </button>
          </div>
        </div>
      </div>

      <p v-if="store.error" class="hint">{{ store.error }}</p>

      <div class="actions">
        <button type="button" class="btn" :disabled="store.busy" @click="save">保存</button>
        <button
          v-if="detail.gear.some((row) => row.slot_id === store.slotId) && !confirming"
          type="button"
          class="btn ghost"
          :disabled="store.busy"
          @click="confirming = true"
        >
          删掉这件
        </button>
        <template v-if="confirming">
          <span class="hint">删掉这件？不可恢复。</span>
          <button type="button" class="btn" :disabled="store.busy" @click="remove">确认删掉</button>
          <button type="button" class="btn ghost" @click="confirming = false">取消</button>
        </template>
        <button type="button" class="btn ghost" @click="router.push(`/character/${props.id}`)">
          返回
        </button>
      </div>
    </section>

    <aside class="res">
      <span class="lab">这件装备</span>
      <p class="big">{{ store.totalRolls }}<small>条 / 满值 9</small></p>
      <p class="verdict">
        {{
          store.preview?.existing_total == null
            ? "还没有可对比的旧件"
            : (store.delta ?? 0) > 0
              ? `比旧件多 ${store.delta} 条`
              : `不比旧件多`
        }}
      </p>

      <div class="rrow">
        <span>旧件词条数</span><b>{{ store.preview?.existing_total ?? "—" }}</b>
      </div>
      <div class="rrow">
        <span>这件差多少</span
        ><b>{{ store.delta == null ? "—" : store.delta > 0 ? "+" + store.delta : store.delta }}</b>
      </div>
      <div class="rrow">
        <span>百分制评分</span><b>{{ store.preview?.score ?? "—" }}</b>
      </div>
      <div class="rrow">
        <span>计入的词条</span><b>{{ store.preview?.counted.length ?? 0 }} 种</b>
      </div>

      <p class="tip">
        只录游戏里能看见的显示值。同一组显示值可能对应不止一种档数，点数字下面的虚点可以换一种读法。
      </p>
    </aside>
  </div>
</template>

<style scoped>
.srow {
  grid-template-columns: 92px minmax(0, 1fr) 86px;
}
.srow .hint {
  grid-column: 1 / -1;
}
.cnt {
  display: flex;
  justify-content: flex-end;
  gap: 2px;
}
</style>
