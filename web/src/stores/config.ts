/** 角色配置草稿：五部位主词条、整体配装构成、期望词条清单。目标线由后端现算。 */

import { defineStore } from "pinia";

import { configApi } from "../api/config";
import { gamesApi } from "../api/games";
import type { CharacterConfig, Detail, GamePayload } from "../api/types";

interface State {
  detail: Detail | null;
  gameData: GamePayload | null;
  mains: Record<string, string>;
  counted: string[];
  composition: number[];
  busy: boolean;
  error: string;
  saved: boolean;
}

export const useConfigStore = defineStore("config", {
  state: (): State => ({
    detail: null,
    gameData: null,
    mains: {},
    counted: [],
    composition: [],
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
      this.mains = Object.fromEntries(
        Object.entries(detail.analysis.mains).filter(([, statId]) => statId !== ""),
      );
      this.counted = [...detail.analysis.counted];
      this.composition = [...detail.analysis.composition];
      this.saved = false;
      this.error = "";
    },
    reset(): void {
      this.detail = null;
      this.gameData = null;
      this.composition = [];
      this.error = "";
      this.saved = false;
    },
    setMain(slotId: string, statId: string): void {
      this.mains = { ...this.mains, [slotId]: statId };
      this.saved = false;
      this.error = "";
    },
    setComposition(composition: number[]): void {
      this.composition = [...composition];
      this.saved = false;
      this.error = "";
    },
    toggleCounted(statId: string): void {
      this.counted = this.counted.includes(statId)
        ? this.counted.filter((id) => id !== statId)
        : [...this.counted, statId];
      this.saved = false;
      this.error = "";
    },
    isCounted(statId: string): boolean {
      return this.counted.includes(statId);
    },
    payload(): CharacterConfig {
      const mains = Object.fromEntries(
        Object.entries(this.mains).filter(([, statId]) => statId !== ""),
      );
      return { mains, counted: this.counted, composition: this.composition };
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
