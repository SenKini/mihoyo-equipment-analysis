/** 后端接口的响应形状：前端只做展示，不重算任何公式。 */

export type GameId = "genshin" | "hsr" | "zzz";

/** 侧栏的账号筛选：全部 / 未归属 / 某个账号。 */
export type AccountFilter = "all" | "none" | number;

export interface Account {
  id: number;
  game: GameId;
  name: string;
  uid: string;
  created_at: string;
  character_count: number;
}

export interface Character {
  id: number;
  name: string;
  game: GameId;
  created_at: string;
  account_id: number | null;
  account_name: string | null;
  account_uid: string | null;
}

export interface ListResponse<T> {
  items: T[];
}

export interface MainStat {
  id: string;
  label: string;
}

interface GameSlot {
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
  uid_length: number;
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
  gear_set_code: string | null;
  main_stat_id: string;
  main_label: string;
  current: number | null;
  /** 这一件在当前期望词条下的上限：起手能落几条计入 + 强化次数，不写死 9。 */
  max_rolls: number;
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

interface Cheapest {
  slot_id: string;
  label: string;
  main_label: string;
  runs: number | null;
  stamina: number | null;
  p_hit: number | null;
}

interface Analysis {
  target_rolls: number;
  target_runs: number;
  target_confidence: number;
  total_rolls: number;
  gap: number;
  filled_slots: number;
  slot_count: number;
  score: number;
  counted: string[];
  mains: Record<string, string>;
  composition: number[];
  cheapest: Cheapest | null;
  slots: SlotAnalysis[];
}

interface GearSubstat {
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
  composition: number[];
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
  account_id: number | null;
  account_name: string | null;
  account_uid: string | null;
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
  max_rolls: number;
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
type ImportPiece = Omit<GearRow, "updated_at">;

interface ShowcasePiece extends ImportPiece {
  set_id: string;
}

export interface ShowcaseItem {
  external_id: string;
  name: string;
  level: number;
  status: "new" | "overwrite";
  character_id: number | null;
  matched_name: string | null;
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
  account_id: number | null;
  characters: {
    external_id: string;
    name: string;
    character_id: number | null;
    pieces: ImportPiece[];
  }[];
}

interface ImportedCharacter {
  id: number;
  name: string;
  status: "new" | "overwrite";
  piece_count: number;
}

export interface ImportResult {
  characters: ImportedCharacter[];
  piece_count: number;
}
