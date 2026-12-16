"""The quant scorecard: four tests a fund runs before it trades a backtest, on the top 3 and round 10's strategies.
Writes results/scorecard.json. Run after verify.py:  python scorecard.py

  1 parameter sensitivity : the 8 settings next to the chosen one on its two main parameters (channel EMA x0.8 / x1.2
                            and band -0.25 / +0.25 ATR; for round 10's strangles the strike -0.25 / +0.25 expected
                            moves and the buy-back stop -0.25 / +0.25 x the credit); pass when 7 or 8 of 8 make money,
                            January 2020 - November 2026
  2 walk-forward efficiency: tune on 3 years (the best of verify.py's 243 settings), trade the next, unseen year,
                            2023-2026; R a year unseen / R a year tuned, pass at 50% or more
  3 Monte Carlo reshuffle : the same trades in 20,000 random orders; pass when at most 1 in 20 has a drawdown past
                            a 15% limit at 1% of the account risked a trade (15R; per option slot when several can be
                            open, so a 2-slot strategy risks 0.5% an option)
  4 deflated Sharpe       : Bailey & Lopez de Prado at every variant tried (results.json's trial count) against the
                            spread of every strategy's 2024 Sharpe (verify.py); pass at 0.95 or more
Real quotes: tests 3 and 4 again with sold options priced as real OPRA quotes showed (Nov 2025 - Jun 2026, calls,
1 to 1.5 expected moves out): volatility x 0.9 and a flat call wing. The model sells those calls 1.4 to 1.8x too dear.
Tests 1, 2 read results/verify.json; tests 3, 4 run each strategy once (twice when it sells options).
"""
from __future__ import annotations

import json
from dataclasses import replace

import numpy as np

import engine as E
from run import FULL, OUT as RESULTS
from verify import BY, OUT as VERIFY, YEARS, deflated_sharpe, model, session_r, slots
from strategies import timed_entry

OUT = E.ROOT / "results" / "scorecard.json"
TUNE = 3  # years tuned before each unseen year
YEAR_LEN = {2026: 11 / 12}  # 2026 runs to 30 November
SHUFFLES, LIMIT_PCT, RISK_PCT = 20_000, 15.0, 1.0
REAL = dict(iv_mult=0.9, SMILE_CALL=0.0)  # the fit to real quotes, for sold options


def max_drawdowns(r: np.ndarray, n: int, seed: int = 7) -> np.ndarray:
    """Worst peak-to-trough drop (R, positive) of each of n random orders of the trades r."""
    rng, out = np.random.default_rng(seed), []
    for k in range(0, n, 1000):
        x = np.cumsum(rng.permuted(np.tile(r, (min(1000, n - k), 1)), axis=1), axis=1)
        x = np.concatenate([np.zeros((len(x), 1)), x], axis=1)  # the account starts at its peak
        out.append((np.maximum.accumulate(x, axis=1) - x).max(axis=1))
    return np.concatenate(out)


def _dd(r: np.ndarray) -> float:
    x = np.r_[0.0, np.cumsum(r)]
    return float((np.maximum.accumulate(x) - x).max())


def plays(s) -> tuple:
    return s.members or (s,)


def axes(s) -> tuple[str, str]:
    return ("off", "band") if all(m.fn is timed_entry for m in plays(s)) else ("ema", "band")


def sensitivity(o: dict) -> dict:
    s = BY[o["key"]]
    a, exit_t = axes(s), plays(s)[0].spec.exit_time
    rest = dict(ema=1.0, band=0.0, off=0.0, start=0, exit=exit_t)
    near = [g for g in o["neighbourhood"]["grid"] if all(g[k] == v for k, v in rest.items() if k not in a)
            and any(g[k] != rest[k] for k in a)]
    assert len(near) == 8, len(near)
    won = sum(g["net_r"] > 0 for g in near)
    return dict(axes=a, profitable=won, of=8, min_r=round(min(g["net_r"] for g in near), 2),
                every_year=sum(all(g[str(y)] > 0 for y in YEARS) for g in near),
                grid=[dict({k: g[k] for k in a}, net_r=g["net_r"]) for g in near], passed=won >= 7)


def walk_forward(o: dict) -> dict:
    grid, rows = o["neighbourhood"]["grid"], []
    for y in YEARS[TUNE:]:
        train = [str(x) for x in range(y - TUNE, y)]
        g = max(grid, key=lambda g: sum(g[x] for x in train))
        rows.append(dict(year=y, tuned_on=f"{train[0]}-{train[-1]}",
                         pick={k: g[k] for k in ("ema", "band", "off", "exit", "start")},
                         tuned_r_yr=round(sum(g[x] for x in train) / TUNE, 2), unseen_r=round(g[str(y)], 2)))
    tuned = np.mean([r["tuned_r_yr"] for r in rows])
    unseen = sum(r["unseen_r"] for r in rows) / sum(YEAR_LEN.get(r["year"], 1.0) for r in rows)
    wfe = unseen / tuned
    return dict(years=rows, tuned_r_yr=round(float(tuned), 2), unseen_r_yr=round(float(unseen), 2),
                efficiency=round(float(wfe), 3), passed=bool(wfe >= 0.5))


