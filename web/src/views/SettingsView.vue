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

  <el-alert
    v-if="store.error"
    :title="store.error"
    type="error"
    :closable="false"
    show-icon
    class="page-alert"
  />
  <el-alert
    v-if="invalid"
    :title="invalid"
    type="warning"
    :closable="false"
    show-icon
    class="page-alert"
  />

  <el-form label-width="180px" label-position="left" class="form">
    <el-form-item label="默认目标线">
      <el-input-number
        v-model="store.values.default_target"
        :min="1"
        :max="60"
        :step="1"
        controls-position="right"
        @change="dirty"
      />
      <span class="unit">条</span>
      <span class="desc">新建角色时用的目标词条总数；每个角色都能在配置页单独改。</span>
    </el-form-item>

    <el-form-item label="每天自然恢复体力">
      <el-input-number
        v-model="store.values.daily_stamina"
        :min="1"
        :max="10000"
        :step="10"
        controls-position="right"
        @change="dirty"
      />
      <span class="unit">/ 天</span>
      <span class="desc">只用于把期望体力换算成「要刷几天」。</span>
    </el-form-item>
  </el-form>

  <div class="block">
    <div class="rulehead"><h2>数据与版本</h2></div>
    <el-descriptions :column="1" class="desc-rows">
      <el-descriptions-item label="数据版本">
        {{ meta?.data_version ?? "—" }} / {{ meta?.rules_version ?? "—" }}
      </el-descriptions-item>
      <el-descriptions-item label="说明">
        内置静态数据与规则数据的版本；启动时按 schema_version 校验。
      </el-descriptions-item>
      <el-descriptions-item label="关于">
        单人自用的装备词条台账：只存你输的数字，概率与成本每次现算。v{{
          meta?.app_version ?? "0.1.0"
        }}
      </el-descriptions-item>
    </el-descriptions>
  </div>

  <div class="actions">
    <el-button type="primary" @click="save">保存</el-button>
    <span v-if="store.saved" class="saved">已保存</span>
  </div>
</template>

<style scoped>
.page-alert {
  margin-top: 18px;
}
/* 设置页每行比另两页略高，单独覆盖 */
.form :deep(.el-form-item) {
  padding: 16px 0;
}
.unit {
  margin-left: 8px;
  color: var(--ink2);
  font-size: 13px;
}
.desc {
  margin-left: 22px;
  font-size: 12px;
  color: var(--ink3);
  max-width: 360px;
}
.desc-rows :deep(.el-descriptions__content) {
  font-size: 13px;
  color: var(--ink2);
}
.saved {
  font-size: 12.5px;
  color: var(--ok);
}
</style>
