<script setup lang="ts">
defineProps<{
  label: string;
  value: number;
  suffix: string;
  verdict: string;
  rows: { label: string; value: string | number }[];
  tip?: string;
}>();
</script>

<template>
  <aside class="res">
    <span class="lab">{{ label }}</span>
    <el-statistic :value="value">
      <template #suffix>{{ suffix }}</template>
    </el-statistic>
    <p class="verdict">{{ verdict }}</p>
    <el-descriptions :column="1" class="desc-rows">
      <el-descriptions-item v-for="row in rows" :key="row.label" :label="row.label">
        {{ row.value }}
      </el-descriptions-item>
    </el-descriptions>
    <slot />
    <p v-if="tip" class="tip">{{ tip }}</p>
  </aside>
</template>
