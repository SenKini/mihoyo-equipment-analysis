/** 静态数据：部位、主词条池、副词条池。 */

import { request } from "./http";
import type { GameId, GamePayload } from "./types";

export const gamesApi = {
  get: (game: GameId) => request<GamePayload>(`/games/${game}`),
};
