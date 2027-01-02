"""Self-checks for the option model and the trade loop. python test_engine.py"""
from multiprocessing import Pool

import numpy as np

import engine as E

YEAR_MIN = 390 * 252  # tests price on a flat clock: tau in years of session minutes


def test_pricing():
    rng = np.random.default_rng(0)
    S = rng.uniform(400, 700, 2000)
    K = np.round(S + rng.uniform(-15, 15, 2000))
    tau, vol = rng.uniform(0, 390, 2000) / YEAR_MIN, rng.uniform(0.1, 0.6, 2000)
    c, p = E.option(1, S, K, tau, vol), E.option(-1, S, K, tau, vol)
    assert np.all(c >= np.maximum(S - K, 0) - 1e-9) and np.all(p >= np.maximum(K - S, 0) - 1e-9), "above intrinsic"
    assert np.allclose(c - p, S - K), "put-call parity at zero rates"
    assert np.isclose(E.option(1, 101.0, 100.0, 0.0, 0.2), 1.0) and np.isclose(E.option(-1, 101.0, 100.0, 0.0, 0.2), 0.0)
    t = 120 / YEAR_MIN
    # no strike arbitrage with the calibrated smile: calls cheapen as the strike rises, puts as it falls
    for tt in (10 / YEAR_MIN, t, 380 / YEAR_MIN):
        Ks = np.linspace(440, 560, 2401)
        assert np.all(np.diff(E.option(1, 500.0, Ks, tt, 0.25)) <= 1e-9)
        assert np.all(np.diff(E.option(-1, 500.0, Ks, tt, 0.25)) >= -1e-9)
    assert np.isclose(E.side_cost(E.Spec()), 0.014)
    assert E.legs_for(1, E.Spec()) == (1,) and E.legs_for(-1, E.Spec()) == (-1,)
    assert E.legs_for(1, E.Spec(sell=True)) == (-1,) and E.legs_for(-1, E.Spec(sell=True, pair=True)) == (1, -1)


def test_trades():
    from strategies import STRATEGIES
    by = {s.key: s for s in STRATEGIES}
    # bought: R never below -1, one position at a time, flat by the exit time, same day
    df = E.to_frame(E.run(by["N01"], start="2024-01-01", end="2024-12-31"))
    assert len(df) > 200 and (df["r"] >= -1 - 1e-12).all(), "a bought option loses at most 1R"
    assert np.allclose(df["risk"], df["value"] + E.side_cost(E.Spec()))
    x = df["exit_t"].dt.hour * 60 + df["exit_t"].dt.minute
    assert (x <= 15 * 60 + 55).all() and (df["exit_t"].dt.date == df["entry_t"].dt.date).all()
    assert (df["exit_t"].values[:-1] <= df["entry_t"].values[1:]).all(), "one position at a time"
    # bought with a bracket: exits at the levels or worse on a gap
    df = E.to_frame(E.run(by["N13"], start="2024-01-01", end="2024-06-30"))
    st = df[df["reason"] == "option stop"]
    assert len(st) and (st["exit_value"] <= 0.5 * st["value"] + 1e-9).all()
    tg = df[df["reason"] == "target"]
    assert len(tg) and (tg["exit_value"] >= 2 * tg["value"] - 1e-9).all()
    # sold: a stop exit loses at least 1R (exactly 1R unless it gapped), a win at most the credit
    for k in ("N15", "N17"):
        df = E.to_frame(E.run(by[k], start="2024-01-01", end="2024-12-31"))
        sp = by[k].spec
        cost = len(E.legs_for(1, sp)) * E.side_cost(sp)
        assert np.allclose(df["risk"], (sp.stop - 1) * df["value"] + 2 * cost)
        st = df[df["reason"] == "option stop"]
        assert len(st) and (st["r"] <= -1 + 1e-9).all() and np.isclose(st["r"].max(), -1)
        assert (df["r"] <= (df["value"] - cost) / df["risk"] + 1e-9).all(), "a sold option earns at most its credit"
        x = df["exit_t"].dt.hour * 60 + df["exit_t"].dt.minute
        assert (x <= 16 * 60).all()
    try:
        E.run(by["N15"], E.Spec(sell=True, stop=0.0))
        raise AssertionError("a sold option without a stop must be refused")
    except ValueError:
        pass


def test_round2_signals():
    """The signal families added in round 2: bounded ratios, the z-score formula, no signal before its data exists."""
    import strategies as ST
    d = E.load()
    er = ST.session_er(d)
    assert np.nanmin(er) >= 0 and np.nanmax(er) <= 1 + 1e-9, "efficiency ratio in [0, 1]"
    z, i, k = ST.z_move(d), 500, 20  # slot 20 closes at 11:15, 105 minutes after the open
    want = np.log(d["C"][i, k] / d["O"][i]) / (d["vol"][i] * np.sqrt(d["tau"][0] - d["tau"][105]))
    assert np.isclose(z[i, k], want), "z = ln(close / open) / (VXN x sqrt(variance time elapsed))"
    spec = E.Spec(window_start="09:50", window_end="15:00")
    ib = ST.initial_balance(d, spec, ib="09:45", stop="mid")
    assert not (ib["long"] | ib["short"])[:, :3].any(), "no breakout before the range is complete"
    j = np.argwhere(ib["long"])[0]
    assert ib["stop"][j[0], j[1]] < d["C"][j[0], j[1]], "a long's stop sits below its entry close"
    for fn in (ST.keltner, ST.ema_cross, ST.supertrend, ST.zscore_momentum, ST.prior_day_break, ST.donchian,
               ST.bollinger, ST.squeeze, ST.macd, ST.rsi_shift, ST.adx_dmi, ST.psar, ST.heikin_ashi, ST.vol_breakout,
               ST.pivots, ST.regression_t, ST.elder_impulse, ST.hull_turn, ST.twap_reclaim, ST.ichimoku,
               ST.rsi2_pullback):
        s = fn(d, E.Spec(window_start="10:00", window_end="15:00"))
        assert not (s["long"] & s["short"]).any(), f"{fn.__name__}: long and short at once"
        on = np.flatnonzero((s["long"] | s["short"]).any(axis=0))
        # mark-based families check 10:00 to 15:00 inclusive (as N04 does); the others stop before 15:00
        assert on.min() >= ST._slot("10:00") and on.max() <= ST._slot("15:00"), f"{fn.__name__}: outside the window"



def test_time_stop():
    """N49's time stop: only losing options, only once 45 minutes have passed."""
    import strategies as ST
    by = {s.key: s for s in ST.STRATEGIES}
    df = E.to_frame(E.run(by["N49"], start="2024-01-01", end="2024-06-30", keep_paths=False))
    ts = df[df["reason"] == "time stop"]
    assert len(ts) > 0, "some options hit the time stop"
    assert ((ts["exit_t"] - ts["entry_t"]).dt.total_seconds() >= 45 * 60).all(), "never before 45 minutes"
    assert (ts["exit_value"] < ts["value"]).all() and (ts["r"] < 0).all(), "only options under water"



def test_position_cap():
    """A portfolio's max_open: never more options open than the cap, and the cap only removes trades."""
    import strategies as ST
    from dataclasses import replace
    by = {s.key: s for s in ST.STRATEGIES}
    free = E.run(by["N82"], start="2024-01-01", end="2024-06-30", keep_paths=False)
    capped = E.run(by["N82"], replace(by["N82"].spec, max_open=2), "2024-01-01", "2024-06-30", keep_paths=False)
    assert E.max_open(capped["trades"]) <= 2 < E.max_open(free["trades"])
    key = lambda t: (t["entry_t"], t["book"], t["exit_t"])
    assert {key(t) for t in capped["trades"]} <= {key(t) for t in free["trades"]}, "the cap only skips trades"


def test_sided():
    """Round 8's per-side rules only remove entries: None drops a side, () keeps it, a gate keeps a subset."""
    import strategies as ST
    d = E.load()
    sp = E.Spec(**ST.R3)
    base = ST.keltner(d, sp, ema=30)
    puts = ST.sided(d, sp, ST.keltner, ema=30, calls=None)
    day = ST.sided(d, sp, ST.keltner, ema=30, calls=(("day", 0.0),))
    z = ST.z_move(d)
    assert not puts["long"].any() and (puts["short"] == base["short"]).all()
    assert (day["short"] == base["short"]).all() and not (day["long"] & ~base["long"]).any()
    with np.errstate(invalid="ignore"):
        assert (z[day["long"]] > 0).all() and day["long"].sum() < base["long"].sum()


