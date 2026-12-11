/** 账号：同一游戏下的多个 UID，导入页选账号就能直接读它的展柜。 */

import { request } from "./http";
import type { Account, GameId, ListResponse } from "./types";

export const accountsApi = {
  list: (game?: GameId) =>
    request<ListResponse<Account>>(game ? `/accounts?game=${game}` : "/accounts"),
  create: (game: GameId, name: string, uid: string) =>
    request<Account>("/accounts", {
      method: "POST",
      body: JSON.stringify({ game, name, uid }),
    }),
  rename: (id: number, name: string) =>
    request<Account>(`/accounts/${id}`, { method: "PATCH", body: JSON.stringify({ name }) }),
  remove: (id: number) => request<void>(`/accounts/${id}`, { method: "DELETE" }),
};
