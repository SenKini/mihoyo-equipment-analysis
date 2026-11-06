/** 角色列表状态：跨页面共用，写操作后统一刷新。 */

import { defineStore } from "pinia";

import { charactersApi, type Character, type GameId } from "../api/characters";

interface State {
  items: Character[];
  game: GameId;
  loading: boolean;
  error: string;
}

export const useCharactersStore = defineStore("characters", {
  state: (): State => ({ items: [], game: "genshin", loading: false, error: "" }),
  getters: {
    visible: (state): Character[] => state.items.filter((item) => item.game === state.game),
  },
  actions: {
    async load(): Promise<void> {
      this.loading = true;
      try {
        this.items = await charactersApi.list();
        this.error = "";
      } catch (error) {
        this.error = (error as Error).message;
      } finally {
        this.loading = false;
      }
    },
    async create(name: string): Promise<void> {
      await charactersApi.create(name, this.game);
      await this.load();
    },
    setGame(game: GameId): void {
      this.game = game;
    },
  },
});
