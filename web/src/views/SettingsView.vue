<script setup lang="ts">
import { onMounted } from "vue";

import { useSettingsStore } from "../stores/settings";

const store = useSettingsStore();

onMounted(() => {
  if (!store.loading) void store.load();
});
</script>

<template>
  <h1 class="lede">设置</h1>
  <p class="sub">体力口径与默认目标线改完立刻生效，不需要重启。</p>

  <p v-if="store.error" class="hint">{{ store.error }}</p>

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
        aria-label="默认目标线"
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
        max="2000"
        aria-label="每天自然恢复体力"
      />
    </div>
  </div>

  <div class="setrow">
    <div>
      <h4>关于</h4>
      <p class="desc">单人自用的装备词条台账：只存你输的数字，概率与成本每次现算。</p>
    </div>
    <div class="val">v0.1</div>
    <div class="acts" />
  </div>

  <div class="actions">
    <button type="button" class="btn" @click="store.save">保存</button>
    <span v-if="store.saved" class="note-sm">已保存</span>
  </div>
</template>
