"""The top 10 against the quant scorecard video, test by test as the video words them. Writes results/recheck.json.
Run after scorecard.py:  python recheck.py  (the top 10), or  python recheck.py N225 ...  (these as well)

scorecard.py's four tests come from the same video. This runs them again more literally, at three sets of option prices
(the model, real call quotes, real call and put quotes: realcheck.py):

  1 parameter sensitivity : "nudge each setting up and down": every number in the rules on its own, not only the two
                            scorecard.py moves; pass when at least 7 in 8 of the nudged versions make money
  2 walk-forward          : tune on three years, trade the next, roll forward; pass at 50% of the tuned return
  3 Monte Carlo reshuffle : 20,000 orders at 1% of the account a slot, compounding; pass when at most 1 in 20 falls past
                            15%. Shuffled twice: trade by trade, as the video does, and in whole days, because losses on
                            the same day come together and shuffling single trades pulls them apart
  4 deflated Sharpe       : at every version tried. The video's bar is the best Sharpe luck alone gives that many tries
                            (its 0.56 for 10 and 1.02 for 300 over 8 years); scorecard.py's bar is higher, because it uses
                            the spread of all strategies' one-year Sharpes. Both are reported; pass at 0.95
Also the sessions after 30 November 2026 in the price file: no strategy was chosen or tested on them.
"""
from __future__ import annotations

import json
import os
import sys
from dataclasses import replace
from multiprocessing import Pool

import numpy as np

import engine as E
import realcheck
import strategies as ST
from run import FULL, OUT as RESULTS
from scorecard import LIMIT_PCT, OUT as CARD, RISK_PCT, SHUFFLES, real_grids, walk_forward
from verify import BY, YEARS, _hhmm, _spread, deflated_sharpe, model, session_r, slots, variant

OUT = E.ROOT / "results" / "recheck.json"
NAMES = {ST.pivots: "Camarilla", ST.zscore_momentum: "z-score", ST.keltner: "Keltner", ST.rolling_model: "rolling model",
         ST.initial_balance: "opening range", ST.reverse_general: "stop-and-reverse"}
# the numbers inside each breakout's rule: (+-20%, or a step in minutes)
NUMBERS = {ST.pivots: dict(width=0.2), ST.zscore_momentum: dict(z_in=0.2, every=5), ST.keltner: dict(ema=0.2, mult=0.2),
           ST.rolling_model: dict(z_in=0.2, train=0.2, lam=0.2, every=5), ST.initial_balance: dict(ib=5),
           ST.reverse_general: dict(band_mult=0.2, lookback=0.2, every=10)}
DEFAULTS = {ST.pivots: dict(width=1.1), ST.keltner: dict(mult=2.0), ST.reverse_general: dict(lookback=14),
            ST.rolling_model: dict(z_in=1.0, train=252, lam=0.1, every=30)}


def base_of(m):
    return m.params.get("base", m.fn)


def _look_back(m, f: float):
    """The calm / stormy look-back (sessions of VXN) times f, wherever a playbook uses it."""
    p = dict(m.params)
    if p.get("calm_days"):
        p["calm_days"] = round(p["calm_days"] * f)
    for side in ("calls", "puts"):
        if p.get(side):
            p[side] = tuple((n, round(a * f)) if n in ("calm", "storm") else (n, a) for n, a in p[side])
    return replace(m, params=p)


def _number(m, name: str, step, sign: int):
    old = m.params.get(name, DEFAULTS.get(base_of(m), {}).get(name))
    if isinstance(old, str):
        new = _hhmm(old, sign * step)
    else:
        new = old + sign * step if step >= 1 else old * (1 + sign * step)
        new = round(new) if isinstance(old, int) else round(new, 4)
    return replace(m, params=dict(m.params, **{name: new})), f"{old} to {new}"


def _clock(m, end: str, minutes: int):
    """First entry or last signal moved, in the place each signal reads it from; None when its marks are fixed."""
    b = base_of(m)
    if b is ST.rolling_model or (b is ST.initial_balance and end == "start" and minutes < 0):  # its range is not done yet
        return None
    if b is ST.zscore_momentum:
        name, old = ("first", "10:00") if end == "start" else ("last", "15:00")
    elif b is ST.reverse_general:
        name, old, minutes = ("morning", "10:00", minutes) if end == "start" else ("last", m.params["last"], minutes * 4)
    else:
        return variant(m, {end: minutes})
    return replace(m, params=dict(m.params, **{name: _hhmm(m.params.get(name, old), minutes)}))


