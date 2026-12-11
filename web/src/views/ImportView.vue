<script setup lang="ts">
import { ElMessageBox } from "element-plus";
import { computed, nextTick, ref, watch } from "vue";
import { useRouter } from "vue-router";

import { accountsApi } from "../api/accounts";
import { gamesApi } from "../api/games";
import { ApiError } from "../api/http";
import { importsApi } from "../api/imports";
import type { Account, GameId } from "../api/types";
import ShowcaseTable from "../components/ShowcaseTable.vue";
import type { ImportRow } from "../lib/imports";
import { rowName, tally } from "../lib/imports";
import { useCharactersStore } from "../stores/characters";

const store = useCharactersStore();
const router = useRouter();

const uid = ref("");
const accountId = ref<number | null>(null);
const rows = ref<ImportRow[]>([]);
const selected = ref<ImportRow[]>([]);
const loading = ref(false);
const saving = ref(false);
const storing = ref(false);
const error = ref("");
const errorCode = ref("");
// 接口给不给名字是数据说了算：哪个游戏都可能变，不按游戏写死
const unnamed = ref(false);
// 读过一次且展柜里没有角色，区别于「还没开始读」
const readDone = ref(false);
// 上一次读到结果时的 UID：改了 UID 就不能拿旧结果去导入
const readUid = ref("");
const uidLength = ref(9);

const showcase = ref<InstanceType<typeof ShowcaseTable>>();
const matchedAccount = computed(() => accountForUid(uid.value));
// 认人只在这个 UID 对应的账号（含未归属）里挑
const bindable = computed(() => {
  const base = store.bindable(matchedAccount.value?.id ?? null);
  // 后端靠展柜来源认下的角色可能在别的账号里：也列出来，界面上的「覆盖」才不会落空
  const resolved = rows.value
    .map((row) => row.character_id)
    .filter((id): id is number => id !== null);
  const extra = store.items.filter(
    (item) =>
      item.game === store.game &&
      resolved.includes(item.id) &&
      !base.some((row) => row.id === item.id),
  );
  return extra.length ? [...base, ...extra] : base;
});
const tallyValue = computed(() => tally(rows.value, selected.value, bindable.value));
const canImport = computed(() => selected.value.length > 0 && !saving.value);
const canSaveAccount = computed(
  () =>
    matchedAccount.value === null &&
    new RegExp("^\\d{" + uidLength.value + "}$").test(uid.value.trim()),
);

const errorTitles: Record<string, string> = {
  bad_uid: "UID 打错了",
  not_found: "UID 打错了",
  maintenance: "接口在维护",
  network: "网络不通",
  bad_json: "接口返回看不懂",
  rate_limited: "请求太频繁",
};

const errorTitle = computed(() => errorTitles[errorCode.value] ?? "没读到展柜");
const emptyTitle = computed(() =>
  readDone.value ? "展柜里没有角色" : uid.value.trim() ? "点「读取」读展柜" : "先填 UID",
);

function accountForUid(value: string): Account | null {
  const text = value.trim();
  return store.accounts.find((item) => item.uid === text) ?? null;
}

function reset(): void {
  rows.value = [];
  selected.value = [];
  error.value = "";
  errorCode.value = "";
  unnamed.value = false;
  readDone.value = false;
}

async function loadUidLength(game: GameId): Promise<void> {
  try {
    uidLength.value = (await gamesApi.get(game)).uid_length;
  } catch {
    // 读不到就沿用上一次的位数：真读展柜时后端还会再校验一次
  }
}

watch(
  () => store.game,
  (game) => {
    reset();
    void loadUidLength(game);
    // 侧栏正筛着某个账号就顺着它，省得再选一次
    const preset =
      typeof store.account === "number"
        ? store.accounts.find((account) => account.id === store.account)
        : undefined;
    accountId.value = preset?.id ?? null;
    uid.value = preset?.uid ?? "";
    readUid.value = "";
  },
  { immediate: true },
);

watch(
  () => uid.value,
  (value) => {
    // 账号选择跟着 UID 走：手填已记过的 UID 也能直接挂到那个账号上
    accountId.value = accountForUid(value)?.id ?? null;
    if (readUid.value && value.trim() !== readUid.value) reset();
  },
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
  const saved = accountForUid(value);
  accountId.value = saved?.id ?? null;
  loading.value = true;
  try {
    const data = await importsApi.preview(store.game, value, saved?.id ?? null);
    readUid.value = value;
    rows.value = data.items.map((item) => ({ ...item, pick: item.character_id }));
    unnamed.value = data.items.some((item) => !item.name.trim());
    readDone.value = true;
    await nextTick();
    if (data.items.length > 0) showcase.value?.selectAll();
  } catch (caught) {
    const failure = caught as ApiError;
    errorCode.value = failure.code ?? "";
    error.value = failure.message;
  } finally {
    loading.value = false;
  }
}

