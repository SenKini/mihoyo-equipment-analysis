/** 全局设置：体力口径和默认目标线。 */

import { defineStore } from "pinia";

import { settingsApi } from "../api/settings";
import type { Settings } from "../api/types";

interface State {
  values: Settings;
  loading: boolean;
  error: string;
  saved: boolean;
}

export const useSettingsStore = defineStore("settings", {
  state: (): State => ({
    values: { default_target: 22, daily_stamina: 180 },
    loading: false,
    error: "",
    saved: false,
  }),
  actions: {
    async load(): Promise<void> {
      this.loading = true;
      try {
        this.values = await settingsApi.get();
        this.error = "";
      } catch (error) {
        this.error = (error as Error).message;
      } finally {
        this.loading = false;
      }
    },
    async save(): Promise<void> {
      try {
        this.values = await settingsApi.save(this.values);
        this.saved = true;
        this.error = "";
      } catch (error) {
        this.saved = false;
        this.error = (error as Error).message;
      }
    },
  },
});
