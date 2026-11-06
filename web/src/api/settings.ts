/** 全局设置：体力口径与默认目标线。 */

import { request } from "./http";
import type { Settings } from "./types";

export const settingsApi = {
  get: () => request<Settings>("/settings"),
  save: (payload: Settings) =>
    request<Settings>("/settings", { method: "PUT", body: JSON.stringify(payload) }),
};
