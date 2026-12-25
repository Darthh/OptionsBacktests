"""NasdaqBacktests' verification suite, on every survivor, January 2020 - November 2026. Writes results/verify.json.
Run after run.py:  python verify.py  (all survivors in results.json)  or  python verify.py N149 N142  (only these).

  periods      : 2020-2023 (years no test had seen), 2024-2025, 2026, and all of it; every year 2020-2026
  stress       : costs, volatility level, the smile and each wing, opening volatility, the strike, exit time,
                 entry window (first entry 09:45 / 10:15 / 10:30, last signal 14:30 / 14:45)
  neighbourhood: 3^5 = 243 settings, +-1 step on each axis: channel EMA x0.8 / x1.2, band +-0.25 ATR,
                 strike +-0.25 expected moves, exit 15:00 / 15:30 / 15:55, first entry -15 / +15 minutes.
                 For round 12, ema changes the factor window (5/6/7 bars) and band shifts the threshold by 0.10.
  walk-forward : anchored, 2021-2026: pick the best of those 243 on 2020 up to the year before, trade the year;
                 and across the survivors, the best of them on the same rule
  luck         : 200 random-direction controls on the same entries, a weekly block bootstrap of R per trade,
                 the deflated Sharpe ratio (Bailey & Lopez de Prado) at 10 to 1,000 trials and at every variant tried
  fragility    : without the best 5% of trades, the longest losing streak, the longest wait for a new high,
                 how trades end
Each row is a full run of the strategy, so later signals change with it. Jobs run on every core but four.
"""
from __future__ import annotations

import json
import math
import os
import sys
from contextlib import contextmanager
from dataclasses import replace
from multiprocessing import Pool
from statistics import NormalDist

import numpy as np
import pandas as pd

import engine as E
from run import FULL, OUT as RESULTS, YEAR1
from strategies import STRATEGIES, internal_bar_strength, keltner, keltner_wide_calls, morning_factor, streak, timed_entry

OUT = E.ROOT / "results" / "verify.json"
YEARS = tuple(range(2020, 2027))
PERIODS = {"2020-2023": ("2020-01-01", "2023-12-31"), "2024-2025": ("2024-01-01", "2025-12-31"),
           "2026": ("2026-01-01", FULL[1]), "full": FULL}
SPANS = dict(early=(2020, 2023), mid=(2024, 2025), late=(2026, 2026))
N_RANDOM = 200
BY = {s.key: s for s in STRATEGIES}
AXES = ("ema", "band", "off", "exit", "start")
NEIGH = [dict(ema=e, band=b, off=o, exit=x, start=t) for e in (0.8, 1.0, 1.2) for b in (-0.25, 0.0, 0.25)
         for o in (-0.25, 0.0, 0.25) for x in ("15:00", "15:30", "15:55") for t in (-15, 0, 15)]


@contextmanager
def model(**over):
    """Temporarily replace calibrated engine constants (SMILE_PUT, SMILE_CALL, ATM_M)."""
    old = {k: getattr(E, k) for k in over}
    for k, v in over.items():
        setattr(E, k, v)
    try:
        yield
    finally:
        for k, v in old.items():
            setattr(E, k, v)


def _hhmm(t: str, minutes: int) -> str:
    m = E._minute(t) + minutes
    return f"{m // 60:02d}:{m % 60:02d}"


