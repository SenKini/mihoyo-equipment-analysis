<script setup lang="ts">
import type { Reading } from "../api/types";
import { useEntryStore } from "../stores/entry";

const store = useEntryStore();

function readingFor(index: number): Reading | null {
  const draft = store.substats[index];
  return store.preview?.substats.find((row) => row.id === draft?.id) ?? null;
}

function pickedOf(id: string): number | undefined {
  return store.rows.find((row) => row.id === id)?.picked;
}

// 下拉里不能选：这件装备的主词条（主副不重复），以及已经被别的行占用的词条
function taken(id: string, current: string): boolean {
  return id !== current && store.substats.some((item) => item.id === id);
}

function readingHint(row: Reading): string {
  if (row.exact || row.nearest == null) return "";
  return "凑不出来，最近 " + row.nearest;
}

function rowClass({ rowIndex }: { rowIndex: number }): string {
  const reading = readingFor(rowIndex);
  return reading && !reading.exact ? "flag" : "";
}
</script>

<template>
  <div class="subs">
    <el-table :data="store.substats" :row-class-name="rowClass" class="subs-table">
      <el-table-column label="副词条" width="170">
        <template #default="{ row, $index }">
          <el-select
            :model-value="row.id"
            placeholder="选择词条"
            @change="store.setRowId($index, $event as string)"
          >
            <el-option
              v-for="stat in store.gameData?.substats ?? []"
              :key="stat.id"
              :label="stat.label"
              :value="stat.id"
              :disabled="stat.id === store.mainStatId || taken(stat.id, row.id)"
            />
          </el-select>
        </template>
      </el-table-column>
      <el-table-column label="显示值" width="180">
        <template #default="{ row, $index }">
          <el-input
            :model-value="row.raw"
            class="num-input"
            inputmode="decimal"
            placeholder="游戏里显示的数字"
            @input="store.setRowValue($index, $event)"
          />
        </template>
      </el-table-column>
      <el-table-column label="词条数" min-width="150" align="right">
        <template #default="{ row, $index }">
          <template v-if="readingFor($index)">
            <el-tooltip
              v-if="(readingFor($index)?.candidates.length ?? 0) > 1"
              content="点它换一种读法"
              placement="top"
            >
              <el-button link type="primary" @click="store.toggleReading(row.id)">
                {{ pickedOf(row.id) }} 条
              </el-button>
            </el-tooltip>
            <span v-else class="mono">{{ readingFor($index)?.rolls }} 条</span>
            <div v-if="readingHint(readingFor($index) as Reading)" class="flag-text">
              {{ readingHint(readingFor($index) as Reading) }}
            </div>
          </template>
          <span v-else>—</span>
        </template>
      </el-table-column>
      <el-table-column width="70" align="right">
        <template #default="{ $index }">
          <el-button link type="danger" @click="store.removeRow($index)">删</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div class="subs-acts">
      <el-button size="small" :disabled="!store.canAdd" @click="store.addRow"> + 加一条 </el-button>
      <span class="hint">最多 4 条副词条。</span>
    </div>
  </div>
</template>

<style scoped>
.subs {
  width: 100%;
}
.subs-table {
  margin-top: 4px;
}
.subs-table :deep(.el-table__body tr.flag > td.el-table__cell) {
  background: rgba(174, 53, 39, 0.055);
}
.num-input {
  width: 100%;
}
.num-input :deep(.el-input__inner) {
  text-align: right;
  font-family: var(--num);
}
.subs-acts {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-top: 12px;
}
.hint {
  font-size: 12.5px;
  color: var(--ink3);
}
.flag-text {
  margin-top: 3px;
  font-size: 11.5px;
  color: var(--danger);
}
</style>
