"""The quant scorecard: four tests on the round 9 top 3, all strategies from round 10 onward, and any other strategy
named once (it stays in on later runs; it needs a results/verify.json entry). Writes results/scorecard.json.
Run after verify.py:  python scorecard.py  (every strategy, about two hours), or
python scorecard.py N196 N197 ...  (these in full; the others keep tests 1-3, which neither data nor settings changed,
and run tests 3-4 again: the deflated Sharpe counts every new try)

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
Real quotes: all four tests again with every option priced as the OPRA grid quoted (Nov 2025 - Jun 2026, calls,
10:00-14:45): realcheck.opra_fit scales the model's time value by the median real / model ratio for that hour and
strike (the model sold calls 1.5 moves out at 10:00 about 1.7x too dear). Puts take the at-the-money ratio.
Round 12 and mixes with non-Keltner breakouts vary strike and first entry in test 1.
Tests 1, 2 read results/verify.json (and run the 243 settings again at real quotes); tests 3, 4 run each strategy.
Put check: tests 3, 4 and R by year once more, with put strikes also priced as real put quotes showed
(realcheck.put_fit: one-day puts at the close). It is not one of the four tests; it shows what a pass that sells puts
rests on, because at those prices a put 1.5 moves out brings in about half of what "real quotes" assumes.
The top 5 (the user's rule, 20 December 2026): only strategies passing all four tests both on the model and at real
quotes qualify; they rank by R a slot on the model, January 2020 - November 2026 (then at real quotes). The first 3
are the README's (`showcase`, drawn by report.py).
"""
from __future__ import annotations

import json
import sys

import numpy as np

import engine as E
from run import FULL, OUT as RESULTS
import os
from multiprocessing import Pool

import realcheck
from verify import (BY, OUT as VERIFY, YEARS, _spread, deflated_sharpe, job, model, neighbours, session_r, slots)
from strategies import keltner, keltner_wide_calls, timed_entry

OUT = E.ROOT / "results" / "scorecard.json"
TUNE = 3  # years tuned before each unseen year
YEAR_LEN = {2026: 11 / 12}  # 2026 runs to 30 November
SHUFFLES, LIMIT_PCT, RISK_PCT = 20_000, 15.0, 1.0
SHOW = 3  # the README's strategies: the first of the top 5
TOP = 5  # the top 5: 4 of 4 on the model and at real quotes, then R a slot


def top(rows: list) -> list:
    """The top 5: all four tests passed on the model and at real quotes, ranked by R a slot (model, then real)."""
    ok = [r for r in rows if r["passed"] == 4 and r["real_quotes"]["passed"] == 4]
    return sorted(ok, key=lambda r: (-r["reshuffle"]["net_r_slot"], -r["real_quotes"]["reshuffle"]["net_r_slot"]))[:TOP]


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
    kelt = lambda m: m.fn in (keltner, keltner_wide_calls) or m.params.get("base") is keltner
    if all(m.fn is timed_entry for m in plays(s)):
        return "off", "band"  # strike and buy-back stop
    return ("ema", "band") if all(kelt(m) or m.fn is timed_entry for m in plays(s)) else ("off", "start")


def sensitivity(key: str, grid: list) -> dict:
    s = BY[key]
    a, exit_t = axes(s), plays(s)[0].spec.exit_time
    rest = dict(ema=1.0, band=0.0, off=0.0, start=0, exit=exit_t)
    near = [g for g in grid if all(g[k] == v for k, v in rest.items() if k not in a)
            and any(g[k] != rest[k] for k in a)]
    assert len(near) == 8, len(near)
    won = sum(g["net_r"] > 0 for g in near)
    return dict(axes=a, profitable=won, of=8, min_r=round(min(g["net_r"] for g in near), 2),
                every_year=sum(all(g[str(y)] > 0 for y in YEARS) for g in near),
                grid=[dict({k: g[k] for k in a}, net_r=g["net_r"]) for g in near], passed=won >= 7)


def walk_forward(grid: list) -> dict:
    rows = []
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


def luck(s, sr_all: np.ndarray, trials: int, fit: dict | None = None) -> tuple[dict, dict]:
    """Tests 3 and 4 from one full run; fit = engine constants pricing options as the real quotes did."""
    with model(**(fit or {})):
        res = E.run(s, start=FULL[0], end=FULL[1], keep_paths=False)
    n = slots(s)
    r = E.to_frame(res).sort_values("exit_t")["r"].values / n
    by_year = E.yearly(res)
    dd, limit = max_drawdowns(r, SHUFFLES), LIMIT_PCT / RISK_PCT
    past, p95 = float((dd > limit).mean()), float(np.percentile(dd, 95))
    shuffle = dict(trades=len(r), slots=n, net_r_slot=round(float(r.sum()), 2), shuffles=SHUFFLES, limit_r=limit,
                   past_limit=round(past, 4), actual_dd_r=round(_dd(r), 2), median_dd_r=round(float(np.median(dd)), 2),
                   p95_dd_r=round(p95, 2), worst_dd_r=round(float(dd.max()), 2),
                   risk_pct_to_pass=round(LIMIT_PCT / p95, 2), passed=past <= 0.05,
                   yearly={str(y): round(by_year.get(y, 0.0) / n, 2) for y in YEARS})
    x = session_r(res, *FULL)
    d = float(deflated_sharpe(x, sr_all, trials))
    return shuffle, dict(trials=trials, sharpe_annual=round(float(x.mean() / x.std() * np.sqrt(252)), 2),
                         value=round(d, 3), passed=d >= 0.95)