function onAccount(value: number | null | undefined): void {
  accountId.value = typeof value === "number" ? value : null;
  const account = store.accounts.find((item) => item.id === accountId.value);
  if (!account) return;
  uid.value = account.uid;
  void read();
}

async function saveAccount(): Promise<void> {
  if (!canSaveAccount.value) return;
  const value = uid.value.trim();
  storing.value = true;
  try {
    const { value: name } = await ElMessageBox.prompt(
      "给这个 UID 起个名字，以后导入页选账号就能直接读它的展柜。",
      "存为账号",
      {
        inputValue: "账号 " + value,
        inputPattern: /\S+/,
        inputErrorMessage: "名字不能为空",
        confirmButtonText: "存为账号",
        cancelButtonText: "取消",
      },
    );
    const created = await accountsApi.create(store.game, name.trim(), value);
    await store.load();
    accountId.value = created.id;
    await read();
  } catch (caught) {
    if (caught === "cancel" || caught === "close") return;
    errorCode.value = "";
    error.value = (caught as Error).message;
  } finally {
    storing.value = false;
  }
}

function onSelection(value: ImportRow[]): void {
  selected.value = value;
}

async function doImport(): Promise<void> {
  if (!canImport.value) return;
  saving.value = true;
  try {
    const result = await importsApi.write({
      game: store.game,
      uid: uid.value.trim(),
      account_id: accountForUid(uid.value)?.id ?? null,
      characters: selected.value.map((row) => ({
        external_id: row.external_id,
        name: rowName(row),
        character_id: row.pick,
        pieces: row.pieces,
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
    <template v-if="store.accounts.length">
      <label for="account">账号</label>
      <el-select
        id="account"
        v-model="accountId"
        class="acct-inp"
        clearable
        placeholder="选账号自动填 UID"
        @change="onAccount"
      >
        <el-option
          v-for="account in store.accounts"
          :key="account.id"
          :label="account.name + ' · ' + account.uid"
          :value="account.id"
        />
      </el-select>
    </template>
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
    <el-button v-if="canSaveAccount" link type="primary" :loading="storing" @click="saveAccount">
      存为账号
    </el-button>
    <span class="meta">
      {{ rows.length ? `读到 ${rows.length} 个角色` : "只读公开展柜，不登录、不上传" }}
    </span>
  </div>

  <p v-if="unnamed" class="hint">
    接口没给角色名：给新角色起个名字，或从「关联已有角色」里选一个，选中的会被整组覆盖。
  </p>

  <section v-if="error" class="state" aria-live="polite">
    <h2>{{ errorTitle }}</h2>
    <p>{{ error }}</p>
    <el-button @click="reset">改 UID</el-button>
  </section>

  <section v-else-if="!rows.length" class="state">
    <h2>{{ emptyTitle }}</h2>
    <p v-if="readDone">游戏里打开「角色详情显示」再读一次；已录入的装备不受影响。</p>
    <p v-else>游戏里打开「角色详情显示」，这里才读得到展柜里的角色。</p>
    <el-button v-if="readDone" :loading="loading" @click="read">重读</el-button>
  </section>

  <section v-else class="block">
    <div class="rulehead">
      <h2>展柜里的角色</h2>
      <span class="meta">只有已装备的件，没有背包</span>
    </div>

    <ShowcaseTable
      ref="showcase"
      :rows="rows"
      :characters="bindable"
      @select="onSelection"
    />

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
      <p>
        <b>关联</b
        >：接口不给角色名时，挑一个已有角色，这次就整组覆盖它；以后再导同一个展柜角色自动认出它。
      </p>
      <p><b>待配置</b>：新导进来的角色只有装备，主词条和期望词条还没设，所以还算不出词条数。</p>
    </div>
  </section>

  <p class="foot">读取方式 Enka 公开接口 · 不登录 · 不上传</p>
</template>

<style scoped>
.uidbar {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
  margin-top: 26px;
  padding-bottom: 18px;
  border-bottom: 1px solid var(--line);
}
.uidbar label {
  font-size: 12.5px;
  color: var(--ink3);
}
.acct-inp {
  width: 220px;
}
.uid-inp {
  width: 200px;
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
