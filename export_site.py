"""Export the signals' rules and backtest results for a website (feargreedflow.com's Signal lab and GEX 1m chart).

python export_site.py --site <web root>     writes, under that folder:
  lib/nakedSignals.json       the signals shown live on the site: rules, parameters and their backtest
  scripts/fixtures/naked-signals-fixture.json
                              QQQ 5-minute candles for late 2026 with the engine's own entries, so a port of the
                              signal rules to another language can be checked against this engine

Run after run.py, verify.py, holdout.py and report.py. The site only displays these files; the Python engine
here stays the one that computes them.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

import engine as E
from run import FULL, round_of
from holdout import HOLD
from strategies import STRATEGIES

ROOT = Path(__file__).parent
# The site shows the best of each kind (the user's choice, 2026-12-10), plus rounds 8's and 7's new top-5 strategies,
# and the top 5's first two (N171, N210: Camarilla breakouts and two calm-day strangles; the user, 2026-12-20)
MIXES = ("N171", "N210")  # several option slots each: results are per slot, strangle trades have side 0
SIGNALS = [*MIXES, "N149", "N145", "N148", "N142", "N146", "N139", "N129", "N126", "N140",
           "N115", "N106", "N21", "N22", "N23", "N03", "N05", "N06"]
FIXTURE_FROM, FIXTURE_TO = "2026-10-15", "2026-11-30"   # 14+ sessions of noise-band history, then the tested ones
FIXTURE_TESTED = 10                                     # the last sessions whose entries the fixture records


def _r(x, n=2):
    return None if x is None or not np.isfinite(x) else round(float(x), n)


def signal_results() -> list[dict]:
    """The signals' backtest on the full window and the 2020-2023 hold-out, whatever the kill line says."""
    by = {s.key: s for s in STRATEGIES}
    rows = []
    for key in SIGNALS:
        s = by[key]
        res = E.run(s, start=FULL[0], end=FULL[1], keep_paths=True)
        st, yr = E.stats(res), E.yearly(res)
        hold = E.stats(E.run(s, start=HOLD[0], end=HOLD[1], keep_paths=False))
        df = E.to_frame(res)
        sp = (s.members[0] if s.members else s).spec  # a shared slot: its playbooks' window and rearm
        n = len(s.members) if key in MIXES else 1  # each member holds its own slot: R per slot
        pair = df["legs"].map(len) == 2
        rows.append(dict(slots=n,
            key=key, name=s.name, source=s.source, idea=s.idea, rules=s.rules, round=round_of(key),
            offset=sp.offset, exit_time=sp.exit_time, window=[sp.window_start, sp.window_end], rearm=sp.rearm,
            stop_atr=sp.stop_atr, trail_atr=sp.trail_atr, params={k: getattr(v, "__name__", v) for k, v in s.params.items()},
            fn=s.fn.__name__ if s.fn else ("own slots" if n > 1 else "shared slot"), net_r=_r(st["net_r"] / n, 1),
            years={str(k): _r(v / n, 1) for k, v in yr.items()},
            trades=st["trades"], win_rate=_r(st["win_rate"], 3), pf=_r(st["pf"], 2), max_dd=_r(st["max_dd"] / n, 1),
            expectancy=_r(st["expectancy"], 3), holdout_r=_r(hold["net_r"] / n, 1),
            calls_r=_r(df.loc[(df.side == 1) & ~pair, "r"].sum() / n, 1), puts_r=_r(df.loc[(df.side == -1) & ~pair, "r"].sum() / n, 1),
            strangles_r=_r(df.loc[pair, "r"].sum() / n, 1),
            avg_premium=_r(df["risk"].mean() * 100, 0)))
    return rows


def fixture() -> dict:
    """Late-2026 QQQ M5 candles (the engine's own series, overnight included) with each signal's entries."""
    d = E.load()
    a, b = np.searchsorted(d["days"], pd.Timestamp(FIXTURE_FROM)), np.searchsorted(d["days"], pd.Timestamp(FIXTURE_TO), "right")
    days = d["days"][a:b]
    t0 = pd.Timestamp(FIXTURE_FROM).value // 60_000_000_000 - 3 * 1440      # three days of warm-up before
    t1 = pd.Timestamp(FIXTURE_TO).value // 60_000_000_000 + 1440
    sel = (d["e5"] >= t0) & (d["e5"] <= t1)
    candles = [[int(t), _r(o, 4), _r(h, 4), _r(l, 4), _r(c, 4)]
               for t, o, h, l, c in zip(d["e5"][sel], d["o5"][sel], d["h5"][sel], d["l5"][sel], d["c5"][sel])]
    v = pd.Series(d["vol"])
    calm = (v < v.rolling(60).median().shift(1)).values  # timed_entry's calm_days=60: VXN below its prior 60-session median
    sessions = [dict(date=str(day.date()), open=_r(d["O"][a + j], 4), prev_close=_r(d["P"][a + j], 4),
                     vol=_r(d["vol"][a + j], 6), tradable=bool(d["tradable"][a + j]), calm=bool(calm[a + j]))
                for j, day in enumerate(days)]
    tested = [s["date"] for s in sessions][-FIXTURE_TESTED:]
    by = {s.key: s for s in STRATEGIES}
    entries = {}
    for key in SIGNALS:
        res = E.run(by[key], start=tested[0], end=tested[-1], keep_paths=False)
        entries[key] = [dict(date=pd.Timestamp(t["entry_t"] * 60_000_000_000).strftime("%Y-%m-%d"),
                             time=pd.Timestamp(t["entry_t"] * 60_000_000_000).strftime("%H:%M"),
                             exit=pd.Timestamp(t["exit_t"] * 60_000_000_000).strftime("%H:%M"),
                             side=0 if len(t["legs"]) == 2 else int(t["side"]), reason=t["reason"]) for t in res["trades"]]
    prof = json.loads(E.PROFILE_FILE.read_text())
    return dict(note="Candle times are New York minutes since 1970-01-01 at each M5 candle's close (the engine's e5).",
                candles=candles, sessions=sessions, tested=tested, entries=entries,
                vol_profile=dict(intraday_share=prof["intraday_share"], remaining=prof["remaining"]))


def main(site: Path) -> None:
    (site / "lib").mkdir(exist_ok=True)
    rows = signal_results()
    (site / "lib" / "nakedSignals.json").write_text(json.dumps(dict(
        source="github.com/Darthh/NakedOptionsBacktests", window=list(FULL), holdout=list(HOLD),
        vol_profile=fixture_profile(), signals=rows), indent=1))
    fx = site / "scripts" / "fixtures"
    fx.mkdir(parents=True, exist_ok=True)
    (fx / "naked-signals-fixture.json").write_text(json.dumps(fixture(), separators=(",", ":")))
    print("signals: " + ", ".join(f"{r['key']} {r['net_r']:+.1f}R" for r in rows))


def fixture_profile() -> dict:
    """The variance clock the z-score signal needs: the share of a day's variance left at each minute after 09:30."""
    prof = json.loads(E.PROFILE_FILE.read_text())
    return dict(intraday_share=prof["intraday_share"], remaining=[round(x, 6) for x in prof["remaining"]])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--site", type=Path, required=True, help="the website's repository folder")
    main(p.parse_args().site)