def variant(s, v: dict):
    """s with every playbook changed by v: plain Spec fields, plus relative steps 'off' (strike), 'start' / 'end'
    (minutes), 'ema' (factor) and 'band' (ATR) on Keltner channels. Spec changes go to each playbook's own spec, so a
    portfolio's playbooks keep their own strikes and windows."""
    plain = {k: x for k, x in v.items() if k in E.Spec.__dataclass_fields__}

    def one(m):
        sp = replace(m.spec, **plain)
        timed = m.fn in (timed_entry, morning_factor, internal_bar_strength, streak)
        p = dict(m.params)
        if v.get("off"):
            sp = replace(sp, offset=sp.offset + v["off"])
        if v.get("xshift"):  # the exit moved by this many minutes from each playbook's own, never past 16:00
            sp = replace(sp, exit_time=min(_hhmm(sp.exit_time, v["xshift"]), "16:00"))
        if v.get("start"):
            sp = replace(sp, window_start=_hhmm(sp.window_start, v["start"]))
            if timed:
                sp = replace(sp, window_end=_hhmm(sp.window_end, v["start"]))
                if "at" in p:
                    p["at"] = _hhmm(p["at"], v["start"])
        if v.get("end") and not timed:
            sp = replace(sp, window_end=_hhmm(sp.window_end, v["end"]))
        if m.fn is morning_factor:
            p["n"] = round(p["n"] * v.get("ema", 1.0))
            p["threshold"] = round(p["threshold"] + 0.4 * v.get("band", 0.0), 3)
        if m.fn is timed_entry:  # round 10's strangles: 'ema' scales the calm look-back, 'band' moves the buy-back stop
            if v.get("ema", 1.0) != 1.0 and p.get("calm_days"):
                p["calm_days"] = round(p["calm_days"] * v["ema"])
            if v.get("band") and sp.sell:
                sp = replace(sp, stop=sp.stop + v["band"])
        if v.get("ema", 1.0) != 1.0 or v.get("band"):
            f, db = v.get("ema", 1.0), v.get("band", 0.0)
            if m.fn is keltner_wide_calls:
                p.update(ema=round(p.get("ema", 30) * f), call_mult=p.get("call_mult", 2.5) + db,
                         put_mult=p.get("put_mult", 2.0) + db)
            elif m.fn is keltner or p.get("base") is keltner:
                p.update(ema=round(p.get("ema", 20) * f), mult=p.get("mult", 2.0) + db)
        return replace(m, spec=sp, params=p)

    if not s.members:
        return one(s)
    return replace(s, spec=replace(s.spec, **plain), members=tuple(one(m) for m in s.members))


def stress_rows(s) -> list[tuple[str, str, dict, dict]]:
    """(family, label, variant, engine-constant overrides)"""
    first = s.members[0] if s.members else s
    sp = first.spec
    earliest = min(m.spec.window_start for m in (s.members or (s,)))
    dear_open = dict(sorted({575: E.ATM_M[600] * 1.2, **E.ATM_M}.items()))
    return [
        ("costs", "$0.01 half spread, $0.40 fee per contract (base)", {}, {}),
        ("costs", "$0.02 half spread and $0.65 fee", dict(half_spread=0.02, fee=0.65), {}),
        ("costs", "$0.05 half spread and $0.65 fee (a fast market)", dict(half_spread=0.05, fee=0.65), {}),
        ("costs", "$0.005 half spread, $0.10 fee (low-cost broker)", dict(half_spread=0.005, fee=0.10), {}),
        ("volatility", "x 0.9", dict(iv_mult=0.9), {}),
        ("volatility", "x 1.1 (2024 one-day options sat 6% above 2026's)", dict(iv_mult=1.1), {}),
        ("volatility", "x 1.2", dict(iv_mult=1.2), {}),
        ("opening", "09:35 volatility 20% above the 10:00 level (no quotes before 10:00)", {}, dict(ATM_M=dear_open)),
        ("smile", "flat across strikes", dict(smile=0.0), {}),
        ("smile", "1.5 x the calibrated smile", dict(smile=1.5), {}),
        ("put wing", "c = 0.06, as 1-day options at the close", {}, dict(SMILE_PUT=0.06)),
        ("call wing", "c = 0 (flat)", {}, dict(SMILE_CALL=0.0)),
        ("strike", f"{sp.offset - 0.25:+g} expected moves", dict(off=-0.25), {}),
        ("strike", f"{sp.offset:+g} (base)", {}, {}),
        ("strike", f"{sp.offset + 0.25:+g}", dict(off=0.25), {}),
        ("exit", f"{sp.exit_time} (base)", {}, {}),
        *[("exit", t, dict(exit_time=t), {}) for t in ("15:00", "15:30", "15:55") if t != sp.exit_time],
        *[("window", f"first entry {_hhmm(earliest, t)}", dict(start=t), {}) for t in (-15, 15, 30)],
        *[("window", f"last signal {_hhmm(sp.window_end, t)}", dict(end=t), {}) for t in (-30, -15)
          if first.fn is not morning_factor],
    ]


