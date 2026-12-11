import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("../api/characters", () => ({ charactersApi: { list: vi.fn() } }));
vi.mock("../api/overview", () => ({ overviewApi: { get: vi.fn() } }));
vi.mock("../api/accounts", () => ({ accountsApi: { list: vi.fn() } }));

import { accountsApi } from "../api/accounts";
import { charactersApi } from "../api/characters";
import type { Character } from "../api/types";
import { overviewApi } from "../api/overview";
import { useCharactersStore } from "./characters";

function character(id: number, name: string, accountId: number | null): Character {
  return {
    id,
    name,
    game: "genshin",
    created_at: "2026-01-01T00:00:00+00:00",
    account_id: accountId,
    account_name: accountId === null ? null : "主号",
    account_uid: accountId === null ? null : "100000001",
  };
}

const roster = [character(1, "胡桃", 3), character(2, "钟离", 4), character(3, "甘雨", null)];

describe("characters store 账号筛选", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    vi.mocked(charactersApi.list).mockResolvedValue({ items: roster });
    vi.mocked(overviewApi.get).mockResolvedValue({ items: [], target_runs: 378 });
    vi.mocked(accountsApi.list).mockResolvedValue({
      items: [
        {
          id: 3,
          game: "genshin",
          name: "主号",
          uid: "100000001",
          created_at: "2026-01-01T00:00:00+00:00",
          character_count: 1,
        },
        {
          id: 4,
          game: "genshin",
          name: "小号",
          uid: "100000002",
          created_at: "2026-01-01T00:00:00+00:00",
          character_count: 1,
        },
      ],
    });
  });

  it("全部账号列出所有角色，并把筛选传给概览", async () => {
    const store = useCharactersStore();
    await store.load();
    expect(store.visible.map((row) => row.name)).toEqual(["胡桃", "钟离", "甘雨"]);
    expect(overviewApi.get).toHaveBeenCalledWith("genshin", "all");
  });

  it("选账号只列这个账号的角色", async () => {
    const store = useCharactersStore();
    await store.load();
    await store.setAccount(4);
    expect(store.visible.map((row) => row.name)).toEqual(["钟离"]);
    expect(overviewApi.get).toHaveBeenLastCalledWith("genshin", 4);
  });

  it("未归属只列还没挂账号的角色", async () => {
    const store = useCharactersStore();
    await store.load();
    await store.setAccount("none");
    expect(store.visible.map((row) => row.name)).toEqual(["甘雨"]);
  });

  it("导入页能关联的列表包含未归属的", async () => {
    const store = useCharactersStore();
    await store.load();
    expect(store.bindable(4).map((row) => row.name)).toEqual(["钟离", "甘雨"]);
    expect(store.bindable(null).map((row) => row.name)).toEqual(["胡桃", "钟离", "甘雨"]);
  });

  it("切游戏回到全部账号", async () => {
    const store = useCharactersStore();
    await store.load();
    await store.setAccount(3);
    vi.mocked(charactersApi.list).mockResolvedValue({ items: [] });
    await store.setGame("hsr");
    expect(store.account).toBe("all");
    expect(overviewApi.get).toHaveBeenLastCalledWith("hsr", "all");
  });
});
