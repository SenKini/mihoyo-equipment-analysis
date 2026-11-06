<script setup lang="ts">
import { computed, ref, watch } from "vue";

import { useCharactersStore } from "../stores/characters";

const props = defineProps<{ modelValue: boolean }>();
const emit = defineEmits<{ "update:modelValue": [value: boolean] }>();
const store = useCharactersStore();

const name = ref("");
const busy = ref(false);
const error = ref("");
const input = ref<HTMLInputElement | null>(null);

const canSubmit = computed(() => name.value.trim().length > 0 && !busy.value);

function close(): void {
  emit("update:modelValue", false);
  name.value = "";
  error.value = "";
}

async function submit(): Promise<void> {
  if (!canSubmit.value) return;
  busy.value = true;
  try {
    await store.create(name.value.trim());
    close();
  } catch (caught) {
    error.value = (caught as Error).message;
  } finally {
    busy.value = false;
  }
}

watch(
  () => props.modelValue,
  (open) => {
    if (open) void input.value?.focus();
  },
);
</script>

<template>
  <div v-if="modelValue" class="scrim" @click.self="close" @keydown.esc="close">
    <div class="dialog" role="dialog" aria-modal="true" aria-label="添加角色">
      <h3>添加角色</h3>
      <p class="dsub">只填名字。目标线、主词条、期望词条去「角色配置」里设。</p>
      <div class="drow">
        <label for="new-character-name">角色名</label>
        <input
          id="new-character-name"
          ref="input"
          v-model="name"
          class="inp text"
          maxlength="20"
          placeholder="角色名"
          @keyup.enter="submit"
        />
      </div>
      <p v-if="error" class="dlg-error">{{ error }}</p>
      <div class="dacts">
        <button type="button" class="btn" :disabled="!canSubmit || busy" @click="submit">
          {{ busy ? "创建中…" : "创建" }}
        </button>
        <button type="button" class="btn ghost" @click="close">取消</button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.dlg-error {
  margin: 10px 0 0;
  font-size: 12px;
  color: var(--danger);
}
</style>
