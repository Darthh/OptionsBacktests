"""Second round: every variant tried while looking for strategies over +140R, logged in order.

results/search.jsonl is the trial count: each line is one variant (a tag run again is not counted twice). The
search sees January 2024 - November 2026 only. 2019-2023 stays unseen until the picks are fixed; holdout.py then
runs it once on them.

python search.py <batch> [...]   run batches defined below, in order
python search.py --count         how many variants have been tried
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import engine as E
import strategies as ST
from engine import Spec
from strategies import Strategy

LOG = Path(__file__).parent / "results" / "search.jsonl"
FULL = ("2024-01-01", "2026-11-30")


def S(tag, fn, spec, **params) -> Strategy:
    return Strategy(key=tag, name=tag, idea="", rules="", fn=fn, spec=spec, params=params)


def P(tag, *members, spec=Spec()) -> Strategy:
    """A portfolio: members trade side by side."""
    return Strategy(key=tag, name=tag, idea="", rules="", fn=None, spec=spec, members=members)


def logged() -> dict:
    return {json.loads(x)["tag"]: json.loads(x) for x in LOG.read_text().splitlines()} if LOG.exists() else {}


def trial(s: Strategy, note: str = "") -> dict:
    if not s.only_buys:  # the user's rule since 24 December 2026
        raise ValueError(f"{s.key} sells an option to open; only bought calls and puts are tested")
    res = E.run(s, start=FULL[0], end=FULL[1], keep_paths=False)
    st, y = E.stats(res), E.yearly(res)
    row = dict(tag=s.key, note=note, net_r=round(st["net_r"], 1), trades=st["trades"],
               pf=st["pf"] and round(st["pf"], 2), exp=st["expectancy"] and round(st["expectancy"], 3),
               **{str(k): round(v, 1) for k, v in y.items()})
    if s.key not in logged():
        LOG.parent.mkdir(exist_ok=True)
        with LOG.open("a") as f:
            f.write(json.dumps(row) + "\n")
    print(f"{s.key:10s} {row['net_r']:+7.1f}R  2024 {row.get('2024', 0):+6.1f}  2025 {row.get('2025', 0):+6.1f}  "
          f"2026 {row.get('2026', 0):+6.1f}  n={row['trades']:4d} pf={row['pf']}  {note}", flush=True)
    return row


Q = dict(offset=0.25, exit_time="15:30")  # N03/N04's option: a quarter move out, sold at 15:30
DAY = dict(window_start="10:00", window_end="15:00")
FLIP_ = ST.FLIP

BATCHES = {
    # new signal families, one or two shapes each
    "families": lambda: [
        S("Z1", ST.zscore_momentum, Spec(**DAY, **Q), every=30, z_in=1.0),
        S("Z2", ST.zscore_momentum, Spec(**DAY, **Q), every=30, z_in=0.75),
        S("Z3", ST.zscore_momentum, Spec(**DAY, **Q), every=15, z_in=1.0),
        S("IB1", ST.initial_balance, Spec(window_start="10:35", window_end="15:00", **Q), stop="mid"),
        S("IB2", ST.initial_balance, Spec(window_start="10:35", window_end="15:00", **Q), stop="none"),
        S("IB3", ST.initial_balance, Spec(window_start="10:05", window_end="15:00", **Q), ib="10:00", stop="none"),
        S("ST1", ST.supertrend, Spec(**DAY, rearm="always", **Q), period=10, mult=3.0),
        S("ST2", ST.supertrend, Spec(**DAY, rearm="always", **Q), period=10, mult=2.0),
        S("ER1", ST.trend_er_break, Spec(**DAY, rearm="once", **Q), er_min=0.3),
        S("ER2", ST.trend_er_break, Spec(**DAY, **Q), er_min=0.4, band_exit=True),
        S("LH1", ST.last_half_hour, Spec(window_start="15:30", window_end="15:31", rearm="once",
                                          exit_time="16:00")),
        S("LH2", ST.last_half_hour, Spec(window_start="15:30", window_end="15:31", rearm="once",
                                          exit_time="16:00"), need_first=False),
        S("FC1", ST.noise_breakout, Spec(window_start="10:00", window_end="15:00", **Q)),
        S("FC2", ST.noise_breakout, Spec(window_start="10:00", window_end="15:00", stop_atr=2, trail_atr=3.5, **Q)),
    ],
    # the best new families' levers: threshold, check spacing, strike, exit time
    "levers": lambda: [
        S("Z4", ST.zscore_momentum, Spec(**DAY, **Q), every=30, z_in=0.5),
        S("Z5", ST.zscore_momentum, Spec(**DAY, **Q), every=15, z_in=0.75),
        S("Z6", ST.zscore_momentum, Spec(**DAY, offset=0.5, exit_time="15:30"), every=30, z_in=0.75),
        S("Z7", ST.zscore_momentum, Spec(**DAY, offset=0.25, exit_time="15:55"), every=30, z_in=0.75),
        S("Z8", ST.zscore_momentum, Spec(**DAY, **Q), every=30, z_in=0.75, z_out=0.25),
        S("Z9", ST.zscore_momentum, Spec(**DAY, rearm="always", **Q), every=30, z_in=0.75),
        S("ST3", ST.supertrend, Spec(**DAY, rearm="always", offset=0.5, exit_time="15:30"), period=10, mult=2.0),
        S("ST4", ST.supertrend, Spec(**DAY, rearm="always", **Q), period=14, mult=1.5),
        S("IB4", ST.initial_balance, Spec(window_start="10:35", window_end="15:00", offset=0.5, exit_time="15:30"),
          stop="mid"),
        S("IB5", ST.initial_balance, Spec(window_start="10:35", window_end="15:00", **Q), stop="mid", every=30),
    ],
    # session filters on the three best new shapes, and two-playbook portfolios (S30's structure)
    "filters": lambda: [
        S("Z9t", ST.filtered, Spec(**DAY, rearm="always", **Q), base=ST.zscore_momentum, trend_sma=20,
          every=30, z_in=0.75),
        S("Z9v", ST.filtered, Spec(**DAY, rearm="always", **Q), base=ST.zscore_momentum, vxn_days=60,
          every=30, z_in=0.75),
        S("Z9e", ST.filtered, Spec(**DAY, rearm="always", **Q), base=ST.zscore_momentum, er_min=0.25,
          every=30, z_in=0.75),
        S("ST2t", ST.filtered, Spec(**DAY, rearm="always", **Q), base=ST.supertrend, trend_sma=20,
          period=10, mult=2.0),
        S("ST2e", ST.filtered, Spec(**DAY, rearm="always", **Q), base=ST.supertrend, er_min=0.25,
          period=10, mult=2.0),
        S("IB1t", ST.filtered, Spec(window_start="10:35", window_end="15:00", **Q), base=ST.initial_balance,
          trend_sma=20, stop="mid"),
        P("ZP1", S("Z9", ST.zscore_momentum, Spec(**DAY, rearm="always", **Q), every=30, z_in=0.75),
          S("B20", ST.half_hour_noise, Spec(window_start="10:30", window_end="15:01", rearm="once", **Q),
            band_exit=False, lookback=20), spec=Spec(**Q)),
        P("ZP2", S("Z9", ST.zscore_momentum, Spec(**DAY, rearm="always", **Q), every=30, z_in=0.75),
          S("IB1", ST.initial_balance, Spec(window_start="10:35", window_end="15:00", **Q), stop="mid"),
          spec=Spec(**Q)),
        P("SP1", S("ST2", ST.supertrend, Spec(**DAY, rearm="always", **Q), period=10, mult=2.0),
          S("IB1", ST.initial_balance, Spec(window_start="10:35", window_end="15:00", **Q), stop="mid"),
          spec=Spec(**Q)),
    ],
    # more families, so the picks need not share a playbook
    "families2": lambda: [
        S("PD1", ST.prior_day_break, Spec(**DAY, **Q)),
        S("PD2", ST.prior_day_break, Spec(**DAY, **Q), every=30),
        S("KC1", ST.keltner, Spec(**DAY, **Q)),
        S("KC2", ST.keltner, Spec(**DAY, **Q), mult=2.5),
        S("EC1", ST.ema_cross, Spec(**DAY, rearm="always", **Q)),
        S("EC2", ST.ema_cross, Spec(**DAY, rearm="always", **Q), every=30),
        S("OR15", ST.initial_balance, Spec(window_start="09:50", window_end="15:00", **Q), ib="09:45", stop="mid"),
        S("OR30", ST.initial_balance, Spec(window_start="10:05", window_end="15:00", **Q), ib="10:00", stop="mid"),
        S("GAO1", ST.reverse_general, Spec(**FLIP_, **Q), every=15, lookback=10, band_mult=1.25, anchor="close"),
        S("REV15", ST.reverse_general, Spec(**FLIP_, **Q), every=15, lookback=10, band_mult=1.25),
    ],
    # the same families with the entry window applied (the first runs above entered from 09:35 to 15:29)
    "windowed": lambda: [
        S("KC1w", ST.keltner, Spec(**DAY, **Q)),
        S("KC2w", ST.keltner, Spec(**DAY, **Q), mult=2.5),
        S("PD1w", ST.prior_day_break, Spec(**DAY, **Q)),
        S("EC1w", ST.ema_cross, Spec(**DAY, rearm="always", **Q)),
        S("OR15w", ST.initial_balance, Spec(window_start="09:50", window_end="15:00", **Q), ib="09:45", stop="mid"),
        S("IB1w", ST.initial_balance, Spec(window_start="10:35", window_end="15:00", **Q), stop="mid"),
    ],
    # NasdaqBacktests' five conditions with a Keltner-style exit; z-score and EMA-cross shapes
    "five": lambda: [
        S("FC3", ST.noise_breakout, Spec(**DAY, **Q), ema_exit=True),
        S("FC4", ST.noise_breakout, Spec(**DAY, rearm="always", **Q), ema_exit=True),
        S("FC5", ST.noise_breakout, Spec(**DAY, **Q), ema_exit=True, er_min=0.30),
        S("Z10", ST.zscore_momentum, Spec(**DAY, rearm="always", **Q), every=15, z_in=0.75),
        S("Z11", ST.zscore_momentum, Spec(**DAY, rearm="always", **Q), every=5, z_in=1.0),
        S("EC3", ST.ema_cross, Spec(**DAY, rearm="always", **Q), every=15),
        S("EC4", ST.ema_cross, Spec(**DAY, rearm="always", **Q), fast=5, slow=20),
    ],
    # last levers on the z-score; the five conditions looser, or paired with a trend-flip playbook
    "close": lambda: [
        S("Z12", ST.zscore_momentum, Spec(**DAY, rearm="always", **Q), every=15, z_in=0.6),
        S("Z13", ST.zscore_momentum, Spec(**DAY, rearm="always", offset=0.25, exit_time="15:45"), every=15,
          z_in=0.75),
        S("Z14", ST.zscore_momentum, Spec(**DAY, rearm="always", **Q), every=15, z_in=0.75, z_out=-0.25),
        S("FC6", ST.noise_breakout, Spec(**DAY, **Q), ema_exit=True, er_min=0.20),
        S("FC7", ST.noise_breakout, Spec(**DAY, **Q), ema_exit=True, er_min=0.30, breakout=4),
        P("FP1", S("FC5", ST.noise_breakout, Spec(**DAY, **Q), ema_exit=True, er_min=0.30),
          S("ST2", ST.supertrend, Spec(**DAY, rearm="always", **Q), period=10, mult=2.0), spec=Spec(**Q)),
        P("FP2", S("FC5", ST.noise_breakout, Spec(**DAY, **Q), ema_exit=True, er_min=0.30),
          S("EC1w", ST.ema_cross, Spec(**DAY, rearm="always", **Q)), spec=Spec(**Q)),
    ],
    # the user's follow-up: +140R with every year positive. Modify the near misses (z-score, opening range,
    # five conditions) rather than add families
    "goal": lambda: [
        S("Z15", ST.zscore_momentum, Spec(**DAY, rearm="always", **Q), every=15, z_in=0.7),
        S("Z16", ST.zscore_momentum, Spec(**DAY, rearm="always", **Q), every=10, z_in=0.75),
        S("Z17", ST.zscore_momentum, Spec(**DAY, rearm="always", **Q), every=15, z_in=0.6, er_min=0.2),
        S("Z18", ST.zscore_momentum, Spec(**DAY, rearm="always", offset=0.25, exit_time="15:45"), every=15,
          z_in=0.6),
        S("OR15b", ST.initial_balance, Spec(**DAY, **Q), ib="09:45", stop="mid"),
        S("OR15c", ST.initial_balance, Spec(**DAY, **Q), ib="09:45", stop="mid", every=15),
        S("OR15d", ST.initial_balance, Spec(window_start="09:50", window_end="15:00", **Q), ib="09:45", stop="far"),
        S("OR15t", ST.filtered, Spec(window_start="09:50", window_end="15:00", **Q), base=ST.initial_balance,
          trend_sma=20, ib="09:45", stop="mid"),
        S("OR15e", ST.filtered, Spec(window_start="09:50", window_end="15:00", **Q), base=ST.initial_balance,
          er_min=0.2, ib="09:45", stop="mid"),
        P("FP3", S("FC6", ST.noise_breakout, Spec(**DAY, **Q), ema_exit=True, er_min=0.20),
          S("N05q", ST.half_hour_noise, Spec(**DAY, **Q)), spec=Spec(**Q)),
        P("FP5", S("FC6", ST.noise_breakout, Spec(**DAY, **Q), ema_exit=True, er_min=0.20),
          S("Z9v", ST.filtered, Spec(**DAY, rearm="always", **Q), base=ST.zscore_momentum, vxn_days=60,
            every=30, z_in=0.75), spec=Spec(**Q)),
    ],
    # a z-score strategy over +140R every year without the five-condition playbook FP3 uses
    "goal2": lambda: [
        S("Z21", ST.zscore_momentum, Spec(**DAY, rearm="always", **Q), every=15, z_in=0.65),
        P("ZP3", S("Z15", ST.zscore_momentum, Spec(**DAY, rearm="always", **Q), every=15, z_in=0.7),
          S("IB1t", ST.filtered, Spec(window_start="10:35", window_end="15:00", **Q), base=ST.initial_balance,
            trend_sma=20, stop="mid"), spec=Spec(**Q)),
        P("ZP4", S("Z15", ST.zscore_momentum, Spec(**DAY, rearm="always", **Q), every=15, z_in=0.7),
          S("OR15tb", ST.filtered, Spec(**DAY, **Q), base=ST.initial_balance, trend_sma=20, ib="09:45",
            stop="mid"), spec=Spec(**Q)),
    ],
}


if __name__ == "__main__":
    if sys.argv[1:] == ["--count"]:
        print(len(logged()), "variants tried")
    for b in sys.argv[1:]:
        if b in BATCHES:
            for s in BATCHES[b]():
                trial(s, b)
