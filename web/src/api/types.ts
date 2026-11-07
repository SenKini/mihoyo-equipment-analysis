/** 后端接口的响应形状：前端只做展示，不重算任何公式。 */

export type GameId = "genshin" | "hsr" | "zzz";

export interface Character {
  id: number;
  name: string;
  game: GameId;
  created_at: string;
}

export interface ListResponse<T> {
  items: T[];
}

export interface MainStat {
  id: string;
  label: string;
}

export interface GameSlot {
  id: string;
  label: string;
  set_role: string;
  set_group: string;
  main_stats: MainStat[];
}

export interface GamePayload {
  game: GameId;
  label: string;
  slot_p: number;
  stamina: number;
  max_rolls: number;
  slots: GameSlot[];
  substats: MainStat[];
}

export interface Reading {
  id: string;
  label: string;
  value: number;
  rolls: number;
  exact: boolean;
  candidates: number[];
  nearest: number | null;
  guessed: boolean;
  counted: boolean;
}

export interface SlotAnalysis {
  slot_id: string;
  label: string;
  set_role: string;
  set_code: string | null;
  gear_set_code?: string | null;
  main_stat_id: string;
  main_label: string;
  current: number | null;
  score: number | null;
  substats: Reading[];
  target_rolls: number;
  p_set: number | null;
  p_slot: number | null;
  p_main: number | null;
  p_sub: number | null;
  p_hit: number | null;
  runs: number | null;
  stamina: number | null;
}

export interface Cheapest {
  slot_id: string;
  label: string;
  main_label: string;
  runs: number | null;
  stamina: number | null;
  p_hit: number | null;
}

export interface Analysis {
  target_rolls: number;
  target_runs: number;
  target_quantile: number;
  total_rolls: number;
  gap: number;
  filled_slots: number;
  slot_count: number;
  score: number;
  counted: string[];
  mains: Record<string, string>;
  sets: Record<string, string>;
  cheapest: Cheapest | null;
  slots: SlotAnalysis[];
}

export interface GearSubstat {
  id: string;
  value: number;
  rolls?: number;
}

export interface GearRow {
  slot_id: string;
  set_code: string;
  main_stat_id: string;
  substats: GearSubstat[];
  updated_at: string;
}

export interface CharacterConfig {
  mains: Record<string, string>;
  counted: string[];
  sets: Record<string, string>;
}

export interface Detail {
  character: Character;
  game: { game: GameId; label: string };
  gear: GearRow[];
  config: CharacterConfig | null;
  analysis: Analysis;
}

export interface OverviewRow {
  id: number;
  name: string;
  total_rolls: number;
  target_rolls: number;
  gap: number;
  filled_slots: number;
  slot_count: number;
  cheapest: Cheapest | null;
}

export interface OverviewResponse {
  items: OverviewRow[];
  target_runs: number;
}

export interface Preview {
  slot_id: string;
  counted: string[];
  total: number;
  score: number;
  substats: Reading[];
  existing_total: number | null;
  delta: number | null;
  has_existing: boolean;
}

export interface Settings {
  target_days: number;
  daily_stamina: number;
}

export interface GearInput {
  set_code: string;
  main_stat_id: string;
  substats: GearSubstat[];
}
export interface ImportPiece {
  slot_id: string;
  set_code: string;
  main_stat_id: string;
  substats: GearSubstat[];
}

export interface ShowcasePiece extends ImportPiece {
  set_id: string;
}

export interface ShowcaseItem {
  external_id: string;
  name: string;
  level: number;
  status: "new" | "overwrite";
  current_total: number | null;
  import_total: number | null;
  piece_count: number;
  pieces: ShowcasePiece[];
  skipped: { slot_id: string; reason: string }[];
}

export interface ShowcasePreview {
  game: GameId;
  uid: string;
  items: ShowcaseItem[];
}

export interface ImportRequest {
  game: GameId;
  uid: string;
  characters: { external_id: string; name: string; pieces: ImportPiece[] }[];
}

export interface ImportedCharacter {
  id: number;
  name: string;
  status: "new" | "overwrite";
  piece_count: number;
}

export interface ImportResult {
  characters: ImportedCharacter[];
  piece_count: number;
}
