/** 装备录入、删除与读数预览。 */

import { request } from "./http";
import type { GearInput, GearRow, Preview } from "./types";

export const gearApi = {
  save: (characterId: number, slotId: string, payload: GearInput) =>
    request<{ gear: GearRow }>(`/characters/${characterId}/gear/${slotId}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    }),
  remove: (characterId: number, slotId: string) =>
    request<void>(`/characters/${characterId}/gear/${slotId}`, { method: "DELETE" }),
  preview: (characterId: number, slotId: string, payload: GearInput) =>
    request<Preview>(`/characters/${characterId}/preview?slot_id=${slotId}`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
};
