"""The quant scorecard: four tests a fund runs before it trades a backtest, on the top 3. Writes results/scorecard.json.
Run after verify.py:  python scorecard.py

  1 parameter sensitivity : the 8 settings next to the chosen one (channel EMA x0.8 / x1.2, band -0.25 / +0.25 ATR);
                            pass when nearly all make money (7 or 8 of 8), January 2020 - November 2026
  2 walk-forward efficiency: tune on 3 years (the best of verify.py's 243 settings), trade the next, unseen year,
                            2023-2026; R a year unseen / R a year tuned, pass at 50% or more
  3 Monte Carlo reshuffle : the same trades in 20,000 random orders; pass when at most 1 in 20 has a drawdown past
                            a 15% limit, at 1% of the account risked a trade (15R)
  4 deflated Sharpe       : verify.py's figure at every variant tried (230); pass at 0.95 or more
Tests 1, 2 and 4 read results/verify.json; test 3 runs each strategy once for its trades.
"""
from __future__ import annotations

import json

import numpy as np

import engine as E
from run import FULL, OUT as RESULTS
from verify import BY, OUT as VERIFY, YEARS

OUT = E.ROOT / "results" / "scorecard.json"
TUNE = 3  # years tuned before each unseen year
YEAR_LEN = {2026: 11 / 12}  # 2026 runs to 30 November
SHUFFLES, LIMIT_PCT, RISK_PCT = 20_000, 15.0, 1.0


def max_drawdowns(r: np.ndarray, n: int, seed: int = 7) -> np.ndarray:
    """Worst peak-to-trough drop (R, positive) of each of n random orders of the trades r."""
    rng, out = np.random.default_rng(seed), []
    for k in range(0, n, 1000):
        x = np.cumsum(rng.permuted(np.tile(r, (min(1000, n - k), 1)), axis=1), axis=1)
        x = np.concatenate([np.zeros((len(x), 1)), x], axis=1)  # the account starts at its peak
        out.append((np.maximum.accumulate(x, axis=1) - x).max(axis=1))
    return np.concatenate(out)


def sensitivity(o: dict) -> dict:
    exit_t = (BY[o["key"]].members[0].spec if BY[o["key"]].members else BY[o["key"]].spec).exit_time
    near = [g for g in o["neighbourhood"]["grid"] if g["off"] == 0 and g["start"] == 0 and g["exit"] == exit_t
            and (g["ema"], g["band"]) != (1.0, 0.0)]
    assert len(near) == 8, len(near)
    won = sum(g["net_r"] > 0 for g in near)
    return dict(profitable=won, of=8, min_r=round(min(g["net_r"] for g in near), 2),
                every_year=sum(all(g[str(y)] > 0 for y in YEARS) for g in near),
                grid=[dict(ema=g["ema"], band=g["band"], net_r=g["net_r"]) for g in near], passed=won >= 7)


def walk_forward(o: dict) -> dict:
    grid, rows = o["neighbourhood"]["grid"], []
    for y in YEARS[TUNE:]:
        train = [str(x) for x in range(y - TUNE, y)]
        g = max(grid, key=lambda g: sum(g[x] for x in train))
        rows.append(dict(year=y, tuned_on=f"{train[0]}-{train[-1]}", pick={k: g[k] for k in ("ema", "band", "off", "exit", "start")},
                         tuned_r_yr=round(sum(g[x] for x in train) / TUNE, 2), unseen_r=round(g[str(y)], 2)))
    tuned = np.mean([r["tuned_r_yr"] for r in rows])
    unseen = sum(r["unseen_r"] for r in rows) / sum(YEAR_LEN.get(r["year"], 1.0) for r in rows)
    wfe = unseen / tuned
    return dict(years=rows, tuned_r_yr=round(float(tuned), 2), unseen_r_yr=round(float(unseen), 2),
                efficiency=round(float(wfe), 3), passed=bool(wfe >= 0.5))


def reshuffle(key: str) -> dict:
    r = E.to_frame(E.run(BY[key], start=FULL[0], end=FULL[1], keep_paths=False)).sort_values("exit_t")["r"].values
    dd = max_drawdowns(r, SHUFFLES)
    limit = LIMIT_PCT / RISK_PCT
    past = float((dd > limit).mean())
    p95 = float(np.percentile(dd, 95))
    return dict(trades=len(r), shuffles=SHUFFLES, limit_r=limit, past_limit=round(past, 4),
                actual_dd_r=round(_dd(r), 2),
                median_dd_r=round(float(np.median(dd)), 2), p95_dd_r=round(p95, 2), worst_dd_r=round(float(dd.max()), 2),
                risk_pct_to_pass=round(LIMIT_PCT / p95, 2), passed=past <= 0.05)


def _dd(r: np.ndarray) -> float:
    x = np.r_[0.0, np.cumsum(r)]
    return float((np.maximum.accumulate(x) - x).max())


def main() -> None:
    assert _dd(np.array([1.0, -2, -1, 3, -4])) == 4.0 and max_drawdowns(np.array([1.0, -2, -1, 3, -4]), 3).max() <= 7
    meta = json.loads(RESULTS.read_text())["meta"]
    ver = {o["key"]: o for o in json.loads(VERIFY.read_text())["strategies"]}
    rows = []
    for k in meta["top"]:
        o = ver[k]
        dsr = o["deflated_sharpe"][str(meta["trials"])]
        row = dict(key=k, net_r=o["base"]["net_r"], sharpe_annual=o["sharpe_annual"],
                   sensitivity=sensitivity(o), walk_forward=walk_forward(o), reshuffle=reshuffle(k),
                   deflated_sharpe=dict(trials=meta["trials"], value=dsr, passed=dsr >= 0.95))
        row["passed"] = sum(row[t]["passed"] for t in ("sensitivity", "walk_forward", "reshuffle", "deflated_sharpe"))
        rows.append(row)
        s, w, m, d = (row[t] for t in ("sensitivity", "walk_forward", "reshuffle", "deflated_sharpe"))
        print(f"{k}: sensitivity {s['profitable']}/8  WFE {w['efficiency']:.0%}  reshuffle {m['past_limit']:.1%} past "
              f"{m['limit_r']:g}R (p95 {m['p95_dd_r']}R, passes at {m['risk_pct_to_pass']}% risk)  DSR {d['value']}"
              f"  -> {row['passed']}/4", flush=True)
    OUT.write_text(json.dumps(dict(window=FULL, limit_pct=LIMIT_PCT, risk_pct=RISK_PCT, strategies=rows), indent=1))


if __name__ == "__main__":
    main()
