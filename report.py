"""Build the dashboard data (results/dashboard.json) and the README charts (docs/assets/*.png).
Run after run.py, verify.py and realcheck.py:  python report.py

Re-runs the top 3 strategies for their trades; everything else comes from results.json, verify.json,
realcheck.json, search.jsonl and data/sources.json.
"""
from __future__ import annotations

import json
import re
import textwrap
from datetime import datetime

import numpy as np
import pandas as pd

import engine as E
from run import FULL, GOAL_R, KILL_R, OUT as RESULTS, TARGET_R, round_of
from search import logged
from strategies import STRATEGIES
from verify import OUT as VERIFY

ROOT = E.ROOT
DASH = ROOT / "results" / "dashboard.json"
ASSETS = ROOT / "docs" / "assets"
REAL = ROOT / "results" / "realcheck.json"
YEARS = [str(y) for y in range(2020, 2027)]
# FearGreedFlow dark theme
BG, PANEL, BORDER, GRID = "#000000", "#161616", "#2b2b2b", "#262626"
TEXT, SOFT = "#f2f2f2", "#9a9a9a"
ACCENT, BLUE, ORANGE, UP, DOWN, WARN = "#22c3ab", "#4fc3e8", "#ff9f0a", "#30cc5a", "#f63538", "#dca94c"
PALETTE = [ACCENT, BLUE, ORANGE, "#b48ead", "#e0af68", "#d0d0d0", "#f7768e", "#9ece6a", "#7aa2f7"]
CHART_KILL_R = 127.0  # the scoreboard chart's kill line only (the user's choice, 2026-12-12); bars under it show red
PERIODS = {**{y: (f"{y}-01-01", f"{y}-12-31") for y in YEARS[:-1]}, "2026": ("2026-01-01", FULL[1]),
           "2020-2023": ("2020-01-01", "2023-12-31"), "2024-2025": ("2024-01-01", "2025-12-31"), "full": FULL}


def short(name: str) -> str:
    """A strategy's name without its parenthetical notes."""
    return re.sub(r"\s*\(.*?\)", "", name)


