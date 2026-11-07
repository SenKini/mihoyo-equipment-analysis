import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";

import type { Detail, GamePayload } from "../api/types";

vi.mock("../api/games", () => ({ gamesApi: { get: vi.fn() } }));
vi.mock("../api/gear", () => ({
  gearApi: { preview: vi.fn(), save: vi.fn(), remove: vi.fn() },
}));

import { gearApi } from "../api/gear";
import { useEntryStore } from "./entry";

const detail = {
  character: { id: 1, name: "胡桃", game: "genshin" },
  analysis: {
    slots: [
      { slot_id: "flower", label: "生之花", main_stat_id: "hp_flat" },
      { slot_id: "plume", label: "死之羽", main_stat_id: null },
    ],
  },
  gear: [],
} as unknown as Detail;

const gameData = {
  game: "genshin",
  slots: [
    { id: "flower", main_stats: [{ id: "hp_flat" }] },
    { id: "plume", main_stats: [{ id: "atk_flat" }] },
  ],
} as unknown as GamePayload;

describe("entry store", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    vi.mocked(gearApi.save).mockReset();
    vi.mocked(gearApi.preview).mockReset();
  });

  it("上一次保存成功后，这一次失败不能被当成保存成功", async () => {
    const store = useEntryStore();
    store.detail = detail;
    store.gameData = gameData;
    store.selectSlot("flower");
    vi.mocked(gearApi.save).mockResolvedValueOnce({ gear: { slot_id: "flower" } } as never);
    await store.save();
    expect(store.saved).toBe(true);
    vi.mocked(gearApi.save).mockRejectedValueOnce(new Error("副词条不能和主词条相同"));
    await store.save();
    expect(store.saved).toBe(false);
  });

  it("下一件空白时继承副词条，但跳过它的主词条", () => {
    const store = useEntryStore();
    store.detail = detail;
    store.gameData = gameData;
    store.selectSlot("flower");
    store.setCarry(["crit_rate", "atk_flat"]);
    store.selectSlot("plume");
    expect(store.substats).toEqual([{ id: "crit_rate", raw: "" }]);
    expect(store.carry).toEqual([]);
  });

  it("下一件已录入时不覆盖它的词条", () => {
    const store = useEntryStore();
    store.detail = {
      ...detail,
      gear: [{ slot_id: "plume", main_stat_id: "atk_flat", set_code: "A", substats: [] }],
    } as unknown as Detail;
    store.gameData = gameData;
    store.setCarry(["crit_rate"]);
    store.selectSlot("plume");
    expect(store.substats).toEqual([]);
    expect(store.carry).toEqual([]);
  });
});

describe("entry store exact rolls", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  it("导入的精确档数会跟着保存；手动改显示值后不再用它", () => {
    const store = useEntryStore();
    store.detail = {
      ...detail,
      gear: [
        {
          slot_id: "flower",
          main_stat_id: "hp_flat",
          set_code: "A",
          substats: [{ id: "crit_rate", value: 6.6, rolls: 5 }],
        },
      ],
    } as unknown as Detail;
    store.gameData = gameData;
    store.selectSlot("flower");
    expect(store.payload().substats[0]).toEqual({ id: "crit_rate", value: 6.6, rolls: 5 });
    store.setRowValue(0, "6.6");
    expect(store.payload().substats[0]).toEqual({ id: "crit_rate", value: 6.6 });
  });
});
