/** 录入页的草稿：部位、主词条、四条显示值，以及后端读出的档数。 */

import { defineStore } from "pinia";

import { gamesApi } from "../api/games";
import { gearApi } from "../api/gear";
import { carryRows } from "../lib/drafts";
import type { Detail, GamePayload, GearInput, Preview, SlotAnalysis } from "../api/types";

interface DraftRow {
  id: string;
  raw: string;
  /** 导入时接口给的精确档数；手动改过显示值就丢掉，回到反推。 */
  rolls?: number;
}

interface State {
  gameData: GamePayload | null;
  detail: Detail | null;
  slotId: string;
  mainStatId: string;
  setCode: string;
  substats: DraftRow[];
  chosen: Record<string, number>;
  preview: Preview | null;
  busy: boolean;
  error: string;
  saved: boolean;
  /** 「下一件」要继承的副词条（只有词条名），跳过去铺完草稿就清空。 */
  carry: string[];
}

const MAX_SUBSTAS = 4;

function pickMain(
  gear: { main_stat_id: string } | undefined,
  slot: SlotAnalysis | undefined,
  pool: { main_stats: { id: string }[] } | undefined,
): string {
  if (gear) return gear.main_stat_id;
  if (slot?.main_stat_id) return slot.main_stat_id;
  return pool?.main_stats[0]?.id ?? "";
}

function pickSet(
  gear: { set_code: string } | undefined,
  pool: { set_role: string } | undefined,
): string {
  if (gear) return gear.set_code;
  return pool?.set_role === "free" ? "free" : "A";
}

function readValue(raw: string): number | null {
  const text = raw.trim();
  if (text === "") return 0;
  const value = Number(text);
  if (!Number.isFinite(value) || value < 0) return null;
  return value;
}

function toDrafts(
  gear: { substats: { id: string; value: number; rolls?: number }[] } | undefined,
): DraftRow[] {
  if (!gear) return [];
  return gear.substats.map((row) => ({ id: row.id, raw: String(row.value), rolls: row.rolls }));
}

export const useEntryStore = defineStore("entry", {
  state: (): State => ({
    gameData: null,
    detail: null,
    slotId: "",
    mainStatId: "",
    setCode: "A",
    substats: [],
    chosen: {},
    preview: null,
    busy: false,
    error: "",
    saved: false,
    carry: [],
  }),
  getters: {
    slot(state): SlotAnalysis | undefined {
      return state.detail?.analysis.slots.find((row) => row.slot_id === state.slotId);
    },
    slotPool(state) {
      return state.gameData?.slots.find((row) => row.id === state.slotId);
    },
    mainOptions(state) {
      const pool = state.gameData?.slots.find((row) => row.id === state.slotId);
      return pool?.main_stats ?? state.gameData?.slots[0]?.main_stats ?? [];
    },
    rows(state) {
      return (state.preview?.substats ?? []).map((reading) => {
        const index = state.chosen[reading.id] ?? 0;
        const picked = reading.candidates[index] ?? reading.rolls;
        return { ...reading, picked, choices: reading.candidates };
      });
    },
    totalRolls(): number {
      return this.rows.reduce((sum, row) => sum + (row.counted ? row.picked : 0), 0);
    },
    delta(): number | null {
      const existing = this.preview?.existing_total;
      return existing == null ? null : this.totalRolls - existing;
    },
    canAdd(state): boolean {
      return state.substats.length < MAX_SUBSTAS;
    },
  },
  actions: {
    reset(): void {
      this.detail = null;
      this.slotId = "";
      this.mainStatId = "";
      this.substats = [];
      this.preview = null;
      this.error = "";
      this.saved = false;
      this.carry = [];
    },
    invalidValue(): boolean {
      return this.substats.some((row) => row.id !== "" && readValue(row.raw) === null);
    },
    async open(detail: Detail, slotId: string): Promise<void> {
      this.detail = detail;
      this.error = "";
      this.saved = false;
      if (this.gameData?.game !== detail.character.game) {
        this.gameData = await gamesApi.get(detail.character.game);
      }
      this.selectSlot(slotId);
    },
    selectSlot(slotId: string): void {
      const slot = this.detail?.analysis.slots.find((row) => row.slot_id === slotId);
      const pool = this.gameData?.slots.find((row) => row.id === slotId);
      const gear = this.detail?.gear.find((row) => row.slot_id === slotId);
      this.slotId = slotId;
      this.mainStatId = pickMain(gear, slot, pool);
      this.setCode = pickSet(gear, pool);
      this.substats = gear ? toDrafts(gear) : carryRows(this.carry, this.mainStatId);
      this.chosen = {};
      this.preview = null;
      this.carry = [];
    },
    setCarry(ids: string[]): void {
      this.carry = ids;
    },
    setMain(statId: string): void {
      this.mainStatId = statId;
    },
    setSet(code: string): void {
      this.setCode = code;
    },
    addRow(): void {
      if (this.substats.length >= MAX_SUBSTAS) return;
      const used = new Set([...this.substats.map((row) => row.id), this.mainStatId]);
      const next = this.gameData?.substats.find((stat) => !used.has(stat.id));
      this.substats.push({ id: next?.id ?? "", raw: "" });
    },
    removeRow(index: number): void {
      this.substats.splice(index, 1);
    },
    setRowId(index: number, id: string): void {
      this.substats[index].id = id;
      this.substats[index].rolls = undefined;
      this.chosen = {};
    },
    setRowValue(index: number, raw: string): void {
      this.substats[index].raw = raw;
      this.substats[index].rolls = undefined;
    },
    toggleReading(statId: string): void {
      const row = this.preview?.substats.find((item) => item.id === statId);
      if (!row || row.candidates.length < 2) return;
      const now = this.chosen[statId] ?? 0;
      this.chosen[statId] = (now + 1) % row.candidates.length;
    },
    payload(): GearInput {
      return {
        set_code: this.setCode,
        main_stat_id: this.mainStatId,
        substats: this.substats
          .filter((row) => row.id && row.raw.trim() !== "")
          .map((row) => ({
            id: row.id,
            value: readValue(row.raw) ?? 0,
            ...(row.rolls == null ? {} : { rolls: row.rolls }),
          })),
      };
    },
    async refreshPreview(): Promise<void> {
      if (!this.detail || !this.slotId || !this.mainStatId) return;
      if (this.invalidValue()) {
        this.preview = null;
        this.error = "显示值要填不小于 0 的数字";
        return;
      }
      try {
        this.preview = await gearApi.preview(this.detail.character.id, this.slotId, this.payload());
        this.error = "";
      } catch (error) {
        this.preview = null;
        this.error = (error as Error).message;
      }
    },
    async save(): Promise<void> {
      if (!this.detail) return;
      this.saved = false;
      if (this.invalidValue()) {
        this.error = "显示值要填不小于 0 的数字";
        return;
      }
      this.busy = true;
      try {
        await gearApi.save(this.detail.character.id, this.slotId, this.payload());
        this.saved = true;
        this.error = "";
      } catch (error) {
        this.error = (error as Error).message;
      } finally {
        this.busy = false;
      }
    },
    async removeGear(): Promise<void> {
      if (!this.detail) return;
      this.saved = false;
      this.busy = true;
      try {
        await gearApi.remove(this.detail.character.id, this.slotId);
        this.saved = true;
        this.error = "";
      } catch (error) {
        this.error = (error as Error).message;
      } finally {
        this.busy = false;
      }
    },
  },
});
