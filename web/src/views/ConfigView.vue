<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { useRouter } from "vue-router";

import { charactersApi } from "../api/characters";
import type { MainStat } from "../api/types";
import ResultPanel from "../components/ResultPanel.vue";
import { useCharactersStore } from "../stores/characters";
import { useConfigStore } from "../stores/config";

const props = defineProps<{ id: string }>();
const store = useConfigStore();
const characters = useCharactersStore();
const router = useRouter();

const detail = computed(() => store.detail);
const compositions = computed<number[][]>(() =>
  detail.value?.character.game === "genshin"
    ? [
        [4, 1],
        [2, 2, 1],
      ]
    : [
        [4, 2],
        [2, 2, 2],
      ],
);
const compositionValue = computed(() => store.composition.join("+"));
const confidenceText = computed(() => {
  const value = detail.value?.analysis.target_confidence ?? 0.75;
  return Math.round(value * 100) + "%";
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
  const a = detail.value?.analysis;
  if (!a) return "";
  return a.target_rolls > a.total_rolls
    ? "还差 " + (a.target_rolls - a.total_rolls) + " 条"
    : "已到目标线";
});

const nameDraft = ref("");
const notice = ref("");
const failure = ref("");

watch(
  () => props.id,
  async (id) => {
    notice.value = "";
    failure.value = "";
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

function setComposition(value: string): void {
  store.setComposition(value.split("+").map(Number));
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
    failure.value = "角色名不能为空";
    return;
  }
  if (next.length > 20) {
    failure.value = "角色名最多 20 个字";
    return;
  }
  try {
    const updated = await charactersApi.rename(Number(props.id), next);
    nameDraft.value = updated.name;
    failure.value = "";
    notice.value = "已改名";
    await characters.loadDetail(Number(props.id));
    await characters.load();
    if (characters.detail) await store.open(characters.detail);
  } catch (error) {
    failure.value = (error as Error).message;
  }
}

async function setAccount(value: number | null | undefined): Promise<void> {
  const next = typeof value === "number" ? value : null;
  try {
    await charactersApi.update(Number(props.id), { account_id: next });
    failure.value = "";
    notice.value = "已改归属账号";
    // 只刷新角色本身，不重开配置草稿：没保存的主词条与期望词条不能被换账号带走
    await characters.loadDetail(Number(props.id));
    await characters.load();
  } catch (error) {
    failure.value = (error as Error).message;
  }
}

async function removeCharacter(): Promise<void> {
  try {
    await charactersApi.remove(Number(props.id));
    await characters.load();
    void router.push("/");
  } catch (error) {
    failure.value = (error as Error).message;
  }
}
</script>

<template>
  <h1 class="lede">{{ detail?.character.name ?? "角色" }} <em>· 配置</em></h1>
  <p class="sub">
    目标线按当前装备与期望词条现算，主词条决定能不能命中，期望词条决定哪些副词条算数。
  </p>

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

        <el-form-item v-if="characters.accounts.length > 0" label="账号">
          <div class="rowline">
            <el-select
              :model-value="characters.detail?.character.account_id ?? undefined"
              clearable
              placeholder="未归属"
              style="width: 240px"
              @change="setAccount($event as number | null | undefined)"
            >
              <el-option
                v-for="account in characters.accounts"
                :key="account.id"
                :label="account.name + ' · ' + account.uid"
                :value="account.id"
              />
            </el-select>
            <span class="desc">换账号只改归属，装备与配置都不动。</span>
          </div>
        </el-form-item>

        <el-form-item label="目标线">
          <div class="rowline">
            <span class="mono">{{ detail.analysis.target_rolls }} 条</span>
            <span class="desc">
              现在 {{ detail.analysis.total_rolls }} 条。把设置折算成 {{ detail.analysis.target_runs }}
              次全投给这个角色，{{ confidenceText }} 把握至少能达到这个数。
            </span>
          </div>
        </el-form-item>

        <el-form-item label="配装">
          <div class="rowline">
            <el-radio-group
              :model-value="compositionValue"
              @change="setComposition($event as string)"
            >
              <el-radio-button
                v-for="composition in compositions"
                :key="composition.join('+')"
                :value="composition.join('+')"
              >
                {{ composition.join(" + ") }}
              </el-radio-button>
            </el-radio-group>
          </div>
        </el-form-item>
      </el-form>

      <div class="block">
        <div class="rulehead">
          <h2>部位主词条</h2>
          <span class="meta">按当前游戏的池子</span>
        </div>
        <el-table :data="detail.analysis.slots" class="plain">
          <el-table-column label="部位" width="120" prop="label" />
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
          <el-table-column label="词条 / 上限" width="130" align="right">
            <template #default="{ row }">
              <span class="mono">{{ row.current ?? 0 }} / {{ row.max_rolls }} 条</span>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <div class="block">
        <div class="rulehead">
          <h2>期望词条</h2>
          <span class="meta">打勾的才计入词条数，也决定每件的上限</span>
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
        v-if="failure"
        :title="failure"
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
      :suffix="'/ 目标 ' + detail.analysis.target_rolls + ' 条'"
      :verdict="verdict"
      :rows="rows"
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
