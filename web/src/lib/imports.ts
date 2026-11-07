/** 导入页的纯展示规则：词条数怎么写、勾选汇总。 */

import type { ShowcaseItem } from "../api/types";

export function rollsText(item: ShowcaseItem): string {
  if (item.status === "new") return "待配置";
  if (item.current_total === null || item.import_total === null) return "—";
  if (item.current_total === item.import_total) return `${item.import_total} 条`;
  return `${item.current_total} → ${item.import_total} 条`;
}

export function shelfCodes(item: ShowcaseItem): string[] {
  return item.pieces.map((piece) => piece.set_code);
}

export interface ImportTally {
  selected: number;
  create: number;
  overwrite: number;
}

export function tally(items: ShowcaseItem[], selected: ShowcaseItem[]): ImportTally {
  const chosen = items.filter((item) => selected.includes(item));
  return {
    selected: chosen.length,
    create: chosen.filter((item) => item.status === "new").length,
    overwrite: chosen.filter((item) => item.status === "overwrite").length,
  };
}
