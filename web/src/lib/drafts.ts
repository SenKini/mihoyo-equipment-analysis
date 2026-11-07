/** 「下一件」的副词条继承：只带词条名，不带数值；跳过与下一件主词条重复的。 */

export interface DraftRow {
  id: string;
  raw: string;
}

export function carryRows(carry: string[], mainStatId: string): DraftRow[] {
  const used = new Set<string>([mainStatId]);
  const rows: DraftRow[] = [];
  for (const id of carry) {
    if (used.has(id)) continue;
    used.add(id);
    rows.push({ id, raw: "" });
  }
  return rows;
}
