/** 角色配置草稿：目标线、五部位主词条、期望词条清单。 */

import { defineStore } from "pinia";

import { configApi } from "../api/config";
import { gamesApi } from "../api/games";
import type { CharacterConfig, Detail, GamePayload } from "../api/types";

interface State {
  detail: Detail | null;
  gameData: GamePayload | null;
  target: number;
  mains: Record<string, string>;
  counted: string[];
  busy: boolean;
  error: string;
  saved: boolean;
}

export const useConfigStore = defineStore("config", {
  state: (): State => ({
    detail: null,
    gameData: null,
    target: 22,
    mains: {},
    counted: [],
    busy: false,
    error: "",
    saved: false,
  }),
  getters: {
    slots(state) {
      return state.detail?.analysis.slots ?? [];
    },
  },
  actions: {
    async open(detail: Detail): Promise<void> {
      this.detail = detail;
      this.gameData = await gamesApi.get(detail.character.game);
      this.target = detail.analysis.target_rolls;
      this.mains = { ...detail.analysis.mains };
      this.counted = [...detail.analysis.counted];
      this.saved = false;
      this.error = "";
    },
    setTarget(target: number): void {
      this.target = target;
    },
    setMain(slotId: string, statId: string): void {
      this.mains = { ...this.mains, [slotId]: statId };
    },
    toggleCounted(statId: string): void {
      this.counted = this.counted.includes(statId)
        ? this.counted.filter((id) => id !== statId)
        : [...this.counted, statId];
    },
    isCounted(statId: string): boolean {
      return this.counted.includes(statId);
    },
    payload(): CharacterConfig {
      return { target_rolls: this.target, mains: this.mains, counted: this.counted };
    },
    async save(): Promise<void> {
      if (!this.detail) return;
      this.busy = true;
      try {
        await configApi.save(this.detail.character.id, this.payload());
        this.saved = true;
        this.error = "";
      } catch (error) {
        this.error = (error as Error).message;
      } finally {
        this.busy = false;
      }
    },
  },
});
