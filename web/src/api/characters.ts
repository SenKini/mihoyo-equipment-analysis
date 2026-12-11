/** 角色与角色详情。 */

import { request } from "./http";
import type { Character, Detail, GameId, ListResponse } from "./types";

export const charactersApi = {
  list: (game?: GameId) =>
    request<ListResponse<Character>>(game ? `/characters?game=${game}` : "/characters"),
  detail: (id: number) => request<Detail>(`/characters/${id}/detail`),
  create: (name: string, game: GameId, accountId: number | null = null) =>
    request<Character>("/characters", {
      method: "POST",
      body: JSON.stringify({ name, game, account_id: accountId }),
    }),
  update: (id: number, patch: { name?: string; account_id?: number | null }) =>
    request<Character>(`/characters/${id}`, {
      method: "PATCH",
      body: JSON.stringify(patch),
    }),
  rename: (id: number, name: string) => charactersApi.update(id, { name }),
  remove: (id: number) => request<void>(`/characters/${id}`, { method: "DELETE" }),
};
