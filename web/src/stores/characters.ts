/** 角色列表 + 账号 + 概览 + 单个角色详情：跨页面共用的读数都从这里来。 */

import { defineStore } from "pinia";

import { accountsApi } from "../api/accounts";
import { charactersApi } from "../api/characters";
import { overviewApi } from "../api/overview";
import type { Account, AccountFilter, Character, Detail, GameId, OverviewRow } from "../api/types";

interface State {
  items: Character[];
  accounts: Account[];
  account: AccountFilter;
  overview: OverviewRow[];
  game: GameId;
  loading: boolean;
  error: string;
  detail: Detail | null;
  detailLoading: boolean;
  detailError: string;
}

function inAccount(row: Character, account: AccountFilter): boolean {
  if (account === "all") return true;
  if (account === "none") return row.account_id === null;
  return row.account_id === account;
}

export const useCharactersStore = defineStore("characters", {
  state: (): State => ({
    items: [],
    accounts: [],
    account: "all",
    overview: [],
    game: "genshin",
    loading: false,
    error: "",
    detail: null,
    detailLoading: false,
    detailError: "",
  }),
  getters: {
    visible: (state): Character[] =>
      state.items.filter((item) => item.game === state.game && inAccount(item, state.account)),
    /** 导入页能关联的角色：这个账号的 + 还没归属的；没选账号就是全部。 */
    bindable:
      (state) =>
      (accountId: number | null): Character[] =>
        state.items.filter(
          (item) =>
            item.game === state.game &&
            (accountId === null || item.account_id === null || item.account_id === accountId),
        ),
    rowFor:
      (state) =>
      (id: number): OverviewRow | undefined =>
        state.overview.find((row) => row.id === id),
  },
  actions: {
    async load(): Promise<void> {
      this.loading = true;
      try {
        const [list, board, accounts] = await Promise.all([
          charactersApi.list(),
          overviewApi.get(this.game, this.account),
          accountsApi.list(this.game),
        ]);
        this.items = list.items;
        this.overview = board.items;
        this.accounts = accounts.items;
        this.error = "";
      } catch (error) {
        this.error = (error as Error).message;
      } finally {
        this.loading = false;
      }
    },
    async setGame(game: GameId): Promise<void> {
      this.game = game;
      this.account = "all";
      this.detail = null;
      await this.load();
    },
    async setAccount(account: AccountFilter): Promise<void> {
      this.account = account;
      await this.load();
    },
    async create(name: string, accountId: number | null = null): Promise<Character> {
      const created = await charactersApi.create(name, this.game, accountId);
      await this.load();
      return created;
    },
    async loadDetail(id: number): Promise<void> {
      this.detailLoading = true;
      try {
        this.detail = await charactersApi.detail(id);
        this.detailError = "";
      } catch (error) {
        this.detail = null;
        this.detailError = (error as Error).message;
      } finally {
        this.detailLoading = false;
      }
    },
  },
});