def r2(x):
    """Round floats for a compact JSON file."""
    if isinstance(x, float):
        return round(x, 4) if np.isfinite(x) else None
    if isinstance(x, dict):
        return {k: r2(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [r2(v) for v in x]
    return x


def legs_text(legs, sell) -> str:
    """'sold 612P / 628C', 'bought 620C'."""
    return ("sold " if sell else "bought ") + " / ".join(f"{K:g}{'C' if cp > 0 else 'P'}" for cp, K in legs)


def strategy_block(s, ver: dict | None) -> tuple[dict, pd.DataFrame]:
    res = E.run(s, start=FULL[0], end=FULL[1], keep_paths=True)
    df = E.to_frame(res)
    trades = [dict(entry=t.entry_t.strftime("%Y-%m-%d %H:%M"), exit=t.exit_t.strftime("%Y-%m-%d %H:%M"),
                   side=int(t.side), option=legs_text(t.legs, t.sell), spot=t.spot, spot_exit=t.spot_exit, vol=t.vol,
                   value=t.value, exit_value=t.exit_value, risk=t.risk, r=t.r, reason=t.reason,
                   book=getattr(t, "book", "") if "book" in df else "")
              for t in df.itertuples()]
    sp = s.members[0].spec if s.members else s.spec
    block = dict(key=s.key, name=s.name, short=short(s.name), idea=s.idea, rules=s.rules, source=s.source,
                 positions=(s.spec.max_open or len(s.members)) if s.members else 1, offset=sp.offset,
                 exit_time=sp.exit_time,
                 periods={k: E.stats(res, *v) for k, v in PERIODS.items()}, yearly=E.yearly(res),
                 trades=trades, verify=ver)
    if ver:  # verify.json rounds to 2 decimals; use the exact total so +199.15 does not show as +199.2 here only
        exact = block["periods"]["full"]["net_r"]
        ver["base"]["net_r"] = exact
        for r in ver["stress"]:
            if "(base)" in r["label"]:
                r["net_r"] = exact
    return block, df


def main() -> None:
    res = json.loads(RESULTS.read_text())
    meta, rows = res["meta"], res["strategies"]
    vj = json.loads(VERIFY.read_text()) if VERIFY.exists() else {}
    ver = {o["key"]: o for o in vj.get("strategies", [])}
    sc = ROOT / "results" / "scorecard.json"
    card = json.loads(sc.read_text()) if sc.exists() else {}
    scores = {}
    if card.get("trials") == meta["trials"]:
        for r in card["strategies"]:
            k = r["key"]
            scores[k] = [r["passed"], r["real_quotes"]["passed"]]
            if k in meta["top"] and k in ver:
                ver[k]["deflated_sharpe"][str(meta["trials"])] = r["deflated_sharpe"]["value"]
    real = json.loads(REAL.read_text()) if REAL.exists() else None
    search = list(logged().values())
    sources = json.loads((ROOT / "data" / "sources.json").read_text())
    by = {s.key: s for s in STRATEGIES}
    blocks, frames = [], {}
    for k in meta["top"]:
        b, df = strategy_block(by[k], ver.get(k))
        blocks.append(b)
        frames[k] = df
        print(f"{k}: {len(df)} trades", flush=True)
    board = [dict(key=r["key"], name=r["name"], kind=r["kind"], source=r["source"], idea=r["idea"], rules=r["rules"],
                  status=r["status"], year1=r["year1"], full=r.get("full"), yearly=r.get("yearly"),
                  year1_slot=r.get("year1_slot"), full_slot=r.get("full_slot"),
                  round=round_of(r["key"]), score=scores.get(r["key"]))
             for r in rows]
    skipped = [x for x in sources["sessions_not_traded"] if FULL[0] <= x <= FULL[1]]
    out = dict(meta=dict(generated=datetime.now().strftime("%Y-%m-%d %H:%M"), goal_r=GOAL_R, kill_r=KILL_R,
                         target_r=TARGET_R, goal_years=meta["goal_years"], tried=meta["tried"], top=meta["top"],
                         round1=meta["round1"], round2=meta["round2"], round3=meta["round3"], round4=meta["round4"], round5=meta["round5"], round6=meta["round6"], round7=meta["round7"], round8=meta["round8"],
                         rounds=meta["rounds"], trials=meta["trials"],
                         searched=meta["searched"],
                         data_from=meta["data_from"], data_to=meta["data_to"], sessions_not_traded=skipped,
                         defaults=meta["defaults"],
                         model=dict(atm_m=E.ATM_M, smile_call=E.SMILE_CALL, smile_put=E.SMILE_PUT,
                                    cap_call=E.SMILE_ZMAX_CALL, cap_put=E.SMILE_ZMAX_PUT, call_z0=E.CALL_Z0,
                                    sticky=E.STICKY, rv_k=E.RV_K, rv_beta=E.RV_BETA)),
               board=board, strategies=blocks, realcheck=real, search=search,
               cross_walk_forward=vj.get("cross_walk_forward"),
               survivors=[{k: o[k] for k in ("key", "slots", "base", "periods", "neighbourhood", "random",
                                              "fragility", "deflated_sharpe")} | dict(
                   neighbourhood={k: v for k, v in o["neighbourhood"].items() if k != "grid"},
                   random={k: v for k, v in o["random"].items() if k != "values"}) for o in vj.get("strategies", [])])
    DASH.write_text(json.dumps(r2(out), separators=(",", ":"), default=str))
    print(f"{DASH.name}: {DASH.stat().st_size / 1e6:.2f} MB")
    scoreboard([r for r in rows if round_of(r["key"]) <= 9])
    charts(blocks, frames, real)
    showcase(by, ver)
    if scores:  # only when scorecard.json counts the same tries as results.json
        scorecard_chart(card)


# ---------------------------------------------------------------- charts

def _style(ax, title=None):
    ax.set_facecolor(PANEL)
    ax.tick_params(colors=SOFT, labelsize=8)
    for sp in ax.spines.values():
        sp.set_color(BORDER)
    ax.grid(color=GRID, lw=0.6)
    if title:
        ax.set_title(title, color=TEXT, fontsize=10, loc="left", pad=8, fontweight="bold")


def _fig(w, h, n=1, m=1):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "text.color": TEXT, "axes.labelcolor": SOFT})
    fig, ax = plt.subplots(n, m, figsize=(w, h), dpi=120)
    fig.patch.set_facecolor(BG)
    return plt, fig, ax


