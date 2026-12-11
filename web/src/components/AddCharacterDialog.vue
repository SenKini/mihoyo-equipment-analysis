<script setup lang="ts">
import { computed, nextTick, ref, watch } from "vue";
import { useRouter } from "vue-router";

import { useCharactersStore } from "../stores/characters";

const props = defineProps<{ modelValue: boolean }>();
const emit = defineEmits<{ "update:modelValue": [value: boolean] }>();
const store = useCharactersStore();
const router = useRouter();

const name = ref("");
const accountId = ref<number | null>(null);
const busy = ref(false);
const error = ref("");
const inputRef = ref<{ focus: () => void } | null>(null);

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
    const created = await store.create(name.value.trim(), accountId.value);
    close();
    void router.push("/character/" + created.id);
  } catch (caught) {
    error.value = (caught as Error).message;
  } finally {
    busy.value = false;
  }
}

watch(
  () => props.modelValue,
  (open) => {
    if (!open) return;
    // 侧栏已经筛着某个账号就顺着它，省得再选一次
    accountId.value = typeof store.account === "number" ? store.account : null;
    void nextTick(() => inputRef.value?.focus());
  },
  { flush: "post" },
);
</script>

<template>
  <el-dialog
    v-if="modelValue"
    :model-value="modelValue"
    title="添加角色"
    width="404"
    append-to-body
    @update:model-value="emit('update:modelValue', $event)"
  >
    <p class="dsub">只填名字。目标线、主词条、期望词条去「角色配置」里设。</p>
    <el-form label-width="56px" @submit.prevent>
      <el-form-item label="角色名">
        <el-input
          ref="inputRef"
          v-model="name"
          maxlength="20"
          placeholder="角色名"
          @keyup.enter="submit"
        />
      </el-form-item>
      <el-form-item v-if="store.accounts.length > 0" label="账号">
        <el-select v-model="accountId" clearable placeholder="未归属账号">
          <el-option
            v-for="account in store.accounts"
            :key="account.id"
            :label="account.name + ' · ' + account.uid"
            :value="account.id"
          />
        </el-select>
      </el-form-item>
    </el-form>
    <p v-if="error" class="dlg-error">{{ error }}</p>
    <template #footer>
      <el-button @click="close">取消</el-button>
      <el-button type="primary" :loading="busy" :disabled="!canSubmit" @click="submit">
        创建
      </el-button>
    </template>
  </el-dialog>
</template>

<style scoped>
.dsub {
  font-size: 12.5px;
  color: var(--ink3);
  margin-bottom: 18px;
}
.dlg-error {
  margin-top: 10px;
  font-size: 12px;
  color: var(--danger);
}
</style>
