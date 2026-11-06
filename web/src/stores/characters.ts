/** 角色列表 + 概览 + 单个角色详情：跨页面共用的读数都从这里来。 */

import { defineStore } from "pinia";

import { charactersApi } from "../api/characters";
import { overviewApi } from "../api/overview";
import type { Character, Detail, GameId, OverviewRow } from "../api/types";

interface State {
  items: Character[];
  overview: OverviewRow[];
  defaultTarget: number;
  game: GameId;
  loading: boolean;
  error: string;
  detail: Detail | null;
  detailLoading: boolean;
  detailError: string;
}

export const useCharactersStore = defineStore("characters", {
  state: (): State => ({
    items: [],
    overview: [],
    defaultTarget: 22,
    game: "genshin",
    loading: false,
    error: "",
    detail: null,
    detailLoading: false,
    detailError: "",
  }),
  getters: {
    visible: (state): Character[] => state.items.filter((item) => item.game === state.game),
    rowFor:
      (state) =>
      (id: number): OverviewRow | undefined =>
        state.overview.find((row) => row.id === id),
  },
  actions: {
    async load(): Promise<void> {
      this.loading = true;
      try {
        const [list, board] = await Promise.all([charactersApi.list(), overviewApi.get(this.game)]);
        this.items = list.items;
        this.overview = board.items;
        this.defaultTarget = board.default_target;
        this.error = "";
      } catch (error) {
        this.error = (error as Error).message;
      } finally {
        this.loading = false;
      }
    },
    async setGame(game: GameId): Promise<void> {
      this.game = game;
      this.detail = null;
      await this.load();
    },
    async create(name: string): Promise<Character> {
      const created = await charactersApi.create(name, this.game);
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