def _save(plt, fig, name):
    ASSETS.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(ASSETS / name, facecolor=fig.get_facecolor())
    plt.close(fig)


def _legend(ax, loc="upper left"):
    ax.legend(facecolor=PANEL, edgecolor=BORDER, labelcolor=TEXT, fontsize=8, loc=loc)


def scoreboard(rows):
    plt, fig, ax = _fig(11, 1.6 + 0.2 * len(rows))
    _style(ax, f"All {len(rows)} naked 0DTE strategies, R per option slot: 2024 decides (+{CHART_KILL_R:g}R or killed), "
                "then Jan 2020 - Nov 2026")
    y = np.arange(len(rows))[::-1]
    slot = lambda st: st["net_r"] / max(1, st.get("max_open") or 1)
    alive = [r["status"] != "killed" and slot(r["year1"]) >= CHART_KILL_R for r in rows]
    ax.barh(y, [slot(r["year1"]) for r in rows], 0.62, color=[ACCENT if a else "#5a2a2a" for a in alive],
            label="2024 R per option slot (the kill test)")
    full = [(yy, slot(r["full"])) for yy, r, a in zip(y, rows, alive) if a and r.get("full")]
    ax.scatter([f for _, f in full], [yy for yy, _ in full], marker="D", s=46, color=ORANGE, zorder=3,
               label="Jan 2020 - Nov 2026 R per option slot (survivors only)")
    ax.axvline(CHART_KILL_R, color=DOWN, ls="--", lw=1)
    ax.text(CHART_KILL_R - 2, y[0] + 0.45, f"kill line +{CHART_KILL_R:g}R", color=DOWN, fontsize=8, ha="right")
    ax.axvline(0, color=SOFT, lw=0.8)
    sold = [r["kind"].startswith("sold") for r in rows]
    tag = lambda r, s: "[sold] " if s else f"[round {round_of(r['key'])}] " if round_of(r["key"]) > 1 else ""
    ax.set_yticks(y, [f"{r['key']} {tag(r, s)}{textwrap.shorten(short(r['name']), 58, placeholder='...')}"
                      for r, s in zip(rows, sold)], fontsize=8)
    ax.set_xlabel("net R per option slot: net R / the most options open at once (1R = the premium paid)")
    _legend(ax, "lower right")
    _save(plt, fig, "scoreboard.png")


def stress_chart(checked, name) -> None:
    """One row per stress test, one column per strategy (stress_rows lists them in the same order for all)."""
    keep = [i for i, r in enumerate(checked[0]["verify"]["stress"]) if "(base)" not in r["label"] or r["family"] == "costs"]
    grid = np.array([[b["verify"]["stress"][i]["slot_r"] for b in checked] for i in keep])
    every = np.array([[all(b["verify"]["stress"][i][y] > 0 for y in YEARS) for b in checked] for i in keep])
    plt, fig, ax = _fig(11, 8.6)
    _style(ax, "R per slot, Jan 2020 - Nov 2026, under each stress test (green: every year positive; red: a loss)")
    from matplotlib.colors import ListedColormap
    ax.imshow(np.where(every & (grid > 0), 2, np.where(grid > 0, 1, 0)), aspect="auto", vmin=0, vmax=2,
              cmap=ListedColormap(["#5a2a2a", "#1f4f49", "#1e6b3a"]))
    for i in range(grid.shape[0]):
        for j in range(grid.shape[1]):
            ax.text(j, i, f"{grid[i, j]:+.0f}", ha="center", va="center", color=TEXT, fontsize=8)
    rows = [checked[0]["verify"]["stress"][i] for i in keep]
    base_off = checked[0]["offset"]

    def label(r):
        if r["family"] == "strike":
            d = float(r["label"].split(" ")[0]) - base_off
            return f"strike: {abs(d):g} expected moves {'further out' if d > 0 else 'nearer the money'}"
        return f"{r['family']}: " + re.sub(r"\s*\(.*", "", r["label"])
    ax.set_yticks(range(len(rows)), [label(r).replace("$", r"\$") for r in rows], fontsize=7.5)  # $ starts mathtext
    ax.set_xticks(range(len(checked)), [b["key"] for b in checked])
    ax.xaxis.tick_top()
    ax.grid(False)
    _save(plt, fig, name)