def test_verify_variant():
    """verify.py's neighbourhood steps reach every playbook's own spec and Keltner parameters, relative to each."""
    import verify as V
    n109 = V.variant(V.BY["N109"], dict(off=0.25, start=15, ema=1.2, band=-0.25))
    assert [m.spec.offset for m in n109.members] == [0.5, 0.75, 0.75, 0.5, 0.5]
    assert all(m.spec.window_start == "10:15" for m in n109.members)
    assert n109.members[1].params == dict(mult=2.75, ema=24) and n109.members[3].params == V.BY["N109"].members[3].params
    assert V.variant(V.BY["N145"], dict(ema=0.8, band=0.25)).params == dict(ema=24, call_mult=2.75, put_mult=2.25)
    assert V.variant(V.BY["N149"], {}) == V.BY["N149"]


def test_round12():
    import strategies as ST
    from run import round_of
    from verify import BY, variant

    singles = [BY[f"N{i}"] for i in range(176, 188)]
    mixes = [BY[f"N{i}"] for i in range(188, 196)]
    assert [round_of(k) for k in ("N170", "N171", "N175", "N176", "N195")] == [10, 11, 11, 12, 12]
    assert len({s.params["factor"] for s in singles}) == 12
    assert all(len(s.members) >= 2 and all(m in singles for m in s.members) for s in mixes)
    d = E.load()
    activity = {}
    for s in singles:
        sig = s.signals(d, s.spec)
        k = ST._slot(s.spec.window_start)
        active = sig["long"] | sig["short"]
        assert np.flatnonzero(active.any(axis=0)).tolist() == [k]
        assert not (sig["long"] & sig["short"]).any()
        activity[s.key] = active[:, k]
        if s.spec.sell:
            assert not sig["short"].any() and s.spec.pair and s.spec.stop > 1
            assert not (activity[s.key] & ~ST._gate(d, "calm", 60, 1)[:, 0]).any()
        # Removing later closes cannot change the decision. A missing decision bar must suppress it.
        partial = dict(d, C=d["C"].copy(), J=d["J"].copy())
        partial["C"][:, k + 1:] = np.nan
        i = np.flatnonzero(active[:, k])[0]
        partial["J"][i, k] = -1
        check = s.signals(partial, s.spec)
        for side in ("long", "short"):
            expected = sig[side].copy()
            expected[i, k] = False
            np.testing.assert_array_equal(check[side], expected)
    for key in ("N188", "N189"):
        a, b = BY[key].members
        assert BY[key].spec.max_open == 1 and not (activity[a.key] & activity[b.key]).any()
    shifted = variant(BY["N194"], dict(start=-15, ema=1.2, band=0.25, off=0.25))
    assert [m.spec.window_start for m in shifted.members] == ["10:15", "10:15", "10:45"]
    assert [m.spec.offset for m in shifted.members] == [-0.25, 1.75, 1.75]
    assert [m.params["threshold"] for m in shifted.members] == [0.6, 0.35, 0.85]
    assert all(m.params["n"] == 7 for m in shifted.members)


def test_round13():
    """Round 13: Alpha158 factors match their formulas, Tukey's fences ignore the row they judge, the rolling model
    uses only sessions before each month, and every new signal stays in its window."""
    import strategies as ST
    d = E.load()
    h, l, i, n = d["h5"], d["l5"], 5000, 20
    assert np.isclose(ST._alpha("imxd", n)[i], (h[i - n + 1:i + 1].argmax() - l[i - n + 1:i + 1].argmin()) / n)
    lo, hi = l[i - n + 1:i + 1].min(), h[i - n + 1:i + 1].max()
    assert np.isclose(ST._alpha("rsv", n)[i], 2 * (d["c5"][i] - lo) / (hi - lo + 1e-12) - 1)
    for f in ST.FACTORS:
        assert np.nanmax(np.abs(ST._alpha(f, n))) <= 1 + 1e-9, f"{f} within -1..1"
    x = np.arange(100.0)[:, None]
    flo, fhi = ST._fences(x, 20)
    assert np.isclose(fhi[50, 0], 44.25 + 1.5 * 9.5), "Q3 + 1.5 IQR of rows 30-49, not row 50"
    # the rolling model refitted with every session from June 2024 on scrambled: forecasts before June unchanged
    sp = E.Spec(**ST.R3)
    a = ST.rolling_model(d, sp)
    cut = int(np.searchsorted(d["days"], np.datetime64("2024-06-01")))
    dd = dict(d, C=d["C"].copy())
    dd["C"][cut:] = dd["C"][cut:][::-1]
    b = ST.rolling_model(dd, sp)
    assert (a["long"][:cut] == b["long"][:cut]).all() and (a["short"][:cut] == b["short"][:cut]).all()
    for fn in (ST.alpha_cross, ST.wide_candle, ST.line_pullback, ST.rolling_model, ST.tukey_break):
        s = fn(d, sp)
        assert not (s["long"] & s["short"]).any(), f"{fn.__name__}: long and short at once"
        on = np.flatnonzero((s["long"] | s["short"]).any(axis=0))
        assert on.min() >= ST._slot("10:00") and on.max() <= ST._slot("15:00"), f"{fn.__name__}: outside the window"


def _same_run(_):
    """One of several workers that all simulate and store the same run at once."""
    import verify as V
    s = V.BY["N216"].members[2]
    return sum(t["r"] for _ in range(3) for t in E.run(s, start="2024-01-01", end="2024-03-31", keep_paths=False)["trades"])


def test_compiled_and_cached():
    """The compiled pricing matches numpy and the normal distribution; a run read back from the cache is the run that
    was simulated; and what a run depends on (spec, constants, signal code outside strategies.py) changes its file."""
    import math
    from statistics import NormalDist
    import verify as V
    xs, ys = np.array([-1.0, 0.0, 0.5, 2.0]), np.array([3.0, 1.0, 4.0, 2.0])
    for x in (-2.0, -1.0, -0.3, 0.0, 0.2, 1.7, 2.0, 9.0):
        assert np.isclose(E._interp(x, xs, ys), np.interp(x, xs, ys))
    sq = 0.2 * math.sqrt(0.002)
    d1 = (math.log(500 / 503) + 0.5 * sq * sq) / sq
    assert np.isclose(E.call(500, 503, 0.002, 0.2), 500 * NormalDist().cdf(d1) - 503 * NormalDist().cdf(d1 - sq), atol=1e-9)
    s, window = V.BY["N216"].members[2], dict(start="2024-01-01", end="2024-06-30")
    file = E._run_file(s, s.spec, window["start"], window["end"])
    file.unlink(missing_ok=True)
    fresh, again, full = (E.run(s, **window, keep_paths=k) for k in (False, False, True))
    assert file.exists() and fresh == again and len(fresh["trades"]) > 20
    assert [t["r"] for t in full["trades"]] == [t["r"] for t in fresh["trades"]], "keeping paths changes no trade"
    file.unlink()
    file.mkdir()  # a file that cannot be read: the run is simulated again
    assert E.run(s, **window, keep_paths=False) == fresh
    file.rmdir()
    with V.model(SMILE_PUT=0.06):
        assert E._run_file(s, s.spec, window["start"], window["end"]) != file
        assert [t["r"] for t in E.run(s, **window, keep_paths=False)["trades"]] != [t["r"] for t in fresh["trades"]]
    shared = E._run_file(s, s.spec, "2024-01-01", "2024-03-31")
    with Pool(4) as pool:  # workers racing to write one file neither crash nor disagree, and leave nothing half-written
        for _ in range(3):
            shared.unlink(missing_ok=True)
            assert len(set(pool.map(_same_run, range(8), chunksize=1))) == 1
    assert shared.exists() and not [f for f in shared.parent.glob(f"{shared.stem}.*") if f != shared]
    assert E._run_file(s, E.replace(s.spec, stop=3.0), window["start"], window["end"]) != file
    assert E._run_file(E.replace(s, fn=lambda d, spec: None), s.spec, window["start"], window["end"]) is None


