"""The model against real money: single 0DTE QQQ calls bought at real OPRA asks and held to the 16:00 expiry,
against the engine's R for the same strike at the same minute. Writes results/realcheck.json.

Needs the OPRA grid OptionsBacktests calibrated on (aymanokoji/0DTE_QQQ_OPTIONS, also in Nasdaq-QQQ-Options-Data):
<data>/raw/opra-0dte/0dte_real_opra_v6_grid.csv, 96 sessions, Nov 2025 - Jun 2026, call asks at 10:00-14:45.
Calls only: the grid has no puts.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

import engine as E

GRID = E.DATA / "raw" / "opra-0dte" / "0dte_real_opra_v6_grid.csv"
OUT = E.ROOT / "results" / "realcheck.json"
OFFSETS = (0.0, 0.25, 0.5, 1.0)  # strike, in expected moves out of the money


def trades() -> pd.DataFrame:
    d = E.load()
    g = pd.read_csv(GRID, parse_dates=["date"])
    di = {pd.Timestamp(x): i for i, x in enumerate(d["days"])}
    g["i"] = g["date"].map(di)
    g = g[g["i"].notna()].copy()
    i = g["i"].astype(int).values
    minute = g["entry_hour"].str[:2].astype(int).values * 60 + g["entry_hour"].str[3:].astype(int).values
    k = minute - 570
    g["tau"] = d["tau"][k]
    g["vol"] = d["vol"][i] * E.atm_m(minute) * E.rv_factor(d["rv_q"][i, k], k)
    g["em"] = g["qqq_entry"] * g["vol"] * np.sqrt(g["tau"])
    fee, cost = E.Spec().fee / 100, E.side_cost(E.Spec())
    rows = []
    for (date, hour), q in g.groupby(["date", "entry_hour"]):
        asks, r0 = q.set_index("strike")["entry_ask"], q.iloc[0]
        for off in OFFSETS:
            K = float(np.round(r0["qqq_entry"] + off * r0["em"]))
            if K not in asks.index or asks[K] < 0.05:
                continue
            real = asks[K] + fee  # the ask already holds the half spread
            model = float(E.option(1, r0["qqq_entry"], K, r0["tau"], r0["vol"], 1.0, d["O"][int(r0["i"])])) + cost
            pay = max(r0["qqq_close"] - K, 0.0)
            rows.append(dict(date=str(date.date()), hour=hour, offset=off, real_r=(pay - real) / real,
                             model_r=(pay - model) / model, price_ratio=model / real))
    return pd.DataFrame(rows)


ZS = (0.0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5)  # strike, in expected moves out of the money


def opra_fit() -> dict:
    """engine.PRICE_FIT from the OPRA grid: by hour and strike, the median of the real mid (the ask less a cent, at
    least half a cent) over the model's value. Puts take the at-the-money ratio (the grid has no puts)."""
    d = E.load()
    g = pd.read_csv(GRID, parse_dates=["date"])
    di = {pd.Timestamp(x): i for i, x in enumerate(d["days"])}
    g["i"] = g["date"].map(di)
    g = g[g["i"].notna()].copy()
    taus, R = [], []
    for hour, q in sorted(g.groupby("entry_hour"), key=lambda x: -int(x[0][:2] + x[0][3:])):  # tau ascending
        mi = int(hour[:2]) * 60 + int(hour[3:])
        k, i = mi - 570, q["i"].astype(int).values
        vol = d["vol"][i] * E.atm_m(mi) * E.rv_factor(d["rv_q"][i, k], k)
        S, K, tau = q["qqq_entry"].values, q["strike"].values, float(d["tau"][k])
        z = np.log(K / S) / (vol * np.sqrt(tau))
        model = np.array([float(E.option(1, s, kk, tau, v, 1.0, o)) for s, kk, v, o in zip(S, K, vol, d["O"][i])])
        real = np.maximum(q["entry_ask"].values - 0.01, 0.005)
        r = real / np.maximum(model, 1e-4)
        taus.append(tau)
        R.append([round(float(np.median(r[np.abs(z - c) <= 0.125])), 3) for c in ZS])
    return dict(taus=taus, zs=list(ZS), ratios=R, hours=sorted(g["entry_hour"].unique(), reverse=True))


def main() -> None:
    t = trades()
    cell = lambda x: dict(n=int(len(x)), real_r=round(float(x["real_r"].mean()), 3),
                          model_r=round(float(x["model_r"].mean()), 3),
                          model_over_real=round(float(x["price_ratio"].median()), 3))
    out = dict(sessions=int(t["date"].nunique()), first=t["date"].min(), last=t["date"].max(),
               by_offset={f"{o:+g}": cell(x) for o, x in t.groupby("offset")},
               at_10={f"{o:+g}": cell(x) for o, x in t[t["hour"] == "10:00"].groupby("offset")},
               gap_rms=round(float(np.sqrt(np.mean([(v["model_r"] - v["real_r"]) ** 2 for v in
                                                    (cell(x) for _, x in t.groupby(["offset", "hour"]))]))), 3))
    OUT.write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