def showcase(by: dict, ver: dict) -> None:
    """The README's showcase (scorecard.json: most tests passed): R per slot on the model and at real quotes."""
    sc = ROOT / "results" / "scorecard.json"
    if not sc.exists() or "showcase" not in json.loads(sc.read_text()):
        return
    import realcheck
    from verify import model
    keys = json.loads(sc.read_text())["showcase"]
    f = realcheck.opra_fit()
    fit = dict(PRICE_FIT=(f["taus"], f["zs"], f["ratios"]))
    n = {k: (by[k].spec.max_open or len(by[k].members)) if by[k].members else 1 for k in keys}
    runs = {}
    for k in keys:
        runs[k] = E.to_frame(E.run(by[k], start=FULL[0], end=FULL[1], keep_paths=False)).sort_values("exit_t")
        with model(**fit):
            runs[k, "real"] = E.to_frame(E.run(by[k], start=FULL[0], end=FULL[1], keep_paths=False)).sort_values("exit_t")
    plt, fig, ax = _fig(11, 5.4)
    _style(ax, "The showcase: cumulative R per option slot from January 2020 (solid: model; dashed: real-quote prices)")
    for k, col in zip(keys, PALETTE):
        for real, ls in ((False, "-"), (True, "--")):
            df = runs[(k, "real") if real else k]
            ax.step(df["exit_t"], df["r"].cumsum() / n[k], where="post", color=col, lw=2.0 if not real else 1.4, ls=ls,
                    label=f"{k} {short(by[k].name)}{' at real quotes' if real else ''}: {df['r'].sum() / n[k]:+.1f}R a slot")
    for y in range(2021, 2027):
        ax.axvline(pd.Timestamp(f"{y}-01-01"), color=BORDER, lw=1)
    ax.axhline(0, color=SOFT, lw=0.6)
    ax.set_ylabel("cumulative R per option slot")
    ax.legend(facecolor=PANEL, edgecolor=BORDER, labelcolor=TEXT, fontsize=7.5, loc="upper left")
    _save(plt, fig, "showcase-equity.png")

    plt, fig, ax = _fig(11, 4.2)
    _style(ax, "The showcase: R per option slot by year (light: real-quote prices)")
    w = 0.8 / len(keys)
    for i, (k, col) in enumerate(zip(keys, PALETTE)):
        x = np.arange(len(YEARS)) + (i - (len(keys) - 1) / 2) * w
        for real, a in ((False, 1.0), (True, 0.45)):
            df = runs[(k, "real") if real else k]
            yr = df.groupby(df["entry_t"].dt.year)["r"].sum() / n[k]
            ax.bar(x + (w * 0.23 if real else -w * 0.23), [yr.get(int(y), 0.0) for y in YEARS], w * 0.44, color=col,
                   alpha=a, label=f"{k}{' at real quotes' if real else ''}")
    ax.axhline(0, color=SOFT, lw=0.8)
    ax.set_xticks(np.arange(len(YEARS)), [*YEARS[:6], "2026 to 30 Nov"])
    ax.set_ylabel("R per option slot")
    ax.legend(facecolor=PANEL, edgecolor=BORDER, labelcolor=TEXT, fontsize=7.5, loc="upper left", ncol=3)
    _save(plt, fig, "showcase-yearly.png")
    checked = [dict(key=k, offset=(by[k].members or (by[k],))[0].spec.offset, verify=ver[k]) for k in keys if k in ver]
    if checked:
        stress_chart(checked, "showcase-stress.png")


