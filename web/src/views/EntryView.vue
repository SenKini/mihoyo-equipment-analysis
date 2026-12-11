<script setup lang="ts">
import { computed, onBeforeUnmount, watch } from "vue";
import { useRoute, useRouter } from "vue-router";

import ResultPanel from "../components/ResultPanel.vue";
import SubstatEditor from "../components/SubstatEditor.vue";
import { formatRate } from "../lib/format";
import { useCharactersStore } from "../stores/characters";
import { useEntryStore } from "../stores/entry";

const props = defineProps<{ id: string }>();
const store = useEntryStore();
const characters = useCharactersStore();
const route = useRoute();
const router = useRouter();

const detail = computed(() => store.detail);
const setOptions = computed(() =>
  store.slotPool?.set_role === "free" ? ["A", "B", "C", "free"] : ["A", "B", "C"],
);
const rows = computed(() => [
  { label: "旧件词条数", value: store.preview?.existing_total ?? "—" },
  {
    label: "这件差多少",
    value: store.delta == null ? "—" : store.delta > 0 ? "+" + store.delta : store.delta,
  },
  { label: "百分制评分", value: store.preview?.score ?? "—" },
  { label: "计入的词条", value: (store.preview?.counted.length ?? 0) + " 种" },
]);
const verdict = computed(() => {
  if (store.preview?.existing_total == null) return "还没有可对比的旧件";
  return (store.delta ?? 0) > 0 ? "比旧件多 " + store.delta + " 条" : "不比旧件多";
});
const tip = computed(
  () =>
    "只录游戏里能看见的显示值。同一组显示值可能对应不止一种档数，点「词条数」可以换一种读法。上限按当前配置算：起手能落几条计入词条 + 强化次数。单次命中 " +
    formatRate(store.slot?.p_hit ?? 0) +
    "。",
);
const suffix = computed(() => (store.preview ? "条 / 上限 " + store.preview.max_rolls : "条"));

function pick(slotId: string): void {
  store.selectSlot(slotId);
  void store.refreshPreview();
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
  try {
    await store.save();
    if (!store.saved) return;
    await characters.loadDetail(Number(props.id));
    await characters.load();
    void router.push("/character/" + props.id);
  } catch (error) {
    store.error = (error as Error).message;
  }
}

function nextSlot(): { slot_id: string } | null {
  const list = detail.value?.analysis.slots ?? [];
  const index = list.findIndex((row) => row.slot_id === store.slotId);
  return index >= 0 && index + 1 < list.length ? list[index + 1] : null;
}

async function saveAndNext(): Promise<void> {
  try {
    const carry = store.substats.map((row) => row.id).filter((id) => id !== "");
    await store.save();
    if (!store.saved) {
      if (!store.error) store.error = "没保存成功，再点一次试试";
      return;
    }
    await characters.load();
    const next = nextSlot();
    if (!next) {
      void router.push("/character/" + props.id);
      return;
    }
    // 下一件若还是空白，就带上这件的副词条（只有词条名）
    store.setCarry(carry);
    // 用 query 驱动：watch 会重新读详情并按新部位铺开草稿
    await router.replace({ path: route.path, query: { slot: next.slot_id } });
  } catch (error) {
    store.error = (error as Error).message;
  }
}

async function remove(): Promise<void> {
  await store.removeGear();
  if (store.saved) {
    await characters.loadDetail(Number(props.id));
    await characters.load();
    void router.push("/character/" + props.id);
  }
}
</script>

<template>
  <h1 class="lede">照着游戏里抄<em>一遍</em>就行</h1>
  <p class="sub">只填看得见的数字；档数、词条数、能不能替换，由工具算。</p>

  <el-alert
    v-if="!detail && characters.detailError"
    :title="characters.detailError"
    type="error"
    :closable="false"
    show-icon
  />
  <p v-else-if="!detail" class="hint">正在读这个角色…</p>

  <div v-else class="split">
    <section>
      <el-form label-width="88px" label-position="left" class="form">
        <el-form-item label="部位">
          <el-radio-group :model-value="store.slotId" @change="pick($event as string)">
            <el-radio-button
              v-for="slot in detail.analysis.slots"
              :key="slot.slot_id"
              :value="slot.slot_id"
            >
              {{ slot.label }}
            </el-radio-button>
          </el-radio-group>
        </el-form-item>

        <el-form-item label="主词条">
          <el-select
            :model-value="store.mainStatId"
            :disabled="store.mainOptions.length < 2"
            style="width: 240px"
            @change="store.setMain($event as string)"
          >
            <el-option
              v-for="stat in store.mainOptions"
              :key="stat.id"
              :label="stat.label"
              :value="stat.id"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="套装">
          <el-radio-group :model-value="store.setCode" @change="store.setSet($event as string)">
            <el-radio-button v-for="code in setOptions" :key="code" :value="code">
              {{ code === "free" ? "自由位" : "套装 " + code }}
            </el-radio-button>
          </el-radio-group>
        </el-form-item>

        <el-form-item label="副词条">
          <SubstatEditor />
        </el-form-item>
      </el-form>

      <el-alert
        v-if="store.error"
        :title="store.error"
        type="error"
        :closable="false"
        show-icon
        class="form-alert"
      />

      <div class="actions">
        <el-button type="primary" :loading="store.busy" @click="save">保存</el-button>
        <el-button :disabled="store.busy || !store.slotId" @click="saveAndNext">下一件</el-button>
        <el-popconfirm
          v-if="detail.gear.some((row) => row.slot_id === store.slotId)"
          title="删掉这件？不可恢复。"
          confirm-button-text="确认删掉"
          cancel-button-text="取消"
          @confirm="remove"
        >
          <template #reference>
            <el-button :disabled="store.busy">删掉这件</el-button>
          </template>
        </el-popconfirm>
        <el-button @click="router.push('/character/' + props.id)">返回</el-button>
      </div>
    </section>

    <ResultPanel
      label="这件装备"
      :value="store.totalRolls"
      :suffix="suffix"
      :verdict="verdict"
      :rows="rows"
      :tip="tip"
    />
  </div>
</template>

<style scoped>
.hint {
  font-size: 12.5px;
  color: var(--ink3);
}
</style>
