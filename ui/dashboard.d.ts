// Fields used by the dashboard from report.py and app.py.
export type Year = '2020' | '2021' | '2022' | '2023' | '2024' | '2025' | '2026';
export type PeriodKey = Year | '2020-2023' | '2024-2025' | 'full';

export interface Stats {
  trades: number;
  net_r: number;
  pf: number;
  win_rate: number;
  avg_win: number;
  avg_loss: number;
  expectancy: number;
  avg_value: number;
  worst: number;
  best: number;
  max_dd: number;
  max_open: number;
}

export interface Trade {
  entry: string;
  exit: string;
  side: number;
  option: string;
  spot: number;
  spot_exit: number;
  vol: number;
  value: number;
  exit_value: number;
  risk: number;
  r: number;
  reason: string;
  book: string;
}

interface VerifyStats {
  net_r: number;
  slot_r: number;
  trades: number;
  pf: number;
  max_dd: number;
  max_open: number;
  '2020': number;
  '2021': number;
  '2022': number;
  '2023': number;
  '2024': number;
  '2025': number;
  '2026': number;
}

interface StressRow extends VerifyStats {
  family: string;
  label: string;
}

interface VerifyPeriodStats {
  net_r: number;
  slot_r: number;
  trades: number;
  pf: number;
  max_dd: number;
  win_rate: number;
}

interface Fragility {
  best_5pct: number;
  without_best_5pct: number;
  without_top5: number;
  without_top20: number;
  losing_streak: { trades: number; start: string; end: string };
  longest_wait: { days: number; start: string; end: string };
  exits: Record<string, number>;
}

interface Interval {
  lo: number;
  hi: number;
  mean: number;
  weeks: number;
}

export interface Verify {
  key: string;
  slots: number;
  base: VerifyStats;
  periods: Record<'2020-2023' | '2024-2025' | '2026' | 'full', VerifyPeriodStats>;
  by_side: Record<'calls' | 'puts', Record<Year, number>>;
  fragility: Fragility;
  stress: StressRow[];
  random: { n: number; at_or_above: number; median: number; p5: number; p95: number; best: number; values: number[] };
  bootstrap: { full: Interval; early: Interval; late: Interval };
  deflated_sharpe: Record<string, number>;
}

export interface Strategy {
  key: string;
  name: string;
  short: string;
  idea: string;
  rules: string;
  source: string;
  positions: number;
  offset: number;
  exit_time: string;
  periods: Record<PeriodKey, Stats>;
  yearly: Record<Year, number>;
  trades: Trade[];
  verify: Verify | null;
}

export interface BoardRow {
  key: string;
  name: string;
  kind: string;
  source: string;
  idea: string;
  rules: string;
  status: string;
  year1: Stats;
  full: Stats | null;
  yearly: Partial<Record<'2024' | '2025' | '2026', number>> | null;
  year1_slot: number;
  full_slot: number | null;
  round: number;
  score: [number, number] | null;
}

interface OffsetStats {
  n: number;
  real_r: number;
  model_r: number;
  model_over_real: number;
}

interface Realcheck {
  sessions: number;
  first: string;
  last: string;
  by_offset: Record<string, OffsetStats>;
  at_10: Record<string, OffsetStats>;
}

export type SearchRow = {
  tag: string;
  note: string;
  net_r: number;
  pf: number;
  trades: number;
} & Partial<Record<Year, number>>;

export interface Results {
  meta: {
    generated: string;
    goal_r: number | null;
    kill_r: number;
    tried: number;
    top: string[];
    round1: number;
    round2: number;
    round3: number;
    round4: number;
    round5: number;
    round6: number;
    round7: number;
    round8: number;
    rounds: number[];
    trials: number;
    searched: number;
    data_from: string;
    data_to: string;
    sessions_not_traded: string[];
    defaults: { half_spread: number; fee: number };
  };
  board: BoardRow[];
  top5: Array<{ key: string; name: string; checks: number; total_checks?: number; slots: number; r: number; unseen_weeks_r?: number; hold_r?: number }>;
  strategies: Strategy[];
  realcheck: Realcheck | null;
  search: SearchRow[];
}

export interface DayTrade {
  side: 'Long' | 'Short';
  entry_t: string;
  exit_t: string;
  spot: number;
  spot_exit: number;
  option: string;
  strikes: number[];
  value: number;
  exit_value: number;
  r: number;
  reason: string;
  book: string;
}

export interface Session {
  key: string;
  date: string;
  labels: string[];
  open: (number | null)[];
  high: (number | null)[];
  low: (number | null)[];
  close: (number | null)[];
  ema: (number | null)[];
  upper: (number | null)[];
  lower: (number | null)[];
  day_open: number | null;
  vxn: number;
  trades: DayTrade[];
}