def test_round14():
    """Round 14: calm and stormy sessions never overlap, so sharing slots skips no trade; puts are sold on calm days
    only; and the put fit keeps put prices rising with the strike."""
    import strategies as ST
    import realcheck
    from verify import BY, model, slots, variant
    d = E.load()
    calm, storm = ST._gate(d, "calm", 60, 1)[:, 0], ST._gate(d, "storm", 60, 1)[:, 0]
    assert not (calm & storm).any() and (calm | storm)[60:].all()
    for i in range(216, 226):
        s = BY[f"N{i}"]
        puts = [m for m in s.members if m.spec.sell]
        always = [m for m in s.members if not m.spec.sell and ST.STORM not in m.params.get("calls", ())]
        assert max(len(puts), len(s.members) - len(puts) - len(always)) + len(always) == slots(s) == s.spec.max_open
        for m in puts:
            sig = m.signals(d, m.spec)
            assert not sig["short"].any() and not (sig["long"].any(axis=1) & ~calm).any()
    s = BY["N219"]
    window = dict(start="2024-01-01", end="2024-12-31", keep_paths=False)
    assert len(E.run(s, **window)["trades"]) == sum(len(E.run(m, **window)["trades"]) for m in s.members)
    moved = variant(s, dict(start=-15, band=0.25))
    assert [m.spec.window_start for m in moved.members] == ["09:45", "09:45", "09:45", "09:45", "10:15", "10:45"]
    assert moved.members[3].params["at"] == "09:45" and moved.members[3].spec.stop == 2.25
    if realcheck.GRID.exists():
        f = realcheck.put_fit()
        with model(PRICE_FIT=(f["taus"], f["zs"], f["ratios"])):
            for k in (30, 150, 270):
                v = [float(E.option(-1, 600.0, K, d["tau"][k], 0.15, 1.0, 600.0)) for K in np.arange(580.0, 601.0)]
                assert np.all(np.diff(v) > 0), "a put struck higher is worth more"


def test_round15():
    """Round 15's rules read only what was known: scrambling later sessions, or later candles of the same session, changes
    no signal already given. Its bought-only strategies hold no short option, and shared slots never skip a trade."""
    import strategies as ST
    from verify import BY, slots
    d, sp = E.load(), E.Spec(**ST.R3)
    cut, k = int(np.searchsorted(d["days"], np.datetime64("2024-06-01"))), ST._slot("12:00")
    later = dict(d, C=d["C"].copy())
    later["C"][cut:] = later["C"][cut:][::-1]
    later["C"][:, k + 1:] = np.nan
    for fn in (ST.dual_thrust, ST.r_breaker, ST.cusum_events, ST.internal_bar_strength):
        a, b = fn(d, sp), fn(later, sp)
        for side in ("long", "short"):
            assert (a[side][:cut, :k + 1] == b[side][:cut, :k + 1]).all(), fn.__name__
        on = np.flatnonzero((a["long"] | a["short"]).any(axis=0))
        assert not (a["long"] & a["short"]).any() and on.min() >= ST._slot("10:00") and on.max() < ST._slot("15:00")
    vr, c = ST._variance_ratio(), np.log(d["c5"])
    i = 5000
    one, six = np.diff(c[i - 78:i + 1]), c[i - 77:i + 1] - c[i - 83:i - 5]
    assert np.isclose(vr[i], six.var(ddof=1) / (6 * one.var(ddof=1)))
    window = dict(start="2024-01-01", end="2024-12-31", keep_paths=False)
    for n in range(226, 236):
        s = BY[f"N{n}"]
        assert any(m.spec.sell for m in s.members) == (n <= 230)
        t = E.run(s, **window)["trades"]
        assert len(t) == sum(len(E.run(m, **window)["trades"]) for m in s.members) and E.max_open(t) <= slots(s)


def test_round16():
    """Round 16's rules read only what was known; its afternoon signals enter from 13:00; its slots are shared, so a mix
    holds no more options than it says; N241-N245 only buy."""
    import strategies as ST
    from verify import BY, slots
    d, sp = E.load(), E.Spec(**ST.R3)
    cut, k = int(np.searchsorted(d["days"], np.datetime64("2024-06-03"))), ST._slot("12:00")
    seen = np.searchsorted(d["e5"], d["day0"][cut] + 12 * 60, "right")  # candles closed by 12:00 on session cut
    later = dict(d, C=d["C"].copy(), h5=d["h5"].copy(), l5=d["l5"].copy(), c5=d["c5"].copy())
    later["C"][cut, k + 1:], later["C"][cut + 1:] = 1.0, later["C"][cut + 1:][::-1]
    for f, x in (("h5", 9e3), ("l5", 1.0), ("c5", 1.0)):
        later[f][seen:] = x
    for fn in (ST.overnight_range, ST.signed_jump, ST.consensus, ST.trend_scan):
        a, b = fn(d, sp), fn(later, sp)
        for f in ("long", "short", "exit_long", "exit_short"):
            assert (a[f][:cut] == b[f][:cut]).all() and (a[f][cut, :k + 1] == b[f][cut, :k + 1]).all(), (fn.__name__, f)
        assert (a["long"].sum() > 500) and (a["short"].sum() > 500) and not (a["long"] & a["short"]).any()
    i = cut - 100
    night = (d["e5"] > d["day0"][i] - 360) & (d["e5"] <= d["day0"][i] + 570)
    H, L = ST._overnight(d)
    assert (H[i, 0], L[i, 0]) == (d["h5"][night].max(), d["l5"][night].min())
    n = ST._broken(d)
    assert np.abs(n).max() == 8 and (np.sign(n[n >= 6]) == 1).all()
    window = dict(start="2024-01-01", end="2024-12-31", keep_paths=False)
    for key in range(236, 246):
        s = BY[f"N{key}"]
        assert any(m.spec.sell for m in s.members) == (key <= 240)
        t, alone = E.run(s, **window)["trades"], [E.run(m, **window)["trades"] for m in s.members]
        assert E.max_open(t) <= slots(s) and (len(t) < sum(map(len, alone))) == (len(s.members) > slots(s))
        for m, own in zip(s.members, alone):
            if m.spec.window_start == "13:00":
                assert own and min(x["entry_t"] % 1440 for x in own) >= 13 * 60


def test_round17():
    """Round 17's rules read only what was known, meta_label's model included; it only drops signals of its own rule;
    N251-N255 only buy."""
    import strategies as ST
    from verify import BY, slots
    d, sp = E.load(), E.Spec(**ST.R3)
    cut, k = int(np.searchsorted(d["days"], np.datetime64("2024-06-12"))), ST._slot("12:00")
    seen = np.searchsorted(d["e5"], d["day0"][cut] + 12 * 60, "right")
    later = dict(d, **{f: np.array(d[f]) for f in ("C", "O", "P", "vol", "rv_q", "h5", "l5", "c5")})
    later["C"][cut, k + 1:], later["rv_q"][cut, 12 * 60 - 570 + 1:] = 1.0, 9.0
    for f in ("C", "O", "P", "vol", "rv_q"):
        later[f][cut + 1:] = later[f][cut + 1:][::-1]
    for f, x in (("h5", 9e3), ("l5", 1.0), ("c5", 1.0)):
        later[f][seen:] = x
    for fn, kw in ((ST.fresh_variation, {}), (ST.acceptance, {}), (ST.meta_label, {}), (ST.meta_label, dict(on="Camarilla", level=1.1))):
        a, b = fn(d, sp, **kw), fn(later, sp, **kw)
        for f in ("long", "short", "exit_long", "exit_short"):
            assert (a[f][:cut] == b[f][:cut]).all() and (a[f][cut, :k + 1] == b[f][cut, :k + 1]).all(), (fn.__name__, kw, f)
        assert (a["long"].sum() > 500) and (a["short"].sum() > 500) and not (a["long"] & a["short"]).any()
        on = np.flatnonzero((a["long"] | a["short"]).any(axis=0))
        assert on.min() >= ST._slot("10:00") and on.max() < ST._slot("15:00")
    rule, kept = ST.pivots(d, sp, kind="camarilla"), ST.meta_label(d, sp, on="Camarilla", level=1.1)
    assert not (kept["long"] & ~rule["long"]).any() and kept["long"].sum() < rule["long"].sum()
    window = dict(start="2024-01-01", end="2024-12-31", keep_paths=False)
    for key in range(246, 256):
        s = BY[f"N{key}"]
        assert any(m.spec.sell for m in s.members) == (key <= 250)
        assert E.max_open(E.run(s, **window)["trades"]) <= slots(s)


