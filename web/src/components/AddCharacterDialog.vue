<script setup lang="ts">
import { ElButton, ElDialog, ElInput } from "element-plus";
import { computed, ref } from "vue";

import { useCharactersStore } from "../stores/characters";

const visible = defineModel<boolean>({ required: true });
const store = useCharactersStore();

const name = ref("");
const busy = ref(false);
const error = ref("");

const canSubmit = computed(() => name.value.trim().length > 0 && !busy.value);

function reset(): void {
  name.value = "";
  error.value = "";
}

async function submit(): Promise<void> {
  if (!canSubmit.value) return;
  busy.value = true;
  try {
    await store.create(name.value.trim());
    visible.value = false;
    reset();
  } catch (caught) {
    error.value = (caught as Error).message;
  } finally {
    busy.value = false;
  }
}
</script>

<template>
  <ElDialog v-model="visible" title="添加角色" width="404" @closed="reset">
    <p class="dsub">只填名字。目标线、主词条、期望词条去「角色配置」里设。</p>
    <ElInput
      v-model="name"
      placeholder="角色名"
      maxlength="20"
      class="dlg-name"
      @keyup.enter="submit"
    />
    <p v-if="error" class="dlg-error">{{ error }}</p>
    <template #footer>
      <ElButton @click="visible = false">取消</ElButton>
      <ElButton type="primary" :disabled="!canSubmit" :loading="busy" @click="submit">
        创建
      </ElButton>
    </template>
  </ElDialog>
</template>

<style scoped>
.dsub {
  margin: 0 0 14px;
  font-size: 12.5px;
  color: var(--ink3);
}
.dlg-name {
  width: 100%;
}
.dlg-error {
  margin: 10px 0 0;
  font-size: 12px;
  color: var(--danger);
}
</style>
