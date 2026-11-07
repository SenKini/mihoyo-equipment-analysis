import { describe, expect, it } from "vitest";

import { carryRows } from "./drafts";

describe("carryRows", () => {
  it("只带词条名，数值留空", () => {
    expect(carryRows(["crit_rate", "crit_dmg"], "atk_pct")).toEqual([
      { id: "crit_rate", raw: "" },
      { id: "crit_dmg", raw: "" },
    ]);
  });

  it("跳过与下一件主词条重复的那条", () => {
    expect(carryRows(["atk_pct", "crit_rate"], "atk_pct")).toEqual([{ id: "crit_rate", raw: "" }]);
  });

  it("去重且保持顺序", () => {
    expect(carryRows(["em", "em", "crit_rate"], "hp_pct").map((row) => row.id)).toEqual([
      "em",
      "crit_rate",
    ]);
  });

  it("没有可继承的就给空", () => {
    expect(carryRows([], "crit_rate")).toEqual([]);
    expect(carryRows(["crit_rate"], "crit_rate")).toEqual([]);
  });
});