def test_round18():
    """Round 18's rules read only what was known; no playbook of N256-N265 computes a z-score or a Camarilla line; N262-N265
    only buy."""
    import strategies as ST
    from verify import BY, slots
    d, sp = E.load(), E.Spec(**ST.R3)
    cut, k = int(np.searchsorted(d["days"], np.datetime64("2024-06-12"))), ST._slot("12:00")
    seen = np.searchsorted(d["e5"], d["day0"][cut] + 12 * 60, "right")
    later = dict(d, **{f: np.array(d[f]) for f in ("C", "O", "P", "vol", "h5", "l5", "c5", "atr5")})
    later["C"][cut, k + 1:] = 1.0
    for f in ("C", "O", "P", "vol"):
        later[f][cut + 1:] = later[f][cut + 1:][::-1]
    for f, x in (("h5", 9e3), ("l5", 1.0), ("c5", 1.0), ("atr5", 9.0)):
        later[f][seen:] = x
    for fn in (ST.noise_variation, ST.hawkes_jumps, ST.crabel_stretch, ST.value_area, ST.noise_acceptance):
        for kw in ({}, dict(base=fn, calls=(ST._TREND38, ST._WITH_GAP), puts=(ST._TREND38, ST._WITH_GAP))):
            a, b = (ST.sided if kw else fn)(d, sp, **kw), (ST.sided if kw else fn)(later, sp, **kw)
            for f in ("long", "short", "exit_long", "exit_short"):
                assert (a[f][:cut] == b[f][:cut]).all() and (a[f][cut, :k + 1] == b[f][cut, :k + 1]).all(), (fn.__name__, kw, f)
            assert a["long"].sum() > 300 and a["short"].sum() > 300 and not (a["long"] & a["short"]).any()
            on = np.flatnonzero((a["long"] | a["short"]).any(axis=0))
            assert on.min() >= ST._slot("10:00") and on.max() < ST._slot("15:00")
    # the user's rule for this round: the banned functions raise, and every playbook must still give its signals
    def banned(*a, **kw):
        raise AssertionError("a z-score or Camarilla line was used")
    window, old = dict(start="2024-01-01", end="2024-12-31", keep_paths=False), {f: getattr(ST, f) for f in ("z_move", "pivots")}
    try:
        for f in old:
            setattr(ST, f, banned)
        for key in range(256, 266):
            for m in BY[f"N{key}"].members:
                m.signals(d, m.spec)
    finally:
        for f, v in old.items():
            setattr(ST, f, v)
    for key in range(256, 266):
        s = BY[f"N{key}"]
        assert any(m.spec.sell for m in s.members) == (key <= 261)
        assert E.max_open(E.run(s, **window)["trades"]) <= slots(s)


def test_round19():
    """The checklist and gap and go read only what was known, asking for more of the four never adds a signal, and N266-N275
    only buy, without a z-score or a Camarilla line."""
    import strategies as ST
    from verify import BY, slots
    d, sp = E.load(), E.Spec(**ST.R3)
    cut, k = int(np.searchsorted(d["days"], np.datetime64("2024-06-12"))), ST._slot("12:00")
    seen = np.searchsorted(d["e5"], d["day0"][cut] + 12 * 60, "right")
    later = dict(d, **{f: np.array(d[f]) for f in ("C", "O", "P", "vol", "rv_q", "h5", "l5", "c5", "atr5")})
    later["C"][cut, k + 1:], later["rv_q"][cut, 12 * 60 - 570 + 1:] = 1.0, 9.0
    for f in ("C", "O", "P", "vol", "rv_q"):
        later[f][cut + 1:] = later[f][cut + 1:][::-1]
    for f, x in (("h5", 9e3), ("l5", 1.0), ("c5", 1.0), ("atr5", 9.0)):
        later[f][seen:] = x
    a, b = ST.gap_go(d, sp), ST.gap_go(later, sp)
    for f in ("long", "short", "exit_long", "exit_short"):
        assert (a[f][:cut] == b[f][:cut]).all() and (a[f][cut, :k + 1] == b[f][cut, :k + 1]).all(), f
    assert a["long"].sum() > 300 and a["short"].sum() > 300 and not (a["long"] & a["short"]).any()
    for side in (1, -1):
        now, then = ([ST._gate(x, *ST._CHECKS(n), side) for n in range(5)] for x in (d, later))
        assert now[0].all() and all((more <= less).all() for less, more in zip(now, now[1:])) and now[4].any()
        for x, y in zip(now, then):
            assert (x[:cut] == y[:cut]).all() and (x[cut, :k + 1] == y[cut, :k + 1]).all()

    def banned(*a, **kw):
        raise AssertionError("a z-score or Camarilla line was used")
    old = {f: getattr(ST, f) for f in ("z_move", "pivots")}
    try:
        for f in old:
            setattr(ST, f, banned)
        for key in range(266, 276):
            for m in BY[f"N{key}"].members:
                m.signals(d, m.spec)
    finally:
        for f, v in old.items():
            setattr(ST, f, v)
    for key in range(266, 276):
        s = BY[f"N{key}"]
        assert s.only_buys and E.max_open(E.run(s, start="2024-01-01", end="2024-12-31", keep_paths=False)["trades"]) <= slots(s)


def test_round20():
    """Round 20's entries read only what was known, are held until back through the open, and N276-N285 only buy, without a
    z-score or a Camarilla line."""
    import strategies as ST
    from verify import BY, slots, variant
    d, sp = E.load(), E.Spec(**ST.R3)
    cut, k = int(np.searchsorted(d["days"], np.datetime64("2024-06-12"))), ST._slot("12:00")
    noon = d["day0"][cut] + 12 * 60
    later = dict(d, **{f: np.array(d[f]) for f in ("C", "O", "P", "vol", "h5", "l5", "c5", "atr5", "c1")})
    later["C"][cut, k + 1:] = 1.0
    for f in ("C", "O", "P", "vol"):
        later[f][cut + 1:] = later[f][cut + 1:][::-1]
    for f, x in (("h5", 9e3), ("l5", 1.0), ("c5", 1.0), ("atr5", 9.0)):
        later[f][np.searchsorted(d["e5"], noon, "right"):] = x
    later["c1"][np.searchsorted(d["t1"], noon):] = 1.0  # the bar that starts at 12:00 closes after the slot
    C, O = d["C"], d["O"][:, None]
    for fn, kw in ((ST.straight_hour, {}), (ST.noise_break, {}), (ST.round_strikes, {}), (ST.range_edge, {}), (ST.stacked, {}),
                   (ST.streak, {}), (ST.patient, dict(of=ST.donchian)), (ST.patient, dict(of=ST.elder_impulse))):
        a, b = fn(d, sp, **kw), fn(later, sp, **kw)
        for f in ("long", "short"):
            assert (a[f][:cut] == b[f][:cut]).all() and (a[f][cut, :k + 1] == b[f][cut, :k + 1]).all(), (fn.__name__, f)
        assert a["long"].sum() > 100 and a["short"].sum() > 100 and not (a["long"] & a["short"]).any()
        if fn is not ST.streak:
            on = d["J"] >= 0
            with np.errstate(invalid="ignore"):
                assert (a["exit_long"] == on & (C < O)).all() and (a["exit_short"] == on & (C > O)).all() and not (a["long"] & (C <= O)).any()
    fade = variant(BY["N276"].members[-1], dict(start=15))
    assert fade.params["at"] == "10:15" and (fade.spec.window_start, fade.spec.window_end) == ("10:15", "10:16")

    def banned(*a, **kw):
        raise AssertionError("a z-score or Camarilla line was used")
    old = {f: getattr(ST, f) for f in ("z_move", "pivots")}
    try:
        for f in old:
            setattr(ST, f, banned)
        for key in range(276, 286):
            for m in BY[f"N{key}"].members:
                m.signals(d, m.spec)
    finally:
        for f, v in old.items():
            setattr(ST, f, v)
    for key in range(276, 286):
        s = BY[f"N{key}"]
        assert s.only_buys and E.max_open(E.run(s, start="2024-01-01", end="2024-12-31", keep_paths=False)["trades"]) <= slots(s)