def scorecard_chart(card: dict) -> None:
    """Every strategy the scorecard ran: its Sharpe ratio at real quotes, coloured by tests passed at real quotes."""
    rows = sorted(card["strategies"], key=lambda r: (r.get("round") or 9, int(r["key"][1:])))
    plt, fig, ax = _fig(11, 1.6 + 0.17 * len(rows))
    _style(ax, f"The quant scorecard, Jan 2020 - Nov 2026, at real-quote prices ({card['trials']} tries counted): "
               "Sharpe ratio and tests passed")
    y = np.arange(len(rows))[::-1]
    col = {4: UP, 3: BLUE, 2: ORANGE}
    real = [r["real_quotes"]["passed"] for r in rows]
    sr = [r["real_quotes"]["deflated_sharpe"]["sharpe_annual"] for r in rows]
    ax.barh(y, sr, 0.62, color=[col.get(p, DOWN) for p in real])
    for yy, s, r, p in zip(y, sr, rows, real):
        ax.text(max(s, 0) + 0.05, yy, f"{p}/4 real quotes · {r['passed']}/4 model", va="center", color=SOFT, fontsize=7)
    ax.set_yticks(y, [f"{r['key']} [round {r.get('round') or 9}] {textwrap.shorten(short(r['name']), 52, placeholder='...')}"
                      for r in rows], fontsize=7.5)
    ax.axvline(0, color=SOFT, lw=0.8)
    ax.set_xlim(min(0, min(sr)) - 0.2, max(sr) + 1.6)
    ax.set_xlabel("annualised Sharpe ratio of daily R at real-quote prices (green: 4 of 4 tests passed; blue: 3; "
                  "orange: 2; red: fewer)")
    _save(plt, fig, "scorecard.png")