def luck(s, sr_all: np.ndarray, trials: int, real: bool = False) -> tuple[dict, dict]:
    """Tests 3 and 4 from one full run; real=True prices sold options as the real quotes did."""
    if real:
        s = replace(s, spec=replace(s.spec, iv_mult=REAL["iv_mult"]) if s.spec.sell else s.spec,
                    members=tuple(replace(m, spec=replace(m.spec, iv_mult=REAL["iv_mult"])) if m.spec.sell else m
                                  for m in s.members))
    with model(**({"SMILE_CALL": REAL["SMILE_CALL"]} if real else {})):
        res = E.run(s, start=FULL[0], end=FULL[1], keep_paths=False)
    n = slots(s)
    r = E.to_frame(res).sort_values("exit_t")["r"].values / n
    dd, limit = max_drawdowns(r, SHUFFLES), LIMIT_PCT / RISK_PCT
    past, p95 = float((dd > limit).mean()), float(np.percentile(dd, 95))
    shuffle = dict(trades=len(r), slots=n, net_r_slot=round(float(r.sum()), 2), shuffles=SHUFFLES, limit_r=limit,
                   past_limit=round(past, 4), actual_dd_r=round(_dd(r), 2), median_dd_r=round(float(np.median(dd)), 2),
                   p95_dd_r=round(p95, 2), worst_dd_r=round(float(dd.max()), 2),
                   risk_pct_to_pass=round(LIMIT_PCT / p95, 2), passed=past <= 0.05)
    x = session_r(res, *FULL)
    d = float(deflated_sharpe(x, sr_all, trials))
    return shuffle, dict(trials=trials, sharpe_annual=round(float(x.mean() / x.std() * np.sqrt(252)), 2),
                         value=round(d, 3), passed=d >= 0.95)


TESTS = ("sensitivity", "walk_forward", "reshuffle", "deflated_sharpe")


def main() -> None:
    assert _dd(np.array([1.0, -2, -1, 3, -4])) == 4.0 and max_drawdowns(np.array([1.0, -2, -1, 3, -4]), 3).max() <= 7
    results = json.loads(RESULTS.read_text())
    meta, ver = results["meta"], json.loads(VERIFY.read_text())
    sr_all, trials = np.array(ver["sr_all"]), meta["trials"]
    ver = {o["key"]: o for o in ver["strategies"]}
    keys = meta["top"] + [r["key"] for r in results["strategies"] if r.get("round") == 10]
    rows = []
    for k in keys:
        o, s = ver[k], BY[k]
        row = dict(key=k, name=s.name, round=10 if k not in meta["top"] else 9, net_r=o["base"]["net_r"],
                   sensitivity=sensitivity(o), walk_forward=walk_forward(o))
        row["reshuffle"], row["deflated_sharpe"] = luck(s, sr_all, trials)
        row["passed"] = sum(row[t]["passed"] for t in TESTS)
        if any(m.spec.sell for m in plays(s)):
            m3, m4 = luck(s, sr_all, trials, real=True)
            row["real_quotes"] = dict(reshuffle=m3, deflated_sharpe=m4, passed=int(m3["passed"]) + int(m4["passed"]))
        rows.append(row)
        rq = row.get("real_quotes")
        print(f"{k}: sensitivity {row['sensitivity']['profitable']}/8  WFE {row['walk_forward']['efficiency']:.0%}  "
              f"reshuffle {row['reshuffle']['past_limit']:.1%} past (p95 {row['reshuffle']['p95_dd_r']}R)  "
              f"DSR {row['deflated_sharpe']['value']} (SR {row['deflated_sharpe']['sharpe_annual']})  -> {row['passed']}/4"
              + (f"  | real quotes: reshuffle {rq['reshuffle']['past_limit']:.1%} past (p95 {rq['reshuffle']['p95_dd_r']}R)"
                 f", DSR {rq['deflated_sharpe']['value']} (SR {rq['deflated_sharpe']['sharpe_annual']}), "
                 f"net {rq['reshuffle']['net_r_slot']:+.0f}R a slot" if rq else ""), flush=True)
    OUT.write_text(json.dumps(dict(window=FULL, limit_pct=LIMIT_PCT, risk_pct=RISK_PCT, trials=trials, real_fit=REAL,
                                   strategies=rows), indent=1))


if __name__ == "__main__":
    main()