def nudges(s) -> list[tuple[str, object]]:
    """Every setting of a strategy moved down and up on its own: (what moved, the strategy with it moved)."""
    out = []

    def add(label, which, change):
        for sign in (-1, 1):
            new = [change(m, sign) if which(m) else m for m in s.members]
            if all(m is not None for m in new) and tuple(new) != s.members:
                out.append((f"{label} {'down' if sign < 0 else 'up'}", replace(s, members=tuple(new))))
    sold = lambda m: m.spec.sell
    add("VXN look-back 20%", lambda m: True, lambda m, x: _look_back(m, 1 + 0.2 * x))
    add("sold options: strike 0.25 moves", sold, lambda m, x: variant(m, dict(off=0.25 * x)))
    add("sold options: buy-back 20%", sold, lambda m, x: replace(m, spec=replace(m.spec, stop=round(m.spec.stop * (1 + 0.2 * x), 3))))
    add("sold options: time 15 minutes", sold, lambda m, x: variant(m, dict(start=15 * x)))
    for b in (m for m in s.members if not m.spec.sell):
        this, name = (lambda m, b=b: m is b), NAMES[base_of(b)]
        add(f"{name}: strike 0.25 moves", this, lambda m, x: variant(m, dict(off=0.25 * x)))
        add(f"{name}: exit 25 minutes", this, lambda m, x: variant(m, dict(xshift=25 * x)))
        add(f"{name}: first entry", this, lambda m, x: _clock(m, "start", 15 * x))
        add(f"{name}: last signal", this, lambda m, x: _clock(m, "end", 15 * x))
        for n, step in NUMBERS[base_of(b)].items():
            add(f"{name}: {n}", this, lambda m, x, n=n, step=step: _number(m, n, step, x)[0])
        if any(g == "day" for g, _ in b.params.get("calls", ())):
            add(f"{name}: calls only on up days", this, lambda m, x: replace(m, params=dict(m.params, calls=tuple(
                (g, round(a * (1 + 0.2 * x), 3)) if g == "day" else (g, a) for g, a in m.params["calls"]))))
    return out


def past_limit(r: np.ndarray, day: np.ndarray | None = None, n: int = SHUFFLES, seed: int = 7) -> tuple[float, float]:
    """Share of n random orders whose worst drawdown passes LIMIT_PCT, and the drawdown 1 in 20 pass (%). r: each trade's
    return on the account, compounding. day: shuffle whole days, each day's trades staying together and in order."""
    rng, dd = np.random.default_rng(seed), []
    g = np.log1p(r)
    for k in range(0, n, 1000):
        m = min(1000, n - k)
        if day is None:
            x = rng.permuted(np.tile(g, (m, 1)), axis=1)
        else:
            rank = rng.permuted(np.tile(np.arange(day.max() + 1), (m, 1)), axis=1)
            x = g[np.argsort(rank[:, day], axis=1, kind="stable")]
        eq = np.concatenate([np.zeros((m, 1)), np.cumsum(x, axis=1)], axis=1)
        dd.append(100 * (1 - np.exp((eq - np.maximum.accumulate(eq, axis=1)).min(axis=1))))
    dd = np.concatenate(dd)
    return float((dd > LIMIT_PCT).mean()), float(np.percentile(dd, 95))


def luck_bar_dsr(x: np.ndarray, trials: int) -> float:
    """The deflated Sharpe with the video's bar: the best of `trials` strategies with no edge over the same sessions,
    whose Sharpe ratios spread by 1 / sqrt(sessions)."""
    sd = 1 / np.sqrt(len(x))
    return float(deflated_sharpe(x, np.array([sd, -sd]), trials))


def _net(a) -> float:
    s, const = a
    with model(**const):
        return sum(t["r"] for t in E.run(s, start=FULL[0], end=FULL[1], keep_paths=False)["trades"]) / slots(s)


def _sharpe(a) -> float:
    s, const = a
    with model(**const):
        x = session_r(E.run(s, start=FULL[0], end=FULL[1], keep_paths=False), *FULL)
    return float(x.mean() / x.std())


def _base(a) -> dict:
    """Tests 3 and 4 and the unseen sessions, for one strategy at one set of prices."""
    key, const, sr_all, trials, every_run = a
    s, last = BY[key], str(E.load()["days"][-1].date())
    with model(**const):
        res = E.run(s, start=FULL[0], end=FULL[1], keep_paths=False)
        new = E.run(s, start=FULL[1], end=last, keep_paths=False)["trades"]
    df, n = E.to_frame(res).sort_values("exit_t"), slots(s)
    r = df["r"].values / n * RISK_PCT / 100
    day = np.unique(df["entry_t"].dt.normalize().values, return_inverse=True)[1]
    x = session_r(res, *FULL)
    trades, days = past_limit(r), past_limit(r, day)
    yearly = E.yearly(res)
    new = [t for t in new if np.datetime64(t["entry_t"], "m") >= np.datetime64(FULL[1]) + 1]
    return dict(net_r_slot=round(float(df["r"].sum()) / n, 2), yearly={str(y): round(yearly.get(y, 0.0) / n, 2) for y in YEARS},
                sharpe=round(float(x.mean() / x.std() * np.sqrt(252)), 2),
                shuffle_trades=dict(past=round(trades[0], 4), p95=round(trades[1], 2)),
                shuffle_days=dict(past=round(days[0], 4), p95=round(days[1], 2)),
                dsr_luck=round(luck_bar_dsr(x, trials), 3), dsr_luck_every_run=round(luck_bar_dsr(x, every_run), 3),
                dsr_scorecard=round(float(deflated_sharpe(x, sr_all["one_year"], trials)), 3),
                dsr_same_window=round(float(deflated_sharpe(x, sr_all["same_window"], trials)), 3),
                unseen=dict(to=last, trades=len(new), r_slot=round(sum(t["r"] for t in new) / n, 2)))


