import { describe, expect, it } from "vitest";

import type { ShowcaseItem } from "../api/types";
import { rollsText, shelfCodes, tally } from "./imports";

function item(over: Partial<ShowcaseItem>): ShowcaseItem {
  return {
    external_id: "1",
    name: "钟离",
    level: 90,
    status: "overwrite",
    current_total: 18,
    import_total: 25,
    piece_count: 5,
    pieces: [],
    skipped: [],
    ...over,
  };
}

describe("imports 展示规则", () => {
  it("覆盖现有显示导入前后", () => {
    expect(rollsText(item({}))).toBe("18 → 25 条");
  });

  it("条数一样时只写一个数", () => {
    expect(rollsText(item({ current_total: 22, import_total: 22 }))).toBe("22 条");
  });

  it("新建角色待配置", () => {
    expect(rollsText(item({ status: "new", current_total: null, import_total: null }))).toBe(
      "待配置",
    );
  });

  it("装备条按件取套装代号", () => {
    const codes = item({
      pieces: [
        { set_id: "a", slot_id: "flower", set_code: "A", main_stat_id: "hp_flat", substats: [] },
        { set_id: "b", slot_id: "plume", set_code: "B", main_stat_id: "atk_flat", substats: [] },
      ],
    });
    expect(shelfCodes(codes)).toEqual(["A", "B"]);
  });

  it("勾选汇总分新建与覆盖", () => {
    const rows = [item({}), item({ external_id: "2", status: "new" })];
    expect(tally(rows, [rows[0]!, rows[1]!])).toEqual({ selected: 2, create: 1, overwrite: 1 });
    expect(tally(rows, [rows[0]!])).toEqual({ selected: 1, create: 0, overwrite: 1 });
  });
});
