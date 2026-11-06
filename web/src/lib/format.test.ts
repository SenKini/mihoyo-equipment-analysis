import { describe, expect, it } from "vitest";

import { formatAmount, formatRate } from "./format";

describe("formatAmount", () => {
  it("千分位取整", () => {
    expect(formatAmount(1140)).toBe("1,140");
    expect(formatAmount(28.4)).toBe("28");
  });

  it("零与非法值显示占位符", () => {
    expect(formatAmount(0)).toBe("—");
    expect(formatAmount(Number.NaN)).toBe("—");
  });
});

describe("formatRate", () => {
  it("两位小数百分比", () => {
    expect(formatRate(0.0245)).toBe("2.45%");
  });

  it("极小概率给下界", () => {
    expect(formatRate(0.00001)).toBe("<0.01%");
  });
});