def ranked(card: dict, n: int = 10) -> list[str]:
    ok = [r for r in card["strategies"] if r["passed"] == 4 and r["real_quotes"]["passed"] == 4]
    return [r["key"] for r in sorted(ok, key=lambda r: (-r["reshuffle"]["net_r_slot"],
                                                        -r["real_quotes"]["reshuffle"]["net_r_slot"]))[:n]]


def main(also: list[str] = ()) -> None:
    _spread()
    card, trials = json.loads(CARD.read_text()), json.loads(RESULTS.read_text())["meta"]["trials"]
    keys = list(dict.fromkeys([*ranked(card), *also]))
    fits = [realcheck.opra_fit(), realcheck.put_fit()]
    prices = dict(zip(("model", "real_calls", "real_calls_and_puts"),
                      ({}, *(dict(PRICE_FIT=(f["taus"], f["zs"], f["ratios"])) for f in fits))))
    moved = {k: nudges(BY[k]) for k in keys}
    one_year = np.array(json.loads((E.ROOT / "results" / "verify.json").read_text())["sr_all"])
    every_run = trials + 243 * len(card["strategies"]) + sum(map(len, moved.values()))  # neighbours counted as tries too
    grids = {p: real_grids(keys, const) for p, const in prices.items()}
    out = {k: dict(name=BY[k].name, slots=slots(BY[k]), prices={}) for k in keys}
    with Pool(max(1, min(12, (os.cpu_count() or 8) - 4)), initializer=_spread) as pool:
        for p, const in prices.items():
            same = np.array(pool.map(_sharpe, [(s, const) for s in ST.STRATEGIES], chunksize=2))
            sr_all = dict(one_year=one_year, same_window=same)
            rows = pool.map(_base, [(k, const, sr_all, trials, every_run) for k in keys], chunksize=1)
            plan = [(k, label, s) for k in keys for label, s in moved[k]]
            nets = pool.map(_net, [(s, const) for _, _, s in plan], chunksize=4)
            for k, row in zip(keys, rows):
                mine = [(label, round(v, 2)) for (kk, label, _), v in zip(plan, nets) if kk == k]
                won = sum(v > 0 for _, v in mine)
                low = min(mine, key=lambda x: x[1])
                row["nudged"] = dict(n=len(mine), profitable=won, lowest=low[1], lowest_setting=low[0], each=mine)
                row["walk_forward"] = walk_forward(grids[p][k])
                ok = [won >= 7 / 8 * len(mine), row["walk_forward"]["passed"]]
                row["video"] = [*ok, row["shuffle_trades"]["past"] <= 0.05, row["dsr_luck"] >= 0.95]
                row["strict"] = [*ok, row["shuffle_days"]["past"] <= 0.05, row["dsr_scorecard"] >= 0.95]
                out[k]["prices"][p] = row
                print(f"{p:20s} {k} {row['net_r_slot']:+7.1f}R SR {row['sharpe']:5.2f} | nudged {won}/{len(mine)} low {low[1]:+.0f} "
                      f"({low[0]}) | WFE {row['walk_forward']['efficiency']:.0%} | past 15%: trades "
                      f"{row['shuffle_trades']['past']:.1%} (p95 {row['shuffle_trades']['p95']}) days {row['shuffle_days']['past']:.1%} "
                      f"(p95 {row['shuffle_days']['p95']}) | DSR video {row['dsr_luck']} every run {row['dsr_luck_every_run']} "
                      f"same window {row['dsr_same_window']} scorecard {row['dsr_scorecard']} | video {sum(row['video'])}/4 strict "
                      f"{sum(row['strict'])}/4 | unseen {row['unseen']['r_slot']:+.1f}R in {row['unseen']['trades']}", flush=True)
    OUT.write_text(json.dumps(dict(window=FULL, trials=trials, every_run=every_run, limit_pct=LIMIT_PCT, risk_pct=RISK_PCT,
                                   shuffles=SHUFFLES, strategies=out), indent=1, default=lambda x: x.item()))


if __name__ == "__main__":
    main(sys.argv[1:])
