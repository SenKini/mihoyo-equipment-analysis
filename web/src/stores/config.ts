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
      this.mains = Object.fromEntries(
        Object.entries(detail.analysis.mains).filter(([, statId]) => statId !== ""),
      );
      this.counted = [...detail.analysis.counted];
      this.saved = false;
      this.error = "";
    },
    reset(): void {
      this.detail = null;
      this.gameData = null;
      this.error = "";
      this.saved = false;
    },
    setTarget(target: number): void {
      this.target = target;
      this.saved = false;
      this.error = "";
    },
    setMain(slotId: string, statId: string): void {
      this.mains = { ...this.mains, [slotId]: statId };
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
      return { target_rolls: this.target, mains, counted: this.counted };
    },
    async save(): Promise<void> {
      if (!this.detail) return;
      if (!Number.isInteger(this.target) || this.target < 1 || this.target > 60) {
        this.error = "目标线要在 1~60 条之间";
        return;
      }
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
