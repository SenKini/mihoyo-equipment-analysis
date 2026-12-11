import { describe, expect, it } from "vitest";

import type { Character } from "../api/types";
import type { ImportRow } from "./imports";
import { autoName, rollsText, rowName, shelfCodes, tally, targetOf } from "./imports";

const roster: Character[] = [
  {
    id: 7,
    name: "胡桃",
    game: "genshin",
    created_at: "2026-01-01T00:00:00+00:00",
    account_id: null,
    account_name: null,
    account_uid: null,
  },
  {
    id: 8,
    name: "钟离",
    game: "genshin",
    created_at: "2026-01-01T00:00:00+00:00",
    account_id: 1,
    account_name: "主号",
    account_uid: "100000001",
  },
];

function item(over: Partial<ImportRow>): ImportRow {
  return {
    external_id: "10000021",
    name: "钟离",
    level: 90,
    status: "new",
    character_id: null,
    matched_name: null,
    current_total: 18,
    import_total: 25,
    piece_count: 5,
    pieces: [],
    skipped: [],
    pick: null,
    ...over,
  };
}

describe("imports 认人", () => {
  it("同名且只有一个，就当覆盖它", () => {
    expect(targetOf(item({}), roster)).toEqual({ id: 8, name: "钟离" });
  });

  it("重名不自动认，留给用户点", () => {
    const twins = [...roster, { ...roster[1]!, id: 9 }];
    expect(targetOf(item({}), twins)).toBeNull();
  });

  it("用户点的角色优先于同名", () => {
    expect(targetOf(item({ pick: 7 }), roster)).toEqual({ id: 7, name: "胡桃" });
  });

  it("展柜不给名字时留空，不拿占位名当名字", () => {
    const row = item({ name: "", external_id: "10000021" });
    expect(targetOf(row, roster)).toBeNull();
    expect(rowName(row)).toBe("展柜角色 10000021");
  });

  it("后端认下的角色改名后仍按来源认", () => {
    const row = item({ name: "", character_id: 7, matched_name: "我的胡桃", pick: 7 });
    expect(targetOf(row, [])).toEqual({ id: 7, name: "我的胡桃" });
  });

  it("占位名就是接口没给名字时的落库名", () => {
    expect(autoName("1011")).toBe("展柜角色 1011");
  });
});

describe("imports 展示规则", () => {
  it("覆盖现有显示导入前后", () => {
    expect(rollsText(item({}), true)).toBe("18 → 25 条");
  });

  it("条数一样时只写一个数", () => {
    expect(rollsText(item({ current_total: 22, import_total: 22 }), true)).toBe("22 条");
  });

  it("新建角色待配置", () => {
    expect(rollsText(item({ current_total: null, import_total: null }), false)).toBe("待配置");
  });

  it("刚关联上的角色还没算过条数", () => {
    expect(rollsText(item({ current_total: null, import_total: null }), true)).toBe("—");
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
    const bound = item({ name: "", pick: 7 });
    const fresh = item({ external_id: "10000022", name: "" });
    const rows = [bound, fresh];
    expect(tally(rows, rows, roster)).toEqual({ selected: 2, create: 1, overwrite: 1 });
    expect(tally(rows, [fresh], roster)).toEqual({ selected: 1, create: 1, overwrite: 0 });
  });
});
