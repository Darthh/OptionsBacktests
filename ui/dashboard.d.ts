// Fields the dashboard consumes from report.py and app.py.
export interface Stats {
  trades: number;
  net_r: number;
  max_open?: number;
  pf: number | null;
  win_rate: number | null;
  avg_win: number | null;
  avg_loss: number | null;
  max_dd: number;
}

export interface BoardRow {
  key: string;
  name: string;
  kind: string;
  source: string;
  status: string;
  round: number;
  year1: Stats;
  full: Stats | null;
  yearly: Record<string, number> | null;
  score: [number, number] | null;
}

interface OptionTrade {
  option: string;
  spot: number;
  spot_exit: number;
  value: number;
  exit_value: number;
  r: number;
  reason: string;
  book: string;
}

export interface Trade extends OptionTrade {
  entry: string;
  exit: string;
  side: 1 | -1;
  risk: number;
}

interface Verification {
  base: { net_r: number };
  stress: Array<{
    family: string;
    label: string;
    net_r: number;
    pf: number | null;
    max_dd: number;
    [year: number]: number;
  }>;
  random: { n: number; at_or_above: number; median: number; p5: number; p95: number; values: number[] };
  fragility: { best_5pct: number; without_best_5pct: number; without_top20: number };
  bootstrap: Record<'full' | 'early', { lo: number; hi: number; weeks: number }>;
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
  periods: Record<string, Stats>;
  yearly: Record<string, number>;
  trades: Trade[];
  verify: Verification | null;
}

interface QuoteCheck {
  n: number;
  real_r: number;
  model_r: number;
  model_over_real: number;
}

export interface Dashboard {
  meta: {
    generated: string;
    goal_r: number | null;
    kill_r: number;
    tried: number;
    trials: number;
    searched: number;
    rounds: number[];
    [round: `round${number}`]: number;
    data_from: string;
    data_to: string;
    sessions_not_traded: string[];
    defaults: { half_spread: number; fee: number };
  };
  board: BoardRow[];
  strategies: Strategy[];
  top5: Array<{ key: string; name: string; checks: number; slots: number; r: number }>;
  search: Array<{
    tag: string;
    note: string;
    net_r: number;
    trades: number;
    pf: number | null;
    [year: number]: number | undefined;
  }>;
  realcheck: {
    sessions: number;
    first: string;
    last: string;
    by_offset: Record<string, QuoteCheck>;
    at_10: Record<string, QuoteCheck>;
  } | null;
}

type Series = (number | null)[];

export interface Session {
  labels: string[];
  open: Series;
  high: Series;
  low: Series;
  close: Series;
  upper: Series;
  lower: Series;
  ema: Series;
  vxn: number | null;
  trades: Array<OptionTrade & {
    side: 'Long' | 'Short';
    entry_t: string;
    exit_t: string;
    strikes: number[];
  }>;
}
