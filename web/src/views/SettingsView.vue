<script setup lang="ts">
import { onMounted, ref } from "vue";

import { metaApi } from "../api/meta";
import type { Meta } from "../api/meta";
import { useSettingsStore } from "../stores/settings";

const store = useSettingsStore();
const meta = ref<Meta | null>(null);
const invalid = ref("");

onMounted(async () => {
  if (!store.loading) void store.load();
  try {
    meta.value = await metaApi.get();
  } catch {
    meta.value = null;
  }
});

function dirty(): void {
  store.saved = false;
  invalid.value = "";
}

async function save(): Promise<void> {
  const target = Number(store.values.default_target);
  const daily = Number(store.values.daily_stamina);
  if (!Number.isInteger(target) || target < 1 || target > 60) {
    invalid.value = "默认目标线要在 1~60 条之间";
    return;
  }
  if (!Number.isInteger(daily) || daily < 1 || daily > 10000) {
    invalid.value = "每天自然恢复体力要在 1~10000 之间";
    return;
  }
  invalid.value = "";
  await store.save();
}
</script>

<template>
  <h1 class="lede">设置</h1>
  <p class="sub">体力口径与默认目标线改完立刻生效，不需要重启。</p>

  <p v-if="store.error" class="hint">{{ store.error }}</p>
  <p v-if="invalid" class="hint">{{ invalid }}</p>

  <div class="setrow">
    <div>
      <h4>默认目标线</h4>
      <p class="desc">新建角色时用的目标词条总数；每个角色都能在配置页单独改。</p>
    </div>
    <div class="val">
      <b>{{ store.values.default_target }}</b> 条
    </div>
    <div class="acts">
      <input
        v-model.number="store.values.default_target"
        class="inp"
        type="number"
        min="1"
        max="60"
        step="1"
        aria-label="默认目标线"
        @input="dirty"
      />
    </div>
  </div>

  <div class="setrow">
    <div>
      <h4>每天自然恢复体力</h4>
      <p class="desc">只用于把期望体力换算成「要刷几天」。</p>
    </div>
    <div class="val">
      <b>{{ store.values.daily_stamina }}</b> / 天
    </div>
    <div class="acts">
      <input
        v-model.number="store.values.daily_stamina"
        class="inp"
        type="number"
        min="1"
        max="10000"
        step="1"
        aria-label="每天自然恢复体力"
        @input="dirty"
      />
    </div>
  </div>

  <div class="setrow">
    <div>
      <h4>数据版本</h4>
      <p class="desc">内置静态数据与规则数据的版本；启动时按 schema_version 校验。</p>
    </div>
    <div class="val">{{ meta?.data_version ?? "—" }} / {{ meta?.rules_version ?? "—" }}</div>
    <div class="acts" />
  </div>

  <div class="setrow">
    <div>
      <h4>关于</h4>
      <p class="desc">单人自用的装备词条台账：只存你输的数字，概率与成本每次现算。</p>
    </div>
    <div class="val">v{{ meta?.app_version ?? "0.1.0" }}</div>
    <div class="acts" />
  </div>

  <div class="actions">
    <button type="button" class="btn" @click="save">保存</button>
    <span v-if="store.saved" class="note-sm">已保存</span>
  </div>
</template>
