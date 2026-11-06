/** 角色配置：目标线、各部位主词条、期望词条清单。 */

import { request } from "./http";
import type { CharacterConfig } from "./types";

export const configApi = {
  save: (characterId: number, payload: CharacterConfig) =>
    request<CharacterConfig>(`/characters/${characterId}/config`, {
      method: "PUT",
      body: JSON.stringify(payload),
    }),
};
