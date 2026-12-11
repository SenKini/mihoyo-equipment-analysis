<script setup lang="ts">
import { ElMessageBox } from "element-plus";
import { computed, ref, watch } from "vue";

import { accountsApi } from "../api/accounts";
import { gamesApi } from "../api/games";
import type { Account, GameId } from "../api/types";
import { useCharactersStore } from "../stores/characters";

const store = useCharactersStore();

const labels: Record<GameId, string> = {
  genshin: "原神",
  hsr: "星穹铁道",
  zzz: "绝区零",
};

const name = ref("");
const uid = ref("");
const uidLength = ref(9);
const busy = ref(false);
const error = ref("");
const notice = ref("");

const gameLabel = computed(() => labels[store.game]);
const uidValid = computed(
  () => new RegExp("^\\d{" + uidLength.value + "}$").test(uid.value.trim()),
);
const canAdd = computed(() => name.value.trim().length > 0 && uidValid.value && !busy.value);

watch(
  () => store.game,
  (game) => {
    reset();
    void loadUidLength(game);
  },
  { immediate: true },
);

function reset(): void {
  name.value = "";
  uid.value = "";
  error.value = "";
  notice.value = "";
}

async function loadUidLength(game: GameId): Promise<void> {
  try {
    uidLength.value = (await gamesApi.get(game)).uid_length;
  } catch {
    // 读不到就沿用上一次的位数：后端新增账号时还会再校验一次
  }
}

async function add(): Promise<void> {
  if (!canAdd.value) return;
  busy.value = true;
  try {
    await accountsApi.create(store.game, name.value.trim(), uid.value.trim());
    name.value = "";
    uid.value = "";
    error.value = "";
    notice.value = "已新增账号";
    await store.load();
  } catch (caught) {
    error.value = (caught as Error).message;
  } finally {
    busy.value = false;
  }
}

async function rename(account: Account): Promise<void> {
  try {
    const { value } = await ElMessageBox.prompt("账号名只是标签，随时可改。", "改名", {
      inputValue: account.name,
      inputPattern: /\S+/,
      inputErrorMessage: "名字不能为空",
      confirmButtonText: "保存",
      cancelButtonText: "取消",
    });
    await accountsApi.rename(account.id, value.trim());
    error.value = "";
    notice.value = "已改名";
    await store.load();
  } catch (caught) {
    if (caught === "cancel" || caught === "close") return;
    error.value = (caught as Error).message;
  }
}

async function remove(account: Account): Promise<void> {
  try {
    await accountsApi.remove(account.id);
    error.value = "";
    notice.value = "已删除账号，角色留成未归属";
    if (store.account === account.id) {
      await store.setAccount("all");
    } else {
      await store.load();
    }
  } catch (caught) {
    error.value = (caught as Error).message;
  }
}

function plainRow(): string {
  return "plain";
}
</script>

<template>
  <h1 class="lede">一个游戏，<em>几个号分开记</em></h1>
  <p class="sub">
    账号靠 UID 区分，名字只是标签；导入页选账号就能直接读它的展柜，不用再抄一遍 UID。
  </p>

  <el-alert
    v-if="error"
    :title="error"
    type="error"
    :closable="false"
    show-icon
    class="page-alert"
  />
  <el-alert
    v-else-if="notice"
    :title="notice"
    type="success"
    :closable="false"
    show-icon
    class="page-alert"
  />

  <div class="block">
    <div class="rulehead">
      <h2>新增账号</h2>
      <span class="meta">{{ gameLabel }} · UID {{ uidLength }} 位</span>
    </div>
    <div class="addrow">
      <el-input
        v-model="name"
        class="inp-name"
        maxlength="20"
        placeholder="名字，例如 主号"
        @keyup.enter="add"
      />
      <el-input
        v-model="uid"
        class="inp-uid"
        :maxlength="uidLength"
        :placeholder="uidLength + ' 位 UID'"
        @keyup.enter="add"
      />
      <el-button type="primary" :loading="busy" :disabled="!canAdd" @click="add">添加</el-button>
    </div>
    <p class="hint">UID 就是游戏里的那串数字：{{ gameLabel }} 是 {{ uidLength }} 位，位数不对会拦下来。</p>
  </div>

  <div class="block">
    <div class="rulehead">
      <h2>已记账号</h2>
      <span class="meta">删账号不会删角色</span>
    </div>

    <el-table
      v-if="store.accounts.length"
      :data="store.accounts"
      :row-class-name="plainRow"
    >
      <el-table-column label="名称" min-width="160">
        <template #default="{ row }">
          <b class="acct-name">{{ row.name }}</b>
        </template>
      </el-table-column>
      <el-table-column label="UID" width="140">
        <template #default="{ row }">
          <span class="mono">{{ row.uid }}</span>
        </template>
      </el-table-column>
      <el-table-column label="角色" width="90" align="right">
        <template #default="{ row }">
          <span class="mono">{{ row.character_count }}</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="170" align="right">
        <template #default="{ row }">
          <el-button link @click="rename(row)">改名</el-button>
          <el-popconfirm
            :title="`删掉「${row.name}」？${row.character_count} 个角色会变成未归属，装备不会删。`"
            confirm-button-text="确认删除"
            cancel-button-text="取消"
            width="260"
            @confirm="remove(row)"
          >
            <template #reference>
              <el-button link type="danger">删除</el-button>
            </template>
          </el-popconfirm>
        </template>
      </el-table-column>
    </el-table>
    <p v-else class="muted empty">
      这个游戏还没有账号。加一个之后，角色就能按账号分开看，导入也能直接选它。
    </p>
  </div>

  <div class="note">
    <h3>账号怎么用</h3>
    <div class="body">
      <p><b>分开看</b>：侧栏选「全部账号」时按账号写角色来源，选某个账号就只列它的角色。</p>
      <p><b>快捷导入</b>：导入页选账号会自动填好 UID 并读展柜，导入的角色挂在这个账号下。</p>
      <p><b>未归属</b>：老角色和手填 UID 导入的角色没有账号，可以在角色配置里补上。</p>
    </div>
  </div>

  <p class="foot">账号只存在本机 data/ledger.db；UID 只用于读公开展柜，不登录、不上传。</p>
</template>

<style scoped>
.page-alert {
  margin-top: 18px;
}
.addrow {
  display: flex;
  gap: 12px;
  align-items: center;
  margin-top: 18px;
}
.inp-name {
  width: 200px;
}
.inp-uid {
  width: 180px;
}
.hint {
  margin-top: 10px;
  font-size: 11.5px;
  color: var(--ink3);
}
.acct-name {
  font-size: 15px;
  font-weight: 600;
}
.empty {
  margin-top: 16px;
}
</style>