def charts(blocks, frames, real) -> None:
    # 1. equity curves of the top 3
    plt, fig, ax = _fig(11, 5.4)
    _style(ax, "Cumulative R from January 2020: the top 3")
    for b, col in zip(blocks, PALETTE):
        df = frames[b["key"]]
        tag = "one position" if b["positions"] == 1 else f"up to {b['positions']} open"
        ax.step(df["exit_t"], df["r"].cumsum(), where="post", color=col, lw=2.0,
                label=f"{b['key']} {b['short']} ({tag}): {df['r'].sum():+.1f}R")
    ax.axvspan(pd.Timestamp("2024-01-01"), pd.Timestamp("2024-12-31"), color=ACCENT, alpha=0.07)
    ax.text(pd.Timestamp("2024-01-20"), ax.get_ylim()[1] * 0.95, f"2024: the kill test (+{KILL_R:g}R)", color=ACCENT,
            fontsize=8, va="top")
    ax.text(pd.Timestamp("2020-01-20"), ax.get_ylim()[1] * 0.95, "2020-2023: never run before round 9", color=SOFT,
            fontsize=8, va="top")
    for y in range(2021, 2027):
        ax.axvline(pd.Timestamp(f"{y}-01-01"), color=BORDER, lw=1)
    ax.axhline(0, color=SOFT, lw=0.6)
    ax.set_ylabel("cumulative R")
    _legend(ax, "lower right")
    _save(plt, fig, "equity-curve.png")

    # 2. net R by year
    plt, fig, ax = _fig(11, 4.2)
    _style(ax, "Net R by year: 2020-2023 never run before round 9, 2024 the kill test, 2026 to 30 Nov")
    w = 0.8 / len(blocks)
    for i, (b, col) in enumerate(zip(blocks, PALETTE)):
        ax.bar(np.arange(len(YEARS)) + (i - (len(blocks) - 1) / 2) * w, [b["yearly"].get(int(y), 0.0) for y in YEARS],
               w * 0.92, color=col, label=b["key"])
    ax.axhline(0, color=SOFT, lw=0.8)
    ax.set_xticks(np.arange(len(YEARS)), [*YEARS[:4], "2024 (kill test)", "2025", "2026 to 30 Nov"])
    ax.set_ylabel("net R")
    _legend(ax, "upper right")
    _save(plt, fig, "yearly.png")

    checked = [b for b in blocks if b["verify"]]
    if not checked:
        return
    stress_chart(checked, "stress.png")

    # 4. coin-flip controls
    plt, fig, axes = _fig(18, 3.6, 1, len(checked))
    for ax, b in zip(np.atleast_1d(axes), checked):
        rnd, base = b["verify"]["random"], b["verify"]["base"]["net_r"]
        _style(ax, f"{b['key']}: 200 coin-flip directions")
        ax.hist(rnd["values"], bins=30, color="#4a4a4a")
        ax.axvline(base, color=ACCENT, lw=2.2, label=f"{b['key']} {base:+.1f}R")
        ax.axvline(rnd["median"], color=SOFT, ls="--", lw=1, label=f"coin-flip median {rnd['median']:+.1f}R")
        ax.set_xlabel(f"net R ({rnd['at_or_above']} of 200 at or above the strategy)")
        _legend(ax)
    _save(plt, fig, "random-direction.png")

    # 5. the neighbourhood: 243 settings each, 2020-2023 R per slot (the years no test had seen)
    plt, fig, axes = _fig(18, 4.4, 1, len(checked))
    for ax, b in zip(np.atleast_1d(axes), checked):
        nb, n = b["verify"]["neighbourhood"], b["verify"]["slots"]
        g = sorted(nb["grid"], key=lambda x: (x["ema"], x["band"], x["off"], x["exit"], x["start"]))
        early = np.array([sum(x[y] for y in YEARS[:4]) / n for x in g]).reshape(9, 27)
        _style(ax, f"{b['key']}: {nb['profitable']['early']} of {nb['n']} settings profitable on 2020-2023")
        im = ax.imshow(early, aspect="auto", cmap="RdYlGn", vmin=-max(abs(early).max(), 1), vmax=max(abs(early).max(), 1))
        ax.set_yticks(range(9), [f"EMA x{e:g}, band {d:+g}" for e in (0.8, 1.0, 1.2) for d in (-0.25, 0, 0.25)],
                      fontsize=7)
        ax.set_xticks([4, 13, 22], ["strike -0.25", "strike +0", "strike +0.25"], fontsize=7)
        ax.set_xlabel("each block: exit 15:00 / 15:30 / 15:55 x first entry -15 / 0 / +15 min", fontsize=7)
        ax.grid(False)
        fig.colorbar(im, ax=ax, fraction=0.03).ax.tick_params(colors=SOFT, labelsize=7)
    _save(plt, fig, "neighbourhood.png")

    # 6. the model against calls bought at real OPRA asks
    if real:
        plt, fig, ax = _fig(11, 3.6)
        _style(ax, f"Calls bought at real OPRA asks and held to expiry vs the model, {real['sessions']} sessions "
                   f"{real['first']} to {real['last']}")
        offs = list(real["by_offset"])
        x = np.arange(len(offs))
        ax.bar(x - 0.18, [real["by_offset"][o]["real_r"] for o in offs], 0.34, color=ACCENT, label="real OPRA asks")
        ax.bar(x + 0.18, [real["by_offset"][o]["model_r"] for o in offs], 0.34, color=ORANGE, label="model")
        ax.set_xticks(x, [f"{o} expected moves out" for o in offs])
        ax.axhline(0, color=SOFT, lw=0.8)
        ax.set_ylabel("R per call, all entry hours")
        _legend(ax)
        _save(plt, fig, "real-check.png")
    print("charts:", ", ".join(sorted(p.name for p in ASSETS.glob("*.png"))))


if __name__ == "__main__":
    main()
