"""Export the signals' rules and backtest results for a website (feargreedflow.com's Signal lab and GEX 1m chart).

python export_site.py --site <web root>     writes, under that folder:
  lib/nakedSignals.json       the signals shown live on the site: rules, parameters and their backtest
  scripts/fixtures/naked-signals-fixture.json
                              QQQ 5-minute candles for late 2026 with the engine's own entries, so a port of the
                              signal rules to another language can be checked against this engine

Run after run.py, verify.py, scorecard.py and recheck.py N149. The site only displays these files; the Python engine
here stays the one that computes them.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

import engine as E
import realcheck
import recheck
from run import FULL
from strategies import STRATEGIES, _rolling_fits
from verify import model, slots

# The site shows the ranking's first seven (recheck.py: checks passed before R) and N149, the best single-slot Keltner
# (the user, 2026-12-21).
TOP, ALSO = 7, ("N149",)
FIXTURE_FROM, FIXTURE_TO = "2026-09-10", "2026-10-30"   # 14+ sessions of noise-band history, then the tested ones
FIXTURE_TESTED = 20                                     # the last sessions, 8 calm and 12 stormy, whose entries it records


def _r(x, n=2):
    return None if x is None or not np.isfinite(x) else round(float(x), n)


def signals() -> list[str]:
    ranking = json.loads(recheck.OUT.read_text())["ranking"]
    assert all(k in ranking for k in ALSO), f"run python recheck.py {' '.join(ALSO)} first"
    return [*ranking[:TOP], *(k for k in ALSO if k not in ranking[:TOP])]


def signal_results(keys: list[str]) -> list[dict]:
    """Each signal's backtest per option slot. The headline numbers use option prices fitted to real call and put quotes,
    the most cautious of recheck.py's three price levels; r holds the net R at all three and checks the checks passed."""
    by, checked = {s.key: s for s in STRATEGIES}, json.loads(recheck.OUT.read_text())["strategies"]
    f = realcheck.put_fit()
    rows = []
    for key in keys:
        s, n, prices = by[key], slots(by[key]), checked[key]["prices"]
        with model(PRICE_FIT=(f["taus"], f["zs"], f["ratios"])):
            res = E.run(s, start=FULL[0], end=FULL[1], keep_paths=True)
        st, df, sold = E.stats(res), E.to_frame(res), [m for m in s.members if m.spec.sell]
        assert abs(st["net_r"] / n - prices["real_calls_and_puts"]["net_r_slot"]) < 0.01, key
        rows.append(dict(
            key=key, name=s.name, rules=re.sub(r"\bN\d+'s ", "", s.rules), slots=n,  # visitors do not know N38
            exit_time=(s.members or (s,))[0].spec.exit_time,
            checks=checked[key]["passes"], of=len(recheck.CHECKS) * len(recheck.PRICES),
            r={p: _r(prices[p]["net_r_slot"], 1) for p in recheck.PRICES},
            years={y: _r(v, 1) for y, v in prices["real_calls_and_puts"]["yearly"].items()},
            trades=st["trades"], win_rate=_r(st["win_rate"], 3), pf=_r(st["pf"], 2), max_dd=_r(st["max_dd"] / n, 1),
            puts_sold=[m.params["at"] for m in sold], moves_out=sold[0].spec.offset if sold else None))
    return rows


def rolling_weights(first_month: str) -> dict:
    """N203's monthly ridge fits from first_month on: a website cannot refit 252 sessions, so it carries the weights.
    Export again each month after the price files are updated; the site uses the newest month it has."""
    r = lambda a: [float(f"{x:.10g}") for x in a]
    return {m: dict(mu=r(mu), sd=r(sd), w=r(w), mean=float(mean), scale=float(scale))
            for m, _, _, _, _, (mu, sd, w, mean, scale) in _rolling_fits(E.load()) if m >= first_month}


def fixture(keys: list[str]) -> dict:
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
    for key in keys:
        res = E.run(by[key], start=tested[0], end=tested[-1], keep_paths=False)
        entries[key] = [dict(date=pd.Timestamp(t["entry_t"] * 60_000_000_000).strftime("%Y-%m-%d"),
                             time=pd.Timestamp(t["entry_t"] * 60_000_000_000).strftime("%H:%M"),
                             exit=pd.Timestamp(t["exit_t"] * 60_000_000_000).strftime("%H:%M"),
                             side=0 if t["sell"] else int(t["side"]), reason=t["reason"]) for t in res["trades"]]
    prof = json.loads(E.PROFILE_FILE.read_text())
    return dict(note="Candle times are New York minutes since 1970-01-01 at each M5 candle's close (the engine's e5).",
                candles=candles, sessions=sessions, tested=tested, entries=entries,
                rolling=rolling_weights(FIXTURE_FROM[:7]),
                vol_profile=dict(intraday_share=prof["intraday_share"], remaining=prof["remaining"]))


def main(site: Path) -> None:
    (site / "lib").mkdir(exist_ok=True)
    keys = signals()
    rows = signal_results(keys)
    last = str(E.load()["days"][-1].date())[:7]
    (site / "lib" / "nakedSignals.json").write_text(json.dumps(dict(
        source="github.com/Darthh/OptionsBacktests", window=list(FULL), vol_profile=fixture_profile(),
        rolling=rolling_weights(last), signals=rows), indent=1))
    fx = site / "scripts" / "fixtures"
    fx.mkdir(parents=True, exist_ok=True)
    (fx / "naked-signals-fixture.json").write_text(json.dumps(fixture(keys), separators=(",", ":")))
    print("signals: " + ", ".join(f"{r['key']} {r['checks']}/{r['of']} {r['r']}" for r in rows))


def fixture_profile() -> dict:
    """The variance clock the z-score signal needs: the share of a day's variance left at each minute after 09:30."""
    prof = json.loads(E.PROFILE_FILE.read_text())
    return dict(intraday_share=prof["intraday_share"], remaining=[round(x, 6) for x in prof["remaining"]])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--site", type=Path, required=True, help="the website's repository folder")
    main(p.parse_args().site)
