/** 角色相关接口的类型化封装。 */

import { request } from "./http";

export type GameId = "genshin" | "hsr" | "zzz";

export interface Character {
  id: number;
  name: string;
  game: GameId;
  created_at: string;
}

export const charactersApi = {
  list: () => request<Character[]>("/characters"),
  create: (name: string, game: GameId) =>
    request<Character>("/characters", { method: "POST", body: JSON.stringify({ name, game }) }),
  rename: (id: number, name: string) =>
    request<Character>(`/characters/${id}`, {
      method: "PATCH",
      body: JSON.stringify({ name }),
    }),
  remove: (id: number) => request<void>(`/characters/${id}`, { method: "DELETE" }),
};
