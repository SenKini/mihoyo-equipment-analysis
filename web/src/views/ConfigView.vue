<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { useRouter } from "vue-router";

import { charactersApi } from "../api/characters";
import type { MainStat } from "../api/types";
import ResultPanel from "../components/ResultPanel.vue";
import SetMark from "../components/SetMark.vue";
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
const rows = computed(() => {
  const a = detail.value?.analysis;
  if (!a) return [];
  return [
    { label: "计入词条", value: store.counted.length + " 种" },
    { label: "已录部位", value: a.filled_slots + " / " + a.slot_count },
  ];
});
const verdict = computed(() => {
  const total = detail.value?.analysis.total_rolls ?? 0;
  return store.target > total ? "还差 " + (store.target - total) + " 条" : "已到目标线";
});

const nameDraft = ref("");
const notice = ref("");

watch(
  () => props.id,
  async (id) => {
    notice.value = "";
    await characters.loadDetail(Number(id));
    if (characters.detail) {
      await store.open(characters.detail);
      nameDraft.value = characters.detail.character.name;
    } else {
      store.reset();
      nameDraft.value = "";
    }
  },
  { immediate: true },
);

function mainsOf(slotId: string): MainStat[] {
  return store.gameData?.slots.find((row) => row.id === slotId)?.main_stats ?? [];
}

function onTargetInput(value: number | undefined): void {
  store.setTarget(Number.isFinite(value) ? Math.trunc(value as number) : 0);
}

async function save(): Promise<void> {
  await store.save();
  if (store.saved) {
    await characters.loadDetail(Number(props.id));
    await characters.load();
    void router.push("/character/" + props.id);
  }
}

async function rename(): Promise<void> {
  const next = nameDraft.value.trim();
  if (!next) {
    notice.value = "角色名不能为空";
    return;
  }
  if (next.length > 20) {
    notice.value = "角色名最多 20 个字";
    return;
  }
  try {
    const updated = await charactersApi.rename(Number(props.id), next);
    nameDraft.value = updated.name;
    notice.value = "已改名";
    await characters.loadDetail(Number(props.id));
    await characters.load();
    if (characters.detail) await store.open(characters.detail);
  } catch (error) {
    notice.value = (error as Error).message;
  }
}

async function removeCharacter(): Promise<void> {
  try {
    await charactersApi.remove(Number(props.id));
    await characters.load();
    void router.push("/");
  } catch (error) {
    notice.value = (error as Error).message;
  }
}
</script>

<template>
  <h1 class="lede">{{ detail?.character.name ?? "角色" }} <em>· 配置</em></h1>
  <p class="sub">目标线决定缺口，主词条决定能不能命中，期望词条决定哪些副词条算数。</p>

  <el-alert
    v-if="!detail"
    :title="characters.detailError || '正在读这个角色…'"
    type="info"
    :closable="false"
    show-icon
  />

  <div v-else class="split">
    <section>
      <el-form label-width="88px" label-position="left" class="form">
        <el-form-item label="角色名">
          <div class="namerow">
            <el-input v-model="nameDraft" maxlength="20" aria-label="角色名" />
            <el-button @click="rename">改名</el-button>
          </div>
        </el-form-item>

        <el-form-item label="目标线">
          <div class="rowline">
            <el-radio-group :model-value="store.target" @change="onTargetInput($event as number)">
              <el-radio-button v-for="preset in presets" :key="preset" :value="preset">
                {{ preset }} 条
              </el-radio-button>
            </el-radio-group>
            <el-input-number
              :model-value="store.target"
              :min="1"
              :max="60"
              :step="1"
              controls-position="right"
              @change="onTargetInput($event)"
            />
          </div>
        </el-form-item>

        <el-form-item label="套装达成">
          <div class="rowline">
            <template v-if="setGroups.length">
              <el-tag
                v-for="group in setGroups"
                :key="group.code"
                size="large"
                effect="plain"
                disable-transitions
              >
                <SetMark :code="group.code" />{{ group.count }} 件
              </el-tag>
            </template>
            <span v-else class="muted">还没录装备</span>
          </div>
        </el-form-item>
      </el-form>

      <div class="block">
        <div class="rulehead">
          <h2>部位主词条</h2>
          <span class="meta">按当前游戏的池子</span>
        </div>
        <el-table :data="detail.analysis.slots" class="plain">
          <el-table-column label="部位" width="120">
            <template #default="{ row }">
              <SetMark :code="row.set_code" :free="row.set_role === 'free'" />{{ row.label }}
            </template>
          </el-table-column>
          <el-table-column label="主词条">
            <template #default="{ row }">
              <el-select
                :model-value="store.mains[row.slot_id] ?? ''"
                :disabled="mainsOf(row.slot_id).length < 2"
                placeholder="未设"
                style="width: 240px"
                @change="store.setMain(row.slot_id, $event as string)"
              >
                <el-option v-if="mainsOf(row.slot_id).length > 1" label="未设" value="" />
                <el-option
                  v-for="stat in mainsOf(row.slot_id)"
                  :key="stat.id"
                  :label="stat.label"
                  :value="stat.id"
                />
              </el-select>
            </template>
          </el-table-column>
          <el-table-column label="当前条数" width="110" align="right">
            <template #default="{ row }">
              <span class="mono">{{ row.current ?? 0 }} 条</span>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <div class="block">
        <div class="rulehead">
          <h2>期望词条</h2>
          <span class="meta">打勾的才计入词条数</span>
        </div>
        <el-table :data="store.gameData?.substats ?? []" class="plain">
          <el-table-column label="词条" prop="label" width="150" />
          <el-table-column label="计入" width="110" align="right">
            <template #default="{ row }">
              <el-switch
                :model-value="store.isCounted(row.id)"
                @change="store.toggleCounted(row.id)"
              />
            </template>
          </el-table-column>
        </el-table>
      </div>

      <el-alert
        v-if="store.error"
        :title="store.error"
        type="error"
        :closable="false"
        show-icon
        class="form-alert"
      />
      <el-alert
        v-if="notice"
        :title="notice"
        type="success"
        :closable="false"
        show-icon
        class="form-alert"
      />

      <div class="actions">
        <el-button type="primary" :loading="store.busy" @click="save">保存配置</el-button>
        <el-button @click="router.push('/character/' + props.id)">返回</el-button>
        <el-popconfirm
          title="删掉这个角色和全部装备？不可恢复。"
          confirm-button-text="确认删除"
          cancel-button-text="取消"
          @confirm="removeCharacter"
        >
          <template #reference>
            <el-button type="danger" plain>删除角色</el-button>
          </template>
        </el-popconfirm>
      </div>
    </section>

    <ResultPanel
      label="当前练度"
      :value="detail.analysis.total_rolls"
      :suffix="'/ 目标 ' + store.target + ' 条'"
      :verdict="verdict"
      :rows="rows"
      tip="改目标线或期望词条后，概览页与角色页的数字会跟着重算。"
    />
  </div>
</template>

<style scoped>
.namerow {
  display: flex;
  gap: 10px;
  width: 100%;
  max-width: 420px;
}
.rowline {
  display: flex;
  gap: 14px;
  align-items: center;
  flex-wrap: wrap;
}
</style>