def exits(s) -> tuple[str, ...]:
    """The neighbourhood's three exit times: 15:00 / 15:30 / 15:55, or 15:30 / 15:55 / 16:00 for a hold to expiry."""
    base = (s.members[0].spec if s.members else s.spec).exit_time
    return ("15:00", "15:30", "15:55") if base in ("15:00", "15:30", "15:55") else ("15:30", "15:55", base)


def neighbours(s) -> list[dict]:
    return [dict(n, exit=exits(s)[("15:00", "15:30", "15:55").index(n["exit"])]) for n in NEIGH]


def slots(s) -> int:
    return (s.spec.max_open or len(s.members)) if s.members else 1


def summary(res: dict, n: int) -> dict:
    full = E.stats(res, *FULL)
    out = dict(net_r=round(full["net_r"], 2), slot_r=round(full["net_r"] / n, 2), trades=full["trades"],
               pf=round(full["pf"] or 0, 3), max_dd=round(full["max_dd"], 2), max_open=full.get("max_open"))
    yr = E.yearly(res)
    for y in YEARS:
        out[str(y)] = round(yr.get(y, 0.0), 2)
    return out


def session_r(res: dict, start: str, end: str) -> np.ndarray:
    s = E.daily_r(res)
    return s[(s.index >= start) & (s.index <= end)].values


def job(a):
    """One full run in a worker: (key, variant, engine constants, what) -> summary, or the 2024 per-session Sharpe."""
    key, v, const, what = a
    with model(**const):
        s = variant(BY[key], v)
        if what == "sharpe":
            x = session_r(E.run(s, start=YEAR1[0], end=YEAR1[1], keep_paths=False), *YEAR1)
            return float(x.mean() / x.std())
        return summary(E.run(s, start=FULL[0], end=FULL[1], keep_paths=False), slots(BY[key]))


def _spread() -> None:
    """Pool initializer: a worker inherits its parent's CPU affinity, which can be a couple of cores (a game booster
    pinned this machine's shells to two); spread over every core, below normal priority. Needs psutil, else a no-op."""
    try:
        import psutil
        p = psutil.Process()
        p.cpu_affinity(list(range(psutil.cpu_count())))
        p.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS if os.name == "nt" else 10)
    except Exception:  # psutil missing or the change refused: run where the parent runs
        pass


def weekly_bootstrap(df: pd.DataFrame, n: int = 10_000, seed: int = 7) -> dict:
    wk = df.groupby(df["entry_t"].dt.to_period("W-FRI"))["r"].agg(["sum", "count"])
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(wk), size=(n, len(wk)))
    exp = wk["sum"].values[idx].sum(1) / wk["count"].values[idx].sum(1)
    return dict(lo=round(float(np.percentile(exp, 2.5)), 4), hi=round(float(np.percentile(exp, 97.5)), 4),
                mean=round(float(exp.mean()), 4), weeks=int(len(wk)))


def deflated_sharpe(r: np.ndarray, sr_all: np.ndarray, trials: int) -> float:
    """Bailey & Lopez de Prado (2014): probability the true Sharpe is above the best of `trials` lucky ones."""
    nd, g = NormalDist(), 0.5772156649
    sr = r.mean() / r.std()
    z = pd.Series(r)
    skew, kurt = float(z.skew()), float(z.kurt()) + 3.0
    sr0 = math.sqrt(sr_all.var()) * ((1 - g) * nd.inv_cdf(1 - 1 / trials) + g * nd.inv_cdf(1 - 1 / (trials * math.e)))
    return nd.cdf((sr - sr0) * math.sqrt(len(r) - 1) / math.sqrt(1 - skew * sr + (kurt - 1) / 4 * sr ** 2))