TESTS = ("sensitivity", "walk_forward", "reshuffle", "deflated_sharpe")


def real_grids(keys: list[str], fit: dict) -> dict:
    """The 243 neighbouring settings of each strategy at real-quote prices, as verify.py lays them out."""
    plan = []
    for k in keys:
        plan += [(k, v) for v in neighbours(BY[k])]
    jobs = [(k, {**v, "xshift": E._minute(v["exit"]) - E._minute(plays(BY[k])[0].spec.exit_time)}, fit, "full")
            for k, v in plan]
    with Pool(max(1, min(12, (os.cpu_count() or 8) - 4)), initializer=_spread) as pool:
        out = pool.map(job, jobs, chunksize=4)
    grids = {k: [] for k in keys}
    for (k, v), x in zip(plan, out):
        grids[k].append(dict(v, net_r=x["net_r"], **{str(y): x[str(y)] for y in YEARS}))
    return grids


def _luck(a):
    key, sr_all, trials, fit = a
    return luck(BY[key], sr_all, trials, fit)


def scorecard(key: str, grid: list, lucky: tuple) -> dict:
    row = dict(sensitivity=sensitivity(key, grid), walk_forward=walk_forward(grid))
    row["reshuffle"], row["deflated_sharpe"] = lucky
    row["passed"] = sum(row[t]["passed"] for t in TESTS)
    return row


def line(r: dict) -> str:
    return (f"sensitivity {r['sensitivity']['profitable']}/8  WFE {r['walk_forward']['efficiency']:.0%}  reshuffle "
            f"{r['reshuffle']['past_limit']:.1%} past (p95 {r['reshuffle']['p95_dd_r']}R)  DSR {r['deflated_sharpe']['value']} "
            f"(SR {r['deflated_sharpe']['sharpe_annual']})  -> {r['passed']}/4")


def main(only: list[str]) -> None:
    assert _dd(np.array([1.0, -2, -1, 3, -4])) == 4.0 and max_drawdowns(np.array([1.0, -2, -1, 3, -4]), 3).max() <= 7
    results = json.loads(RESULTS.read_text())
    meta, ver = results["meta"], json.loads(VERIFY.read_text())
    sr_all, trials = np.array(ver["sr_all"]), meta["trials"]
    ver = {o["key"]: o for o in ver["strategies"]}
    keys = meta["top"] + [r["key"] for r in results["strategies"] if (r.get("round") or 0) >= 10]
    scored = [r["key"] for r in json.loads(OUT.read_text())["strategies"]] if OUT.exists() else []
    keys += [k for k in dict.fromkeys(scored + only) if k not in keys]  # named once, kept after
    assert all(k in ver for k in keys), [k for k in keys if k not in ver]
    f = realcheck.opra_fit()
    fit, p = dict(PRICE_FIT=(f["taus"], f["zs"], f["ratios"])), realcheck.put_fit()
    put_fit = dict(PRICE_FIT=(p["taus"], p["zs"], p["ratios"]))
    old = {r["key"]: r for r in json.loads(OUT.read_text())["strategies"]} if only and OUT.exists() else {}
    fresh = [k for k in keys if k in only or k not in old]
    grids = real_grids(fresh, fit)
    with Pool(max(1, min(12, (os.cpu_count() or 8) - 4)), initializer=_spread) as pool:
        lucky = pool.map(_luck, [(k, sr_all, trials, x) for x in (None, fit, put_fit) for k in keys], chunksize=1)
    lucky = {k: lucky[i::len(keys)] for i, k in enumerate(keys)}  # each: on the model, at real quotes, put check
    rows = []
    for k in keys:
        rnd = next(r.get("round") for r in results["strategies"] if r["key"] == k)
        if k in fresh:
            row = dict(key=k, name=BY[k].name, round=rnd, net_r=ver[k]["base"]["net_r"],
                       **scorecard(k, ver[k]["neighbourhood"]["grid"], lucky[k][0]))
            row["real_quotes"] = scorecard(k, grids[k], lucky[k][1])
        else:
            row = old[k]
            for part, x in ((row, lucky[k][0]), (row["real_quotes"], lucky[k][1])):
                part["reshuffle"], part["deflated_sharpe"] = x
                part["passed"] = sum(part[t]["passed"] for t in TESTS)
        row["put_check"] = dict(zip(("reshuffle", "deflated_sharpe"), lucky[k][2]))
        rows.append(row)
        c = row["put_check"]
        print(f"{k}: model: {line(row)}\n      real quotes: {line(row['real_quotes'])}\n      put check: "
              f"{c['reshuffle']['net_r_slot']:+.1f}R a slot, SR {c['deflated_sharpe']['sharpe_annual']}, DSR "
              f"{c['deflated_sharpe']['value']}", flush=True)
    best = [r["key"] for r in top(rows)]
    print("top:", ", ".join(best))
    OUT.write_text(json.dumps(dict(window=FULL, limit_pct=LIMIT_PCT, risk_pct=RISK_PCT, trials=trials,
                                   showcase=best[:SHOW], top5=best,
                                   real_fit=dict(hours=f["hours"], zs=f["zs"], ratios=f["ratios"]),
                                   put_wing=json.loads(realcheck.OUT.read_text())["put_wing"], strategies=rows),
                              indent=1))

if __name__ == "__main__":
    main(sys.argv[1:])
