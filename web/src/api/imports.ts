/** 展柜导入：预览只读，勾选后才整组覆盖。 */

import { request } from "./http";
import type { GameId, ImportRequest, ImportResult, ShowcasePreview } from "./types";

export const importsApi = {
  preview: (game: GameId, uid: string, accountId: number | null = null) => {
    const account = accountId == null ? "" : `&account_id=${accountId}`;
    return request<ShowcasePreview>(
      `/import/showcase?game=${game}&uid=${encodeURIComponent(uid)}${account}`,
    );
  },
  write: (payload: ImportRequest) =>
    request<ImportResult>("/import", { method: "POST", body: JSON.stringify(payload) }),
};