def test_round21():
    """Each finalist trades single bought options, with four rules sharing two slots."""
    from run import round_of
    from verify import BY, slots
    assert round_of("N285") == 20
    seen = set()
    for i in range(286, 296):
        s = BY[f"N{i}"]
        assert round_of(s.key) == 21 and s.only_buys and slots(s) == 2
        assert [m.spec.window_start for m in s.members] == ["10:00", "10:00", "13:00", "13:00"]
        trades = E.run(s, start="2024-01-01", end="2024-12-31", keep_paths=False)["trades"]
        assert E.max_open(trades) == 2 and {t["side"] for t in trades} == {-1, 1}
        assert all(not t["sell"] and len(t["legs"]) == 1 and t["legs"][0][0] == t["side"] for t in trades)
        seen.add(tuple((t["entry_t"], t["exit_t"], t["side"]) for t in trades))
    assert len(seen) == 10


def test_round22():
    """Round 22's signals read only what was known, stay inside their windows, and N296-N305 only buy on two slots."""
    import strategies as ST
    import recheck as R
    from run import round_of
    from verify import BY, slots
    d, sp = E.load(), E.Spec(**ST.R3)
    cut, k = int(np.searchsorted(d["days"], np.datetime64("2024-06-12"))), ST._slot("12:00")
    noon = d["day0"][cut] + 12 * 60
    later = dict(d, **{f: np.array(d[f]) for f in ("C", "O", "P", "vol", "h5", "l5", "c5", "o5", "atr5", "o1", "h1", "l1", "c1")})
    later["C"][cut, k + 1:] = 1.0
    for f in ("C", "O", "P", "vol"):
        later[f][cut + 1:] = later[f][cut + 1:][::-1]
    seen5 = np.searchsorted(d["e5"], noon, "right")
    for f, x in (("o5", 9e3), ("h5", 9e3), ("l5", 1.0), ("c5", 1.0), ("atr5", 9.0)):
        later[f][seen5:] = x
    seen1 = np.searchsorted(d["t1"], noon)
    for f, x in (("o1", 1.0), ("h1", 9e3), ("l1", 1.0), ("c1", 1.0)):
        later[f][seen1:] = x
    for fn in (ST.m1_bipower, ST.m1_body_var, ST.m1_signed_var, ST.m1_skew, ST.m1_accel, ST.realized_skew,
               ST.noise_close_ratio, ST.demark_break):
        a, b = fn(d, sp), fn(later, sp)
        for side in ("long", "short"):
            assert (a[side][:cut] == b[side][:cut]).all() and (a[side][cut, :k + 1] == b[side][cut, :k + 1]).all(), (fn.__name__, side)
        assert a["long"].sum() > 200 and a["short"].sum() > 200 and not (a["long"] & a["short"]).any(), fn.__name__
    seen = set()
    for i in range(296, 306):
        s = BY[f"N{i}"]
        assert round_of(s.key) == 22 and s.only_buys and slots(s) == 2
        trades = E.run(s, start="2024-01-01", end="2024-12-31", keep_paths=False)["trades"]
        assert E.max_open(trades) == 2 and {t["side"] for t in trades} == {-1, 1}
        assert all(not t["sell"] and len(t["legs"]) == 1 and t["legs"][0][0] == t["side"] for t in trades)
        seen.add(tuple((t["entry_t"], t["exit_t"], t["side"]) for t in trades))
        moved = R.nudges(s)
        assert len(moved) == len({label for label, _ in moved}) >= 18
    assert len(seen) == 10


def test_round23():
    """Round 23's signals read only what was known and N306-N315 only buy on two slots."""
    import strategies as ST
    import recheck as R
    from run import round_of
    from verify import BY, slots
    d, sp = E.load(), E.Spec(**ST.R3)
    cut, k = int(np.searchsorted(d["days"], np.datetime64("2024-06-12"))), ST._slot("12:00")
    noon = d["day0"][cut] + 12 * 60
    later = dict(d, **{f: np.array(d[f]) for f in ("C", "O", "P", "vol", "h5", "l5", "c5", "o5", "atr5", "o1", "h1", "l1", "c1")})
    later["C"][cut, k + 1:] = 1.0
    for f in ("C", "O", "P", "vol"):
        later[f][cut + 1:] = later[f][cut + 1:][::-1]
    seen5 = np.searchsorted(d["e5"], noon, "right")
    for f, x in (("o5", 9e3), ("h5", 9e3), ("l5", 1.0), ("c5", 1.0), ("atr5", 9.0)):
        later[f][seen5:] = x
    seen1 = np.searchsorted(d["t1"], noon)
    for f, x in (("o1", 1.0), ("h1", 9e3), ("l1", 1.0), ("c1", 1.0)):
        later[f][seen1:] = x
    for fn in (ST.m1_er_multi, ST.m1_tripower, ST.m1_tsmom_z, ST.m1_downside_ratio, ST.yz_break, ST.prior_range_mid_break):
        a, b = fn(d, sp), fn(later, sp)
        for side in ("long", "short"):
            assert (a[side][:cut] == b[side][:cut]).all() and (a[side][cut, :k + 1] == b[side][cut, :k + 1]).all(), (fn.__name__, side)
        assert a["long"].sum() > 200 and a["short"].sum() > 200 and not (a["long"] & a["short"]).any(), fn.__name__
    seen = set()
    for i in range(306, 316):
        s = BY[f"N{i}"]
        assert round_of(s.key) == 23 and s.only_buys and slots(s) == 2
        trades = E.run(s, start="2024-01-01", end="2024-12-31", keep_paths=False)["trades"]
        assert E.max_open(trades) == 2 and {t["side"] for t in trades} == {-1, 1}
        assert all(not t["sell"] and len(t["legs"]) == 1 and t["legs"][0][0] == t["side"] for t in trades)
        seen.add(tuple((t["entry_t"], t["exit_t"], t["side"]) for t in trades))
        moved = R.nudges(s)
        assert len(moved) == len({label for label, _ in moved}) >= 18
    assert len(seen) == 10


def test_round24():
    """Round 24's signals read only what was known and N316-N325 only buy on two slots."""
    import strategies as ST
    import recheck as R
    from run import round_of
    from verify import BY, slots
    d, sp = E.load(), E.Spec(**ST.R3)
    cut, k = int(np.searchsorted(d["days"], np.datetime64("2024-06-12"))), ST._slot("12:00")
    noon = d["day0"][cut] + 12 * 60
    later = dict(d, **{f: np.array(d[f]) for f in ("C", "O", "P", "vol", "h5", "l5", "c5", "o5", "atr5", "o1", "h1", "l1", "c1")})
    later["C"][cut, k + 1:] = 1.0
    for f in ("C", "O", "P", "vol"):
        later[f][cut + 1:] = later[f][cut + 1:][::-1]
    seen5 = np.searchsorted(d["e5"], noon, "right")
    for f, x in (("o5", 9e3), ("h5", 9e3), ("l5", 1.0), ("c5", 1.0), ("atr5", 9.0)):
        later[f][seen5:] = x
    seen1 = np.searchsorted(d["t1"], noon)
    for f, x in (("o1", 1.0), ("h1", 9e3), ("l1", 1.0), ("c1", 1.0)):
        later[f][seen1:] = x
    for fn in (ST.m1_cmo, ST.m1_frama, ST.m1_hurst_trend, ST.orb_noise, ST.m1_gamma_late, ST.m1_rv_break,
               ST.m1_quadpower, ST.prev_close_bp, ST.m1_persist, ST.woodie_break):
        a, b = fn(d, sp), fn(later, sp)
        for side in ("long", "short"):
            assert (a[side][:cut] == b[side][:cut]).all() and (a[side][cut, :k + 1] == b[side][cut, :k + 1]).all(), (fn.__name__, side)
        assert a["long"].sum() > 200 and a["short"].sum() > 200 and not (a["long"] & a["short"]).any(), fn.__name__
    seen = set()
    for i in range(316, 326):
        s = BY[f"N{i}"]
        assert round_of(s.key) == 24 and s.only_buys and slots(s) == 2
        trades = E.run(s, start="2024-01-01", end="2024-12-31", keep_paths=False)["trades"]
        assert E.max_open(trades) == 2 and {t["side"] for t in trades} == {-1, 1}
        assert all(not t["sell"] and len(t["legs"]) == 1 and t["legs"][0][0] == t["side"] for t in trades)
        seen.add(tuple((t["entry_t"], t["exit_t"], t["side"]) for t in trades))
        moved = R.nudges(s)
        assert len(moved) == len({label for label, _ in moved}) >= 18
    assert len(seen) == 10


