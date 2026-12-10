<script setup lang="ts">
import type { TableInstance } from "element-plus";
import { ref } from "vue";

import type { Character } from "../api/types";
import type { ImportRow } from "../lib/imports";
import { autoName, rollsText, shelfCodes, targetOf } from "../lib/imports";
import SetMark from "./SetMark.vue";

const props = defineProps<{ rows: ImportRow[]; characters: Character[] }>();
const emit = defineEmits<{ select: [rows: ImportRow[]] }>();

const table = ref<TableInstance>();

function bound(row: ImportRow): boolean {
  return targetOf(row, props.characters) !== null;
}

function boundName(row: ImportRow): string {
  return targetOf(row, props.characters)?.name ?? autoName(row.external_id);
}

/** 已关联到别的行的角色不重复给，免得一批里两个展柜角色抢一个人。 */
function candidatesFor(row: ImportRow): Character[] {
  const taken = new Set(
    props.rows.filter((other) => other !== row && other.pick !== null).map((other) => other.pick),
  );
  return props.characters.filter((item) => item.id === row.pick || !taken.has(item.id));
}

function onPick(row: ImportRow, value: unknown): void {
  row.pick = typeof value === "number" ? value : null;
}

function selectAll(): void {
  table.value?.toggleAllSelection();
}

defineExpose({ selectAll });
</script>

<template>
  <el-table
    ref="table"
    :data="rows"
    row-key="external_id"
    @selection-change="emit('select', $event)"
  >
    <el-table-column type="selection" width="48" />
    <el-table-column label="角色" min-width="230">
      <template #default="{ row }">
        <div class="who-line">
          <b v-if="bound(row)">{{ boundName(row) }}</b>
          <el-input
            v-else
            v-model="row.name"
            size="small"
            :placeholder="autoName(row.external_id)"
          />
        </div>
        <div class="where">
          {{ row.level }} 级 · {{ row.piece_count }} 件
          <template v-if="row.skipped.length"> · 跳过 {{ row.skipped.length }} 件</template>
        </div>
        <el-select
          class="bind"
          :model-value="row.pick ?? undefined"
          size="small"
          clearable
          placeholder="关联已有角色"
          @change="onPick(row, $event)"
        >
          <el-option
            v-for="item in candidatesFor(row)"
            :key="item.id"
            :label="item.name"
            :value="item.id"
          />
        </el-select>
      </template>
    </el-table-column>
    <el-table-column label="展柜装备" min-width="190">
      <template #default="{ row }">
        <div class="shelf">
          <SetMark v-for="(code, index) in shelfCodes(row)" :key="index" :code="code" />
        </div>
      </template>
    </el-table-column>
    <el-table-column label="词条数" width="150" align="right">
      <template #default="{ row }">
        <span class="mono">{{ rollsText(row, bound(row)) }}</span>
      </template>
    </el-table-column>
    <el-table-column label="状态" width="110" align="right">
      <template #default="{ row }">
        <el-tag size="small" effect="plain" disable-transitions>
          {{ bound(row) ? "覆盖现有" : "新建角色" }}
        </el-tag>
      </template>
    </el-table-column>
  </el-table>
</template>

<style scoped>
.who-line {
  display: flex;
  align-items: center;
  gap: 8px;
}
.who-line b {
  font-size: 15px;
  font-weight: 600;
}
.who-line :deep(.el-input) {
  width: 100%;
}
.bind {
  width: 100%;
  margin-top: 6px;
}
.where {
  margin-top: 3px;
  font-size: 11.5px;
  color: var(--ink3);
}
.shelf {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}
.shelf :deep(.setmark) {
  margin-right: 0;
}
</style>
