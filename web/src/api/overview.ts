/** 概览：所有角色按最便宜部位的体力升序。 */

import { request } from "./http";
import type { AccountFilter, GameId, OverviewResponse } from "./types";

export const overviewApi = {
  get: (game: GameId, account: AccountFilter = "all") =>
    request<OverviewResponse>(`/overview?game=${game}&account=${account}`),
};