def test_round25():
    """Round 25's signals read only what was known and N326-N335 only buy, never holding more options than their slots."""
    import strategies as ST
    import recheck as R
    from run import round_of
    from verify import BY, slots
    d, sp = E.load(), E.Spec(**ST.R3)
    cut, k = int(np.searchsorted(d["days"], np.datetime64("2024-06-12"))), ST._slot("12:00")
    noon = d["day0"][cut] + 12 * 60
    later = dict(d, **{f: np.array(d[f]) for f in ("C", "O", "P", "vol", "h5", "l5", "c5", "o5", "atr5", "o1", "h1", "l1", "c1")})
    later["C"][cut, k + 1:] = 1.0
    for f in ("C", "O", "P", "vol"):
        later[f][cut + 1:] = later[f][cut + 1:][::-1]
    seen5, seen1 = np.searchsorted(d["e5"], noon, "right"), np.searchsorted(d["t1"], noon)
    for f, x in (("o5", 9e3), ("h5", 9e3), ("l5", 1.0), ("c5", 1.0), ("atr5", 9.0)):
        later[f][seen5:] = x
    for f, x in (("o1", 1.0), ("h1", 9e3), ("l1", 1.0), ("c1", 1.0)):
        later[f][seen1:] = x
    for fn in ST._R25_SIGNALS.values():
        a, b = fn(d, sp), fn(later, sp)
        for side in ("long", "short"):
            assert (a[side][:cut] == b[side][:cut]).all() and (a[side][cut, :k + 1] == b[side][cut, :k + 1]).all(), (fn.__name__, side)
            assert (a[side][cut:] != b[side][cut:]).any(), (fn.__name__, "the changed future was not read at all")
        assert a["long"].sum() > 200 and a["short"].sum() > 200 and not (a["long"] & a["short"]).any(), fn.__name__
    assert np.allclose(ST._tau(np.arange(9.0), 5)[4:], 1) and np.allclose(ST._tau(-np.arange(9.0), 5)[4:], -1)
    c = np.random.default_rng(1).normal(size=40).cumsum()
    slow = [sum(np.sign(c[t - i] - c[t - j]) for j in range(7) for i in range(j)) / 21 for t in range(6, 40)]
    assert np.allclose(ST._tau(c, 7)[6:], slow), "the rolling sum of pairs equals the pairs counted afresh"
    seen = set()
    for i in range(326, 336):
        s = BY[f"N{i}"]
        trades = E.run(s, start="2024-01-01", end="2024-12-31", keep_paths=False)["trades"]
        assert round_of(s.key) == 25 and s.only_buys and E.max_open(trades) == slots(s) == (3 if i == 327 else 2) and {t["side"] for t in trades} == {-1, 1}
        assert all(not t["sell"] and len(t["legs"]) == 1 and t["legs"][0][0] == t["side"] for t in trades)
        seen.add(tuple((t["entry_t"], t["exit_t"], t["side"]) for t in trades))
        moved = R.nudges(s)
        assert len(moved) == len({label for label, _ in moved}) >= 18
    assert len(seen) == 10


def test_round26():
    """Round 26's arithmetic does what it says and N336-N355 only buy, never holding more options than their slots. Its signals are
    in _R25_SIGNALS as well, so test_round25 checks them for reading ahead; the one exit of their own is checked here."""
    import strategies as ST
    import recheck as R
    from run import round_of
    from verify import BY, slots
    y, n = np.random.default_rng(2).normal(size=300).cumsum(), 40
    lines = ST._fitted_lines(y, n)
    for t in range(n, 300, 7):  # no value is under the support line or over the resistance line, and each touches one
        gap = y[t - n:t] - (lines[1, t] - lines[0, t] * np.arange(n, 0, -1)), (lines[3, t] - lines[2, t] * np.arange(n, 0, -1)) - y[t - n:t]
        assert all(-1e-9 < g.min() < 1e-9 for g in gap)
    at = np.array([250])
    saw, coin = np.tile([0.0, 1.0, 2.0, 3.0], 100), np.random.default_rng(3).integers(0, 2, 5000).astype(np.int8)
    assert ST._one_way(saw, at, 60)[0] > 0.3 > 0.05 > ST._one_way(y, at, 200)[0] >= 0, "a slow rise and sudden fall has a direction in time"
    assert ST._lempel_ziv(np.zeros(5000, np.int8), np.array([4999]), 2000)[0] < 0.02 < 0.9 < ST._lempel_ziv(coin, np.array([4999]), 2000)[0] < 1.2
    steep = np.exp(np.arange(260) / 40)
    assert ST._sight(steep, at, 50)[0] == -ST._sight(-steep, at, 50)[0] == -48, "an accelerating rise is seen whole from above"
    wave = np.sin(np.arange(200) / 20)  # rises from candle 95 to 157, then falls
    assert ST._phase(wave, 20)[125] > 0 > ST._phase(wave, 20)[185], "Ehlers' angle is negative on the way down"
    assert (np.diff(ST._kama(wave, 10))[[125, 185]] * [1, -1] > 0).all()
    d, sp = E.load(), E.Spec(**ST.R3)
    cut = int(np.searchsorted(d["days"], np.datetime64("2024-06-12")))
    C = d["C"].copy()
    C[cut, 31:] = 1.0
    a, b = ST.patient_noise(d, sp), ST.patient_noise(dict(d, C=C), sp)
    for side in ("exit_long", "exit_short"):
        assert (a[side][cut, :31] == b[side][cut, :31]).all() and a[side].sum() > 200
    seen = set()
    for i in range(336, 356):
        s = BY[f"N{i}"]
        trades = E.run(s, start="2024-01-01", end="2024-12-31", keep_paths=False)["trades"]
        assert round_of(s.key) == 26 and s.only_buys and E.max_open(trades) == slots(s) and {t["side"] for t in trades} == {-1, 1}
        assert all(not t["sell"] and len(t["legs"]) == 1 and t["legs"][0][0] == t["side"] for t in trades)
        seen.add(tuple((t["entry_t"], t["exit_t"], t["side"]) for t in trades))
        moved = R.nudges(s)
        assert len(moved) == len({label for label, _ in moved}) >= 18
    assert len(seen) == 20


