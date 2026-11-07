<script setup lang="ts">
import type { TableInstance } from "element-plus";
import { computed, nextTick, ref, watch } from "vue";
import { useRouter } from "vue-router";

import { ApiError } from "../api/http";
import { importsApi } from "../api/imports";
import type { ShowcaseItem } from "../api/types";
import SetMark from "../components/SetMark.vue";
import { rollsText, shelfCodes, tally } from "../lib/imports";
import { useCharactersStore } from "../stores/characters";

const store = useCharactersStore();
const router = useRouter();

const uid = ref("");
const rows = ref<ShowcaseItem[]>([]);
const selected = ref<ShowcaseItem[]>([]);
const loading = ref(false);
const saving = ref(false);
const error = ref("");
const errorCode = ref("");

const table = ref<TableInstance>();
const uidLength = computed(() => (store.game === "zzz" ? 8 : 9));
const tallyValue = computed(() => tally(rows.value, selected.value));
const canImport = computed(() => selected.value.length > 0 && !saving.value);

const errorTitles: Record<string, string> = {
  bad_uid: "UID 打错了",
  not_found: "UID 打错了",
  maintenance: "接口在维护",
  network: "网络不通",
  bad_json: "接口返回看不懂",
  rate_limited: "请求太频繁",
};

const errorTitle = computed(() => errorTitles[errorCode.value] ?? "没读到展柜");

function reset(): void {
  rows.value = [];
  selected.value = [];
  error.value = "";
  errorCode.value = "";
}

watch(
  () => store.game,
  () => reset(),
);

async function read(): Promise<void> {
  reset();
  const value = uid.value.trim();
  const length = uidLength.value;
  if (!new RegExp("^\\d{" + length + "}$").test(value)) {
    errorCode.value = "bad_uid";
    error.value = "UID 必须是 " + length + " 位数字。";
    return;
  }
  loading.value = true;
  try {
    const data = await importsApi.preview(store.game, value);
    rows.value = data.items;
    await nextTick();
    if (data.items.length > 0) table.value?.toggleAllSelection();
  } catch (caught) {
    const failure = caught as ApiError;
    errorCode.value = failure.code ?? "";
    error.value = failure.message;
  } finally {
    loading.value = false;
  }
}

function onSelection(value: ShowcaseItem[]): void {
  selected.value = value;
}

async function doImport(): Promise<void> {
  if (!canImport.value) return;
  saving.value = true;
  try {
    const result = await importsApi.write({
      game: store.game,
      uid: uid.value.trim(),
      characters: selected.value.map((item) => ({
        external_id: item.external_id,
        name: item.name,
        pieces: item.pieces,
      })),
    });
    await store.load();
    const first = result.characters[0];
    await router.push(first ? `/character/${first.id}` : "/");
  } catch (caught) {
    errorCode.value = "";
    error.value = (caught as Error).message;
  } finally {
    saving.value = false;
  }
}
</script>

<template>
  <h1 class="lede">照 UID 读一遍，<em>不用一件件抄</em></h1>
  <p class="sub">只读公开的角色详情，读到的还是游戏里显示的数字，档数照旧由工具反推。</p>

  <div class="uidbar">
    <label for="uid">UID</label>
    <el-input
      id="uid"
      v-model="uid"
      class="uid-inp"
      :maxlength="uidLength"
      :placeholder="uidLength + ' 位数字'"
      @keyup.enter="read"
    />
    <el-button :loading="loading" @click="read">{{ rows.length ? "重读" : "读取" }}</el-button>
    <span class="meta">
      {{ rows.length ? `读到 ${rows.length} 个角色` : "只读公开展柜，不登录、不上传" }}
    </span>
  </div>

  <p v-if="store.game !== 'hsr'" class="hint">
    这个游戏的接口不返回角色名，导进来的角色先叫「角色 数字」，可在角色配置里改名。
  </p>

  <section v-if="error" class="state" aria-live="polite">
    <h2>{{ errorTitle }}</h2>
    <p>{{ error }}</p>
    <el-button @click="reset">改 UID</el-button>
  </section>

  <section v-else-if="!rows.length" class="state">
    <h2>先填 UID</h2>
    <p>游戏里打开「角色详情显示」，这里才读得到展柜里的角色。</p>
  </section>

  <section v-else class="block">
    <div class="rulehead">
      <h2>展柜里的角色</h2>
      <span class="meta">只有已装备的件，没有背包</span>
    </div>

    <el-table ref="table" :data="rows" row-key="external_id" @selection-change="onSelection">
      <el-table-column type="selection" width="48" />
      <el-table-column label="角色" min-width="180">
        <template #default="{ row }">
          <div class="who-line">
            <b>{{ row.name }}</b>
          </div>
          <div class="where">
            {{ row.level }} 级 · {{ row.piece_count }} 件
            <template v-if="row.skipped.length"> · 跳过 {{ row.skipped.length }} 件</template>
          </div>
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
          <span class="mono">{{ rollsText(row) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="110" align="right">
        <template #default="{ row }">
          <el-tag size="small" effect="plain" disable-transitions>
            {{ row.status === "new" ? "新建角色" : "覆盖现有" }}
          </el-tag>
        </template>
      </el-table-column>
    </el-table>

    <div class="ift">
      <span class="sel">
        已选 <b>{{ tallyValue.selected }}</b> 个 · 新建 <b>{{ tallyValue.create }}</b> 个 · 覆盖
        <b>{{ tallyValue.overwrite }}</b> 个
      </span>
      <el-button type="primary" :disabled="!canImport" :loading="saving" @click="doImport">
        导入这 {{ tallyValue.selected }} 个角色
      </el-button>
    </div>
  </section>

  <section v-if="rows.length" class="note">
    <h3>名词</h3>
    <div class="body">
      <p><b>展柜</b>：游戏里公开的角色详情，只有已装备的件，没有背包。</p>
      <p><b>覆盖</b>：勾了谁就整组替换，展柜这几件直接换掉同部位的旧件，不逐件比对。</p>
      <p><b>待配置</b>：新导进来的角色只有装备，主词条和期望词条还没设，所以还算不出词条数。</p>
    </div>
  </section>

  <p class="foot">读取方式 Enka 公开接口 · 不登录 · 不上传</p>
</template>

<style scoped>
.uidbar {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-top: 26px;
  padding-bottom: 18px;
  border-bottom: 1px solid var(--line);
}
.uidbar label {
  font-size: 12.5px;
  color: var(--ink3);
}
.uid-inp {
  width: 220px;
}
.uidbar .meta {
  margin-left: auto;
  font-size: 11.5px;
  color: var(--ink3);
}
.hint {
  margin-top: 10px;
  font-size: 11.5px;
  color: var(--ink3);
}
.state {
  margin-top: 34px;
  padding: 26px 28px;
  border: 1px solid var(--line);
  background: var(--surface);
}
.state h2 {
  font-size: 17px;
  font-weight: 600;
}
.state p {
  margin: 8px 0 18px;
  color: var(--ink2);
  font-size: 13px;
}
.who-line b {
  font-size: 15px;
  font-weight: 600;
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
.ift {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 18px;
  margin-top: 18px;
}
.ift .sel {
  font-size: 12.5px;
  color: var(--ink2);
}
.ift .sel b {
  font-family: var(--num);
  font-size: 14px;
}
.foot {
  margin-top: 34px;
  padding-top: 14px;
  border-top: 1px solid var(--line-soft);
  font-size: 11.5px;
  color: var(--ink3);
}
</style>
