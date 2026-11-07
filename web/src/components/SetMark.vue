<script setup lang="ts">
import { computed } from "vue";

const props = defineProps<{ code: string | null; free?: boolean }>();

const label = computed(() => (props.code === "free" ? "·" : (props.code ?? "·")));
</script>

<template>
  <el-tag
    size="small"
    effect="plain"
    disable-transitions
    class="setmark"
    :class="{ free: free || code === 'free', none: !code }"
  >
    {{ label }}
  </el-tag>
</template>

<style scoped>
.setmark {
  width: 20px;
  height: 20px;
  padding: 0;
  justify-content: center;
  margin-right: 8px;
  font-family: var(--num);
  font-size: 11px;
  font-weight: 600;
  vertical-align: -4px;
  border-radius: 2px;
}
.setmark.free {
  border-style: dashed;
  color: var(--ink3);
  border-color: var(--ink3);
}
.setmark.none {
  color: var(--ink3);
  border-color: var(--line);
}
</style>