def test_round27():
    """Round 27's arithmetic does what it says and N356-N368 only buy, never holding more options than their slots. Its signals are in
    _R25_SIGNALS as well, so test_round25 checks them for reading ahead."""
    import strategies as ST
    import recheck as R
    from run import round_of
    from verify import BY, slots
    rng = np.random.default_rng(4)

    def merged(y):  # persistence by joining neighbours from the lowest value up: each basin dies where it meets a deeper one
        root, out = {}, []
        find = lambda i: i if root[i] == i else find(root[i])
        for i in np.argsort(y, kind="stable"):
            root[i] = i
            for j in (i - 1, i + 1):
                if j in root and find(i) != find(j):
                    a, b = sorted((find(i), find(j)), key=lambda q: y[q])
                    out.append(y[i] - y[b])
                    root[b] = a
        return np.array(out)
    for _ in range(20):  # from the lowest to the highest point nothing is left unpaired
        y = rng.normal(size=60).cumsum()
        y = np.r_[y.min() - 1, y, y.max() + 1]
        assert np.isclose(ST._pairs_norm(y[None], np.array([61]), 2.0)[0, 0], np.sqrt((merged(y) ** 2).sum()))
    drift = ST._bocpd(np.r_[rng.normal(0.3, 1, 600), rng.normal(-0.3, 1, 600)], 1 / 120, 0.02, 301)
    assert drift[500:600].mean() > 0.1 and drift[1100:].mean() < -0.1, "the expected drift follows a change"
    line = np.arange(60) * 0.1 + rng.normal(0, 0.01, (3, 60))
    assert np.allclose(ST._ssa(line, 20, 2, 6), 0.6, atol=0.15), "a noisy line is carried on"
    d, k = E.load(), 90
    assert np.isclose(ST._model_value(1, 500.0, 498.0, d["tau"][k], 0.2, 499.0), E.option(1, 500.0, 498.0, d["tau"][k], 0.2, 1.0, 499.0))
    i = np.flatnonzero(d["tradable"])[-200]
    assert np.isclose(ST._atm_vol(d)[i, k], d["vol"][i] * E.atm_m(570 + k) * E.rv_factor(d["rv_q"][i, k], k)), "the engine's own volatility"
    seen = set()
    for i in range(356, 369):
        s = BY[f"N{i}"]
        trades = E.run(s, start="2024-01-01", end="2024-12-31", keep_paths=False)["trades"]
        assert round_of(s.key) == 27 and s.only_buys and E.max_open(trades) == slots(s) == 2 and {t["side"] for t in trades} == {-1, 1}
        assert all(not t["sell"] and len(t["legs"]) == 1 and t["legs"][0][0] == t["side"] for t in trades)
        seen.add(tuple((t["entry_t"], t["exit_t"], t["side"]) for t in trades))
        moved = R.nudges(s)
        assert len(moved) == len({label for label, _ in moved}) >= 18
    assert len(seen) == 13


def test_round28():
    """Round 28's arithmetic does what it says and N369-N380 only buy, never holding more options than their slots. Its signals are in
    _R25_SIGNALS as well, so test_round25 checks them for reading ahead."""
    import strategies as ST
    import recheck as R
    from run import round_of
    from verify import BY, slots
    rng = np.random.default_rng(5)
    for n, lam in ((5, 1.0), (30, 3.0), (60, 5.0)):  # the taut string against the dual problem, solved by plain projected steps
        y, u = rng.normal(size=n) + (np.arange(n) > 0.6 * n) * 0.5, np.zeros(n - 1)
        back = lambda u: np.r_[-u[0], u[:-1] - u[1:], u[-1]]
        for _ in range(30000):
            u = np.clip(u + 0.25 * np.diff(y - back(u)), -lam, lam)
        assert np.isclose(ST._tv_last(y, lam), (y - back(u))[-1], atol=1e-5)
    p = (np.arange(200000) + 0.5) / 200000
    l = np.log(p)
    assert np.isclose(((1 - p + p * l) / (p * l * l)).mean(), 1, atol=0.12), "a bet that is fair when nothing has changed"
    z = rng.normal(size=3000)
    z[2000:2060] += 1.5
    won = ST._exchange(z, np.zeros(3000, bool), 390)
    assert won[2059] > 5 > np.abs(won[390:2000]).mean() and np.allclose(ST._exchange(-z, np.zeros(3000, bool), 390), -won, atol=1e-9)
    px = np.array([[0.0, 1.1, 0.0, -1.2, -1.3, 0.5]])  # clocks of 1 and 2: up, down, down, down, up; the second sees only the last two
    assert np.allclose(ST._dc(px, np.arange(6), np.ones(1), np.array([1.0, 2.0])), [[0, 0.5, -0.5, -1, -1, 0]])
    H, L = np.array([[10.0, 12, 15, 16, 14, 11]]), np.array([[9.0, 10, 13, 14, 12, 9]])  # gaps up 10-13 and 12-14, both filled from above; then a gap down 14-11
    assert np.allclose(ST._gaps(H, L), [[0, 0, 3, 5, 2, -3]])
    d, k = E.load(), 90
    i = np.flatnonzero(d["tradable"])[-200]
    O, S, v = d["O"][i], ST._path(d)[i, k], ST._atm_vol(d)[i, k] * np.sqrt(d["tau"][k])
    step = (E.call(S, O - 0.01, d["tau"][k], ST._atm_vol(d)[i, k]) - E.call(S, O + 0.01, d["tau"][k], ST._atm_vol(d)[i, k])) / 0.02
    from statistics import NormalDist
    assert np.isclose(NormalDist().cdf(np.log(S / O) / v), step, atol=0.01), "the chance digital() uses is the price of a digital call"
    seen = set()
    for i in range(369, 381):
        s = BY[f"N{i}"]
        trades = E.run(s, start="2024-01-01", end="2024-12-31", keep_paths=False)["trades"]
        assert round_of(s.key) == 28 and s.only_buys and E.max_open(trades) == slots(s) == 2 and {t["side"] for t in trades} == {-1, 1}
        assert all(not t["sell"] and len(t["legs"]) == 1 and t["legs"][0][0] == t["side"] for t in trades)
        seen.add(tuple((t["entry_t"], t["exit_t"], t["side"]) for t in trades))
        moved = R.nudges(s)
        assert len(moved) == len({label for label, _ in moved}) >= 18
    assert len(seen) == 12


def test_round29():
    """Round 29's arithmetic does what it says and N381-N392 only buy, never holding more options than their slots. Its signals are in
    _R25_SIGNALS as well, so test_round25 checks them for reading ahead."""
    import strategies as ST
    import recheck as R
    from run import round_of
    from statistics import NormalDist
    from verify import BY, slots
    rng, d = np.random.default_rng(6), E.load()
    h = rng.normal(size=120).cumsum() + 100
    l, a = h - rng.random(120), np.full(120, 1.3)
    up, dn = (max((x[100] - y[100 - n]) / (1.3 * n ** 0.5) * s for n in range(2, 21)) for x, y, s in ((h, l, 1), (l, h, -1)))
    assert np.isclose(ST._rwi(h, l, a, 20)[100], up if up > dn else -dn), "the Random Walk Index, candle by candle"
    at = np.arange(2000, 20000, 500)[None]
    noise = rng.normal(size=20000)
    flat, walk = (np.nanmean(ST._dfa(x, at, 480)) for x in (noise, noise.cumsum()))
    assert 0.4 < flat < 0.65 and 1.3 < walk < 1.7, "a fluctuation exponent of a half for noise and three halves for its sum"
    v = np.cumprod(np.r_[1.0, (np.arange(1, 60) - 0.4) / np.arange(1, 60)])  # long_memory's weights, on returns
    w = np.cumprod(np.r_[1.0, (np.arange(1, 60) - 1 - 0.4) / np.arange(1, 60)])  # (1 - L)^0.4, on prices
    assert np.allclose(np.cumsum(w), v), "a price differenced 0.4 times is its returns differenced -0.6 times"
    cum, y = np.cumsum(np.ones(50)), np.arange(50.0) ** 2
    assert ST._back_to(cum, y, np.array([[40]]), np.array([10.0]))[0, 0] == 40 ** 2 - 30 ** 2, "ten units of variance are ten minutes here"
    Y, n, ahead = np.stack([rng.normal(size=90), rng.normal(size=90) + 0.5]), 90, 30
    got, t, best = ST._expected_drift(Y, ahead), np.arange(120), (-np.inf, 0)
    for size in (0.05, 0.1, 0.2):
        for mem in (15, 30, 60):  # the textbook way: condition the joint normal of the past and of the sum to come
            K = np.array([[size ** 2 * np.exp(-0.5 * ((i - j) / mem) ** 2) + (i == j) for j in t] for i in t])
            A, B = K[:n, :n], K[:n, n:].sum(1)
            fit = -n / 2 * np.log(Y[1] @ np.linalg.solve(A, Y[1])) - 0.5 * np.linalg.slogdet(A)[1]
            best = max(best, (fit, Y[1] @ np.linalg.solve(A, B) / np.sqrt(K[n:, n:].sum() - B @ np.linalg.solve(A, B))))
    assert np.isclose(got[1], best[1]) and got[1] > 1 and abs(got[0]) < 1
    i, k = np.flatnonzero(d["tradable"])[-200], ST._slot("12:00")
    move = np.log(d["C"][i, k] / d["P"][i]) / (d["vol"][i] / np.sqrt(252))
    for side in (1, -1):
        assert ST._gate(d, "flow", side * move - 0.01, side)[i, k] and not ST._gate(d, "flow", side * move + 0.01, side)[i, k]
    px, em = ST._path(d)[i, :ST._MINS[k] + 1], ST._atm_vol(d)[i, ST._MINS[k]] * np.sqrt(d["tau"][ST._MINS[k]] - d["tau"][360])
    odds = 2 * NormalDist().cdf(-np.log(px.max() / px[-1]) / em)
    sp = E.Spec(window_start="10:00", window_end="15:00")
    assert ST.one_touch(d, sp, p_in=odds - 0.01, k=-9)["long"][i, k] == (px[-1] > px[0]) and not ST.one_touch(d, sp, p_in=min(odds + 0.01, 0.999), k=-9)["long"][i, k]
    seen = set()
    for i in range(381, 393):
        s = BY[f"N{i}"]
        trades = E.run(s, start="2024-01-01", end="2024-12-31", keep_paths=False)["trades"]
        assert round_of(s.key) == 29 and s.only_buys and E.max_open(trades) == slots(s) == 2 and {t["side"] for t in trades} == {-1, 1}
        assert all(not t["sell"] and len(t["legs"]) == 1 and t["legs"][0][0] == t["side"] for t in trades)
        seen.add(tuple((t["entry_t"], t["exit_t"], t["side"]) for t in trades))
        moved = R.nudges(s)
        assert len(moved) == len({label for label, _ in moved}) >= 18
    assert len(seen) == 12


