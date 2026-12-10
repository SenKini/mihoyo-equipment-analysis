/** 导入页的纯展示规则：谁覆盖谁、词条数怎么写、勾选汇总。 */

import type { Character, ShowcaseItem } from "../api/types";

/** 导入页的一行：后端给的状态之外，允许用户改名字、改关联。 */
export interface ImportRow extends ShowcaseItem {
  pick: number | null;
}

interface Target {
  id: number;
  name: string;
}

interface ImportTally {
  selected: number;
  create: number;
  overwrite: number;
}

/** 接口不给角色名时的占位名，也是这一行没起名字时落库的名字。 */
export function autoName(externalId: string): string {
  return `展柜角色 ${externalId}`;
}

export function rowName(row: ImportRow): string {
  return row.name.trim() || autoName(row.external_id);
}

function uniqueByName(name: string, characters: Character[]): Target | null {
  const text = name.trim();
  if (!text) return null;
  const hits = characters.filter((row) => row.name === text);
  return hits.length === 1 ? { id: hits[0].id, name: hits[0].name } : null;
}

function picked(id: number, row: ImportRow, characters: Character[]): Target | null {
  const hit = characters.find((item) => item.id === id);
  if (hit) return { id: hit.id, name: hit.name };
  if (id === row.character_id && row.matched_name) return { id, name: row.matched_name };
  return null;
}

/** 这一行会覆盖哪个已有角色；null 表示新建。点名的人优先，其次才是同名。 */
export function targetOf(row: ImportRow, characters: Character[]): Target | null {
  if (row.pick !== null) return picked(row.pick, row, characters);
  return uniqueByName(row.name, characters);
}

export function rollsText(row: ImportRow, bound: boolean): string {
  if (row.current_total === null || row.import_total === null) return bound ? "—" : "待配置";
  if (row.current_total === row.import_total) return `${row.import_total} 条`;
  return `${row.current_total} → ${row.import_total} 条`;
}

export function shelfCodes(item: ShowcaseItem): string[] {
  return item.pieces.map((piece) => piece.set_code);
}

export function tally(
  rows: ImportRow[],
  selected: ImportRow[],
  characters: Character[],
): ImportTally {
  const chosen = rows.filter((row) => selected.includes(row));
  const overwrite = chosen.filter((row) => targetOf(row, characters) !== null).length;
  return { selected: chosen.length, create: chosen.length - overwrite, overwrite };
}
