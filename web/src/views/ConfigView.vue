<script setup lang="ts">
import { computed, watch } from "vue";
import { useRouter } from "vue-router";

import { useCharactersStore } from "../stores/characters";
import { useConfigStore } from "../stores/config";

const props = defineProps<{ id: string }>();
const store = useConfigStore();
const characters = useCharactersStore();
const router = useRouter();

const presets = [14, 18, 22];
const detail = computed(() => store.detail);
const setGroups = computed(() => {
  const counts = new Map<string, number>();
  for (const gear of detail.value?.gear ?? []) {
    if (gear.set_code === "free") continue;
    counts.set(gear.set_code, (counts.get(gear.set_code) ?? 0) + 1);
  }
  return [...counts.entries()].map(([code, count]) => ({ code, count }));
});

watch(
  () => props.id,
  async (id) => {
    await characters.loadDetail(Number(id));
    if (characters.detail) await store.open(characters.detail);
  },
  { immediate: true },
);

async function save(): Promise<void> {
  await store.save();
  if (store.saved) {
    await characters.loadDetail(Number(props.id));
    router.push(`/character/${props.id}`);
  }
}
</script>

<template>
  <h1 class="lede">{{ detail?.character.name ?? "角色" }} <em>· 配置</em></h1>
  <p class="sub">目标线决定缺口，主词条决定能不能命中，期望词条决定哪些副词条算数。</p>

  <div v-if="!detail" class="hint">正在读这个角色…</div>

  <div v-else class="split">
    <section>
      <div class="frow">
        <label>角色</label>
        <div class="chips">
          <span class="chip" aria-pressed="true">{{ detail.character.name }}</span>
        </div>
      </div>

      <div class="frow">
        <label>目标线</label>
        <div class="chips">
          <button
            v-for="preset in presets"
            :key="preset"
            type="button"
            class="chip"
            :aria-pressed="store.target === preset"
            @click="store.setTarget(preset)"
          >
            {{ preset }} 条
          </button>
        </div>
      </div>

      <div class="frow">
        <label>套装达成</label>
        <div class="chips">
          <span v-for="group in setGroups" :key="group.code" class="chip" aria-pressed="true">
            <span class="setmark">{{ group.code }}</span
            >{{ group.count }} 件
          </span>
          <span v-if="setGroups.length === 0" class="note-sm">还没录装备</span>
        </div>
      </div>

      <div class="block">
        <div class="rulehead">
          <h2>部位主词条</h2>
          <span class="meta">按当前游戏的池子</span>
        </div>
        <div v-for="slot in detail.analysis.slots" :key="slot.slot_id" class="erow">
          <span class="nm">{{ slot.label }}</span>
          <span class="selbox">
            <select
              :value="store.mains[slot.slot_id] ?? ''"
              :disabled="
                (store.gameData?.slots.find((row) => row.id === slot.slot_id)?.main_stats.length ??
                  0) < 2
              "
              @change="store.setMain(slot.slot_id, ($event.target as HTMLSelectElement).value)"
            >
              <option
                v-if="
                  (store.gameData?.slots.find((row) => row.id === slot.slot_id)?.main_stats
                    .length ?? 0) > 1
                "
                value=""
              >
                未设
              </option>
              <option
                v-for="stat in store.gameData?.slots.find((row) => row.id === slot.slot_id)
                  ?.main_stats ?? []"
                :key="stat.id"
                :value="stat.id"
              >
                {{ stat.label }}
              </option>
            </select>
          </span>
          <span class="cnt">{{ slot.current ?? 0 }}<em>条</em></span>
        </div>
      </div>

      <div class="block">
        <div class="rulehead">
          <h2>期望词条</h2>
          <span class="meta">打勾的才计入词条数</span>
        </div>
        <div class="ehead"><span>词条</span><span>说明</span><span>计入</span></div>
        <div v-for="stat in store.gameData?.substats ?? []" :key="stat.id" class="erow">
          <span class="nm">{{ stat.label }}</span>
          <span class="u">副词条池</span>
          <button
            type="button"
            class="yn"
            :class="{ off: !store.isCounted(stat.id) }"
            @click="store.toggleCounted(stat.id)"
          >
            {{ store.isCounted(stat.id) ? "计入" : "不计入" }}
          </button>
        </div>
      </div>

      <p v-if="store.error" class="hint">{{ store.error }}</p>

      <div class="actions">
        <button type="button" class="btn" :disabled="store.busy" @click="save">保存配置</button>
        <button type="button" class="btn ghost" @click="router.push(`/character/${props.id}`)">
          返回
        </button>
      </div>
    </section>

    <aside class="res">
      <span class="lab">当前练度</span>
      <p class="big">
        {{ detail.analysis.total_rolls }}<small>/ 目标 {{ store.target }} 条</small>
      </p>
      <p class="verdict">
        {{
          store.target > detail.analysis.total_rolls
            ? `还差 ${store.target - detail.analysis.total_rolls} 条`
            : "已到目标线"
        }}
      </p>
      <div class="rrow">
        <span>计入词条</span><b>{{ store.counted.length }} 种</b>
      </div>
      <div class="rrow">
        <span>已录部位</span
        ><b>{{ detail.analysis.filled_slots }} / {{ detail.analysis.slot_count }}</b>
      </div>
      <p class="tip">改目标线或期望词条后，概览页与角色页的数字会跟着重算。</p>
    </aside>
  </div>
</template>