def test_only_buying():
    """Nothing new may sell a call or a put to open: a searched variant that does is refused before it runs."""
    import search
    from verify import BY
    sells = [k for k, s in BY.items() if not s.only_buys]
    assert len(sells) == 75 and max(int(k[1:]) for k in sells) == 261
    for k in ("N18", "N256"):  # a sold strangle, and a mix with two sold puts
        try:
            search.trial(BY[k])
        except ValueError as e:
            assert "sells an option to open" in str(e)
        else:
            raise AssertionError(f"{k} was tested although it sells to open")


def test_recheck():
    """recheck.py's deflated Sharpe gives the video's own answers, its shuffles count drawdowns right, and every nudge
    moves something without leaving calm and stormy sessions overlapping; nothing that sells an option to open is ranked."""
    import json
    import recheck as R
    from statistics import NormalDist
    from verify import BY
    z = np.array([NormalDist().inv_cdf((i + 0.5) / 2016) for i in range(2016)])  # 8 years of sessions
    x = z / z.std() + 1.4 / np.sqrt(252)  # the video's two strategies: Sharpe 1.4 a year
    assert BY["N251"].only_buys and BY["N14"].only_buys and not any(BY[k].only_buys for k in ("N18", "N171", "N256"))
    results = json.loads(R.OUT.read_text())
    ranking, top10, rows = results["ranking"], results["top10"], results["strategies"]
    assert results["total_checks"] == R.TOTAL_CHECKS == 20
    assert results["unseen_weeks"] == list(R.UNSEEN_WEEKS) and results["hold"] == R.HOLD == 10
    assert len(ranking) >= 10 and all(BY[k].only_buys for k in ranking)
    assert len(top10) <= 10 and all(rows[k]["unseen_weeks_passed"] for k in top10)
    for k, o in rows.items():
        quotes = o["prices"]["real_calls_and_puts"]
        weeks, hold = quotes["unseen_weeks"]["r_slot"] > 0, quotes["hold"]["r_slot"] > 0
        assert (o["unseen_weeks_passed"], o["hold_passed"]) == (weeks, hold)
        assert o["passes"] == sum(sum(o["prices"][p]["checks"].values()) for p in R.PRICES) + weeks + hold
    assert ranking == sorted(rows, key=lambda k: (-rows[k]["passes"], -rows[k]["prices"]["real_calls_and_puts"]["net_r_slot"]))
    assert top10 == [k for k in ranking if rows[k]["unseen_weeks_passed"]][:10]
    rest = json.loads(R.REST.read_text())
    assert not rest.keys() & rows.keys() and list(rest) == sorted(rest, key=lambda k: (-rest[k][0], -rest[k][1]))
    assert all(R.nudges(BY[k]) for k in rest), "the rules of the early rounds can be nudged too"
    held = [t for t in E.run(BY["N342"], start="2026-01-01", end="2026-06-30", keep_paths=False)["trades"]
            if t["reason"] in ("time", "signal") and t["exit_t"] % 1440 < E.CLOSE]
    assert len(held) > 50 and np.allclose(R.resold(held, lambda t: t["exit_t"]), [t["r"] for t in held], atol=1e-12), \
        "an option resold at its own exit minute must earn what the engine gave it"
    assert round(R.luck_bar_dsr(x, 300), 2) in (0.85, 0.86) and round(R.luck_bar_dsr(x, 10), 2) == 0.99
    assert R.past_limit(np.array([-0.1, -0.1]), n=50)[0] == 1.0 and R.past_limit(np.array([-0.1, 0.5]), n=50)[0] == 0.0
    r, day = np.array([-0.1, -0.1, 0.3, 0.3]), np.array([0, 0, 1, 1])
    assert R.past_limit(r, day, 200)[0] == 1.0 > R.past_limit(r, None, 200)[0] > 0, "days keep their losses together"
    for k in ("N171", "N217", "N218", "N220", "N224", "N227", "N230", "N233", "N236", "N238", "N242", "N244",
              "N246", "N249", "N250", "N251", "N255", "N256", "N260", "N264", "N265", "N266", "N270", "N275", "N276", "N279", "N282", "N284",
              *(f"N{i}" for i in range(286, 296))):
        moved = R.nudges(BY[k])
        assert len(moved) == len({label for label, _ in moved}) >= 18
        for label, s in moved:
            assert s.members != BY[k].members, label
            assert len({a for m in s.members for g, a in m.params.get("puts", ()) if g == "vr"}) <= 1, label
            gates = {a for m in s.members for g, a in m.params.get("calls", ()) if g == "storm"}
            assert not gates or gates == {m.params["calm_days"] for m in s.members if m.spec.sell}, label


if __name__ == "__main__":
    test_pricing()
    print("pricing ok")
    if E.M1_FILE.exists():
        test_trades()
        print("trades ok")
        test_round2_signals()
        print("round 2 and 3 signals ok")
        test_time_stop()
        print("time stop ok")
        test_position_cap()
        print("position cap ok")
        test_sided()
        print("per-side rules ok")
        test_verify_variant()
        print("verify variants ok")
        test_round12()
        print("round 12 signals and combinations ok")
        test_round13()
        print("round 13 signals ok")
        test_compiled_and_cached()
        print("compiled pricing and run cache ok")
        test_round14()
        print("round 14 slots and put prices ok")
        test_round15()
        print("round 15 signals and slots ok")
        test_round16()
        print("round 16 signals and shared slots ok")
        test_round17()
        print("round 17 signals and meta-labelling ok")
        test_round18()
        print("round 18 signals ok, none with a z-score or Camarilla")
        test_round19()
        print("round 19 checklist ok")
        test_round20()
        print("round 20 entries ok")
        test_round21()
        print("round 21 buy-only portfolios ok")
        test_round22()
        print("round 22 buy-only portfolios ok")
        test_round23()
        print("round 23 buy-only portfolios ok")
        test_round24()
        print("round 24 buy-only portfolios ok")
        test_round25()
        print("round 25 signals and slots ok")
        test_round26()
        print("round 26 signals and slots ok")
        test_round27()
        print("round 27 signals and slots ok")
        test_round28()
        print("round 28 signals and slots ok")
        test_round29()
        print("round 29 signals and slots ok")
        test_only_buying()
        print("only buying ok")
        test_recheck()
        print("video recheck ok")