def fragility(df: pd.DataFrame) -> dict:
    r = df["r"].values
    n5 = max(1, round(len(r) * 0.05))
    run = best = end = 0
    for i, x in enumerate(r <= 0):
        run = run + 1 if x else 0
        if run > best:
            best, end = run, i
    eq = np.cumsum(r)
    t = df["exit_t"].values
    highs = t[eq >= np.maximum.accumulate(eq)]  # exits at a new (or equal) equity high
    highs = np.r_[highs, t[-1]]  # an unfinished wait counts to the last exit
    gaps = np.diff(highs)
    g = int(np.argmax(gaps))
    return dict(best_5pct=int(n5), without_best_5pct=round(float(r.sum() - np.sort(r)[-n5:].sum()), 2),
                without_top5=round(float(r.sum() - np.sort(r)[-5:].sum()), 2),
                without_top20=round(float(r.sum() - np.sort(r)[-20:].sum()), 2),
                losing_streak=dict(trades=int(best), start=str(df["entry_t"].iloc[end - best + 1].date()),
                                   end=str(df["entry_t"].iloc[end].date())),
                longest_wait=dict(days=int(gaps[g] / np.timedelta64(1, "D")), start=str(pd.Timestamp(highs[g]).date()),
                                  end=str(pd.Timestamp(highs[g + 1]).date())),
                exits={k: int(v) for k, v in df["reason"].value_counts().items()})


def walk_forward(grid: list[dict], n: int) -> list[dict]:
    """Anchored: each year, the setting with the most R on 2020 up to the year before, traded that year (R per slot)."""
    base = next(g for g in grid if g["base"])
    rows = []
    for y in YEARS[1:]:
        i = int(np.argmax([sum(g["res"][str(x)] for x in YEARS if x < y) for g in grid]))
        rows.append(dict(year=y, pick={k: grid[i][k] for k in AXES}, r=round(grid[i]["res"][str(y)] / n, 2),
                         base=round(base["res"][str(y)] / n, 2)))
    return rows


def assemble(s, mine: list, sr_all: np.ndarray, trials: int) -> dict:
    n = slots(s)
    res = E.run(s, start=FULL[0], end=FULL[1], keep_paths=True)
    df = E.to_frame(res)
    df["year"] = df["entry_t"].dt.year
    df["kind"] = ["pairs" if len(legs) == 2 else "calls" if legs[0][0] == 1 else "puts" for legs in df["legs"]]

    def period(st):
        return dict(net_r=round(st["net_r"], 2), slot_r=round(st["net_r"] / n, 2), trades=st["trades"],
                    pf=st["pf"] and round(st["pf"], 3), max_dd=round(st["max_dd"], 2),
                    win_rate=st["win_rate"] and round(st["win_rate"], 3))
    o = dict(key=s.key, slots=n, base=summary(res, n), periods={p: period(E.stats(res, *w)) for p, w in PERIODS.items()},
             by_side={k: {str(y): round(v, 2) for y, v in g.groupby("year")["r"].sum().items()}
                      for k, g in df.groupby("kind")},
             fragility=fragility(df))
    o["stress"] = [dict(family=p[1], label=p[2], **x) for p, x in mine if p[1] not in ("neighbour", "random")]
    base_exit = (s.members[0].spec if s.members else s.spec).exit_time
    grid = [dict(**json.loads(p[2]), res=x) for p, x in mine if p[1] == "neighbour"]
    for g in grid:
        g["base"] = (g["ema"], g["band"], g["off"], g["start"], g["exit"]) == (1.0, 0.0, 0.0, 0, base_exit)
    span = lambda g, a, b: sum(g["res"][str(y)] for y in YEARS if a <= y <= b)
    o["neighbourhood"] = dict(
        n=len(grid), profitable={p: sum(span(g, a, b) > 0 for g in grid) for p, (a, b) in SPANS.items()},
        every_year=sum(all(g["res"][str(y)] > 0 for y in YEARS) for g in grid),
        min={p: round(min(span(g, a, b) for g in grid) / n, 2) for p, (a, b) in SPANS.items()},
        median={p: round(float(np.median([span(g, a, b) for g in grid])) / n, 2) for p, (a, b) in SPANS.items()},
        rank=1 + sum(g["res"]["net_r"] > o["base"]["net_r"] for g in grid),
        grid=[dict({k: g[k] for k in AXES}, net_r=g["res"]["net_r"], **{str(y): g["res"][str(y)] for y in YEARS})
              for g in grid])
    o["walk_forward"] = walk_forward(grid, n)
    rand = np.array([x["net_r"] for p, x in mine if p[1] == "random"])
    o["random"] = dict(n=N_RANDOM, at_or_above=int((rand >= o["base"]["net_r"]).sum()),
                       median=round(float(np.median(rand)), 2), p5=round(float(np.percentile(rand, 5)), 2),
                       p95=round(float(np.percentile(rand, 95)), 2), best=round(float(rand.max()), 2),
                       values=[round(float(x), 2) for x in rand])
    o["bootstrap"] = dict(full=weekly_bootstrap(df), early=weekly_bootstrap(df[df["year"] <= 2023]),
                          late=weekly_bootstrap(df[df["year"] >= 2024]))
    r_full = session_r(res, *FULL)
    o["deflated_sharpe"] = {str(t): round(deflated_sharpe(r_full, sr_all, t), 3) for t in (10, 100, trials, 1000)}
    o["sharpe_per_session"] = round(float(r_full.mean() / r_full.std()), 4)
    o["sharpe_annual"] = round(o["sharpe_per_session"] * math.sqrt(252), 3)
    return o


def main(keys: list[str]) -> None:
    results = json.loads(RESULTS.read_text())
    keys = keys or [r["key"] for r in results["strategies"] if r["status"].startswith("survived")]
    trials, top = results["meta"]["trials"], results["meta"]["top"]
    round10 = {r["key"] for r in results["strategies"] if (r.get("round") or 0) >= 10}
    plan = []  # (key, family, label, variant, engine constants)
    for k in keys:
        plan += [(k, fam, lab, v, c) for fam, lab, v, c in stress_rows(BY[k])]
        base_exit = (BY[k].members[0].spec if BY[k].members else BY[k].spec).exit_time
        plan += [(k, "neighbour", json.dumps(v), {**v, "xshift": E._minute(v["exit"]) - E._minute(base_exit)}, {})
                 for v in neighbours(BY[k])]
        plan += [(k, "random", str(i), dict(random_seed=i), {}) for i in range(N_RANDOM)]
    print(f"{len(plan)} runs for {len(keys)} strategies, plus {len(STRATEGIES)} for the trial Sharpes", flush=True)
    with Pool(max(1, (os.cpu_count() or 8) - 4), initializer=_spread) as pool:
        sr_all = np.array(pool.map(job, [(s.key, {}, {}, "sharpe") for s in STRATEGIES], chunksize=4))
        out = []
        for i, x in enumerate(pool.imap(job, [(k, v, c, "full") for k, _, _, v, c in plan], chunksize=4)):
            out.append(x)
            if i % 500 == 0:
                print(f"  {i} / {len(plan)}", flush=True)
    done = {o["key"]: o for o in json.loads(OUT.read_text()).get("strategies", [])} if OUT.exists() else {}
    for k in keys:
        o = done[k] = assemble(BY[k], [(p, x) for p, x in zip(plan, out) if p[0] == k], sr_all, trials)
        print(k, json.dumps({kk: o[kk] for kk in ("base", "fragility", "walk_forward", "deflated_sharpe", "bootstrap")}
                            | dict(neighbourhood={kk: v for kk, v in o["neighbourhood"].items() if kk != "grid"},
                                   random={kk: v for kk, v in o["random"].items() if kk != "values"})), flush=True)
        for r in o["stress"]:
            print(f"  {r['family']:10s} {r['label']:66s} {r['slot_r']:+7.1f}R a slot  " +
                  " ".join(f"{y}:{r[str(y)]:+.0f}" for y in YEARS) + f"  PF {r['pf']:.2f}", flush=True)
    # across the survivors: each year, the one with the most R per slot on 2020 up to the year before
    cross = []
    alive = [o for o in done.values() if not o["key"] in round10]
    for y in YEARS[1:]:
        best = max(alive, key=lambda o: sum(o["base"][str(x)] for x in YEARS if x < y) / o["slots"])
        cross.append(dict(year=y, pick=best["key"], r=round(best["base"][str(y)] / best["slots"], 2)))
    order = sorted(done, key=lambda k: (k not in top, top.index(k) if k in top else -done[k]["base"]["slot_r"]))
    OUT.write_text(json.dumps(dict(window=FULL, strategies=[done[k] for k in order], cross_walk_forward=cross,
                                   sr_all=[round(float(x), 6) for x in sr_all]), indent=1))
    print("across survivors:", cross)


if __name__ == "__main__":
    main(sys.argv[1:])
