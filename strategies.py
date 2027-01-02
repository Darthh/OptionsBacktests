"""Every strategy kept, in the order it was written, killed ones included.

Round 1 (N01-N20): written down, with their rules, parameters and option structure, before the first one ran. Each
gets one run on 2024; under the kill line (+25R then, +100R since round 2) it is killed and never run on
2025-2026, and no parameter is tuned to rescue it.

Round 2 (N21-N27): picked from a logged search of 77 variants (search.py, results/search.jsonl). N21-N24 are the
best of four families over +140R. Asked next for +140R with every year positive, two near misses were modified
(14 more variants) into N25-N26; N23's and N24's 2019-2023 results had been seen by then, but the change was chosen
on 2024-2026 alone. The bar then rose to +180R; N27 is the searched variant (ZP4) that clears it with every year
positive and shares no playbook with N21 or N25. No new variant was run for it. The search looked at January 2024 - November 2026, so 2025-2026 are not out of sample for round
2; holdout.py runs 2019-2023 on the picks once.

The signal families come from OptionsBacktests (github.com/Darthh/OptionsBacktests) and NasdaqBacktests
(github.com/Darthh/NasdaqBacktests); what changes here is the trade: one option bought or sold naked, not a spread.
"""
from __future__ import annotations

import math
import warnings
from dataclasses import replace, dataclass, field
from functools import lru_cache
from statistics import NormalDist
from typing import Callable

import numpy as np
import pandas as pd
from numba import njit

import engine as E
from engine import Spec


@dataclass(frozen=True)
class Strategy:
    key: str
    name: str
    idea: str        # why it might work
    rules: str       # what it does, exactly
    fn: Callable
    spec: Spec
    params: dict = field(default_factory=dict)
    members: tuple = ()  # a portfolio: these strategies trade side by side
    source: str = ""     # where the signal comes from

    def signals(self, d: dict, spec: Spec) -> dict:
        return self.fn(d, spec, **self.params)

    @property
    def only_buys(self) -> bool:
        """No playbook sells a call or a put to open; the bought ones are sold to close."""
        return not any(m.spec.sell for m in self.members or (self,))


# ---------------------------------------------------------------- signal families

@lru_cache(maxsize=8)
def _noise(lookback: int) -> np.ndarray:
    return E.noise_m(E.load(), lookback)


def _band(d, lookback=14, mult=1.0):
    """NasdaqBacktests' noise band: upper = max(O, P) x (1 + m), lower = min(O, P) x (1 - m)."""
    m = _noise(lookback) * mult
    return np.fmax(d["O"], d["P"])[:, None] * (1 + m), np.fmin(d["O"], d["P"])[:, None] * (1 - m)


def _empty(d):
    return np.zeros((len(d["days"]), E.SLOTS), bool)


def _slot(hhmm: str) -> int:
    return (E._minute(hhmm) - E.FIRST_SLOT) // 5


def noise_breakout(d, spec, ema=16, ema_slope_bars=3, breakout=8, er_period=20, er_min=0.40, lookback=14,
                   ema_exit=False):
    """NasdaqBacktests' entry, rule for rule: trend (EMA), breakout, efficiency ratio and the noise band. With
    ema_exit, an M5 close back through the EMA closes the trade."""
    c = pd.Series(d["c5"])
    ema_s = c.ewm(span=ema, adjust=False).mean().values
    ema_prev = np.r_[np.full(ema_slope_bars, np.nan), ema_s[:-ema_slope_bars]]
    er = np.abs(c.diff(er_period)).values / np.abs(c.diff()).rolling(er_period).sum().values
    hh = pd.Series(d["h5"]).rolling(breakout).max().shift(1).values
    ll = pd.Series(d["l5"]).rolling(breakout).min().shift(1).values
    g = lambda a: E.on_grid(d, a)
    close, J = d["C"], d["J"]
    upper, lower = _band(d, lookback)
    atr = g(d["atr5"])
    with np.errstate(invalid="ignore"):
        ok = (J >= 0) & (d["n5"][J.clip(min=0)] == 5) & E.in_window(spec)[None, :] & (atr > 0) & (g(er) > er_min)
        long = ok & (close > upper) & (close > g(hh)) & (close > g(ema_s)) & (g(ema_s) > g(ema_prev))
        short = ok & (close < lower) & (close < g(ll)) & (close < g(ema_s)) & (g(ema_s) < g(ema_prev))
        inside = (J >= 0) & (close >= lower) & (close <= upper)
        out = dict(long=long, short=short, inside=inside, atr=atr)
        if ema_exit:
            out.update(exit_long=(J >= 0) & (close < g(ema_s)), exit_short=(J >= 0) & (close > g(ema_s)))
    return out


HALF_HOURS = (E.FIRST_SLOT + 5 * np.arange(E.SLOTS)) % 30 == 0


def half_hour_noise(d, spec, lookback=14, band_exit=True):
    """Zarattini, Aziz & Barbon (2024), 'Beat the Market': at each half-hour mark, long above the noise area and
    short below it; out when a half-hour mark closes back inside it."""
    close, J = d["C"], d["J"]
    upper, lower = _band(d, lookback)
    half = HALF_HOURS[None, :] & (J >= 0)
    with np.errstate(invalid="ignore"):
        ok = half & E.in_window(spec)[None, :]
        out = dict(long=ok & (close > upper), short=ok & (close < lower), inside=half, atr=E.on_grid(d, d["atr5"]))
        if band_exit:
            out.update(exit_long=half & (close <= upper), exit_short=half & (close >= lower))
    return out


def opening_range(d, spec):
    """Zarattini & Aziz (2023), 'Can Day Trading Really Be Profitable?': trade the direction of the first 5-minute
    candle at 09:35, stop at the other end of that candle's range."""
    J = d["J"]
    first = (J[:, 0] >= 0) & (d["n5"][J[:, 0].clip(min=0)] == 5)
    o, c = d["O"], d["C"][:, 0]
    hi, lo = E.on_grid(d, d["h5"])[:, 0], E.on_grid(d, d["l5"])[:, 0]
    long, short = _empty(d), _empty(d)
    with np.errstate(invalid="ignore"):
        long[:, 0], short[:, 0] = first & (c > o), first & (c < o)  # a doji (close = open) is not traded
    stop = np.full(long.shape, np.nan)
    stop[:, 0] = np.where(long[:, 0], lo, hi)
    return dict(long=long, short=short, inside=_empty(d), atr=E.on_grid(d, d["atr5"]), stop=stop)


def close_momentum(d, spec, at="14:30", min_move=0.5):
    """Baltussen, Da, Lammers & Martens (2021): the day's move so far tends to continue into the close as dealers
    and leveraged ETFs hedge. Trade its direction at `at` when the move from the prior close exceeds `min_move`
    implied daily standard deviations (VXN / sqrt 252)."""
    k = _slot(at)
    move = d["C"][:, k] / d["P"] - 1
    sd = d["vol"] / np.sqrt(252)
    long, short = _empty(d), _empty(d)
    with np.errstate(invalid="ignore"):
        ok = (d["J"][:, k] >= 0) & np.isfinite(move) & np.isfinite(sd)
        long[:, k], short[:, k] = ok & (move > min_move * sd), ok & (move < -min_move * sd)
    return dict(long=long, short=short, inside=_empty(d), atr=E.on_grid(d, d["atr5"]))


def first_half_hour(d, spec):
    """Gao, Han, Li & Zhou (2018), 'Market intraday momentum': the first half hour's direction (09:30 open to the
    10:00 close) tends to carry through the session. Decided at 10:00."""
    k = _slot("10:00")
    c, o = d["C"][:, k], d["O"]
    long, short = _empty(d), _empty(d)
    with np.errstate(invalid="ignore"):
        ok = d["J"][:, k] >= 0
        long[:, k], short[:, k] = ok & (c > o), ok & (c < o)
    return dict(long=long, short=short, inside=_empty(d), atr=E.on_grid(d, d["atr5"]))


def reverse_general(d, spec, every=30, lookback=14, band_mult=1.0, morning="10:00", first="10:30", last="15:00",
                    anchor="open"):
    """OptionsBacktests' stop-and-reverse: at `morning`, the first half hour's direction; at marks `every` minutes
    apart from `first` to `last`, a close outside the noise band (`lookback` sessions, x band_mult) against the
    open trade closes it, and 5 minutes later a position opens that way (or opens one when flat). anchor="close"
    measures the morning from the prior session's close instead of the 09:30 open (Gao et al.'s definition)."""
    J, close = d["J"], d["C"]
    km = _slot(morning)
    upper, lower = _band(d, lookback, band_mult)
    slot_min = E.FIRST_SLOT + 5 * np.arange(E.SLOTS)
    marks = ((slot_min - 570) % every == 0) & (slot_min >= E._minute(first)) & (slot_min <= E._minute(last))
    long, short = _empty(d), _empty(d)
    with np.errstate(invalid="ignore"):
        up = (J >= 0) & marks[None, :] & (close > upper)
        down = (J >= 0) & marks[None, :] & (close < lower)
        go = (J[:, km] >= 0) & np.isfinite(close[:, km])
        drift = close[:, km] / (d["O"] if anchor == "open" else d["P"]) - 1
        long[:, km], short[:, km] = go & (drift > 0), go & (drift < 0)
        long[:, 1:] |= up[:, :-1]  # 5 minutes after the break
        short[:, 1:] |= down[:, :-1]
    return dict(long=long & ~short, short=short & ~long, inside=_empty(d), atr=E.on_grid(d, d["atr5"]),
                exit_long=down, exit_short=up)


def trend_sign(d, sma=20) -> np.ndarray:
    """+1 / -1 per session: prior close above / below the mean of the `sma` closes before it."""
    closes = pd.Series(d["C"][:, -1])
    return np.sign(d["P"] - closes.rolling(sma).mean().shift(1).values)


def morning_sign(d) -> np.ndarray:
    """+1 / -1 per session: the 10:00 close above / below the 09:30 open (known from 10:00 on)."""
    return np.sign(d["C"][:, _slot("10:00")] / d["O"] - 1)


def first_only(long, short):
    """Keep each session's first signal: one trade a day, decided by the first setup that qualifies."""
    first = np.argmax(long | short, axis=1)
    any_ = (long | short).any(axis=1)
    keep = np.zeros_like(long)
    keep[np.flatnonzero(any_), first[any_]] = True
    return long & keep, short & keep


def gap_and_go(d, spec, min_gap=0.5):
    """A gap of at least min_gap implied daily moves that the first half hour extends, in the daily trend's
    direction; decided at 10:00."""
    k = _slot("10:00")
    gap = (d["O"] / d["P"] - 1) / (d["vol"] / np.sqrt(252))
    m, t = morning_sign(d), trend_sign(d)
    long, short = _empty(d), _empty(d)
    with np.errstate(invalid="ignore"):
        ok = d["J"][:, k] >= 0
        long[:, k] = ok & (gap > min_gap) & (m > 0) & (t > 0)
        short[:, k] = ok & (gap < -min_gap) & (m < 0) & (t < 0)
    return dict(long=long, short=short, inside=_empty(d), atr=E.on_grid(d, d["atr5"]))


def held_trend(d, spec, marks=("11:30", "12:30", "13:30"), er_min=0.40, er_period=20):
    """Outside the noise band on the same side at three hourly marks, with ER20 above er_min at the last one:
    an established trend day, bought for its last two and a half hours."""
    upper, lower = _band(d)
    ks = [_slot(x) for x in marks]
    c = pd.Series(d["c5"])
    er = E.on_grid(d, (np.abs(c.diff(er_period)) / np.abs(c.diff()).rolling(er_period).sum()).values)
    long, short = _empty(d), _empty(d)
    with np.errstate(invalid="ignore"):
        last = ks[-1]
        long[:, last] = np.all([d["C"][:, k] > upper[:, k] for k in ks], axis=0) & (er[:, last] > er_min)
        short[:, last] = np.all([d["C"][:, k] < lower[:, k] for k in ks], axis=0) & (er[:, last] > er_min)
    return dict(long=long, short=short, inside=_empty(d), atr=E.on_grid(d, d["atr5"]))


def vol_expansion(d, spec, q_min=1.0, ema=16, slope=3):
    """A half-hour close beyond the noise band on a session that has already realised at least q_min times the
    variance VXN priced in by then, with EMA16 sloping the same way; first setup of the day."""
    hb = half_hour_noise(d, spec, band_exit=False)
    q = d["rv_q"][:, E.FIRST_SLOT + 5 * np.arange(E.SLOTS) - 570]
    e = pd.Series(d["c5"]).ewm(span=ema, adjust=False).mean().values
    up = E.on_grid(d, e) > E.on_grid(d, np.r_[np.full(slope, np.nan), e[:-slope]])
    down = E.on_grid(d, e) < E.on_grid(d, np.r_[np.full(slope, np.nan), e[:-slope]])
    with np.errstate(invalid="ignore"):
        long, short = first_only(hb["long"] & (q >= q_min) & up, hb["short"] & (q >= q_min) & down)
    return dict(long=long, short=short, inside=_empty(d), atr=hb["atr"])


def timed_entry(d, spec, at="10:00", inside_band=False, calm_days=0, q_min=0.0, q_max=np.inf, tukey=0):
    """One entry a session at `at`, for a call-and-put pair (the direction is ignored). Optional filters: the close
    is inside the noise band; VXN is below its median of the previous `calm_days` sessions; the variance realised
    since 09:30 is between q_min and q_max times what VXN's clock expected by then; with tukey, no session whose gap
    or previous range is an outlier against the `tukey` sessions before (_outlier_day, round 13)."""
    k = _slot(at)
    ok = (d["J"][:, k] >= 0) & np.isfinite(d["C"][:, k])
    if tukey:
        ok &= ~_outlier_day(d, tukey)
    with np.errstate(invalid="ignore"):
        if inside_band:
            upper, lower = _band(d)
            ok &= (d["C"][:, k] <= upper[:, k]) & (d["C"][:, k] >= lower[:, k])
        if calm_days:
            v = pd.Series(d["vol"])
            ok &= (v < v.rolling(calm_days).median().shift(1)).values
        q = d["rv_q"][:, E._minute(at) - 570]  # through the minute before `at`
        ok &= (q >= q_min) & (q <= q_max)
    long = _empty(d)
    long[:, k] = ok
    return dict(long=long, short=_empty(d), inside=_empty(d), atr=E.on_grid(d, d["atr5"]))


# ---------------------------------------------------------------- signal families added in the second round

SLOT_MIN = E.FIRST_SLOT + 5 * np.arange(E.SLOTS)  # minute of day at each slot's close


def _marks(every=30, first="10:00", last="15:00"):
    return ((SLOT_MIN - 570) % every == 0) & (SLOT_MIN >= E._minute(first)) & (SLOT_MIN <= E._minute(last))


def z_move(d) -> np.ndarray:
    """Standardised move since the open: ln(close / 09:30 open) over VXN's expected move to that time on the
    business variance clock. |z| = 1 is a one-standard-deviation morning by the options' own pricing."""
    elapsed = d["tau"][0] - d["tau"][SLOT_MIN - 570]
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.log(d["C"] / d["O"][:, None]) / (d["vol"][:, None] * np.sqrt(elapsed)[None, :])


def session_er(d) -> np.ndarray:
    """Kaufman's efficiency ratio of the session so far: |close - 09:30 open| over the path length of the M5
    closes since the open (1 = a straight line, 0 = back where it started)."""
    C = d["C"]
    path = pd.DataFrame(np.column_stack([d["O"], C])).ffill(axis=1).values  # a missing candle adds no step
    steps = np.abs(np.diff(path, axis=1))
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.abs(C - d["O"][:, None]) / np.nancumsum(steps, axis=1)


def zscore_momentum(d, spec, every=30, z_in=1.0, z_out=0.0, first="10:00", last="15:00", er_min=0.0):
    """Long when the standardised move since the open is above z_in at a mark (every `every` minutes), short below
    -z_in; out when it falls back through z_out. Optional: the session's efficiency ratio above er_min."""
    z, J = z_move(d), d["J"]
    mk = _marks(every, first, last)[None, :] & (J >= 0)
    er = session_er(d) if er_min else np.ones_like(z)
    with np.errstate(invalid="ignore"):
        long, short = mk & (z > z_in) & (er > er_min), mk & (z < -z_in) & (er > er_min)
        return dict(long=long, short=short, inside=mk & (np.abs(z) <= z_in), atr=E.on_grid(d, d["atr5"]),
                    exit_long=mk & (z < z_out), exit_short=mk & (z > -z_out))


def initial_balance(d, spec, ib="10:30", stop="mid", every=5):
    """Initial-balance breakout (Market Profile): the high and low of the M5 candles from 09:30 to `ib`; after it,
    a close above the high (below the low) at a mark `every` minutes apart is a long (short). The QQQ stop sits at
    the balance's midpoint (stop="mid"), its other end ("far") or nowhere ("none"). Re-arms back inside it."""
    k = _slot(ib)
    with warnings.catch_warnings():  # a session with no candles before `ib` gets NaN levels and no trades
        warnings.simplefilter("ignore", RuntimeWarning)
        H = np.nanmax(E.on_grid(d, d["h5"])[:, :k + 1], axis=1)[:, None]
        L = np.nanmin(E.on_grid(d, d["l5"])[:, :k + 1], axis=1)[:, None]
    J, C = d["J"], d["C"]
    mk = ((SLOT_MIN - 570) % every == 0)[None, :] & (np.arange(E.SLOTS) > k)[None, :] & (J >= 0) &         E.in_window(spec)[None, :]
    with np.errstate(invalid="ignore"):
        long, short = mk & (C > H), mk & (C < L)
        out = dict(long=long, short=short, inside=(J >= 0) & (C <= H) & (C >= L), atr=E.on_grid(d, d["atr5"]))
    if stop != "none":
        mid = (H + L) / 2
        lvl_long, lvl_short = (mid, mid) if stop == "mid" else (L, H)
        out["stop"] = np.where(long, lvl_long, np.where(short, lvl_short, np.nan))
    return out


def supertrend(d, spec, period=10, mult=3.0, open_entry=True):
    """Supertrend on M5 candles (overnight included): a band mult x ATR(period) around the candle's midpoint that
    only tightens, flipping the trend when a close crosses it. Each flip inside the window opens the new side and
    closes the old one; with open_entry, the trend at the window's first slot opens a trade too."""
    h, l, c = d["h5"], d["l5"], d["c5"]
    a = E.atr(d, period)
    mid = (h + l) / 2
    up_b, dn_b = mid - mult * a, mid + mult * a
    trend = np.ones(len(c), np.int8)
    lo_band, hi_band = up_b.copy(), dn_b.copy()
    for i in range(1, len(c)):  # shortcut: a plain loop over ~150k candles, well under a second
        if not np.isfinite(a[i]):
            continue
        lo_band[i] = max(up_b[i], lo_band[i - 1]) if c[i - 1] > lo_band[i - 1] else up_b[i]
        hi_band[i] = min(dn_b[i], hi_band[i - 1]) if c[i - 1] < hi_band[i - 1] else dn_b[i]
        t = trend[i - 1]
        trend[i] = 1 if (t == -1 and c[i] > hi_band[i - 1]) else -1 if (t == 1 and c[i] < lo_band[i - 1]) else t
    T = E.on_grid(d, trend.astype(float))
    prev = E.on_grid(d, np.r_[np.nan, trend[:-1]])  # the candle before each slot's
    win = E.in_window(spec)[None, :]
    first = np.zeros_like(win)
    first[0, np.argmax(win[0])] = open_entry
    with np.errstate(invalid="ignore"):
        flip_up, flip_dn = (T == 1) & (prev == -1), (T == -1) & (prev == 1)
        long = win & (flip_up | (first & (T == 1)))
        short = win & (flip_dn | (first & (T == -1)))
    return dict(long=long, short=short, inside=_empty(d), atr=E.on_grid(d, d["atr5"]),
                exit_long=flip_dn, exit_short=flip_up)


def trend_er_break(d, spec, every=30, er_min=0.3, lookback=14, band_mult=1.0, band_exit=False):
    """A half-hour close outside the noise band on a session whose efficiency ratio so far is above er_min: a
    trend day by both distance and straightness."""
    hb = half_hour_noise(d, spec, lookback=lookback, band_exit=band_exit)
    upper, lower = _band(d, lookback, band_mult)
    er = session_er(d)
    mk = _marks(every, "10:00", "15:00")[None, :] & (d["J"] >= 0)
    with np.errstate(invalid="ignore"):
        hb["long"] = mk & (d["C"] > upper) & (er > er_min) & E.in_window(spec)[None, :]
        hb["short"] = mk & (d["C"] < lower) & (er > er_min) & E.in_window(spec)[None, :]
    return hb


def last_half_hour(d, spec, at="15:30", need_first=True):
    """Gao, Han, Li & Zhou (2018): the first half hour's return (prior close to 10:00) and the 15:00-15:30 return
    both predict the last half hour. Trade at `at` when they agree (or the 15:00-15:30 sign alone)."""
    k, k0, kf = _slot(at), _slot("15:00"), _slot("10:00")
    a = np.sign(d["C"][:, kf] / d["P"] - 1)
    b = np.sign(d["C"][:, k] / d["C"][:, k0] - 1)
    long, short = _empty(d), _empty(d)
    with np.errstate(invalid="ignore"):
        ok = d["J"][:, k] >= 0
        long[:, k] = ok & (b > 0) & ((a > 0) | (not need_first))
        short[:, k] = ok & (b < 0) & ((a < 0) | (not need_first))
    return dict(long=long, short=short, inside=_empty(d), atr=E.on_grid(d, d["atr5"]))


def prior_day_break(d, spec, every=5):
    """A close above the previous full session's high (below its low) at a mark `every` minutes apart; re-arms
    after a close back inside the previous day's range."""
    hi, lo = E.on_grid(d, d["h5"]), E.on_grid(d, d["l5"])
    with np.errstate(invalid="ignore"):
        H = np.r_[np.nan, np.nanmax(hi, axis=1)[:-1]][:, None]
        L = np.r_[np.nan, np.nanmin(lo, axis=1)[:-1]][:, None]
    J, C = d["J"], d["C"]
    mk = ((SLOT_MIN - 570) % every == 0)[None, :] & (J >= 0) & E.in_window(spec)[None, :]
    with np.errstate(invalid="ignore"):
        return dict(long=mk & (C > H), short=mk & (C < L), inside=(J >= 0) & (C <= H) & (C >= L),
                    atr=E.on_grid(d, d["atr5"]))


def keltner(d, spec, ema=20, mult=2.0, mid_exit=True):
    """Keltner channel on M5 candles: EMA(ema) +- mult x ATR14. A close above the upper line is a long (below the
    lower a short); with mid_exit, a close back through the EMA closes it. Re-arms inside the channel."""
    c = pd.Series(d["c5"])
    e = c.ewm(span=ema, adjust=False).mean().values
    g = lambda a: E.on_grid(d, a)
    up, dn, mid = g(e + mult * d["atr5"]), g(e - mult * d["atr5"]), g(e)
    C, J = d["C"], d["J"]
    with np.errstate(invalid="ignore"):
        win = (J >= 0) & E.in_window(spec)[None, :]
        out = dict(long=win & (C > up), short=win & (C < dn), inside=(J >= 0) & (C <= up) & (C >= dn),
                   atr=g(d["atr5"]))
        if mid_exit:
            out.update(exit_long=(J >= 0) & (C < mid), exit_short=(J >= 0) & (C > mid))
    return out


def ema_cross(d, spec, fast=9, slow=21, every=5):
    """EMA(fast) crossing EMA(slow) on M5 candles, checked at marks `every` minutes apart: a cross up opens a
    long and closes a short, and the reverse. The first mark in the window opens the side the EMAs are on."""
    c = pd.Series(d["c5"])
    diff = E.on_grid(d, (c.ewm(span=fast, adjust=False).mean() - c.ewm(span=slow, adjust=False).mean()).values)
    mk = ((SLOT_MIN - 570) % every == 0)[None, :] & (d["J"] >= 0)
    side = np.sign(np.where(mk, diff, np.nan))
    side = pd.DataFrame(side).ffill(axis=1).values
    prev = np.column_stack([np.full(len(side), np.nan), side[:, :-1]])
    win = E.in_window(spec)
    first = np.zeros(E.SLOTS, bool)
    first[np.argmax(win & ((SLOT_MIN - 570) % every == 0))] = True
    with np.errstate(invalid="ignore"):
        flip_up = mk & (side > 0) & ((prev < 0) | first[None, :])
        flip_dn = mk & (side < 0) & ((prev > 0) | first[None, :])
    return dict(long=flip_up & win[None, :], short=flip_dn & win[None, :], inside=_empty(d),
                atr=E.on_grid(d, d["atr5"]), exit_long=mk & (side < 0), exit_short=mk & (side > 0))


def one_side(d, spec, base, side="short", **kw):
    """Another family's signals on one side only: side="short" keeps the puts, "long" the calls."""
    s = dict(base(d, spec, **kw))
    drop = "long" if side == "short" else "short"
    s[drop] = np.zeros_like(s[drop])
    return s


def with_day(d, spec, base, z_min=0.0, **kw):
    """Another family's signals taken only in the direction of the day so far: longs only while the standardised move
    since the open (z_move) is above z_min, shorts only while it is below -z_min."""
    s = dict(base(d, spec, **kw))
    z = z_move(d)
    with np.errstate(invalid="ignore"):
        s["long"], s["short"] = s["long"] & (z > z_min), s["short"] & (z < -z_min)
    return s


def filtered(d, spec, base, trend_sma=0, vxn_days=0, vxn_high=True, er_min=0.0, nr=0, chop_max=0.0, **kw):
    """Another family's signals with session filters: longs only above the `trend_sma`-session mean and shorts
    only below it; only sessions whose prior VXN close is at or above (vxn_high) or below its median of the
    previous `vxn_days`; only slots where the session's efficiency ratio so far is above er_min; only sessions after
    the narrowest regular-hours range of the last `nr` (Crabel's NR7 at nr=7); only slots where the Choppiness
    Index is under chop_max."""
    s = dict(base(d, spec, **kw))
    keep_l = keep_s = np.ones(len(d["days"]), bool)
    if nr:
        H, L, _ = _prior_day(d)
        rng = pd.Series((H - L)[:, 0])
        narrow = (rng <= rng.rolling(nr).min()).values
        keep_l, keep_s = keep_l & narrow, keep_s & narrow
    if chop_max:
        with np.errstate(invalid="ignore"):
            calm = choppiness(d) < chop_max
        s["long"], s["short"] = s["long"] & calm, s["short"] & calm
    if trend_sma:
        t = trend_sign(d, trend_sma)
        keep_l, keep_s = t > 0, t < 0
    if vxn_days:
        v = pd.Series(d["vol"])
        hi = (v >= v.rolling(vxn_days).median().shift(1)).values
        keep_l, keep_s = keep_l & (hi == vxn_high), keep_s & (hi == vxn_high)
    s["long"], s["short"] = s["long"] & keep_l[:, None], s["short"] & keep_s[:, None]
    if er_min:
        with np.errstate(invalid="ignore"):
            er = session_er(d) > er_min
        s["long"], s["short"] = s["long"] & er, s["short"] & er
    return s


# ---------------------------------------------------------------- signal families added in the third round
# Popular quant and trading-desk rules, on M5 candles with the overnight history. Each returns the engine's matrices;
# entries are limited to the spec's window, exits are not.

def _win(d, spec):
    return (d["J"] >= 0) & E.in_window(spec)[None, :]


def _onset(a):
    """True on the first slot of each run of True (a condition that just became true)."""
    prev = np.column_stack([np.zeros(len(a), bool), a[:, :-1]])
    return a & ~prev


def _g(d, a):
    return E.on_grid(d, np.asarray(a, float))


def _flip(d, spec, trend, open_entry=True):
    """Trades for a +1 / -1 trend series on M5 candles: a flip inside the window opens the new side; with open_entry
    the trend at the window's first slot opens one too. A trade closes on any slot where the trend is against it."""
    T, prev = _g(d, trend), _g(d, np.r_[np.nan, trend[:-1]])
    win = _win(d, spec)
    first = np.zeros(E.SLOTS, bool)
    first[np.argmax(E.in_window(spec))] = open_entry
    with np.errstate(invalid="ignore"):
        long = win & (T == 1) & ((prev == -1) | first[None, :])
        short = win & (T == -1) & ((prev == 1) | first[None, :])
        return dict(long=long, short=short, inside=_empty(d), atr=_g(d, d["atr5"]),
                    exit_long=(d["J"] >= 0) & (T == -1), exit_short=(d["J"] >= 0) & (T == 1))


def _prior_day(d):
    """Previous full session's regular-hours high, low and 16:00 close, per session (column vectors)."""
    hi, lo = E.on_grid(d, d["h5"]), E.on_grid(d, d["l5"])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        H = np.r_[np.nan, np.nanmax(hi, axis=1)[:-1]]
        L = np.r_[np.nan, np.nanmin(lo, axis=1)[:-1]]
    return H[:, None], L[:, None], d["P"][:, None]


def _rsi(c, n):
    delta = pd.Series(c).diff()
    up = delta.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-delta.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return (100 - 100 / (1 + up / dn)).values


def donchian(d, spec, n=20, exit_n=10):
    """Turtle-style channel breakout: a close above the highest high of the prior n candles is a long (below the
    lowest low a short); out on a close through the opposite exit_n-candle extreme."""
    h, l = pd.Series(d["h5"]), pd.Series(d["l5"])
    C, win, J = d["C"], _win(d, spec), d["J"]
    with np.errstate(invalid="ignore"):
        return dict(long=win & (C > _g(d, h.rolling(n).max().shift(1))),
                    short=win & (C < _g(d, l.rolling(n).min().shift(1))), inside=_empty(d), atr=_g(d, d["atr5"]),
                    exit_long=(J >= 0) & (C < _g(d, l.rolling(exit_n).min().shift(1))),
                    exit_short=(J >= 0) & (C > _g(d, h.rolling(exit_n).max().shift(1))))


def bollinger(d, spec, n=20, k=2.0):
    """Bollinger band breakout: a close above SMA(n) + k standard deviations is a long (below the lower band a
    short); out on a close back through the middle band; re-armed inside the bands."""
    c = pd.Series(d["c5"])
    m, sd = c.rolling(n).mean(), c.rolling(n).std()
    up, dn, mid = _g(d, m + k * sd), _g(d, m - k * sd), _g(d, m)
    C, win, J = d["C"], _win(d, spec), d["J"]
    with np.errstate(invalid="ignore"):
        return dict(long=win & (C > up), short=win & (C < dn), inside=(J >= 0) & (C <= up) & (C >= dn),
                    atr=_g(d, d["atr5"]), exit_long=(J >= 0) & (C < mid), exit_short=(J >= 0) & (C > mid))


def squeeze(d, spec, n=20, bb_k=2.0, kc_k=1.5, lookback=6, need=3):
    """TTM Squeeze release (John Carter): Bollinger bands inside the Keltner channel on at least `need` of the last
    `lookback` candles, then a close outside the Bollinger band trades that way; out at the middle band."""
    c = pd.Series(d["c5"])
    m, sd = c.rolling(n).mean(), c.rolling(n).std()
    a = pd.Series(d["atr5"])
    on = ((m + bb_k * sd) < (m + kc_k * a)) & ((m - bb_k * sd) > (m - kc_k * a))
    recent = on.astype(float).rolling(lookback).sum().shift(1) >= need
    up, dn, mid, rec = _g(d, m + bb_k * sd), _g(d, m - bb_k * sd), _g(d, m), _g(d, recent) > 0.5
    C, win, J = d["C"], _win(d, spec), d["J"]
    with np.errstate(invalid="ignore"):
        return dict(long=win & rec & (C > up), short=win & rec & (C < dn), inside=(J >= 0) & (C <= up) & (C >= dn),
                    atr=_g(d, d["atr5"]), exit_long=(J >= 0) & (C < mid), exit_short=(J >= 0) & (C > mid))


def macd(d, spec, fast=12, slow=26, signal=9, zero_line=True):
    """MACD (Appel): the MACD line crossing its signal line opens that way (with zero_line, longs only above zero
    and shorts only below); the opposite cross closes it."""
    c = pd.Series(d["c5"])
    m = c.ewm(span=fast, adjust=False).mean() - c.ewm(span=slow, adjust=False).mean()
    sg = m.ewm(span=signal, adjust=False).mean()
    above = (m > sg).values
    up, dn = above & ~np.r_[True, above[:-1]], ~above & np.r_[False, above[:-1]]
    if zero_line:
        up, dn = up & (m.values > 0), dn & (m.values < 0)
    win, J = _win(d, spec), d["J"]
    cross_up, cross_dn = _g(d, above & ~np.r_[True, above[:-1]]) > 0.5, _g(d, ~above & np.r_[False, above[:-1]]) > 0.5
    return dict(long=win & (_g(d, up) > 0.5), short=win & (_g(d, dn) > 0.5), inside=_empty(d), atr=_g(d, d["atr5"]),
                exit_long=(J >= 0) & cross_dn, exit_short=(J >= 0) & cross_up)


def rsi_shift(d, spec, n=14, up=60, dn=40, mid=50):
    """RSI range shift (Constance Brown): RSI(n) crossing above `up` opens a long, below `dn` a short; out when it
    crosses back through `mid`."""
    r = _g(d, _rsi(d["c5"], n))
    prev = _g(d, np.r_[np.nan, _rsi(d["c5"], n)[:-1]])
    win, J = _win(d, spec), d["J"]
    with np.errstate(invalid="ignore"):
        return dict(long=win & (r > up) & (prev <= up), short=win & (r < dn) & (prev >= dn), inside=_empty(d),
                    atr=_g(d, d["atr5"]), exit_long=(J >= 0) & (r < mid), exit_short=(J >= 0) & (r > mid))


def adx_dmi(d, spec, n=14, adx_min=25):
    """Wilder's directional movement: +DI above -DI with ADX(n) above adx_min opens a long (the mirror a short) on
    the candle the condition first holds; out when the DIs cross back."""
    h, l, c = d["h5"], d["l5"], d["c5"]
    up, dn = np.r_[0, np.diff(h)], -np.r_[0, np.diff(l)]
    pdm, mdm = np.where((up > dn) & (up > 0), up, 0.0), np.where((dn > up) & (dn > 0), dn, 0.0)
    pc = np.r_[np.nan, c[:-1]]
    tr = np.nanmax(np.vstack([h - l, np.abs(h - pc), np.abs(l - pc)]), axis=0)
    sm = lambda x: pd.Series(x).ewm(alpha=1 / n, adjust=False).mean().values
    atr_ = sm(tr)
    with np.errstate(divide="ignore", invalid="ignore"):
        pdi, mdi = 100 * sm(pdm) / atr_, 100 * sm(mdm) / atr_
        adx = sm(100 * np.abs(pdi - mdi) / (pdi + mdi))
    P, M, A, win, J = _g(d, pdi), _g(d, mdi), _g(d, adx), _win(d, spec), d["J"]
    with np.errstate(invalid="ignore"):
        bull, bear = (P > M) & (A > adx_min), (M > P) & (A > adx_min)
        return dict(long=win & _onset(bull), short=win & _onset(bear), inside=_empty(d), atr=_g(d, d["atr5"]),
                    exit_long=(J >= 0) & (M > P), exit_short=(J >= 0) & (P > M))


def psar(d, spec, step=0.02, max_af=0.2):
    """Wilder's Parabolic SAR on M5 candles: stop-and-reverse on every flip; at the window's start, the side it is on."""
    h, l = d["h5"], d["l5"]
    trend = np.ones(len(h), np.int8)
    sar, ep, af = l[0], h[0], step
    for i in range(1, len(h)):  # shortcut: a plain loop over ~150k candles, about a second
        sar = sar + af * (ep - sar)
        if trend[i - 1] == 1:
            sar = min(sar, l[i - 1], l[i - 2] if i > 1 else l[i - 1])
            if l[i] < sar:
                trend[i], sar, ep, af = -1, ep, l[i], step
            else:
                trend[i] = 1
                if h[i] > ep:
                    ep, af = h[i], min(af + step, max_af)
        else:
            sar = max(sar, h[i - 1], h[i - 2] if i > 1 else h[i - 1])
            if h[i] > sar:
                trend[i], sar, ep, af = 1, ep, h[i], step
            else:
                trend[i] = -1
                if l[i] < ep:
                    ep, af = l[i], min(af + step, max_af)
    return _flip(d, spec, trend.astype(float))


def heikin_ashi(d, spec, run=2):
    """Heikin-Ashi trend: `run` straight HA candles of one colour with no wick against them open a trade that way;
    the first HA candle of the other colour closes it."""
    o, h, l, c = d["o5"], d["h5"], d["l5"], d["c5"]
    hc = (o + h + l + c) / 4
    ho = pd.Series(hc).shift(1).ewm(alpha=0.5, adjust=False).mean().fillna(pd.Series(o)).values
    hl, hh = np.minimum(l, np.minimum(ho, hc)), np.maximum(h, np.maximum(ho, hc))
    strong_up = (hc > ho) & (hl >= ho - 1e-9)
    strong_dn = (hc < ho) & (hh <= ho + 1e-9)
    su = pd.Series(strong_up.astype(float)).rolling(run).sum().values >= run
    sd_ = pd.Series(strong_dn.astype(float)).rolling(run).sum().values >= run
    win, J = _win(d, spec), d["J"]
    return dict(long=win & _onset(_g(d, su) > 0.5), short=win & _onset(_g(d, sd_) > 0.5), inside=_empty(d),
                atr=_g(d, d["atr5"]), exit_long=(J >= 0) & (_g(d, hc < ho) > 0.5),
                exit_short=(J >= 0) & (_g(d, hc > ho) > 0.5))


def vol_breakout(d, spec, k=0.5):
    """Larry Williams' volatility breakout: a close above the 09:30 open + k x the previous session's range is a long,
    below the open - k x range a short; the QQQ stop is the 09:30 open. One trade a session."""
    H, L, _ = _prior_day(d)
    O = d["O"][:, None]
    C, win = d["C"], _win(d, spec)
    with np.errstate(invalid="ignore"):
        long, short = win & (C > O + k * (H - L)), win & (C < O - k * (H - L))
    stop = np.where(long | short, np.broadcast_to(O, C.shape), np.nan)
    return dict(long=long, short=short, inside=_empty(d), atr=_g(d, d["atr5"]), stop=stop)


def pivots(d, spec, kind="floor", width=1.1):
    """Pivot-point breakouts from the previous session. floor: a close above R1 = 2P - L is a long, below S1 = 2P - H
    a short, out on a close back through the pivot P = (H + L + C) / 3. camarilla: above H4 = C + 1.1 (H - L) / 2 a
    long, below L4 a short, out back inside H3 / L3 (a quarter of the range). Re-armed inside the levels."""
    H, L, Cl = _prior_day(d)
    if kind == "floor":
        P = (H + L + Cl) / 3
        hi, lo, xl, xs = 2 * P - L, 2 * P - H, P, P
    else:
        r = width * (H - L)
        hi, lo, xl, xs = Cl + r / 2, Cl - r / 2, Cl + r / 4, Cl - r / 4
    C, win, J = d["C"], _win(d, spec), d["J"]
    with np.errstate(invalid="ignore"):
        return dict(long=win & (C > hi), short=win & (C < lo), inside=(J >= 0) & (C <= hi) & (C >= lo),
                    atr=_g(d, d["atr5"]), exit_long=(J >= 0) & (C < xl), exit_short=(J >= 0) & (C > xs))


def regression_t(d, spec, n=20, t_in=3.0):
    """Trend t-statistic: the t-stat of the slope of the last n M5 closes on time, t = r sqrt((n - 2) / (1 - r^2)).
    Crossing above t_in opens a long, below -t_in a short; out when it crosses zero."""
    c = pd.Series(d["c5"])
    r = c.rolling(n).corr(pd.Series(np.arange(len(c), dtype=float)))
    with np.errstate(divide="ignore", invalid="ignore"):
        t = (r * np.sqrt((n - 2) / (1 - r * r))).values
    T, prev = _g(d, t), _g(d, np.r_[np.nan, t[:-1]])
    win, J = _win(d, spec), d["J"]
    with np.errstate(invalid="ignore"):
        return dict(long=win & (T > t_in) & (prev <= t_in), short=win & (T < -t_in) & (prev >= -t_in),
                    inside=_empty(d), atr=_g(d, d["atr5"]), exit_long=(J >= 0) & (T < 0), exit_short=(J >= 0) & (T > 0))


def elder_impulse(d, spec, ema=13):
    """Elder's impulse system: EMA13 and the MACD histogram both rising opens a long, both falling a short; the
    opposite impulse closes it."""
    c = pd.Series(d["c5"])
    e = c.ewm(span=ema, adjust=False).mean()
    m = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
    hist = m - m.ewm(span=9, adjust=False).mean()
    green = ((e.diff() > 0) & (hist.diff() > 0)).values
    red = ((e.diff() < 0) & (hist.diff() < 0)).values
    G, R, win, J = _g(d, green) > 0.5, _g(d, red) > 0.5, _win(d, spec), d["J"]
    return dict(long=win & _onset(G), short=win & _onset(R), inside=_empty(d), atr=_g(d, d["atr5"]),
                exit_long=(J >= 0) & R, exit_short=(J >= 0) & G)


def hull_turn(d, spec, n=21):
    """Hull moving average (Alan Hull): HMA(n) = WMA(2 WMA(n/2) - WMA(n), sqrt n). Its turn up opens a long, its turn
    down a short (stop-and-reverse)."""
    def wma(x, k):
        w = np.arange(1, k + 1, dtype=float)
        return pd.Series(x).rolling(k).apply(lambda a: a @ w / w.sum(), raw=True).values
    c = d["c5"]
    hma = wma(2 * wma(c, n // 2) - wma(c, n), int(np.sqrt(n)))
    trend = np.sign(np.r_[np.nan, np.diff(hma)])
    trend = pd.Series(trend).replace(0, np.nan).ffill().values
    return _flip(d, spec, trend)


def twap_reclaim(d, spec, slope_bars=6):
    """VWAP-style reclaim, on a time-weighted average since 09:30 (the bars carry no volume): a close crossing above
    the session TWAP while it has risen over the last slope_bars candles opens a long (the mirror a short); out on a
    close back through the TWAP."""
    C = d["C"]
    tw = np.nancumsum(C, axis=1) / np.cumsum(np.isfinite(C), axis=1).clip(min=1)
    prev_c, prev_t = np.column_stack([np.full(len(C), np.nan), C[:, :-1]]), np.column_stack([tw[:, :1], tw[:, :-1]])
    slope = tw - np.column_stack([np.full((len(C), slope_bars), np.nan), tw[:, :-slope_bars]])
    win, J = _win(d, spec), d["J"]
    with np.errstate(invalid="ignore"):
        return dict(long=win & (C > tw) & (prev_c <= prev_t) & (slope > 0),
                    short=win & (C < tw) & (prev_c >= prev_t) & (slope < 0), inside=_empty(d), atr=_g(d, d["atr5"]),
                    exit_long=(J >= 0) & (C < tw), exit_short=(J >= 0) & (C > tw))


def ichimoku(d, spec, tenkan=9, kijun=26, span_b=52):
    """Ichimoku on M5 candles: a close above the cloud with Tenkan above Kijun opens a long (the mirror a short) on
    the candle it first holds; out on a close through the Kijun."""
    h, l = pd.Series(d["h5"]), pd.Series(d["l5"])
    mid = lambda k: (h.rolling(k).max() + l.rolling(k).min()) / 2
    tk, kj = mid(tenkan), mid(kijun)
    a, b = ((tk + kj) / 2).shift(kijun), mid(span_b).shift(kijun)
    top, bot = np.fmax(a, b), np.fmin(a, b)
    C, win, J = d["C"], _win(d, spec), d["J"]
    TK, KJ, TOP, BOT = _g(d, tk), _g(d, kj), _g(d, top), _g(d, bot)
    with np.errstate(invalid="ignore"):
        return dict(long=win & _onset((C > TOP) & (TK > KJ)), short=win & _onset((C < BOT) & (TK < KJ)),
                    inside=_empty(d), atr=_g(d, d["atr5"]), exit_long=(J >= 0) & (C < KJ),
                    exit_short=(J >= 0) & (C > KJ))


def gap_fade(d, spec, min_gap=0.5):
    """Gap fill: a gap of at least min_gap implied daily moves that the first half hour already trades against is
    bought toward the previous close at 10:00; out when QQQ reaches that close."""
    k = _slot("10:00")
    gap = (d["O"] / d["P"] - 1) / (d["vol"] / np.sqrt(252))
    m = morning_sign(d)
    long, short = _empty(d), _empty(d)
    J, C, P = d["J"], d["C"], d["P"][:, None]
    with np.errstate(invalid="ignore"):
        ok = J[:, k] >= 0
        long[:, k], short[:, k] = ok & (gap < -min_gap) & (m > 0), ok & (gap > min_gap) & (m < 0)
        return dict(long=long, short=short, inside=_empty(d), atr=_g(d, d["atr5"]),
                    exit_long=(J >= 0) & (C >= P), exit_short=(J >= 0) & (C <= P))


def rsi2_pullback(d, spec, trend=200, n=2, lo=10, hi=90, exit_ema=5):
    """Connors' RSI(2) pullback: above the 200-candle EMA, an RSI(2) under `lo` buys the dip (a call); below it, an
    RSI(2) over `hi` sells the rip (a put); out on a close back through the 5-candle EMA."""
    c = pd.Series(d["c5"])
    tr, ex = _g(d, c.ewm(span=trend, adjust=False).mean()), _g(d, c.ewm(span=exit_ema, adjust=False).mean())
    r = _g(d, _rsi(d["c5"], n))
    C, win, J = d["C"], _win(d, spec), d["J"]
    with np.errstate(invalid="ignore"):
        return dict(long=win & (C > tr) & (r < lo), short=win & (C < tr) & (r > hi), inside=_empty(d),
                    atr=_g(d, d["atr5"]), exit_long=(J >= 0) & (C > ex), exit_short=(J >= 0) & (C < ex))


def choppiness(d, n=14) -> np.ndarray:
    """Dreiss' Choppiness Index on M5 candles: 100 log10(sum of n true ranges / (n-candle high - low)) / log10(n);
    under about 38 trending, over about 62 choppy."""
    h, l, c = d["h5"], d["l5"], d["c5"]
    pc = np.r_[np.nan, c[:-1]]
    tr = pd.Series(np.nanmax(np.vstack([h - l, np.abs(h - pc), np.abs(l - pc)]), axis=0))
    rng = pd.Series(h).rolling(n).max() - pd.Series(l).rolling(n).min()
    with np.errstate(divide="ignore", invalid="ignore"):
        return _g(d, 100 * np.log10(tr.rolling(n).sum() / rng) / np.log10(n))


# ---------------------------------------------------------------- the strategies, in the order they were written

ONCE_10 = dict(window_start="10:00", window_end="10:01", rearm="once")
FLIP = dict(window_start="10:00", window_end="15:06", rearm="always")  # entries at 10:00 and at band breaks
S29 = dict(every=60, band_mult=1.25, last="14:00")  # OptionsBacktests S29: hourly checks, no flips after 14:00

STRATEGIES: list[Strategy] = [
    # ---- bought: a call on a long signal, a put on a short one
    Strategy(
        key="N01", name="First half hour, at the money",
        source="Gao, Han, Li & Zhou (2018); OptionsBacktests' core signal",
        idea="The first half hour's direction was the best single signal in OptionsBacktests. A naked option keeps "
             "the whole of a trend day instead of the spread's width.",
        rules="At 10:00, buy the at-the-money 0DTE call if the 10:00 close is above the 09:30 open, the put if "
              "below. No stop. Sell at 15:55.",
        fn=first_half_hour, spec=Spec(**ONCE_10)),
    Strategy(
        key="N02", name="First half hour, half a move out, closed at 15:30",
        source="OptionsBacktests: out-of-the-money strikes and 15:30 exits helped every spread",
        idea="OptionsBacktests' two lessons, applied to a single option: a cheaper, further strike gives more R per "
             "trend day, and the last 25 minutes add risk, not edge.",
        rules="N01's 10:00 direction, buying the option 0.5 expected moves out of the money. No stop. Sell at 15:30.",
        fn=first_half_hour, spec=Spec(**ONCE_10, offset=0.5, exit_time="15:30")),
    Strategy(
        key="N03", name="Stop-and-reverse (OptionsBacktests S29), a quarter move out",
        source="OptionsBacktests S29",
        idea="S29 reached +160R as debit spreads with one position. Reversing a losing morning option on a band "
             "break should cut the -1R days short.",
        rules="At 10:00, the first half hour's direction. At 11:00, 12:00, 13:00 and 14:00 only: a close outside the "
              "noise band (14 sessions, 1.25 x wider) against the open option sells it, and 5 minutes later the "
              "other side is bought. Options 0.25 expected moves out of the money. Sell at 15:30. One at a time.",
        fn=reverse_general, params=S29, spec=Spec(**FLIP, offset=0.25, exit_time="15:30")),
    Strategy(
        key="N04", name="Two playbooks (OptionsBacktests S30), a quarter move out (up to two open)",
        source="OptionsBacktests S30",
        idea="S30 was the strongest spread strategy (+255R). Its two playbooks trade different days: the morning "
             "trend and the later breakout.",
        rules="Playbook A: the 10:00 morning trade, reversed on band breaks checked every 15 minutes from 10:30 to "
              "15:00 on a 10-session band x 1.25. Playbook B: the first half-hour close outside the noise band "
              "(20 sessions) from 10:30 to 15:00, held. Options 0.25 expected moves out of the money, sold at 15:30. "
              "Up to two open.",
        fn=None, spec=Spec(offset=0.25, exit_time="15:30"),
        members=(
            Strategy(key="N04a", name="reversing morning trade", idea="", rules="", fn=reverse_general,
                     params=dict(every=15, lookback=10, band_mult=1.25),
                     spec=Spec(**FLIP, offset=0.25, exit_time="15:30")),
            Strategy(key="N04b", name="first band break from 10:30", idea="", rules="", fn=half_hour_noise,
                     params=dict(band_exit=False, lookback=20),
                     spec=Spec(window_start="10:30", window_end="15:01", rearm="once", offset=0.25,
                               exit_time="15:30")))),
    Strategy(
        key="N05", name="Noise-area breakouts with a band exit",
        source="Zarattini, Aziz & Barbon (2024); NasdaqBacktests' noise band",
        idea="The SPY noise-area strategy, on QQQ options: buy the break, sell when the half-hour close comes back "
             "inside the band.",
        rules="At each half-hour mark from 10:00 to 14:30, buy the at-the-money call above the noise band (14 "
              "sessions) or the put below it. Sell at a half-hour close back inside the band, or at 15:55. Re-arm "
              "after a close inside the band.",
        fn=half_hour_noise, spec=Spec(window_start="10:00", window_end="15:00")),
    Strategy(
        key="N06", name="NasdaqBacktests' five-condition entry with its ATR stop and trail",
        source="NasdaqBacktests, rule for rule",
        idea="The NAS100 strategy that earned about +30R a year on the index itself, traded with options instead "
             "of the CFD.",
        rules="A 5-minute close beyond the noise band and the prior 8-candle high (low), above (below) a rising "
              "(falling) EMA16, with ER20 above 0.40, from 09:40 to 15:00: buy the at-the-money call (put). Sell when "
              "QQQ hits a 2 x ATR14 stop or a 3.5 x ATR14 trail, or at 15:55. Re-arm after a close inside the band.",
        fn=noise_breakout, spec=Spec(stop_atr=2.0, trail_atr=3.5)),
    Strategy(
        key="N07", name="Opening-range breakout at 09:35",
        source="Zarattini & Aziz (2023); OptionsBacktests S03",
        idea="The first 5-minute candle's direction, with a tight stop at its other end; an option keeps the loss "
             "at the premium when the stop gaps.",
        rules="At 09:35, buy the at-the-money call if the first 5-minute candle closed up, the put if down. Sell if "
              "QQQ crosses the other end of that candle, or at 15:55.",
        fn=opening_range, spec=Spec(window_start="09:35", window_end="09:36", rearm="once")),
    Strategy(
        key="N08", name="Into-the-close momentum, held to expiry",
        source="Baltussen, Da, Lammers & Martens (2021); OptionsBacktests S05",
        idea="Hedging flows push a big day further into the close; a 0DTE option bought at 14:30 is cheap and pays "
             "if they do.",
        rules="At 14:30, if QQQ is more than 0.5 implied daily moves from the prior close, buy the at-the-money "
              "option that way. Hold to the 16:00 expiry.",
        fn=close_momentum, spec=Spec(window_start="14:30", window_end="14:31", rearm="once", exit_time="16:00")),
    Strategy(
        key="N09", name="Gap and go",
        source="OptionsBacktests S20",
        idea="A big gap that the first half hour extends, in the daily trend's direction, is a trend day more often "
             "than not.",
        rules="At 10:00, if QQQ opened more than 0.5 implied daily moves above (below) the prior close, the first "
              "half hour went up (down) and the prior close is above (below) its 20-session mean, buy the "
              "at-the-money call (put). Sell at 15:55.",
        fn=gap_and_go, spec=Spec(**ONCE_10)),
    Strategy(
        key="N10", name="Held trend, bought for the afternoon",
        source="OptionsBacktests S21",
        idea="A day outside its noise band at 11:30, 12:30 and 13:30 is trending; options bought at 13:30 are cheap "
             "for what is left.",
        rules="At 13:30, if the half-hour closes at 11:30, 12:30 and 13:30 were all above (below) the noise band and "
              "ER20 is above 0.40, buy the call (put) 0.25 expected moves out of the money. Sell at 15:55.",
        fn=held_trend, spec=Spec(window_start="13:30", window_end="13:31", rearm="once", offset=0.25)),
    Strategy(
        key="N11", name="Volatility-expansion breakout",
        source="OptionsBacktests S19",
        idea="A band break on a day that is already moving more than VXN expected has the realised volatility the "
             "option needs.",
        rules="From 10:00 to 15:00, the first half-hour close outside the noise band on a session that has realised "
              "at least the variance VXN expected by then, with EMA16 sloping the same way: buy the at-the-money "
              "option that way. Sell at 15:55. One a session.",
        fn=vol_expansion, spec=Spec(window_start="10:00", window_end="15:00", rearm="once")),
    Strategy(
        key="N12", name="Lottery ticket: first half hour, one move out, held to expiry",
        source="N01's signal; the far-out-of-the-money 0DTE option retail traders buy",
        idea="Most far options expire worthless, but a trend day pays many times the premium. Is the first half "
             "hour's direction enough to make that pay?",
        rules="At 10:00, buy the option one expected move out of the money in the first half hour's direction. "
              "Hold to the 16:00 expiry.",
        fn=first_half_hour, spec=Spec(**ONCE_10, offset=1.0, exit_time="16:00")),
    Strategy(
        key="N13", name="First half hour with a double-or-half bracket",
        source="N01's signal with a common retail exit",
        idea="Take the double when it comes, and cut the option at half its price instead of riding it to zero.",
        rules="N01's at-the-money 10:00 option. Sell when it is worth twice its entry price, or half of it, or at "
              "15:55. Both levels are checked on each minute's best and worst price.",
        fn=first_half_hour, spec=Spec(**ONCE_10, target=2.0, stop=0.5)),
    Strategy(
        key="N14", name="Long straddle on fast mornings",
        source="The same-day volatility factor measured for OptionsBacktests' model",
        idea="Days that start fast keep moving; if the move left beats what the straddle prices in, buying both "
             "sides pays without guessing the direction.",
        rules="At 10:00, if QQQ has realised at least 1.5 times the variance VXN expected by then, buy the "
              "at-the-money call and put. Sell both at 15:30.",
        fn=timed_entry, params=dict(at="10:00", q_min=1.5),
        spec=Spec(**ONCE_10, pair=True, exit_time="15:30")),
    # ---- sold naked: a put on a long signal, a call on a short one, or a call and a put together
    Strategy(
        key="N15", name="Sell the other side of the first half hour",
        source="N01's signal, sold instead of bought",
        idea="If the morning's direction holds, the option on the other side decays to nothing. Selling it far out "
             "collects the premium the buyer of N12's lottery ticket pays.",
        rules="At 10:00, sell the put (after an up first half hour) or the call (after a down one) one expected move "
              "out of the money. Buy it back if it is worth 3 x the credit (1R = 2 x credit + costs); otherwise "
              "hold to the 16:00 expiry.",
        fn=first_half_hour, spec=Spec(**ONCE_10, sell=True, offset=1.0, stop=3.0, exit_time="16:00")),
    Strategy(
        key="N16", name="Sell against the stop-and-reverse direction",
        source="OptionsBacktests S29, sold instead of bought",
        idea="S29's direction, traded by selling the option it says will die. A reversal buys it back before the "
             "loss grows.",
        rules="N03's signals: at 10:00 and on band breaks at 11:00-14:00, sell the put (long signal) or call (short "
              "signal) 0.5 expected moves out of the money; a reversal buys it back and sells the other side. Buy "
              "back at 3 x the credit (1R = 2 x credit + costs) or at 15:30.",
        fn=reverse_general, params=S29, spec=Spec(**FLIP, sell=True, offset=0.5, stop=3.0, exit_time="15:30")),
    Strategy(
        key="N17", name="Short strangle every day at 10:00 (benchmark)",
        source="The volatility risk premium: implied volatility tends to sit above realised",
        idea="The plainest premium sale: if 0DTE options are dear on average, selling both wings every day earns "
             "it.",
        rules="Every session at 10:00, sell the call and the put one expected move out of the money. Buy both back "
              "if the pair is worth 3 x the credit (1R = 2 x credit + costs); otherwise hold to the 16:00 expiry.",
        fn=timed_entry, params=dict(at="10:00"),
        spec=Spec(**ONCE_10, pair=True, sell=True, offset=1.0, stop=3.0, exit_time="16:00")),
    Strategy(
        key="N18", name="Calm-day short strangle",
        source="N17 with NasdaqBacktests' noise band as a range filter",
        idea="Sell premium only when the market is quiet: VXN below its recent median and the first half hour "
             "still inside the noise band.",
        rules="At 10:00, only if VXN is below its median of the previous 60 sessions and the 10:00 close is inside "
              "the noise band: sell the call and the put one expected move out of the money. Buy back at 2 x the "
              "credit (1R = credit + costs); otherwise hold to the 16:00 expiry.",
        fn=timed_entry, params=dict(at="10:00", inside_band=True, calm_days=60),
        spec=Spec(**ONCE_10, pair=True, sell=True, offset=1.0, stop=2.0, exit_time="16:00")),
    Strategy(
        key="N19", name="Afternoon short straddle on range days",
        source="NasdaqBacktests' noise band, read the other way",
        idea="A day still inside its noise band at 14:00 is a range day; the at-the-money straddle loses most of "
             "its value in the last two hours.",
        rules="At 14:00, if the 14:00 close is inside the noise band, sell the at-the-money call and put. Buy back "
              "at 1.5 x the credit (1R = half the credit + costs) or at 15:55.",
        fn=timed_entry, params=dict(at="14:00", inside_band=True),
        spec=Spec(window_start="14:00", window_end="14:01", rearm="once", pair=True, sell=True, stop=1.5)),
    Strategy(
        key="N20", name="Last-hour short strangle",
        source="The variance clock: the last hour holds little of the day's variance",
        idea="By 15:00 an option one expected move out needs a fast late move to pay; sell both wings and let them "
             "expire.",
        rules="Every session at 15:00, sell the call and the put one expected move out of the money. Buy both back at "
              "3 x the credit (1R = 2 x credit + costs); otherwise hold to the 16:00 expiry.",
        fn=timed_entry, params=dict(at="15:00"),
        spec=Spec(window_start="15:00", window_end="15:01", rearm="once", pair=True, sell=True, offset=1.0, stop=3.0,
                  exit_time="16:00")),
]

# ---- round 2: the four best of 63 searched variants, one per signal family (search.py)
STRATEGIES += [
    Strategy(
        key="N21", name="Keltner channel breakouts, out at the EMA",
        source="Keltner channel (EMA20 +- 2 x ATR14) on M5 candles; search.py KC1w",
        idea="A close two ATRs past its 20-candle mean is a move the option needs; leaving on the first close back "
             "through the mean cuts losers early and lets the trend days run to 15:30.",
        rules="From 10:00 to 15:00, an M5 close above EMA20 + 2 x ATR14 buys the call 0.25 expected moves out of the "
              "money; a close below EMA20 - 2 x ATR14 buys the put. Sell at an M5 close back through EMA20, or at "
              "15:30. Re-arm after a close back inside the channel. One at a time.",
        fn=keltner, spec=Spec(window_start="10:00", window_end="15:00", offset=0.25, exit_time="15:30")),
    Strategy(
        key="N22", name="15-minute opening-range breakouts, stop at the midpoint",
        source="Opening-range breakout (Crabel; Zarattini & Aziz 2023) with Market Profile's balance; search.py OR15w",
        idea="The first 15 minutes set the day's balance; a close outside it is the day choosing a side, and the "
             "range's midpoint says when that choice failed.",
        rules="The high and low of 09:30-09:45. From 09:50 to 15:00, an M5 close above the high buys the call 0.25 "
              "expected moves out of the money, below the low the put. Sell if QQQ crosses the range's midpoint, or "
              "at 15:30. Re-arm after a close back inside the range. One at a time.",
        fn=initial_balance, params=dict(ib="09:45", stop="mid"),
        spec=Spec(window_start="09:50", window_end="15:00", offset=0.25, exit_time="15:30")),
    Strategy(
        key="N23", name="Standardised-move momentum, every 15 minutes",
        source="A z-score of the move since the open against VXN's own expected move; search.py Z12",
        idea="The noise band measures a big move against the last 14 days; this measures it against what the "
             "options themselves price in, on the same business clock the option model uses.",
        rules="Every 15 minutes from 10:00 to 15:00, z = ln(close / 09:30 open) / (VXN x sqrt(variance time since "
              "09:30)). Above 0.6 buy the call 0.25 expected moves out of the money, below -0.6 the put. Sell when z "
              "is back through 0 at a 15-minute mark, or at 15:30. The next signal can open at once.",
        fn=zscore_momentum, params=dict(every=15, z_in=0.6),
        spec=Spec(window_start="10:00", window_end="15:00", rearm="always", offset=0.25, exit_time="15:30")),
    Strategy(
        key="N24", name="NasdaqBacktests' five conditions plus an EMA cross (up to two open)",
        source="NasdaqBacktests' entry (ER20 > 0.30 here) and an EMA9/EMA21 cross; search.py FP2",
        idea="NasdaqBacktests' entry is picky and alone stays under +90R; an EMA cross trades the trend days it "
             "waits through. Both cut a loser on a close back through their own average.",
        rules="Playbook A: NasdaqBacktests' five conditions (close beyond the noise band and the prior 8-candle "
              "high or low, EMA16 on that side and sloping with it, ER20 above 0.30) from 10:00 to 15:00; sell at an "
              "M5 close back through EMA16; re-arm inside the band. Playbook B: EMA9 crossing EMA21 on M5 candles "
              "from 10:00 to 15:00 (at 10:00, the side they are on), reversing on the next cross. Options 0.25 "
              "expected moves out of the money, sold at 15:30. Up to two open.",
        fn=None, spec=Spec(offset=0.25, exit_time="15:30"),
        members=(
            Strategy(key="N24a", name="five conditions, EMA exit", idea="", rules="", fn=noise_breakout,
                     params=dict(ema_exit=True, er_min=0.30),
                     spec=Spec(window_start="10:00", window_end="15:00", offset=0.25, exit_time="15:30")),
            Strategy(key="N24b", name="EMA9/21 cross", idea="", rules="", fn=ema_cross,
                     spec=Spec(window_start="10:00", window_end="15:00", rearm="always", offset=0.25,
                               exit_time="15:30")))),
]

# ---- round 2, follow-up: near misses modified to stay positive in every year (search.py batches goal, goal2)
STRATEGIES += [
    Strategy(
        key="N25", name="NasdaqBacktests' five conditions plus noise-area breakouts (up to two open)",
        source="NasdaqBacktests' entry (ER20 > 0.20 here) and Zarattini, Aziz & Barbon's noise area; search.py FP3",
        idea="N24 lost money in 2026 through its EMA-cross playbook. Pair the five conditions instead with N05's "
             "noise-area breakouts, which were positive in every year, and loosen ER20 so the entry trades more.",
        rules="Playbook A: NasdaqBacktests' five conditions (close beyond the noise band and the prior 8-candle high "
              "or low, EMA16 on that side and sloping with it, ER20 above 0.20) from 10:00 to 15:00; sell at an M5 "
              "close back through EMA16; re-arm inside the band. Playbook B: at each half-hour mark from 10:00 to "
              "14:30, the close outside the noise band (14 sessions) buys that way; sell at a half-hour close back "
              "inside it; re-arm inside it. Options 0.25 expected moves out of the money, sold at 15:30. Up to two "
              "open.",
        fn=None, spec=Spec(offset=0.25, exit_time="15:30"),
        members=(
            Strategy(key="N25a", name="five conditions, EMA exit", idea="", rules="", fn=noise_breakout,
                     params=dict(ema_exit=True, er_min=0.20),
                     spec=Spec(window_start="10:00", window_end="15:00", offset=0.25, exit_time="15:30")),
            Strategy(key="N25b", name="noise-area breakouts", idea="", rules="", fn=half_hour_noise,
                     spec=Spec(window_start="10:00", window_end="15:00", offset=0.25, exit_time="15:30")))),
    Strategy(
        key="N26", name="Standardised-move momentum, threshold 0.65",
        source="N23 with a higher threshold; search.py Z21",
        idea="N23 lost 3.5R in 2026 on its weakest signals; a slightly higher threshold drops some of them.",
        rules="N23's rules with 0.65 in place of 0.6: every 15 minutes from 10:00 to 15:00, z above 0.65 buys the "
              "call 0.25 expected moves out of the money, below -0.65 the put; sell when z is back through 0 at a "
              "15-minute mark, or at 15:30.",
        fn=zscore_momentum, params=dict(every=15, z_in=0.65),
        spec=Spec(window_start="10:00", window_end="15:00", rearm="always", offset=0.25, exit_time="15:30")),
]

# ---- round 2, the bar raised to +180R: the searched variant that clears it every year (search.py batch goal2, ZP4)
STRATEGIES += [
    Strategy(
        key="N27", name="Z-score momentum plus a trend-filtered 15-minute opening range (up to two open)",
        source="search.py ZP4: N26's z-score (threshold 0.7) and N22's opening range with a 20-session trend filter",
        idea="The z-score and the opening range each fell short of +180R alone and lost money in 2026 in some "
             "shapes. Run side by side, with the opening range taken only in the daily trend's direction, they "
             "trade different moments of the same trend days.",
        rules="Playbook A: every 15 minutes from 10:00 to 15:00, z = ln(close / 09:30 open) / (VXN x sqrt(variance "
              "time since 09:30)); above 0.7 buy the call, below -0.7 the put; sell when z is back through 0 at a "
              "15-minute mark; the next signal can open at once. Playbook B: the high and low of 09:30-09:45; from "
              "10:00 to 15:00 an M5 close above the high buys the call if the prior close is above its 20-session "
              "mean, a close below the low buys the put if it is below; sell if QQQ crosses the range's midpoint; "
              "re-arm inside the range. Options 0.25 expected moves out of the money, sold at 15:30. Up to two open.",
        fn=None, spec=Spec(offset=0.25, exit_time="15:30"),
        members=(
            Strategy(key="N27a", name="z-score momentum", idea="", rules="", fn=zscore_momentum,
                     params=dict(every=15, z_in=0.7),
                     spec=Spec(window_start="10:00", window_end="15:00", rearm="always", offset=0.25,
                               exit_time="15:30")),
            Strategy(key="N27b", name="opening range with the trend", idea="", rules="", fn=filtered,
                     params=dict(base=initial_balance, trend_sma=20, ib="09:45", stop="mid"),
                     spec=Spec(window_start="10:00", window_end="15:00", offset=0.25, exit_time="15:30")))),
]

# ---- round 3: written as one batch before any of them ran (kill line +115R in 2024, goal +200R in total).
# Popular quant and trading-desk rules, plus the round-2 winners improved with a filter or a position rule. Every one
# buys the option 0.25 expected moves out of the money, enters from 10:00 to 15:00 and sells by 15:30, round 2's lesson.
R3 = dict(window_start="10:00", window_end="15:00", offset=0.25, exit_time="15:30")


def _s(key, name, source, idea, rules, fn, params=None, **spec):
    return Strategy(key=key, name=name, source=source, idea=idea, rules=rules, fn=fn, params=params or {},
                    spec=Spec(**{**R3, **spec}))


STRATEGIES += [
    _s("N28", "Donchian channel breakout (Turtle rules, on 5-minute candles)", "Dennis & Eckhardt's Turtle system",
       "The original trend-following breakout: buy the new 20-candle high, give it until the 10-candle low.",
       "A close above the highest high of the prior 20 candles buys the call, below the lowest low the put. Sell on a "
       "close through the opposite 10-candle extreme, or at 15:30. The next breakout can open at once.",
       donchian, rearm="always"),
    _s("N29", "Bollinger band breakout, out at the middle band", "Bollinger (1980s); the band-walk breakout",
       "A close two standard deviations out is a move the option needs; the middle band says when it is over.",
       "A close above SMA20 + 2 standard deviations buys the call, below SMA20 - 2 the put. Sell on a close back "
       "through SMA20, or at 15:30. Re-arm inside the bands.", bollinger),
    _s("N30", "TTM Squeeze release", "John Carter, Mastering the Trade: Bollinger bands inside the Keltner channel",
       "Quiet compresses into a move: trade the break out of a squeeze, when the option is cheapest for what comes.",
       "When Bollinger bands (20, 2) sat inside a Keltner channel (20, 1.5 x ATR14) on at least 3 of the last 6 "
       "candles, a close outside the Bollinger band buys that way. Sell at a close back through SMA20, or 15:30.",
       squeeze),
    _s("N31", "MACD signal-line cross above or below zero", "Gerald Appel's MACD (12, 26, 9)",
       "The most-used momentum cross, with the zero line as a trend filter.",
       "MACD crossing above its signal line while above zero buys the call; crossing below while below zero buys "
       "the put. The opposite cross sells it; else 15:30.", macd, rearm="always"),
    _s("N32", "RSI range shift: 60 in, 50 out", "Constance Brown's RSI ranges; Wilder's RSI(14)",
       "In a trend RSI lives above 40 (up) or below 60 (down); a push through 60 or 40 marks the shift.",
       "RSI(14) crossing above 60 buys the call, below 40 the put. Sell when it crosses back through 50, or 15:30.",
       rsi_shift, rearm="always"),
    _s("N33", "ADX/DMI trend start", "Welles Wilder (1978), New Concepts in Technical Trading Systems",
       "Trade direction only when the trend has strength: +DI over -DI with ADX above 25.",
       "+DI above -DI with ADX(14) above 25, on the candle that first holds, buys the call (the mirror the put). "
       "Sell when the DIs cross back, or 15:30.", adx_dmi, rearm="always"),
    _s("N34", "Parabolic SAR stop-and-reverse", "Welles Wilder (1978); step 0.02, maximum 0.2",
       "Always in the market's direction, with a stop that accelerates as the trend runs.",
       "At 10:00 the side the SAR is on; every flip sells the option and buys the other side. 15:30 at the latest.",
       psar, rearm="always"),
    _s("N35", "Heikin-Ashi trend candles", "Heikin-Ashi charting; two straight candles with no counter wick",
       "Smoothed candles with no wick against them are the cleanest read of a trending stretch.",
       "Two Heikin-Ashi candles of one colour with no wick against them buy that way; the first candle of the other "
       "colour sells. 15:30 at the latest.", heikin_ashi, rearm="always"),
    _s("N36", "Larry Williams volatility breakout", "Larry Williams; open +- 0.5 x the previous day's range",
       "A day that travels half of yesterday's range from the open is breaking out; the open is the stop.",
       "A close above the 09:30 open + 0.5 x the previous session's high-low range buys the call, below the open - "
       "0.5 x range the put. QQQ stop at the 09:30 open. One trade a session, sold by 15:30.",
       vol_breakout, rearm="once"),
    _s("N37", "Floor pivot breakout (R1 / S1)", "Floor traders' pivot points from the previous session",
       "R1 and S1 are where the crowd expects the day to stall; a close beyond them is a range day turning trend.",
       "A close above R1 = 2P - L buys the call, below S1 = 2P - H the put, with P = (H + L + C) / 3 of the previous "
       "session. Sell on a close back through P, or 15:30. Re-arm between S1 and R1.", pivots),
    _s("N38", "Camarilla H4 / L4 breakout", "Nick Scott's Camarilla equation",
       "Camarilla's outer levels: beyond H4 or L4 the range trade is off and the breakout is on.",
       "A close above H4 = C + 1.1 (H - L) / 2 buys the call, below L4 the put (previous session's H, L, C). Sell on a "
       "close back inside H3 / L3 (a quarter of the range), or 15:30. Re-arm inside H4 / L4.", pivots,
       params=dict(kind="camarilla")),
    _s("N39", "NR7 opening-range breakout", "Toby Crabel (1990): narrow-range days precede range expansion",
       "After the narrowest day of seven, the next day's breakout from its first 15 minutes tends to run.",
       "Only on sessions after an NR7 day: N22's rules (an M5 close outside the 09:30-09:45 range, stop at its "
       "midpoint, re-arm inside it), from 10:00.", filtered, params=dict(base=initial_balance, nr=7, ib="09:45",
                                                                        stop="mid")),
    _s("N40", "Regression-slope t-statistic", "Quant trend test: the t-stat of a 20-candle price regression",
       "A trend is a slope that is statistically distinct from zero; a t-stat above 3 is unlikely to be noise.",
       "The t-stat of the slope of the last 20 M5 closes on time crossing above 3 buys the call, below -3 the put. "
       "Sell when it crosses zero, or 15:30.", regression_t, rearm="always"),
    _s("N41", "Elder impulse system", "Alexander Elder, Come Into My Trading Room",
       "Inertia (EMA13) and power (MACD histogram) agreeing is the impulse; trade it until they agree the other way.",
       "EMA13 and the MACD histogram both rising buy the call, both falling the put, on the candle that first holds. "
       "The opposite impulse sells it; else 15:30.", elder_impulse, rearm="always"),
    _s("N42", "Hull moving average turn", "Alan Hull's HMA(21)",
       "A moving average with little lag: its turns come early enough to catch the move an option pays for.",
       "At 10:00 the side HMA(21) is sloping; every turn sells the option and buys the other side. 15:30 at the "
       "latest.", hull_turn, rearm="always"),
    _s("N43", "TWAP reclaim with the session trend", "The VWAP reclaim, on a time-weighted average (no volume here)",
       "Desks benchmark to the day's average price; a reclaim of it with the average rising is the trend resuming.",
       "A close crossing above the session TWAP of M5 closes while it has risen over 30 minutes buys the call (the "
       "mirror the put). Sell on a close back through the TWAP, or 15:30.", twap_reclaim, rearm="always"),
    _s("N44", "Ichimoku cloud breakout", "Goichi Hosoda's Ichimoku (9, 26, 52) on M5 candles",
       "Price above the cloud with Tenkan over Kijun is the full Ichimoku trend; the Kijun is its stop.",
       "A close above the cloud with Tenkan above Kijun, on the candle that first holds, buys the call (the mirror "
       "the put). Sell on a close through the Kijun, or 15:30.", ichimoku, rearm="always"),
    _s("N45", "Gap fill fade", "The gap-fill trade: opening gaps that fail tend to close",
       "A gap the first half hour already trades against often fills; the previous close is the target.",
       "At 10:00, after a gap of at least half an implied daily move that the first half hour moved against, buy "
       "the option toward the previous close. Sell when QQQ reaches it, or 15:30.", gap_fade,
       window_start="10:00", window_end="10:01", rearm="once"),
    _s("N46", "Connors RSI(2) pullback in the trend", "Larry Connors & Cesar Alvarez, Short Term Trading Strategies",
       "The best-known mean-reversion rule: buy a deep short-term dip in an uptrend, sell the bounce.",
       "Above the 200-candle EMA, RSI(2) under 10 buys the call; below it, RSI(2) over 90 buys the put. Sell on a "
       "close back through the 5-candle EMA, or 15:30.", rsi2_pullback, rearm="always"),
    _s("N47", "Keltner breakouts on trending stretches only", "N21 with Dreiss' Choppiness Index",
       "N21 loses most on choppy afternoons; skip breakouts while the Choppiness Index says the tape is ranging.",
       "N21's rules, taking a breakout only when the Choppiness Index (14 candles) is under 50.", filtered,
       params=dict(base=keltner, chop_max=50)),
    Strategy(
        key="N48", name="Keltner breakouts with a pyramid add at 3 ATR (up to two open)",
        source="N21 plus the trend follower's pyramid: add to a winner, never to a loser",
        idea="When the move stretches to 3 ATRs the trend is proven; a second option adds size only to trades "
             "already working.",
        rules="Playbook A: N21 (EMA20 +- 2 x ATR14). Playbook B, the add: the same rule at 3 x ATR14, so it opens only "
              "when the move has run further, and closes on the same EMA20 cross. Up to two open.",
        fn=None, spec=Spec(offset=0.25, exit_time="15:30"),
        members=(Strategy(key="N48a", name="Keltner 2 ATR", idea="", rules="", fn=keltner, spec=Spec(**R3)),
                 Strategy(key="N48b", name="pyramid add at 3 ATR", idea="", rules="", fn=keltner,
                          params=dict(mult=3.0), spec=Spec(**R3)))),
    _s("N49", "Z-score momentum with a 45-minute time stop", "N26 plus the time stop: if it has not worked, get out",
       "Momentum that is right pays fast; an option still under water 45 minutes in is decaying for nothing.",
       "N26's rules (z above 0.65 or below -0.65, every 15 minutes), and an option still worth less than its entry "
       "price 45 minutes after entry is sold.", zscore_momentum, params=dict(every=15, z_in=0.65),
       rearm="always", time_stop=45),
    Strategy(
        key="N50", name="Keltner plus z-score momentum (up to two open)",
        source="N21 and N26, the two strongest one-position signals of round 2, side by side",
        idea="One measures the move against its recent range, the other against what the options price in; they "
             "agree on trend days and disagree on noise.",
        rules="Playbook A: N21 (Keltner 20, 2 x ATR14, out at EMA20). Playbook B: N26 (z-score every 15 minutes, "
              "0.65, out at 0). Options 0.25 expected moves out of the money, sold by 15:30. Up to two open.",
        fn=None, spec=Spec(offset=0.25, exit_time="15:30"),
        members=(Strategy(key="N50a", name="Keltner", idea="", rules="", fn=keltner, spec=Spec(**R3)),
                 Strategy(key="N50b", name="z-score momentum", idea="", rules="", fn=zscore_momentum,
                          params=dict(every=15, z_in=0.65), spec=Spec(**{**R3, "rearm": "always"})))),
]

# ---- round 3, second batch: N48's pyramid add was the one rule that lifted a signal far past the goal, so it is
# tried on the other strong signals (written as one batch, after N28-N50 had run)
def _pyramid(key, name, source, idea, rules, base, add, n=2):
    return Strategy(key=key, name=name, source=source, idea=idea, rules=rules, fn=None,
                    spec=Spec(offset=0.25, exit_time="15:30"), members=tuple(base) + tuple(add))


_m = lambda key, name, fn, params=None, **spec: Strategy(key=key, name=name, idea="", rules="", fn=fn,
                                                         params=params or {}, spec=Spec(**{**R3, **spec}))

STRATEGIES += [
    _pyramid("N51", "Z-score momentum with a pyramid add at 1.3 (up to two open)",
             "N26 plus N48's pyramid rule",
             "The add that lifted Keltner: a second option only when the move has stretched twice as far.",
             "Playbook A: N26 (z above 0.65 or below -0.65, every 15 minutes, out at 0). Playbook B, the add: the "
             "same rule at 1.3, so it opens only when the move has gone twice as far. Up to two open.",
             [_m("N51a", "z-score 0.65", zscore_momentum, dict(every=15, z_in=0.65), rearm="always")],
             [_m("N51b", "pyramid add at 1.3", zscore_momentum, dict(every=15, z_in=1.3), rearm="always")]),
    _pyramid("N52", "Bollinger breakouts with a pyramid add at 3 standard deviations (up to two open)",
             "N29 plus N48's pyramid rule",
             "Bollinger's 2-sigma break alone fell short in 2024; an add at 3 sigma puts size only on the stretch.",
             "Playbook A: N29 (SMA20 +- 2 standard deviations, out at SMA20). Playbook B, the add: the same rule at 3 "
             "standard deviations. Up to two open.",
             [_m("N52a", "Bollinger 2 sigma", bollinger)], [_m("N52b", "pyramid add at 3 sigma", bollinger,
                                                                dict(k=3.0))]),
    Strategy(
        key="N53", name="Keltner breakouts plus noise-area breakouts (up to two open)",
        source="N21 and N05's noise-area rule (Zarattini, Aziz & Barbon), at round 2's strike and exit",
        idea="Two definitions of an outsized move, one against the last 20 candles, one against the last 14 days "
             "at the same clock time.",
        rules="Playbook A: N21 (Keltner 20, 2 x ATR14, out at EMA20). Playbook B: at each half-hour mark from 10:00 "
              "to 14:30, a close outside the noise band (14 sessions), out at a half-hour close back inside it. "
              "Options 0.25 expected moves out of the money, sold by 15:30. Up to two open.",
        fn=None, spec=Spec(offset=0.25, exit_time="15:30"),
        members=(_m("N53a", "Keltner", keltner), _m("N53b", "noise-area breakouts", half_hour_noise))),
    _pyramid("N54", "Keltner breakouts with two pyramid adds, at 3 and 4 ATR (up to three open)",
             "N48 with one more step",
             "If the 3-ATR add pays, a 4-ATR add asks whether the furthest stretch pays more again.",
             "N48's two playbooks plus a third: the Keltner rule at 4 x ATR14. Each closes on its own EMA20 cross. Up "
             "to three open.",
             [_m("N54a", "Keltner 2 ATR", keltner)],
             [_m("N54b", "pyramid add at 3 ATR", keltner, dict(mult=3.0)),
              _m("N54c", "pyramid add at 4 ATR", keltner, dict(mult=4.0))]),
]

# ---- round 4: written as one batch before any of them ran (kill line +115R in 2024, goal +300R in total).
# Round 3 found that holding more options on the strongest signals is what lifted totals: a second signal beside the
# first, or a pyramid add when the move stretches. Round 4 pushes that: the Turtles' unit-every-half-ATR pyramid, more
# signals side by side, adds bought further out of the money, and the extreme breakout on its own.
def _multi(key, name, source, idea, rules, *members):
    return Strategy(key=key, name=name, source=source, idea=idea, rules=rules, fn=None,
                    spec=Spec(offset=0.25, exit_time="15:30"), members=members)


K = lambda key, mult=2.0, name=None, **kw: _m(key, name or f"Keltner {mult:g} ATR", keltner,
                                              dict(mult=mult, **{k: v for k, v in kw.items() if k == "ema"}),
                                              **{k: v for k, v in kw.items() if k != "ema"})
Z = lambda key, z=0.65, name=None: _m(key, name or f"z-score {z:g}", zscore_momentum, dict(every=15, z_in=z),
                                      rearm="always")
NB = lambda key: _m(key, "noise-area breakouts", half_hour_noise)
_KZ = "Keltner (EMA20 +- k x ATR14, out at an M5 close back through EMA20) and z-score momentum (every 15 minutes, out at 0)"

STRATEGIES += [
    _multi("N55", "Turtle pyramid on Keltner: a unit every half ATR, up to four",
           "Curtis Faith, Way of the Turtle: add one unit every 0.5 N (ATR), four units at most",
           "The Turtles' own position rule on N21's signal: size grows only while the move keeps extending.",
           "Four Keltner playbooks at 2, 2.5, 3 and 3.5 x ATR14, each bought when a close passes its line and sold on "
           "its own EMA20 cross. Up to four open.",
           K("N55a"), K("N55b", 2.5), K("N55c", 3.0), K("N55d", 3.5)),
    _multi("N56", "Keltner, z-score and noise-area breakouts side by side (up to three open)",
           "N50 plus N53's noise-area playbook",
           "Three definitions of an outsized move: against the last 20 candles, against VXN's priced move, and "
           "against the last 14 days at the same clock time.",
           "Playbook A: Keltner 2 ATR. Playbook B: z-score 0.65. Playbook C: half-hour closes outside the noise band, "
           "out back inside it. Up to three open.", K("N56a"), Z("N56b"), NB("N56c")),
    _multi("N57", "N54's Keltner pyramid plus z-score momentum (up to four open)", "N54 plus N26",
           "The best pyramid and the best second signal together.",
           "Keltner at 2, 3 and 4 ATR, and z-score 0.65. Up to four open.",
           K("N57a"), K("N57b", 3.0), K("N57c", 4.0), Z("N57d")),
    _multi("N58", "Z-score Turtle pyramid: 0.65, 1.0, 1.3 and 1.6", "N51 with the Turtles' four units",
           "The z-score's add at 1.3 paid; add a unit at each step of the stretch instead.",
           "Four z-score playbooks at 0.65, 1.0, 1.3 and 1.6, each out when z is back through 0. Up to four open.",
           Z("N58a"), Z("N58b", 1.0), Z("N58c", 1.3), Z("N58d", 1.6)),
    _multi("N59", "Bollinger Turtle pyramid: 2, 2.5, 3 and 3.5 standard deviations", "N52 with the Turtles' four units",
           "N52's 3-sigma add cleared +200R; a unit at every half sigma asks how far that goes.",
           "Four Bollinger playbooks (SMA20 +- 2, 2.5, 3 and 3.5 standard deviations), each out at SMA20. Up to four "
           "open.", _m("N59a", "Bollinger 2", bollinger), _m("N59b", "Bollinger 2.5", bollinger, dict(k=2.5)),
           _m("N59c", "Bollinger 3", bollinger, dict(k=3.0)), _m("N59d", "Bollinger 3.5", bollinger, dict(k=3.5))),
    _multi("N60", "Keltner pyramid plus noise-area breakouts (up to three open)", "N48 plus N53's noise playbook",
           "N48 and N53 were the two strongest Keltner variants; run their extra playbooks together.",
           "Keltner at 2 and 3 ATR, and half-hour noise-area breakouts. Up to three open.",
           K("N60a"), K("N60b", 3.0), NB("N60c")),
    _multi("N61", "Keltner pyramid plus Camarilla breakouts (up to three open)", "N48 plus N38",
           "Camarilla's H4 / L4 was the second-best popular rule in round 3; its levels come from yesterday, not the "
           "last 20 candles.", "Keltner at 2 and 3 ATR, and N38's Camarilla H4 / L4 breakout. Up to three open.",
           K("N61a"), K("N61b", 3.0), _m("N61c", "Camarilla H4 / L4", pivots, dict(kind="camarilla"))),
    _multi("N62", "Keltner and z-score, each with its pyramid add (up to four open)", "N48 plus N51",
           "Both signals' adds paid on their own; run both pyramids.",
           "Keltner at 2 and 3 ATR, and z-score at 0.65 and 1.3. Up to four open.",
           K("N62a"), K("N62b", 3.0), Z("N62c"), Z("N62d", 1.3)),
    _multi("N63", "Fast and slow Keltner channels with a 3-ATR add (up to three open)",
           "Multiple time frames, approximated by EMA10 and EMA40 channels on M5 candles",
           "A fast channel catches the turn, a slow one the trend; the add sizes up on the stretch.",
           "Keltner on EMA10 at 2 ATR, Keltner on EMA40 at 2 ATR, and Keltner on EMA20 at 3 ATR. Up to three open.",
           K("N63a", 2.0, "fast Keltner (EMA10)", ema=10), K("N63b", 2.0, "slow Keltner (EMA40)", ema=40),
           K("N63c", 3.0)),
    _multi("N64", "Keltner pyramid with the adds half a move out of the money (up to three open)",
           "N54 with cheaper adds: the trend follower's lottery ticket on a proven move",
           "By 3 and 4 ATR the move is under way; an option further out costs less and pays more if it runs.",
           "Keltner at 2 ATR, 0.25 expected moves out; the adds at 3 and 4 ATR buy 0.5 expected moves out. Up to "
           "three open.", K("N64a"), K("N64b", 3.0, offset=0.5), K("N64c", 4.0, offset=0.5)),
    _multi("N65", "Donchian pyramid: 20-, 40- and 80-candle breakouts (up to three open)",
           "The Turtles' two systems (20- and 55-day) on 5-minute candles, plus a longer one",
           "A break of a longer range is a bigger event; add at each one.",
           "N28's Donchian rule at 20, 40 and 80 candles, each out on a close through the opposite 10-candle "
           "extreme. Up to three open.", _m("N65a", "Donchian 20", donchian, rearm="always"),
           _m("N65b", "Donchian 40", donchian, dict(n=40), rearm="always"),
           _m("N65c", "Donchian 80", donchian, dict(n=80), rearm="always")),
    _multi("N66", "Keltner pyramid plus Elder impulse (up to three open)", "N48 plus N41",
           "Elder's impulse (EMA13 and the MACD histogram) times momentum differently from a channel break.",
           "Keltner at 2 and 3 ATR, and N41's impulse system. Up to three open.",
           K("N66a"), K("N66b", 3.0), _m("N66c", "Elder impulse", elder_impulse, rearm="always")),
    _multi("N67", "Keltner pyramid plus Larry Williams' volatility breakout (up to three open)", "N48 plus N36",
           "Williams' breakout uses yesterday's range and today's open; one trade a day, often on the trend day.",
           "Keltner at 2 and 3 ATR, and N36's breakout (open +- 0.5 x the previous range, stop at the open). Up to "
           "three open.", K("N67a"), K("N67b", 3.0), _m("N67c", "Williams breakout", vol_breakout, rearm="once")),
    _multi("N68", "Four signals: Keltner, z-score, noise area and Bollinger (up to four open)",
           "N56 plus N29's Bollinger breakout", "Every signal that made money on its own, side by side.",
           "Keltner 2 ATR, z-score 0.65, half-hour noise-area breakouts, Bollinger 2 standard deviations. Up to four "
           "open.", K("N68a"), Z("N68b"), NB("N68c"), _m("N68d", "Bollinger 2", bollinger)),
    _multi("N69", "Keltner pyramid plus the opening range with the trend (up to three open)", "N48 plus N27's playbook B",
           "N27's trend-filtered opening range kept it positive every year; add it to the Keltner pyramid.",
           "Keltner at 2 and 3 ATR, and the 09:30-09:45 range broken from 10:00 in the 20-session trend's direction, "
           "stop at its midpoint. Up to three open.", K("N69a"), K("N69b", 3.0),
           _m("N69c", "opening range with the trend", filtered,
              dict(base=initial_balance, trend_sma=20, ib="09:45", stop="mid"))),
    _s("N70", "Keltner at 3 ATR on its own", "N48's add as a strategy of its own",
       "If the add carries the pyramid, the extreme breakout alone may be the better trade per option.",
       "A close above EMA20 + 3 x ATR14 buys the call, below EMA20 - 3 x ATR14 the put. Sell on a close back "
       "through EMA20, or 15:30. Re-arm inside the channel. One at a time.", keltner, dict(mult=3.0)),
    _multi("N71", "Extreme Keltner pyramid: 3, 4 and 5 ATR (up to three open)", "N54 without its 2-ATR base, plus 5 ATR",
           "Only the stretched moves, with a unit at each step.",
           "Keltner at 3, 4 and 5 ATR, each out on its own EMA20 cross. Up to three open.",
           K("N71a", 3.0), K("N71b", 4.0), K("N71c", 5.0)),
    _multi("N72", "Z-score pyramid plus noise-area breakouts (up to three open)", "N51 plus N53's noise playbook",
           "N51 without Keltner, with the noise band as its second signal.",
           "Z-score at 0.65 and 1.3, and half-hour noise-area breakouts. Up to three open.",
           Z("N72a"), Z("N72b", 1.3), NB("N72c")),
    _multi("N73", "Keltner and z-score pyramids together: five units (up to five open)", "N54 plus N51",
           "The two pyramids that cleared the goal, at full size.",
           "Keltner at 2, 3 and 4 ATR, and z-score at 0.65 and 1.3. Up to five open.",
           K("N73a"), K("N73b", 3.0), K("N73c", 4.0), Z("N73d"), Z("N73e", 1.3)),
    _multi("N74", "Keltner pyramid, z-score and noise-area breakouts (up to five open)", "N54 plus N56's other playbooks",
           "N54 with both second signals.",
           "Keltner at 2, 3 and 4 ATR, z-score 0.65, and half-hour noise-area breakouts. Up to five open.",
           K("N74a"), K("N74b", 3.0), K("N74c", 4.0), Z("N74d"), NB("N74e")),
]

# ---- round 5: written as one batch before any of them ran (kill line +260R in 2024, goal +560R in total).
# Round 4 found that totals rise with the options held and that cheaper adds (N64) paid more than N54's. Round 5
# stacks the playbooks that earned the most per option on their own (Keltner 2 ATR, a slow EMA40 Keltner, z-score,
# Bollinger, noise area), gives N74 and N55 cheaper adds, and tests one way to raise R per option rather than the
# number of options: breakouts taken only in the direction of the day so far.
BB = lambda key, k=2.0: _m(key, f"Bollinger {k:g}", bollinger, dict(k=k))
CAM = lambda key: _m(key, "Camarilla H4 / L4", pivots, dict(kind="camarilla"))
WIL = lambda key: _m(key, "Williams breakout", vol_breakout, rearm="once")
KS = lambda key, mult=2.0, **kw: K(key, mult, f"slow Keltner {mult:g} ATR (EMA40)", ema=40, **kw)
KF = lambda key, mult=2.0: K(key, mult, f"fast Keltner {mult:g} ATR (EMA10)", ema=10)
KD = lambda key, mult=2.0: _m(key, f"Keltner {mult:g} ATR with the day", with_day, dict(base=keltner, mult=mult))
NBD = lambda key: _m(key, "noise-area breakouts with the day", with_day, dict(base=half_hour_noise))

STRATEGIES += [
    _multi("N75", "N74 plus Bollinger breakouts (up to six open)", "N74 plus N29",
           "Bollinger's 2-sigma break earned the most per option of the popular rules; add it to the best stack.",
           "N74's five playbooks (Keltner at 2, 3 and 4 ATR, z-score 0.65, noise-area breakouts) and Bollinger 2 "
           "standard deviations. Up to six open.", K("N75a"), K("N75b", 3.0), K("N75c", 4.0), Z("N75d"), NB("N75e"),
           BB("N75f")),
    _multi("N76", "N74 plus a slow Keltner channel on EMA40 (up to six open)", "N74 plus N63's slow channel",
           "The EMA40 channel was the strongest single playbook in N63; it waits for broader moves than EMA20.",
           "N74's five playbooks and Keltner on EMA40 at 2 ATR. Up to six open.", K("N76a"), K("N76b", 3.0),
           K("N76c", 4.0), Z("N76d"), NB("N76e"), KS("N76f")),
    _multi("N77", "Turtle Keltner pyramid plus the z-score pyramid (up to six open)", "N55 plus N51",
           "The Turtles' four Keltner units with the z-score and its add.",
           "Keltner at 2, 2.5, 3 and 3.5 ATR, and z-score at 0.65 and 1.3. Up to six open.",
           K("N77a"), K("N77b", 2.5), K("N77c", 3.0), K("N77d", 3.5), Z("N77e"), Z("N77f", 1.3)),
    _multi("N78", "Turtle Keltner pyramid plus z-score and noise-area breakouts (up to six open)", "N55 plus N56's signals",
           "N74's recipe on the Turtle pyramid instead of N54's.",
           "Keltner at 2, 2.5, 3 and 3.5 ATR, z-score 0.65 and noise-area breakouts. Up to six open.",
           K("N78a"), K("N78b", 2.5), K("N78c", 3.0), K("N78d", 3.5), Z("N78e"), NB("N78f")),
    _multi("N79", "N73 plus noise-area breakouts (up to six open)", "N73 plus N53's noise playbook",
           "N73 and N74 differ by one playbook each; run both.",
           "Keltner at 2, 3 and 4 ATR, z-score at 0.65 and 1.3, and noise-area breakouts. Up to six open.",
           K("N79a"), K("N79b", 3.0), K("N79c", 4.0), Z("N79d"), Z("N79e", 1.3), NB("N79f")),
    _multi("N80", "N68 plus the z-score add (up to five open)", "N68 plus N51's add",
           "N68's four different signals, with the one add that paid on the z-score.",
           "Keltner 2 ATR, z-score at 0.65 and 1.3, noise-area breakouts, Bollinger 2. Up to five open.",
           K("N80a"), Z("N80b"), Z("N80c", 1.3), NB("N80d"), BB("N80e")),
    _multi("N81", "Fast, standard and slow Keltner, each with a 3-ATR add (up to six open)",
           "N63 extended: three channel speeds, each pyramided",
           "Three time scales of the same breakout, each sized up when its move stretches.",
           "Keltner on EMA10, EMA20 and EMA40, each at 2 and 3 ATR. Up to six open.",
           KF("N81a"), KF("N81b", 3.0), K("N81c"), K("N81d", 3.0), KS("N81e"), KS("N81f", 3.0)),
    _multi("N82", "All-stars: the seven playbooks with the most R per option (up to seven open)",
           "Every playbook's standalone result in rounds 2-4",
           "Stack only the playbooks that earned the most on their own, one of each.",
           "Keltner 2 ATR (EMA20), Keltner 2 ATR on EMA40, z-score 0.65, Bollinger 2, Keltner 3 ATR, noise-area "
           "breakouts, and Larry Williams' breakout. Up to seven open.",
           K("N82a"), KS("N82b"), Z("N82c"), BB("N82d"), K("N82e", 3.0), NB("N82f"), WIL("N82g")),
    _multi("N83", "Keltner pyramid plus Bollinger pyramid (up to four open)", "N48 plus N52",
           "Two channel definitions (ATR and standard deviation), each with its add.",
           "Keltner at 2 and 3 ATR, Bollinger at 2 and 3 standard deviations. Up to four open.",
           K("N83a"), K("N83b", 3.0), BB("N83c"), BB("N83d", 3.0)),
    _multi("N84", "Keltner and Bollinger Turtle pyramids (up to eight open)", "N55 plus N59",
           "Both four-unit pyramids together.",
           "Keltner at 2, 2.5, 3 and 3.5 ATR, Bollinger at 2, 2.5, 3 and 3.5 standard deviations. Up to eight open.",
           K("N84a"), K("N84b", 2.5), K("N84c", 3.0), K("N84d", 3.5),
           BB("N84e"), BB("N84f", 2.5), BB("N84g", 3.0), BB("N84h", 3.5)),
    _multi("N85", "Keltner and z-score Turtle pyramids (up to eight open)", "N55 plus N58",
           "The two four-unit pyramids on the two strongest signals.",
           "Keltner at 2, 2.5, 3 and 3.5 ATR, z-score at 0.65, 1.0, 1.3 and 1.6. Up to eight open.",
           K("N85a"), K("N85b", 2.5), K("N85c", 3.0), K("N85d", 3.5),
           Z("N85e"), Z("N85f", 1.0), Z("N85g", 1.3), Z("N85h", 1.6)),
    _s("N86", "Keltner breakouts with the day's direction", "N21 filtered by N26's z-score sign",
       "A channel break against the day's move is often a pullback inside the trend; take only breaks that agree with "
       "where the day is going. Raises R per option, if it works, rather than the options held.",
       "N21's rules, taking a long only while the move since the open is up (z above 0) and a short only while it is "
       "down.", with_day, dict(base=keltner)),
    _multi("N87", "N74 with every breakout taken in the day's direction (up to five open)", "N74 plus N86's filter",
           "If the direction filter lifts R per option, it should lift the whole stack.",
           "N74's playbooks, the Keltner and noise-area ones taken only in the direction of the move since the open "
           "(the z-score playbook already is). Up to five open.",
           KD("N87a"), KD("N87b", 3.0), KD("N87c", 4.0), Z("N87d"), NBD("N87e")),
    _multi("N88", "Keltner pyramid plus Camarilla and Williams breakouts (up to four open)", "N48 plus N38 and N36",
           "The two breakouts that use yesterday's range, beside the channel and its add.",
           "Keltner at 2 and 3 ATR, Camarilla H4 / L4, Williams' breakout. Up to four open.",
           K("N88a"), K("N88b", 3.0), CAM("N88c"), WIL("N88d")),
    _multi("N89", "N62 plus noise-area and Bollinger breakouts (up to six open)", "N62 plus N68's other two signals",
           "N62's two pyramids with N68's other signals.",
           "Keltner at 2 and 3 ATR, z-score at 0.65 and 1.3, noise-area breakouts, Bollinger 2. Up to six open.",
           K("N89a"), K("N89b", 3.0), Z("N89c"), Z("N89d", 1.3), NB("N89e"), BB("N89f")),
    _multi("N90", "Slow Keltner pyramid (EMA40) plus z-score (up to four open)", "N54's pyramid on N63's slow channel",
           "The EMA40 channel earned the most per option of the Keltner speeds; pyramid it.",
           "Keltner on EMA40 at 2, 3 and 4 ATR, and z-score 0.65. Up to four open.",
           KS("N90a"), KS("N90b", 3.0), KS("N90c", 4.0), Z("N90d")),
    _multi("N91", "N74 with its adds half a move out of the money (up to five open)", "N74 with N64's cheaper adds",
           "N64's cheaper adds earned about 60R more than N54's; give N74 the same.",
           "N74's playbooks; the 3- and 4-ATR Keltner adds buy 0.5 expected moves out of the money. Up to five open.",
           K("N91a"), K("N91b", 3.0, offset=0.5), K("N91c", 4.0, offset=0.5), Z("N91d"), NB("N91e")),
    _multi("N92", "N91 plus Bollinger breakouts (up to six open)", "N91 plus N75's Bollinger playbook",
           "The cheaper adds and the sixth playbook together.",
           "N91's five playbooks and Bollinger 2 standard deviations. Up to six open.",
           K("N92a"), K("N92b", 3.0, offset=0.5), K("N92c", 4.0, offset=0.5), Z("N92d"), NB("N92e"), BB("N92f")),
    _multi("N93", "N74 with every option half a move out of the money (up to five open)",
           "N74's stress test of a further strike, as a strategy",
           "Further strikes raised every total in round 4's stress tests; test it as the rule, not the stress.",
           "N74's five playbooks, every option bought 0.5 expected moves out of the money. Up to five open.",
           K("N93a", offset=0.5), K("N93b", 3.0, offset=0.5), K("N93c", 4.0, offset=0.5),
           _m("N93d", "z-score 0.65", zscore_momentum, dict(every=15, z_in=0.65), rearm="always", offset=0.5),
           _m("N93e", "noise-area breakouts", half_hour_noise, offset=0.5)),
    _multi("N94", "Turtle Keltner pyramid with its adds half a move out (up to four open)", "N55 with N64's cheaper adds",
           "The Turtle units after the first are bets on a proven move; buy them cheaper.",
           "Keltner at 2 ATR (0.25 out) and adds at 2.5, 3 and 3.5 ATR bought 0.5 expected moves out. Up to four open.",
           K("N94a"), K("N94b", 2.5, offset=0.5), K("N94c", 3.0, offset=0.5), K("N94d", 3.5, offset=0.5)),
]

# ---- round 6: written as one batch before any of them ran. The yardstick changes to R per option slot (net R
# divided by the most options open at once): kill line +115R per slot in 2024, goal +200R per slot over the window,
# above N21's +186.6R. The main lever is a position rule: a shared cap on options open, so several signals take
# turns in one or two slots instead of each holding its own. A few single-option tests look at the trade itself.
def _cap(key, name, source, idea, rules, cap, *members, offset=0.25):
    """offset is the playbooks' strike, kept on the portfolio's spec too so the strike stress tests start from it."""
    return Strategy(key=key, name=name, source=source, idea=idea, rules=rules, fn=None,
                    spec=Spec(offset=offset, exit_time="15:30", max_open=cap), members=members)


SEVEN = lambda p: (K(p + "a"), KS(p + "b"), Z(p + "c"), BB(p + "d"), K(p + "e", 3.0), NB(p + "f"), WIL(p + "g"))
EIGHT = lambda p: (K(p + "a"), KS(p + "b"), KF(p + "c"), Z(p + "d"), BB(p + "e"), NB(p + "f"), WIL(p + "g"),
                   CAM(p + "h"))
CAP_RULE = ("A signal that finds every slot taken is skipped; at the same minute the playbook listed first wins. "
            "Options 0.25 expected moves out of the money, sold by 15:30.")

STRATEGIES += [
    _cap("N95", "One slot: Keltner first, then z-score, then noise-area breakouts", "N74's signals with one shared slot",
         "Keltner, the z-score and the noise band trade different moments of the same days; one option slot that any "
         "of them can fill is busy more of the time than three slots each waiting for its own signal.",
         "Keltner 2 ATR, z-score 0.65 and half-hour noise-area breakouts share one option. " + CAP_RULE, 1,
         K("N95a"), Z("N95b"), NB("N95c")),
    _cap("N96", "One slot shared by N82's seven playbooks", "N82 with a one-option cap",
         "N82's seven playbooks earned the most per option on their own; let them share a single slot.",
         "N82's seven playbooks, in that order, share one option. " + CAP_RULE, 1, *SEVEN("N96")),
    _cap("N97", "Two slots shared by N82's seven playbooks", "N82 with a two-option cap",
         "As N96, with a second slot for the days two signals fire together.",
         "N82's seven playbooks share two options. " + CAP_RULE, 2, *SEVEN("N97")),
    _cap("N98", "One slot: Keltner at three speeds", "N81's channels without their adds, sharing one slot",
         "The EMA20 channel breaks first, the EMA10 one catches turns, the EMA40 one waits for broad moves.",
         "Keltner 2 ATR on EMA20, EMA40 and EMA10 share one option. " + CAP_RULE, 1, K("N98a"), KS("N98b"), KF("N98c")),
    _cap("N99", "One slot: Keltner, then z-score", "N50 with a one-option cap",
         "N50's two signals, without ever holding both.",
         "Keltner 2 ATR and z-score 0.65 share one option. " + CAP_RULE, 1, K("N99a"), Z("N99b")),
    _cap("N100", "One slot: Keltner, then Bollinger", "N21 and N29 sharing one slot",
         "Two channel definitions; the second fills the slot when the first is waiting.",
         "Keltner 2 ATR and Bollinger 2 standard deviations share one option. " + CAP_RULE, 1, K("N100a"),
         BB("N100b")),
    _cap("N101", "One slot: Keltner, then yesterday's levels (Williams, Camarilla)", "N21, N36 and N38 sharing one slot",
         "Breakouts measured from yesterday's range come at different times from a 20-candle channel.",
         "Keltner 2 ATR, Williams' breakout and Camarilla H4 / L4 share one option. " + CAP_RULE, 1,
         K("N101a"), WIL("N101b"), CAM("N101c")),
    _cap("N102", "Two slots shared by N76's six playbooks", "N76 with a two-option cap",
         "Round 5's fourth-best stack, held to two options.",
         "Keltner at 2, 3 and 4 ATR, z-score 0.65, noise-area breakouts and Keltner 2 ATR on EMA40 share two options. "
         + CAP_RULE, 2, K("N102a"), K("N102b", 3.0), K("N102c", 4.0), Z("N102d"), NB("N102e"), KS("N102f")),
    _cap("N103", "Two slots shared by N84's eight playbooks", "N84 with a two-option cap",
         "The sturdiest round-5 stack, held to two options.",
         "Keltner at 2, 2.5, 3 and 3.5 ATR and Bollinger at 2, 2.5, 3 and 3.5 standard deviations share two options. "
         + CAP_RULE, 2, K("N103a"), K("N103b", 2.5), K("N103c", 3.0), K("N103d", 3.5),
         BB("N103e"), BB("N103f", 2.5), BB("N103g", 3.0), BB("N103h", 3.5)),
    _cap("N104", "Two slots shared by N85's eight playbooks", "N85 with a two-option cap",
         "Both Turtle pyramids, held to two options.",
         "Keltner at 2, 2.5, 3 and 3.5 ATR and z-score at 0.65, 1.0, 1.3 and 1.6 share two options. " + CAP_RULE, 2,
         K("N104a"), K("N104b", 2.5), K("N104c", 3.0), K("N104d", 3.5),
         Z("N104e"), Z("N104f", 1.0), Z("N104g", 1.3), Z("N104h", 1.6)),
    _s("N105", "Keltner breakouts, half a move out of the money", "N21 at its stress test's further strike",
       "Round 3's stress test gave N21 +192.6R with the strike 0.25 moves further out; make it the rule.",
       "N21's rules, buying the option 0.5 expected moves out of the money.", keltner, offset=0.5),
    _s("N106", "Slow Keltner channel (EMA40) on its own", "N63's slow channel as a strategy",
       "The EMA40 channel waits for broader moves; on its own it may earn more per option than EMA20.",
       "A close above EMA40 + 2 x ATR14 buys the call, below EMA40 - 2 x ATR14 the put; sell on a close back "
       "through EMA40, or 15:30. Re-arm inside the channel. One at a time.", keltner, dict(ema=40)),
    _s("N107", "Keltner breakouts, puts only", "N21's puts (+190.8R) without its calls (-4.2R)",
       "Chosen after seeing that N21's calls added nothing in 2024-2026: QQQ falls faster than it rises, so put "
       "breakouts may be the real edge. The 2019-2023 hold-out is the test of that choice.",
       "N21's short signals only: a close below EMA20 - 2 x ATR14 buys the put; sell on a close back above EMA20, or "
       "15:30.", one_side, dict(base=keltner, side="short")),
    _s("N108", "Z-score momentum, puts only", "N26's puts (+141.6R) without its calls (+0.6R)",
       "The same choice as N107, made on the z-score after seeing 2024-2026.",
       "N26's short signals only: z below -0.65 at a 15-minute mark buys the put; sell when z is back above 0, or "
       "15:30.", one_side, dict(base=zscore_momentum, side="short", every=15, z_in=0.65), rearm="always"),
    _cap("N109", "Two slots shared by N91's playbooks (cheaper adds)", "N91 with a two-option cap",
         "N91 had the best per-slot figure of round 5's goal-meeting stacks after N81 and N82.",
         "Keltner 2 ATR, Keltner 3 and 4 ATR bought 0.5 out, z-score 0.65 and noise-area breakouts share two "
         "options. " + CAP_RULE, 2, K("N109a"), K("N109b", 3.0, offset=0.5), K("N109c", 4.0, offset=0.5), Z("N109d"),
         NB("N109e")),
    _cap("N110", "Two slots: the four best playbooks per option", "Keltner EMA20, Keltner EMA40, z-score, Bollinger",
         "Only the four signals with the most R per option on their own, two slots between them.",
         "Keltner 2 ATR, Keltner 2 ATR on EMA40, z-score 0.65 and Bollinger 2 share two options. " + CAP_RULE, 2,
         K("N110a"), KS("N110b"), Z("N110c"), BB("N110d")),
    _cap("N111", "Three slots shared by N82's seven playbooks", "N82 with a three-option cap",
         "Between N97's two slots and N82's seven.",
         "N82's seven playbooks share three options. " + CAP_RULE, 3, *SEVEN("N111")),
    _cap("N112", "One slot shared by eight signals", "Every signal that paid on its own, one option between them",
         "The widest net for a single slot.",
         "Keltner 2 ATR on EMA20, EMA40 and EMA10, z-score 0.65, Bollinger 2, noise-area breakouts, Williams' breakout "
         "and Camarilla H4 / L4 share one option. " + CAP_RULE, 1, *EIGHT("N112")),
    _cap("N113", "Two slots shared by eight signals", "N112 with two slots",
         "As N112, with a second slot.", "N112's eight playbooks share two options. " + CAP_RULE, 2, *EIGHT("N113")),
    _cap("N114", "Three slots shared by eight signals", "N112 with three slots",
         "As N112, with three slots.", "N112's eight playbooks share three options. " + CAP_RULE, 3, *EIGHT("N114")),
]

# ---- round 6, second batch (written after N95-N114 had run): the shared slot lowered R per slot, and the one
# strategy over the goal was the slow EMA40 Keltner channel alone (N106). These look around it: other EMA lengths, a
# wider band, a further strike, a slow Bollinger band, a slot shared with the slow channel first, and the direction
# filter. Tuning on the same window: each counts as a try, and the hold-out is the test.
_slow = lambda key, name, idea, rules, fn=keltner, params=None, **spec: _s(
    key, name, "N106, varied after it was the only strategy over +200R a slot", idea, rules, fn, params, **spec)

STRATEGIES += [
    _slow("N115", "Keltner on EMA30", "Between N21's EMA20 and N106's EMA40.",
          "N106's rules on an EMA30 channel (2 x ATR14).", params=dict(ema=30)),
    _slow("N116", "Keltner on EMA50", "Slower than N106.", "N106's rules on an EMA50 channel (2 x ATR14).",
          params=dict(ema=50)),
    _slow("N117", "Keltner on EMA60", "Slower again: an hour of the last five on M5 candles.",
          "N106's rules on an EMA60 channel (2 x ATR14).", params=dict(ema=60)),
    _slow("N118", "Slow Keltner at 2.5 ATR", "A wider slow channel: fewer, bigger breaks.",
          "N106's rules with EMA40 +- 2.5 x ATR14.", params=dict(ema=40, mult=2.5)),
    _slow("N119", "Slow Keltner, half a move out of the money", "N105's further strike on N106.",
          "N106's rules, buying the option 0.5 expected moves out of the money.", params=dict(ema=40), offset=0.5),
    _slow("N120", "Slow Bollinger bands (SMA40, 2 standard deviations)", "N106's slower average on Bollinger's bands.",
          "A close above SMA40 + 2 standard deviations buys the call, below SMA40 - 2 the put; sell on a close back "
          "through SMA40, or 15:30. Re-arm inside the bands.", fn=bollinger, params=dict(n=40)),
    _cap("N121", "One slot: the slow channel first, then the standard one",
         "N98 with N106 first: a slot shared by the EMA40 and EMA20 channels",
         "N98 gave the slot to the EMA20 channel first; give it to the stronger slow channel.",
         "Keltner 2 ATR on EMA40, then on EMA20, share one option. " + CAP_RULE, 1, KS("N121a"), K("N121b")),
    _slow("N122", "Slow Keltner with the day's direction", "N86's filter on N106.",
          "N106's rules, taking a long only while the move since the open is up and a short only while it is down.",
          fn=with_day, params=dict(base=keltner, ema=40)),
]

# ---- round 6, third and last batch (written after N115-N122 had run): the pieces that cleared +200R a slot,
# combined. No further EMA lengths are tried: EMA50 and EMA60 already failed, and more would only fit the window.
STRATEGIES += [
    _slow("N123", "Keltner on EMA30, half a move out of the money", "N115 with N105's further strike.",
          "N115's rules, buying the option 0.5 expected moves out of the money.", params=dict(ema=30), offset=0.5),
    _cap("N124", "One slot: Keltner on EMA30, then EMA40, then EMA20", "N121 with N115's channel first",
         "The three channel speeds in the order they earned on their own, sharing one option.",
         "Keltner 2 ATR on EMA30, EMA40 and EMA20 share one option. " + CAP_RULE, 1,
         K("N124a", 2.0, "Keltner 2 ATR (EMA30)", ema=30), KS("N124b"), K("N124c")),
    _cap("N125", "One slot: the slow channel first, then the standard one, half a move out",
         "N121 with N105's further strike",
         "N121's shared slot, with every option bought further out.",
         "Keltner 2 ATR on EMA40, then on EMA20, share one option bought 0.5 expected moves out of the money. "
         + CAP_RULE.replace("0.25", "0.5"), 1, KS("N125a", offset=0.5), K("N125b", offset=0.5), offset=0.5),
]


# ---------------------------------------------------------------- round 7
# The user's rules: kill +92R a slot in 2024, goal +160R a slot, and each of 2024, 2025 and 2026 must end positive
# or the strategy is killed. N126-N140 were written as one batch before any of them ran. Round 6's results were
# known: single-option Keltner channels earn the most per slot, but most lose a little in 2026, and taking signals
# only with the day's direction (N86, N122) kept 2026 positive. So each new one starts from N115 (Keltner on EMA30,
# the best per slot with every year positive) and changes one thing aimed at the losing year.

_r7 = lambda key, name, idea, rules, fn=keltner, params=None, **spec: _s(
    key, name, "N115 (Keltner on EMA30), varied for round 7's every-year rule", idea, rules, fn,
    {"ema": 30, **(params or {})}, **spec)
KDE = lambda key, ema: _m(key, f"Keltner 2 ATR (EMA{ema}) with the day", with_day, dict(base=keltner, ema=ema))
_DAY = "taking a long only while the move since the open is up and a short only while it is down"

STRATEGIES += [
    _r7("N126", "Keltner on EMA30 with the day's direction", "N122's filter, which kept 2026 positive, on N115.",
        f"N115's rules, {_DAY}.", fn=with_day, params=dict(base=keltner)),
    _r7("N127", "Keltner on EMA30 on clear trend days",
        "A stricter day filter: only follow a break when the day has already moved half a standard deviation.",
        "N115's rules, taking a long only while the standardised move since the open is above +0.5 and a short "
        "only while it is below -0.5.", fn=with_day, params=dict(base=keltner, z_min=0.5)),
    _r7("N128", "Slow Keltner (EMA40) on clear trend days", "N127's filter on N106's slower channel.",
        "N106's rules (EMA40), with N127's +-0.5 day filter.", fn=with_day,
        params=dict(base=keltner, ema=40, z_min=0.5)),
    _cap("N129", "One slot: the three channel speeds, each with the day",
         "N124's shared slot with N126's filter on every channel",
         "N124 earned the most per slot but lost 2026; the day filter may keep its entries and drop the losing ones.",
         f"Keltner 2 ATR on EMA30, EMA40 and EMA20, each {_DAY}, share one option. " + CAP_RULE, 1,
         KDE("N129a", 30), KDE("N129b", 40), KDE("N129c", 20)),
    _r7("N130", "Keltner on EMA30, at the money", "A nearer strike: less leverage, but fewer options that expire "
        "worthless on a break that stalls.", "N115's rules, buying the at-the-money option.", offset=0.0),
    _r7("N131", "Keltner on EMA30, no entries after 14:00", "Late breaks have little time left to run and pay the "
        "steepest decay.", "N115's rules, entries only from 10:00 to 14:00.", window_end="14:00"),
    _r7("N132", "Keltner on EMA30, sold by 15:00", "Leave before the last hour's decay and closing swings.",
        "N115's rules, with every option sold by 15:00.", window_end="14:55", exit_time="15:00"),
    _r7("N133", "Keltner on EMA30, one trade a session", "The first break of the day is the cleanest; re-entries "
        "after a failed one pay costs twice.", "N115's rules, at most one option a session.", rearm="once"),
    _r7("N134", "Keltner on EMA30 when VXN is high", "Breaks follow through more when volatility is high.",
        "N115's rules, only on sessions whose prior VXN close is at or above its median of the 20 sessions before.",
        fn=filtered, params=dict(base=keltner, vxn_days=20, vxn_high=True)),
    _r7("N135", "Keltner on EMA30 on efficient sessions", "Only trade breaks on a session that has been trending, "
        "not chopping.", "N115's rules, entries only while the session's efficiency ratio so far is above 0.2.",
        fn=filtered, params=dict(base=keltner, er_min=0.2)),
    _r7("N136", "Keltner on EMA30 with the 20-session trend", "Trade breaks in the direction of the last month.",
        "N115's rules, longs only above the 20-session mean close and shorts only below it.",
        fn=filtered, params=dict(base=keltner, trend_sma=20)),
    _r7("N137", "Keltner on EMA30 with a 2-ATR trailing stop", "Keep the runners, cut the breaks that reverse hard "
        "before the EMA exit.", "N115's rules, plus a stop 2 x ATR14 behind the best price since entry.",
        trail_atr=2.0),
    _r7("N138", "Keltner on EMA30 with a 60-minute time stop", "A break that has not paid within an hour rarely does.",
        "N115's rules; an option still worth less than its entry 60 minutes after it was bought is sold.",
        time_stop=60),
    _r7("N139", "Keltner on EMA30, puts only", "Puts earned nearly all of every Keltner strategy's R; calls added "
        "costs and noise.", "N115's rules, short signals only: buy the put, never the call.",
        fn=one_side, params=dict(base=keltner, side="short")),
    _r7("N140", "Keltner on EMA30 out of chop", "Breaks fail in choppy markets; the Choppiness Index measures that.",
        "N115's rules, entries only while the 14-candle Choppiness Index is under 50.",
        fn=filtered, params=dict(base=keltner, chop_max=50.0)),
]


# ---------------------------------------------------------------- round 8
# The user's rules: kill +119.6R a slot in 2024 and goal +208R a slot (round 7's, 30% higher), every year positive.
# N141-N160 were written as one batch before any of them ran, after round 7's results and its top 5's results by side
# and year were known: on Keltner EMA30, calls made +32.7R in 2024 and lost 9.7R in 2025 and 33.9R in 2026, while
# puts made money every year. So most give calls and puts their own rules: puts on every break, calls only when a
# condition holds. Others try popular options-quant filters: the variance risk premium, IV rank, the turn of the
# month, the overnight gap, the opening drive and monthly-expiration pinning.

def realised_vol(d, n=20) -> np.ndarray:
    """Per session: the annualised standard deviation of the last n daily log returns, from prior closes only."""
    return (np.log(pd.Series(d["P"])).diff().rolling(n).std() * np.sqrt(252)).values


def _gate(d, name, arg, side):
    """One condition for one side (+1 calls, -1 puts); True where an entry is allowed. Session-level conditions use
    only what is known before the session opens, except the opening drive, known from 10:00."""
    col = lambda a: np.asarray(a, bool)[:, None]
    v = pd.Series(d["vol"])  # VXN's prior close
    with np.errstate(invalid="ignore"):
        if name == "day":     # the move since the open is with the side, beyond arg standard deviations
            z = z_move(d)
            return z > arg if side > 0 else z < -arg
        if name == "trend":   # prior close above (calls) / below (puts) the mean of the arg closes before it
            t = trend_sign(d, arg)
            return col(t > 0 if side > 0 else t < 0)
        if name == "calm":    # VXN below the median of the arg sessions before it
            return col(v < v.rolling(arg).median().shift(1))
        if name == "storm":   # VXN at or above that median
            return col(v >= v.rolling(arg).median().shift(1))
        if name == "chop":    # Choppiness Index under arg
            return choppiness(d) < arg
        if name == "ivrank":  # IV rank: VXN in the lower half of its range over the last arg sessions
            lo, hi = v.rolling(arg).min(), v.rolling(arg).max()
            return col((v - lo) / (hi - lo) < 0.5)
        if name == "vrp":     # options cheap: VXN over 20-session realised vol below its median of the arg before
            ratio = v / realised_vol(d)
            return col(ratio < ratio.rolling(arg).median().shift(1))
        if name == "vxn":     # VXN fell into the session (calls) / rose into it (puts)
            return col(v < v.shift(1) if side > 0 else v > v.shift(1))
        if name == "drive":   # the 10:00 close above (calls) / below (puts) the 09:30 open
            m = morning_sign(d)
            return col(m > 0 if side > 0 else m < 0)
        if name == "range":   # beyond the previous session's high (calls) / low (puts)
            H, L, _ = _prior_day(d)
            return d["C"] > H if side > 0 else d["C"] < L
        if name == "gap":     # opened above (calls) / below (puts) the prior close
            return col(d["O"] > d["P"] if side > 0 else d["O"] < d["P"])
        if name == "tom":     # the turn of the month: its last session and its first three
            m = pd.Series(d["days"].to_period("M"))
            return col((m.groupby(m).cumcount() < 3) | (m.groupby(m).cumcount(ascending=False) == 0))
        if name == "opex":    # not a monthly expiration day (the third Friday)
            days = d["days"]
            return col(~((days.weekday == 4) & (days.day >= 15) & (days.day <= 21)))
        if name == "vr":      # round 15: Lo & MacKinlay's variance ratio above arg: moves have been extending
            return _g(d, _variance_ratio()) > arg
        if name == "checks":  # round 19: at least arg[0] of four things favour the side
            need, chop, sma, q = arg
            n = [choppiness(d) < chop, _gate(d, "gap", 0, side), _gate(d, "trend", sma, side), d["rv_q"][:, SLOT_MIN - 570] < q]
            return sum(np.broadcast_to(x, d["C"].shape).astype(int) for x in n) >= need
        if name == "flow":    # round 29: the move since the prior close is with the side, beyond arg daily deviations (VXN)
            return side * np.log(d["C"] / d["P"][:, None]) / (d["vol"][:, None] / np.sqrt(252)) > arg
        if name == "vote":    # round 13: the Alpha158 vote (_vote) beyond arg with the side
            v = _g(d, _vote())
            return v > arg if side > 0 else v < -arg
    raise ValueError(name)


def sided(d, spec, base, calls=(), puts=(), **kw):
    """Another family's signals with calls and puts on their own rules: `calls` and `puts` are each a tuple of
    (condition, argument) pairs that must all hold for that side (see _gate), or None to drop the side."""
    s = dict(base(d, spec, **kw))
    for key, side, rules in (("long", 1, calls), ("short", -1, puts)):
        if rules is None:
            s[key] = np.zeros_like(s[key])
        for name, arg in rules or ():
            s[key] = s[key] & _gate(d, name, arg, side)
    return s


def keltner_wide_calls(d, spec, ema=30, call_mult=2.5, put_mult=2.0):
    """Keltner with a wider band for calls: a long needs a close above EMA + call_mult x ATR14, a short a close below
    EMA - put_mult x ATR14; out at an M5 close back through the EMA. Re-arms inside the narrower band."""
    wide, narrow = keltner(d, spec, ema, call_mult), keltner(d, spec, ema, put_mult)
    return dict(narrow, long=wide["long"])


_K8 = "Round 7's N115 (Keltner on EMA30), each side on its own rules"
_r8 = lambda key, name, idea, rules, source=_K8, fn=sided, params=None, **spec: _s(
    key, name, source, idea, rules, fn, {"base": keltner, "ema": 30, **(params or {})}, **spec)
DAY, CHOP = ("day", 0.0), ("chop", 50.0)
KS8 = lambda key, ema, calls=(), puts=(): _m(key, f"Keltner 2 ATR (EMA{ema})", sided,
                                             dict(base=keltner, ema=ema, calls=calls, puts=puts))
_PUTS = "Puts on every break of the lower line"

STRATEGIES += [
    _r8("N141", "Keltner EMA30: puts always, calls with the day",
        "Puts paid every year; calls paid in 2024 and lost after. Keep the puts and take a call only on an up day.",
        f"{_PUTS}; a call on a break of the upper line only while the move since the open is up.",
        params=dict(calls=(DAY,))),
    _r8("N142", "Keltner EMA30: puts always, calls on clear up days",
        "A stricter bar for calls: the day must already be up half a standard deviation.",
        f"{_PUTS}; a call only while the standardised move since the open is above +0.5.",
        params=dict(calls=(("day", 0.5),))),
    _r8("N143", "Keltner EMA30: puts always, calls above the 50-session average",
        "Calls in an uptrend only (Faber's 10-month rule on a shorter clock).",
        f"{_PUTS}; a call only when the prior close is above the mean of the 50 closes before it.",
        params=dict(calls=(("trend", 50),))),
    _r8("N144", "Keltner EMA30: puts always, calls when VXN is calm",
        "Calm markets drift up; calls bought in fear meet mean reversion.",
        f"{_PUTS}; a call only on sessions whose prior VXN close is below its median of the 20 sessions before.",
        params=dict(calls=(("calm", 20),))),
    _s("N145", "Keltner EMA30: calls at 2.5 ATR, puts at 2 ATR", _K8,
       "A threshold per side: a call must break a wider band than a put.",
       "A close above EMA30 + 2.5 x ATR14 buys the call, below EMA30 - 2 x ATR14 the put; sell on a close back "
       "through EMA30, or 15:30. Re-arm inside the 2-ATR band.", keltner_wide_calls, dict(ema=30)),
    _r8("N146", "Keltner EMA30: puts always, calls with the day and out of chop",
        "N141 with N140's filter on the calls too.",
        f"{_PUTS}; a call only while the day is up and the 14-candle Choppiness Index is under 50.",
        params=dict(calls=(DAY, CHOP))),
    _r8("N147", "Keltner EMA30 with the day and out of chop", "N126's and N140's filters together, both sides.",
        "N115's rules; each entry needs the day moving its way and the Choppiness Index under 50.",
        params=dict(calls=(DAY, CHOP), puts=(DAY, CHOP))),
    _cap("N148", "One slot: three speeds, each with the day and out of chop", "N129 with N140's filter",
         "N129, the best per slot with every year positive in round 7, with the choppiness filter on every channel.",
         "Keltner 2 ATR on EMA30, EMA40 and EMA20 share one option; each entry needs the day moving its way and the "
         "Choppiness Index under 50. " + CAP_RULE, 1,
         *(KS8(f"N148{c}", e, (DAY, CHOP), (DAY, CHOP)) for c, e in zip("abc", (30, 40, 20)))),
    _cap("N149", "One slot: three speeds, puts always, calls with the day", "N129 with N141's side rule",
         "N129 filtered both sides by the day; filter only the calls.",
         "Keltner 2 ATR on EMA30, EMA40 and EMA20 share one option: puts on every break, calls only while the day "
         "is up. " + CAP_RULE, 1, *(KS8(f"N149{c}", e, (DAY,)) for c, e in zip("abc", (30, 40, 20)))),
    _cap("N150", "One slot: three speeds, puts only", "N139 on N129's three channels",
         "N139 (puts only) failed the new 2024 line by trading too little; three channels give it more breaks.",
         "Keltner 2 ATR on EMA30, EMA40 and EMA20 share one option and buy puts only. " + CAP_RULE, 1,
         *(KS8(f"N150{c}", e, None) for c, e in zip("abc", (30, 40, 20)))),
    _r8("N151", "Keltner EMA30 when options are cheap", "The variance risk premium (Bollerslev, Tauchen & Zhou 2009; "
        "Carr & Wu 2009): implied volatility usually sits above realised. Buy options only when it sits less so.",
        "N115's rules, only on sessions whose VXN over 20-session realised volatility is below its median of the 60 "
        "sessions before.", source="Variance risk premium", params=dict(calls=(("vrp", 60),), puts=(("vrp", 60),))),
    _r8("N152", "Keltner EMA30 at a low IV rank", "Options desks' IV rank: buy premium when implied volatility is low "
        "in its one-year range.", "N115's rules, only on sessions whose VXN sits in the lower half of its range over "
        "the last 252 sessions.", source="IV rank", params=dict(calls=(("ivrank", 252),), puts=(("ivrank", 252),))),
    _r8("N153", "Keltner EMA30 with VXN's last move", "Volatility falls as stocks rise: a falling VXN favours calls, "
        "a rising one puts.", "N115's rules; a call only on sessions whose prior VXN close fell, a put only when it "
        "rose.", source="VIX direction", params=dict(calls=(("vxn", 0),), puts=(("vxn", 0),))),
    _r8("N154", "Keltner EMA30 with the opening drive", "The first half hour predicts the rest of the day (Gao, Han, "
        "Li & Zhou 2018).", "N115's rules; a call only when the 10:00 close is above the 09:30 open, a put only when "
        "below.", source="Opening drive", params=dict(calls=(("drive", 0),), puts=(("drive", 0),))),
    _r8("N155", "Keltner EMA30 outside yesterday's range", "A break that also clears the prior day's range is a "
        "range expansion, not noise.", "N115's rules; a call only on a close above the previous session's high, a "
        "put only below its low.", source="Prior-day range", params=dict(calls=(("range", 0),), puts=(("range", 0),))),
    _r8("N156", "Keltner EMA30 with the overnight gap", "Gap and go: trade in the direction the market opened.",
        "N115's rules; a call only after an open above the prior close, a put only after one below.",
        source="Gap and go", params=dict(calls=(("gap", 0),), puts=(("gap", 0),))),
    _r8("N157", "Keltner EMA30: puts always, calls at the turn of the month", "The turn-of-the-month effect (Ariel "
        "1987; Lakonishok & Smidt 1988): most of the market's gains come around month ends.",
        f"{_PUTS}; a call only on the last session of a month or the first three of the next.",
        source="Turn of the month", params=dict(calls=(("tom", 0),))),
    _r8("N158", "Keltner EMA30 with the day, sold by 15:00", "N126 with N132's earlier exit, which kept every year "
        "positive.", "N126's rules, entries to 14:55 and every option sold by 15:00.",
        params=dict(calls=(DAY,), puts=(DAY,)), window_end="14:55", exit_time="15:00"),
    _r8("N159", "Keltner EMA30, monthly-expiration days skipped", "Pinning: on monthly expiration days, hedging of "
        "large open interest holds the price near strikes (Ni, Pearson & Poteshman 2005).",
        "N115's rules, no entries on the third Friday of the month.", source="Expiration pinning",
        params=dict(calls=(("opex", 0),), puts=(("opex", 0),))),
    _r8("N160", "Keltner EMA30: puts always, calls with the day above the 50-session average",
        "Two conditions for a call: an up day in an uptrend.",
        f"{_PUTS}; a call only while the day is up and the prior close is above its 50-session mean.",
        params=dict(calls=(DAY, ("trend", 50)))),
]


# ---------------------------------------------------------------- round 10: the quant scorecard (2026-12-16)
# The user: ten new strategies whose only goal is the four-test scorecard (scorecard.py); no kill line, no goal.
# Each was a variant in the scan logged to results/search.jsonl (Q401-Q449), picked on 2020 - November 2026.
_STR = "N18 (calm-day short strangle), moved further out after the scorecard scan (Q401-Q449)"
_SR = ("At {at}, only if VXN is below its median of the previous {calm} sessions{band}: sell the call and the put {off:g} "
       "expected moves out of the money. Buy the pair back at {stop:g} x the credit (1R = what that costs); "
       "otherwise hold to the 16:00 expiry.")


def _once_at(at, **kwargs):
    return Spec(window_start=at, window_end=at[:3] + f"{int(at[3:]) + 1:02d}", rearm="once", **kwargs)


def _strangle_spec(at="10:00", offset=1.5, stop=1.5):
    return _once_at(at, pair=True, sell=True, offset=offset, stop=stop, exit_time="16:00")


def _str(key, name, idea, at="10:00", inside=True, calm=60, offset=1.5, stop=1.5, source=_STR, tukey=0):
    rules = _SR.format(at=at, calm=calm, off=offset, stop=stop,
                       band=" and the close is inside the noise band" if inside else "")
    return Strategy(key=key, name=name, source=source, idea=idea, rules=rules, fn=timed_entry,
                    params=dict(at=at, inside_band=inside, calm_days=calm, **({"tukey": tukey} if tukey else {})),
                    spec=_strangle_spec(at, offset, stop))


STRATEGIES += [
    _str("N161", "Calm-day strangle 1.5 moves out, stop 1.5x", "Sell premium only on quiet days, far enough out that "
         "a normal day expires worthless, and cut a loser early."),
    _str("N162", "Calm-day strangle 1.5 moves out, stop 2x", "N161 with N18's stop: more room before buying back.",
         stop=2.0),
    _str("N163", "Calm-day strangle 1.5 moves out, stop 1.75x", "Between N161's and N162's stops.", stop=1.75),
    _str("N164", "Calm-day strangle 1.25 moves out, stop 1.5x", "Nearer strikes: more credit, more breaches.",
         offset=1.25),
    _str("N165", "Calm-VXN strangle 1.5 moves out, stop 1.5x, no band filter", "N161 without the 10:00 noise-band "
         "condition: every calm session.", inside=False),
    _str("N166", "Calm-day strangle 1.5 moves out, calm over 120 sessions", "N161 judged calm against half a year "
         "of VXN instead of three months.", calm=120),
    Strategy(key="N167", name="Calm-day strangles at 10:00 and 11:00 (two slots)", source=_STR,
             idea="N161 twice a session: a second pair an hour later, when an hour less is left to run.",
             rules=_SR.format(at="10:00 and again at 11:00", calm=60, off=1.5, stop=1.5,
                              band=" and the close is inside the noise band") + " Two pairs can be open at once.",
             fn=None, spec=Spec(offset=1.5, exit_time="16:00"),
             members=(_str("N167a", "10:00", ""), _str("N167b", "11:00", "", at="11:00"))),
    Strategy(key="N168", name="N142 and a calm-day strangle (two slots)", source="N142 and N161 side by side",
             idea="Breakouts win on trend days and strangles on quiet ones: their daily results correlate at -0.19.",
             rules="N142's rules on one slot (a put on every break of EMA30 - 2 ATR, a call above EMA30 + 2 ATR while the "
                   "day is up half a standard deviation, out at EMA30 or 15:30) and N161's strangle on the other.",
             fn=None, spec=Spec(offset=0.25, exit_time="15:30"),
             members=(Strategy(key="N168a", name="N142", idea="", rules="", fn=sided,
                               params=dict(base=keltner, ema=30, calls=(("day", 0.5),), puts=()), spec=Spec(**R3)),
                      _str("N168b", "strangle", ""))),
    _str("N169", "Calm-day strangle 1.75 moves out, stop 2x", "Further out again, with N18's stop.", offset=1.75,
         stop=2.0),
    _str("N170", "Calm-day strangle 1.25 moves out, stop 1.75x", "Nearer strikes with a middle stop.", offset=1.25,
         stop=1.75),
]


# ---------------------------------------------------------------- round 11: the scorecard at real quotes (2026-12-16)
# The user: keep searching until one passes all four tests with options priced as real OPRA quotes showed
# (realcheck.opra_fit). Members were scanned at those prices (Q450-Q484) and 36 mixes scored offline (C...), all
# logged to results/search.jsonl. Each playbook holds its own slot, so a mix is its members' trades side by side.
_MIX = "Round 11: a breakout family and calm-VXN strangles, scanned at real-quote prices"
_PIV = lambda key, offset=0.25: replace(next(s for s in STRATEGIES if s.key == "N38"), key=key,
                                        spec=replace(next(s for s in STRATEGIES if s.key == "N38").spec, offset=offset))
_ZS = lambda key, offset=0.25: replace(next(s for s in STRATEGIES if s.key == "N23"), key=key,
                                       spec=replace(next(s for s in STRATEGIES if s.key == "N23").spec, offset=offset))
_S = lambda key, at="10:00", stop=1.5: _str(key, "", "", at=at, inside=False, stop=stop)
_STR_RULE = ("a calm-VXN strangle (VXN below its median of the previous 60 sessions): the call and the put 1.5 expected "
             "moves out of the money sold at {at}, bought back at {stop} x the credit or left to expire")


def _mix(key, name, idea, rules, *members):
    return Strategy(key=key, name=name, source=_MIX, idea=idea, rules=rules + " Each holds its own option slot.",
                    fn=None, spec=Spec(offset=0.25, exit_time="15:30"), members=members)


STRATEGIES += [
    _mix("N171", "Camarilla breakouts and calm-day strangles at 10:00 and 10:30 (three slots)",
         "Breakouts earn on days that run; strangles on days that do not. Two entry times spread the strangles.",
         "N38's Camarilla H4 / L4 breakouts (a call or put a quarter move out, out at 15:30); "
         + _STR_RULE.format(at="10:00", stop="1.5") + "; and the same at 10:30.",
         _PIV("N171a"), _S("N171b"), _S("N171c", "10:30")),
    _mix("N172", "Camarilla breakouts in the money and two strangles (three slots)",
         "N171 with steadier pieces: the breakout option half a move in the money, the 10:00 strangle's stop at 2x.",
         "N38's breakouts with the option 0.5 expected moves in the money; "
         + _STR_RULE.format(at="10:00", stop="2") + "; and " + _STR_RULE.format(at="10:30", stop="1.5") + ".",
         _PIV("N172a", -0.5), _S("N172b", stop=2.0), _S("N172c", "10:30")),
    _mix("N173", "Z-score momentum in the money and two strangles (three slots)",
         "N171's idea on round 2's z-score momentum instead of pivots.",
         "N23's z-score momentum with the option 0.5 expected moves in the money; "
         + _STR_RULE.format(at="10:00", stop="1.5") + "; and the same at 10:30.",
         _ZS("N173a", -0.5), _S("N173b"), _S("N173c", "10:30")),
    _mix("N174", "Camarilla breakouts and a 10:30 strangle (two slots)", "N171 with one strangle.",
         "N38's breakouts; " + _STR_RULE.format(at="10:30", stop="1.5") + ".", _PIV("N174a"), _S("N174b", "10:30")),
    _mix("N175", "Calm-day strangles at 10:00 and 10:30 (two slots)", "N171 without the breakouts: premium only.",
         _STR_RULE.format(at="10:00", stop="1.5").capitalize() + "; and the same at 10:30.",
         _S("N175a"), _S("N175b", "10:30")),
]

# ---------------------------------------------------------------- round 12: intraday Alpha158 factors

def morning_factor(d, spec, factor, threshold, n=6):
    """One decision on completed M5 bars. The extra close is the anchor for n price changes."""
    k = _slot(spec.window_start)
    if k < n:
        raise ValueError("the factor needs n changes within the cash session")
    j = d["J"][:, k - n:k + 1]
    valid = (j >= 0).all(axis=1) & (d["n5"][j] == 5).all(axis=1)
    c = d["C"][:, k - n:k + 1]
    o, h, l = (d[field][j[:, 1:]] for field in ("o5", "h5", "l5"))
    last = c[:, -1]
    width = h - l
    high, low = h.max(axis=1), l.min(axis=1)
    valid &= high > low
    location = 2 * (last - low) / (high - low + 1e-12) - 1
    order = (h.argmax(axis=1) - l.argmin(axis=1)) / n
    body = (last - o[:, -1]) / (width[:, -1] + 1e-12)
    steps = np.diff(c, axis=1)
    flow = (last - c[:, 0]) / (np.abs(steps).sum(axis=1) + 1e-12)
    pressure = ((2 * c[:, 1:] - h - l) / (width + 1e-12)).mean(axis=1)
    if factor == "sequence":
        side = np.sign(location) * ((np.abs(location) >= threshold) & (order * location > 0))
    elif factor == "breadth":
        balance = np.sign(steps).mean(axis=1)
        side = np.sign(flow) * ((np.abs(flow) >= threshold) & (np.sign(flow) * balance >= 0.3))
    elif factor == "wick":
        lower = (np.minimum(last, o[:, -1]) - l[:, -1]) / (width[:, -1] + 1e-12)
        upper = (h[:, -1] - np.maximum(last, o[:, -1])) / (width[:, -1] + 1e-12)
        side = np.where((lower > threshold) & (location < 0), 1, 0)
        side = np.where((upper > threshold) & (location > 0), -1, side)
    elif factor == "thrust":
        side = np.where((last > c[:, :-1].max(axis=1)) & (body > threshold), 1, 0)
        side = np.where((last < c[:, :-1].min(axis=1)) & (body < -threshold), -1, side)
    elif factor == "pullback":
        side = np.sign(order) * ((np.abs(order) >= threshold) & (order * body < 0) & (order * location > 0))
    elif factor == "gap":
        gap = d["O"] - d["P"]
        side = np.sign(pressure) * ((np.abs(pressure) >= threshold) & (pressure * gap < 0)
                                    & (pressure * (last - d["P"]) > 0))
    elif factor == "center":
        side = np.abs(location) < threshold
    elif factor == "churn":
        side = np.abs(flow) < threshold
    elif factor == "cooling":
        half = n // 2
        side = width[:, -half:].sum(axis=1) < threshold * width[:, :half].sum(axis=1)
    elif factor == "alternation":
        side = (steps[:, 1:] * steps[:, :-1] < 0).mean(axis=1) >= threshold
    elif factor == "balance":
        side = np.abs(pressure) < threshold
    elif factor == "cluster":
        side = c[:, 1:].std(axis=1, ddof=1) < threshold * width.mean(axis=1)
    else:
        raise ValueError(f"unknown morning factor: {factor}")
    if spec.sell:
        valid &= _gate(d, "calm", 60, 1)[:, 0]
    long, short = _empty(d), _empty(d)
    long[:, k], short[:, k] = valid & (side > 0), valid & (side < 0)
    return dict(long=long, short=short, inside=_empty(d), atr=E.on_grid(d, d["atr5"]))


def _morning(key, name, at, factor, threshold, idea, rule, sell=False):
    if sell:
        spec = _strangle_spec(at)
        trade = ("Require prior VXN below its preceding 60-session median. Sell a strangle 1.5 expected moves "
                 "out, buy back at 1.5x credit or settle at 16:00.")
    else:
        spec = _once_at(at, offset=-0.5, exit_time="15:30")
        trade = "Buy a call for up or a put for down, 0.5 expected moves in the money. Exit at 15:30."
    return Strategy(key, name, idea, f"At {at}, use six completed M5 bars. {rule} {trade}", morning_factor, spec,
                    dict(factor=factor, threshold=threshold, n=6), source="Round 12, intraday Qlib Alpha158 adaptations")


STRATEGIES += [
    _morning("N176", "Ordered range extension", "10:30", "sequence", 0.65,
             "A late extreme with a close near it may signal continuation.",
             "Up in the top 17.5% of the range with the high after the low. Reverse for down."),
    _morning("N177", "Directional vote and distance", "11:00", "breadth", 0.45,
             "Require agreement between the number and the size of moves.",
             "Follow the net move if it covers at least 45% of the path and the signed bar count agrees by at least 30%."),
    _morning("N178", "Wick rejection", "10:30", "wick", 0.4,
             "A rejection wick on the weak side of the range may start a reversal.",
             "Up below the range midpoint with a final lower wick over 40% of its bar. Mirror for down."),
    _morning("N179", "Body-confirmed close break", "11:00", "thrust", 0.5,
             "Require a decisive candle to confirm a new closing extreme.",
             "Up above all six prior closes with a rising body over half the candle. Mirror for down."),
    _morning("N180", "Orderly pullback", "10:30", "pullback", 0.5,
             "Buy a countertrend bar that holds the trend half of the range.",
             "Up if the high follows the low by at least three bars and a red candle closes above midpoint. Mirror for down."),
    _morning("N181", "Gap failure with sustained pressure", "11:00", "gap", 0.2,
             "Confirm a gap reversal with repeated closes near the same side of each bar.",
             "Up after a gap down if above the prior close and mean signed close location (-1 to 1) is at least 0.2. Mirror for down."),
    _morning("N182", "Centered range strangle", "10:30", "center", 0.5,
             "Avoid selling when price is testing either boundary.",
             "Require a close in the middle half of the six-bar range.", sell=True),
    _morning("N183", "Two-way flow strangle", "11:00", "churn", 0.45,
             "Sell when movement cancels out across bars.",
             "Require net distance below 45% of the total absolute close-to-close path.", sell=True),
    _morning("N184", "Falling range strangle", "10:30", "cooling", 0.9,
             "Look for early activity subsiding before selling premium.",
             "Require the last three bar ranges to sum to less than 90% of the first three.", sell=True),
    _morning("N185", "Alternating returns strangle", "11:00", "alternation", 0.55,
             "Frequent direction changes may identify a two-sided market.",
             "Require at least 55% of adjacent close changes to have opposite signs.", sell=True),
    _morning("N186", "Balanced pressure strangle", "10:30", "balance", 0.25,
             "Avoid consistent buying or selling within candles.",
             "Require mean signed close location within each bar (-1 to 1) strictly between -0.25 and 0.25.", sell=True),
    _morning("N187", "Clustered closes strangle", "11:00", "cluster", 0.75,
             "Look for overlapping prices despite intrabar movement.",
             "Require sample deviation of closes below 75% of mean bar range.", sell=True),
]


def _combine(key, name, idea, *keys, cap=0):
    members = tuple(next(s for s in STRATEGIES if s.key == k) for k in keys)
    slots = "Use one slot for mutually exclusive entries." if cap else "Each uses its own slot."
    return Strategy(key, name, idea, f"Run {' and '.join(keys)} unchanged. {slots}", None,
                    Spec(max_open=cap), members=members, source="Round 12, " + " + ".join(keys))


STRATEGIES += [
    _combine("N188", "Range extension or centered premium",
             "Buy ordered extensions and sell only in the middle of the range.", "N176", "N182", cap=1),
    _combine("N189", "Directional vote or two-way premium",
             "Use the path ratio to separate drift from churn.", "N177", "N183", cap=1),
    _combine("N190", "Rejection then close break",
             "Allow an early fade and a later continuation without selling options.", "N178", "N179"),
    _combine("N191", "Cooling then alternating premium",
             "Test two independent entry times for range contraction and direction changes.", "N184", "N185"),
    _combine("N192", "Range extension with cooling and clustering",
             "Pair a trend entry with range contraction and overlapping closes.", "N176", "N184", "N187"),
    _combine("N193", "Directional vote with balance and alternation",
             "Combine a directional vote with two tests of two-sided trade.", "N177", "N186", "N185"),
    _combine("N194", "Pullback with balance and clustering",
             "Buy orderly pullbacks alongside neutral candle and price dispersion signals.", "N180", "N186", "N187"),
    _combine("N195", "Gap failure with cooling and churn",
             "Add a gap reversal to two entries seeking fading price movement.", "N181", "N184", "N183"),
]

# ---------------------------------------------------------------- round 13: Qlib, RD-Agent, D-Tale, ArcticDB (2026-12-20)
# The user: 20 new strategies from Microsoft's Qlib and RD-Agent and Man Group's ArcticDB and D-Tale, new ones alone
# and new ones mixed with the winners. N176-N195 are left to round 12, written by another agent at the same time.
#   Qlib     : factors from Alpha158 (qlib/contrib/data/loader.py) on M5 candles, overnight included, at its windows;
#              its AverageEnsemble (an equal-weight vote) and its rolling workflow (a model refitted on a moving window).
#   D-Tale   : its outlier rule (dtale/views.py, calc_outlier_range): Tukey's fences, Q1 - 1.5 IQR and Q3 + 1.5 IQR.
#   RD-Agent : its factor loop: propose, code, test, keep what beats the best so far (a new factor that correlates
#              0.99 with a kept one is dropped, factor_runner.deduplicate_new_factors). Batch A (N196-N205) was
#              written before any of it ran; batch B (N206-N215) after, from batch A's results.
#   ArcticDB : snapshot.py stores the bars and quotes this round ran on as a versioned library; no trading rule.
_QL = "Microsoft Qlib, Alpha158 factors (github.com/microsoft/qlib)"
_DT = "Man Group D-Tale's outlier rule (github.com/man-group/dtale)"
FACTORS = ("rsv", "imxd", "cntd", "sumd", "trend")


@lru_cache(maxsize=32)
def _alpha(name: str, n: int = 20) -> np.ndarray:
    """One Alpha158 factor on every M5 candle, from it and the n - 1 candles before, scaled to about -1..1:
      rsv   : 2 x ($close - Min($low, n)) / (Max($high, n) - Min($low, n)) - 1
      imxd  : (IdxMax($high, n) - IdxMin($low, n)) / n  (positive: the high came after the low)
      cntd  : Mean($close > Ref($close, 1), n) - Mean($close < Ref($close, 1), n)
      sumd  : (SUMP - SUMN): the sum of the n moves over the sum of their sizes
      trend : sign(Slope($close, n)) x Rsquare($close, n)
      resi  : Resi($close, n), the last close's distance from the fitted line, in ATR14 (Qlib divides by $close)"""
    d = E.load()
    c, h, l = d["c5"], d["h5"], d["l5"]
    s = pd.Series(c)
    dc, t = s.diff(), pd.Series(np.arange(len(c), dtype=float))
    with np.errstate(divide="ignore", invalid="ignore"):
        if name == "rsv":
            lo, hi = pd.Series(l).rolling(n).min().values, pd.Series(h).rolling(n).max().values
            return 2 * (c - lo) / (hi - lo + 1e-12) - 1
        if name == "imxd":
            w = np.lib.stride_tricks.sliding_window_view
            return np.r_[np.full(n - 1, np.nan), (w(h, n).argmax(1) - w(l, n).argmin(1)) / n]
        if name == "cntd":
            return np.sign(dc).rolling(n).mean().values
        if name == "sumd":
            return (dc.rolling(n).sum() / dc.abs().rolling(n).sum()).values
        if name == "trend":
            r = s.rolling(n).corr(t).values
            return np.sign(r) * r * r
        if name == "resi":  # the line at the last candle: mean + slope x (n - 1) / 2
            b = s.rolling(n).cov(t) / t.rolling(n).var()
            return ((s - s.rolling(n).mean() - b * (n - 1) / 2) / pd.Series(d["atr5"])).values
    raise ValueError(name)


@lru_cache(maxsize=4)
def _vote(n: int = 20) -> np.ndarray:
    """Qlib's AverageEnsemble on five Alpha158 factors: their plain mean, -1 (all say down) to +1 (all say up)."""
    return np.mean([_alpha(f, n) for f in FACTORS], axis=0)


def _cross(d, spec, x, x_in, x_out=0.0):
    """Trades on an M5 series x centred on 0: crossing above x_in opens a long, below -x_in a short; out when it falls
    back through x_out (rises through -x_out)."""
    X, prev, J = _g(d, x), _g(d, np.r_[np.nan, x[:-1]]), d["J"]
    win = _win(d, spec)
    with np.errstate(invalid="ignore"):
        return dict(long=win & (X > x_in) & (prev <= x_in), short=win & (X < -x_in) & (prev >= -x_in),
                    inside=_empty(d), atr=_g(d, d["atr5"]), exit_long=(J >= 0) & (X < x_out),
                    exit_short=(J >= 0) & (X > -x_out))


def alpha_cross(d, spec, factor="vote", n=20, x_in=0.5, x_out=0.0):
    """An Alpha158 factor (or the vote) crossing above x_in buys the call, below -x_in the put; out back through x_out."""
    return _cross(d, spec, _vote(n) if factor == "vote" else _alpha(factor, n), x_in, x_out)


def wide_candle(d, spec, klen=1.5, ksft=0.6):
    """Alpha158's KLEN and KSFT2 on one M5 candle: a range over klen x ATR14 that closes near its top ((2C - H - L) /
    (H - L) above ksft) buys the call, near its bottom the put. QQQ stop at the candle's midpoint."""
    h, l, c = (_g(d, d[k]) for k in ("h5", "l5", "c5"))
    with np.errstate(divide="ignore", invalid="ignore"):
        k2 = (2 * c - h - l) / (h - l + 1e-12)
        big = _win(d, spec) & (h - l > klen * _g(d, d["atr5"]))
        long, short = big & (k2 > ksft), big & (k2 < -ksft)
    return dict(long=long, short=short, inside=_empty(d), atr=_g(d, d["atr5"]),
                stop=np.where(long | short, (h + l) / 2, np.nan))


def line_pullback(d, spec, n=20, rsqr=0.5, depth=1.0):
    """Alpha158's BETA, RSQR and RESI together: in a straight rising line (sign(slope) x R^2 above rsqr) a close more
    than `depth` ATR14 under it buys the call; in a falling one, a close as far over it the put. Out when a close
    crosses the line."""
    tr, rs, J = _g(d, _alpha("trend", n)), _g(d, _alpha("resi", n)), d["J"]
    win = _win(d, spec)
    with np.errstate(invalid="ignore"):
        return dict(long=win & (tr > rsqr) & (rs < -depth), short=win & (tr < -rsqr) & (rs > depth),
                    inside=_empty(d), atr=_g(d, d["atr5"]), exit_long=(J >= 0) & (rs > 0),
                    exit_short=(J >= 0) & (rs < 0))


def _rolling_fits(d, every=30, train=252, lam=0.1):
    """rolling_model's monthly fits: (month, its first and last + 1 session, the marks, their features, the fit). A fit is
    (mean and spread of each feature, weights, mean outcome, spread of the fitted values)."""
    mk = _marks(every, "10:00", "14:30")
    with np.errstate(invalid="ignore"):
        X = np.stack([_g(d, _alpha(f, n)) for f in FACTORS for n in (10, 20, 60)]
                     + [np.clip(z_move(d), -5, 5)], -1)[:, mk]
        y = np.log(d["C"][:, [_slot("15:30")]] / d["C"])[:, mk]
    month = np.asarray(d["days"].to_period("M").astype(str))
    starts = np.flatnonzero(np.r_[True, month[1:] != month[:-1]])
    for a, b in zip(starts, np.r_[starts[1:], len(month)]):
        if a < train:
            continue
        A, t = X[a - train:a].reshape(-1, X.shape[-1]), y[a - train:a].ravel()
        ok = np.isfinite(A).all(1) & np.isfinite(t)
        A, t = A[ok], t[ok]
        mu, sd = A.mean(0), A.std(0) + 1e-12
        Z = (A - mu) / sd
        w = np.linalg.solve(Z.T @ Z + lam * len(Z) * np.eye(Z.shape[1]), Z.T @ (t - t.mean()))
        yield month[a], a, b, mk, X[a:b], (mu, sd, w, t.mean(), (Z @ w).std() + 1e-12)


def rolling_model(d, spec, every=30, train=252, z_in=1.0, lam=0.1):
    """Qlib's rolling workflow: at each mark (10:00-14:30, every `every` minutes) 15 Alpha158 features (FACTORS at 10,
    20 and 60 candles) and the standardised move since the open predict ln(15:30 close / close) with a ridge
    regression, refitted at each month's first session on the `train` sessions before it (their 15:30 closes are
    known by then). Prediction over the in-sample spread above z_in buys the call, below -z_in the put; out at a mark
    where it changes sign."""
    P = np.full(d["C"].shape, np.nan)
    for _, a, b, mk, X, (mu, sd, w, mean, scale) in _rolling_fits(d, every, train, lam):
        P[a:b, mk] = (((X - mu) / sd) @ w + mean) / scale
    J, win = d["J"], _win(d, spec)
    with np.errstate(invalid="ignore"):
        return dict(long=win & (P > z_in), short=win & (P < -z_in), inside=_empty(d), atr=_g(d, d["atr5"]),
                    exit_long=(J >= 0) & (P < 0), exit_short=(J >= 0) & (P > 0))


def _fences(x: np.ndarray, lookback: int, k: float = 1.5):
    """D-Tale's outlier range, per column: Tukey's fences on the `lookback` rows before each row (not the row)."""
    q = lambda p: pd.DataFrame(x).rolling(lookback, min_periods=lookback // 2).quantile(p).shift(1).values
    q1, q3 = q(0.25), q(0.75)
    return q1 - k * (q3 - q1), q3 + k * (q3 - q1)


def tukey_break(d, spec, lookback=60, every=15):
    """D-Tale's outlier rule on the move since the open: ln(close / 09:30 open) over the upper Tukey fence of the same
    clock slot in the `lookback` sessions before buys the call, under the lower fence the put, at marks every `every`
    minutes; out at a mark back inside the fences, re-armed inside them."""
    with np.errstate(divide="ignore", invalid="ignore"):
        x = np.log(d["C"] / d["O"][:, None])
    lo, hi = _fences(x, lookback)
    J = d["J"]
    mk = _marks(every, "10:00", "15:00")[None, :] & (J >= 0)
    with np.errstate(invalid="ignore"):
        return dict(long=mk & _win(d, spec) & (x > hi), short=mk & _win(d, spec) & (x < lo),
                    inside=(J >= 0) & (x >= lo) & (x <= hi), atr=_g(d, d["atr5"]),
                    exit_long=mk & (x <= hi), exit_short=mk & (x >= lo))


def _outlier_day(d, lookback=60) -> np.ndarray:
    """D-Tale's outlier rule on what is known at 09:30: the overnight gap ln(open / previous close) or the previous
    session's range ln(high / low) outside Tukey's fences of the `lookback` sessions before."""
    H, L, _ = _prior_day(d)
    with np.errstate(divide="ignore", invalid="ignore"):
        x = np.column_stack([np.log(d["O"] / d["P"]), np.log(H[:, 0] / L[:, 0])])
    lo, hi = _fences(x, lookback)
    with np.errstate(invalid="ignore"):
        return ((x < lo) | (x > hi)).any(axis=1)


_X = "Out when it falls back through 0 (the mirror for puts), or at 15:30; the option 0.25 expected moves out of the money."
STRATEGIES += [
    # ---- batch A: written before any of it ran
    _s("N196", "Alpha158 IMXD: the high after the low", _QL,
       "Where the extremes sit in time says which way the stretch went: a high made after the low is an advance.",
       "IMXD = (IdxMax(high, 20) - IdxMin(low, 20)) / 20 on M5 candles; crossing above +0.5 buys the call, below -0.5 "
       "the put. " + _X, alpha_cross, dict(factor="imxd", n=20, x_in=0.5), rearm="always"),
    _s("N197", "Alpha158 RSV: a close at the top of 60 candles", _QL,
       "A close in the top 5% of five hours' range is a breakout Qlib scores on every stock.",
       "RSV = (close - lowest low of 60) / (highest high - lowest low); above 0.95 buys the call, under 0.05 the put. "
       "Out when RSV crosses 0.5, or 15:30.", alpha_cross, dict(factor="rsv", n=60, x_in=0.9), rearm="always"),
    _s("N198", "Alpha158 CNTD: more up candles than down", _QL,
       "A trend is many small moves one way, not one big candle: count them.",
       "CNTD = share of the last 20 M5 closes up minus share down; above +0.3 buys the call, below -0.3 the put. " + _X,
       alpha_cross, dict(factor="cntd", n=20, x_in=0.3), rearm="always"),
    _s("N199", "Alpha158 SUMD: net move over the path", _QL,
       "Half the distance travelled kept as net move is a straight market; options pay for straight.",
       "SUMD = sum of the last 20 M5 moves / sum of their sizes; above +0.5 buys the call, below -0.5 the put. " + _X,
       alpha_cross, dict(factor="sumd", n=20, x_in=0.5), rearm="always"),
    _s("N200", "Alpha158 KLEN and KSFT: a wide candle closing at its end", _QL,
       "A candle half again as wide as usual that closes at its extreme is an order flow imbalance, not noise.",
       "An M5 candle whose range is over 1.5 x ATR14 and whose (2 x close - high - low) / range is above 0.6 buys the "
       "call (below -0.6 the put). QQQ stop at the candle's midpoint; else 15:30.", wide_candle, rearm="always"),
    _s("N201", "Alpha158 RSQR and RESI: a pullback to a straight line", _QL,
       "In a clean trend a dip of an ATR below the line is the trend's own noise, and it reverts to the line.",
       "When the last 20 M5 closes fit a rising line with R^2 above 0.5, a close more than 1 x ATR14 under the line "
       "buys the call (the mirror the put). Out when a close crosses the line, or 15:30.", line_pullback,
       rearm="always"),
    _s("N202", "Qlib ensemble: five Alpha158 factors vote", _QL + "; its AverageEnsemble",
       "No single factor is reliable; their average is steadier, as Qlib averages its models.",
       "The mean of RSV, IMXD, CNTD, SUMD and sign(slope) x R^2 over 20 M5 candles; crossing above +0.5 buys the "
       "call, below -0.5 the put. " + _X, alpha_cross, dict(factor="vote", n=20, x_in=0.5), rearm="always"),
    _s("N203", "Qlib rolling model: Alpha158 features, refitted each month", _QL + "; its rolling workflow",
       "Let the data weight the factors, refitted each month on the year before so it follows the market's regime.",
       "At 10:00-14:30 every 30 minutes, a ridge regression of the rest-of-session return (to 15:30) on 15 Alpha158 "
       "features and the move since the open, fitted on the 252 sessions before each month. A forecast more than one "
       "in-sample spread up buys the call (down the put); out at a mark where it changes sign, or 15:30.",
       rolling_model, rearm="always"),
    _s("N204", "D-Tale outliers: a move since the open past Tukey's fence", _DT,
       "D-Tale flags a value past Q3 + 1.5 IQR as an outlier; a session move that far past its usual range is news, "
       "and news days trend.",
       "Every 15 minutes from 10:00, ln(close / 09:30 open) above Q3 + 1.5 IQR of the same time's value over the 60 "
       "sessions before buys the call, below Q1 - 1.5 IQR the put. Out at a mark back inside the fences, or 15:30.",
       tukey_break),
    Strategy(key="N205", name="Calm-VXN strangles at 10:00 and 10:30, outlier sessions skipped (two slots)", source=_DT,
             idea="N175 sold premium on every calm session; skip the ones whose gap or previous range D-Tale would "
                  "flag, the days that move more than the calm says.",
             rules=_STR_RULE.format(at="10:00", stop="1.5").capitalize() + "; and the same at 10:30. Neither on a "
                   "session whose overnight gap or previous range is past Tukey's fences of the 60 sessions before. "
                   "Each holds its own option slot.",
             fn=None, spec=Spec(offset=1.5, exit_time="16:00"),
             members=(_str("N205a", "10:00", "", inside=False, tukey=60),
                      _str("N205b", "10:30", "", at="10:30", inside=False, tukey=60))),
]

# ---- batch B: written after batch A ran, as RD-Agent's loop does: the round's results come back as feedback, the
# next proposals build on them, and a proposal is kept only if it beats the best so far (its parent winner, here by
# Sharpe ratio at real quotes; scorecard.py reports it). Batch A at real quotes: the rolling model (N203) is the
# least correlated with the Keltner winners (0.44 with N149), RSV (N197) the strongest factor alone; both lose 2026,
# as every Alpha158 breakout did. The outlier filter (N205) tracked N175 at 0.98 and did not beat it.
_RD = "Microsoft RD-Agent's loop on batch A's results"
_copy = lambda src, key, **spec: replace(next(s for s in STRATEGIES if s.key == src), key=key,
                                         spec=replace(next(s for s in STRATEGIES if s.key == src).spec, **spec))
VOTE = ("vote", 0.0)
_N38, _N23 = (next(s for s in STRATEGIES if s.key == k) for k in ("N38", "N23"))
_voted = lambda src, key, **spec: replace(src, key=key, fn=sided, spec=replace(src.spec, **spec),
                                          params=dict(base=src.fn, **src.params, calls=(VOTE,), puts=(VOTE,)))
_STRANGLES = _STR_RULE.format(at="10:00", stop="1.5") + "; and the same at 10:30"


def _mix13(key, name, idea, rules, *members):
    return Strategy(key=key, name=name, source=_RD, idea=idea, rules=rules + " Each holds its own option slot.",
                    fn=None, spec=Spec(offset=0.25, exit_time="15:30"), members=members)


STRATEGIES += [
    _mix13("N206", "N171 plus the Qlib rolling model (four slots)",
           "N171, the best at real quotes, with batch A's least-correlated new signal on a fourth slot.",
           "N171's three playbooks (Camarilla breakouts, " + _STRANGLES + ") and N203's rolling-model trades.",
           _PIV("N206a"), _S("N206b"), _S("N206c", "10:30"), _copy("N203", "N206d")),
    _mix13("N207", "N173 plus the Qlib rolling model (four slots)", "N206's idea on N173.",
           "N173's three playbooks (z-score momentum 0.5 moves in the money, " + _STRANGLES + ") and N203's trades.",
           _ZS("N207a", -0.5), _S("N207b"), _S("N207c", "10:30"), _copy("N203", "N207d")),
    _mix13("N208", "Alpha158 RSV breakouts and two calm-day strangles (three slots)",
           "N171's shape with batch A's strongest factor in place of the Camarilla pivots.",
           "N197's RSV breakouts (top / bottom 5% of 60 candles, out at the middle); " + _STRANGLES + ".",
           _copy("N197", "N208a"), _S("N208b"), _S("N208c", "10:30")),
    _mix13("N209", "Qlib rolling model and two calm-day strangles (three slots)",
           "N171's shape with the rolling model as the breakout.",
           "N203's rolling-model trades; " + _STRANGLES + ".",
           _copy("N203", "N209a"), _S("N209b"), _S("N209c", "10:30")),
    _mix13("N210", "Camarilla breakouts the Alpha158 vote agrees with, and two strangles (three slots)",
           "N171 with Qlib's ensemble as a filter: a pivot break only when the five factors lean its way.",
           "N38's Camarilla breakouts, a call only while the five-factor vote is above 0 and a put only while it is "
           "below; " + _STRANGLES + ".", _voted(_N38, "N210a"), _S("N210b"), _S("N210c", "10:30")),
    _mix13("N211", "Z-score momentum the vote agrees with, in the money, and two strangles (three slots)",
           "N210's filter on N173.",
           "N23's z-score momentum 0.5 moves in the money, only with the five-factor vote; " + _STRANGLES + ".",
           _voted(_N23, "N211a", offset=-0.5), _S("N211b"), _S("N211c", "10:30")),
    _cap("N212", "One slot: three speeds with the Alpha158 vote", _RD,
         "N149, round 9's best per slot, with the vote as a second opinion on every break.",
         "N149's rules (Keltner 2 ATR on EMA30, EMA40 and EMA20 sharing one option; calls only while the day is up), "
         "and every entry only while the five-factor vote leans its way. " + CAP_RULE, 1,
         *(KS8(f"N212{c}", e, (DAY, VOTE), (VOTE,)) for c, e in zip("abc", (30, 40, 20)))),
    _mix13("N213", "The SOTA pool: Camarilla, z-score, rolling model and two strangles (five slots)",
           "RD-Agent keeps a pool of the best factors and adds a new one only if it brings something: here every "
           "breakout that passed at real quotes plus batch A's least-correlated new one.",
           "N38's Camarilla breakouts; N23's z-score momentum 0.5 moves in the money; N203's rolling-model trades; "
           + _STRANGLES + ".", _PIV("N213a"), _ZS("N213b", -0.5), _copy("N203", "N213c"), _S("N213d"),
           _S("N213e", "10:30")),
    _mix13("N214", "Alpha158 RSV breakouts in the money and two strangles (three slots)",
           "N208 with N172's lesson: a breakout option half a move in the money is steadier.",
           "N197's RSV breakouts with the option 0.5 expected moves in the money; " + _STRANGLES + ".",
           _copy("N197", "N214a", offset=-0.5), _S("N214b"), _S("N214c", "10:30")),
    _mix13("N215", "Rolling model and RSV breakouts with two strangles (four slots)",
           "Batch A's two best new signals (daily correlation 0.50 at real quotes) beside N171's strangles.",
           "N203's rolling-model trades; N197's RSV breakouts; " + _STRANGLES + ".",
           _copy("N203", "N215a"), _copy("N197", "N215b"), _S("N215c"), _S("N215d", "10:30")),
]

# ---------------------------------------------------------------- round 14: every slot working every day (2026-12-21)
# The user: ten new strategies passing all four tests on the model and at real quotes, with more R a slot. 104 variants
# were logged (Q501-Q635). Three findings built these:
#   1. The strangles' slots sat idle on stormy sessions (VXN at or above its 60-session median), where breakouts do
#      best: a breakout now uses the slot on those days, so R a slot rises without holding more options at once.
#   2. At real call quotes the strangle's short call loses money, so only the put is sold (stop 2x the credit).
#   3. An option half a move in the money makes a breakout steadier (round 11's lesson).
# The put's price is the weak spot: realcheck.put_wing measures it and scorecard.py's put_check reruns with it.
STORM = ("storm", 60)
_R14 = "Round 14: calm-day short puts and stormy-day breakouts sharing slots"
_CALM_PUT = ("On calm sessions (VXN's prior close below its median of the previous 60 sessions), at {at}: sell the put 1.5 "
             "expected moves out of the money, buy it back at 2 x the credit or let it expire. ")


def _put(key, at="10:00", offset=1.5):
    return Strategy(key=key, name=f"calm-day short put {at}", idea="", rules="", fn=timed_entry,
                    params=dict(at=at, calm_days=60),
                    spec=_once_at(at, sell=True, offset=offset, stop=2.0, exit_time="16:00"))


def _storm(src, key, offset=0.25, gate=STORM):
    """Another strategy's signals on stormy sessions only (or behind another two-sided condition of _gate)."""
    s = src if isinstance(src, Strategy) else next(x for x in STRATEGIES if x.key == src)
    p = dict(s.params) if s.fn is sided else dict(s.params, base=s.fn)
    p.update(calls=(*p.get("calls", ()), gate), puts=(*p.get("puts", ()), gate))
    return replace(s, key=key, fn=sided, params=p, spec=replace(s.spec, offset=offset))


def _shared(key, name, idea, breakouts, slots, *members):
    """Members sharing `slots` option slots. Calm and stormy sessions never overlap, so the cap never skips a trade."""
    ats = ("10:00", "10:30", "11:00")[:sum(m.spec.sell for m in members)]
    return Strategy(key=key, name=f"{name} ({('two', 'three')[slots - 2]} slots)", source=_R14, idea=idea,
                    rules=_CALM_PUT.format(at=" and ".join(ats) if len(ats) < 3 else "10:00, 10:30 and 11:00") + breakouts,
                    fn=None, spec=Spec(offset=0.25, exit_time="15:30", max_open=slots), members=members)


_CAMS = "On the other, stormy sessions: N38's Camarilla breakouts (0.25 moves out of the money)"
_ITM = " with the option 0.5 expected moves in the money"
STRATEGIES += [
    _shared("N216", "Calm-day short puts, stormy-day Camarilla and z-score", "Sell time on quiet days, buy movement on loud "
            "ones, in the same two slots.", _CAMS + "; and N23's z-score momentum" + _ITM + ".", 2,
            _storm("N38", "N216a"), _storm("N23", "N216b", -0.5), _put("N216c"), _put("N216d", "10:30")),
    _shared("N217", "Calm-day short puts, stormy-day Camarilla, rolling model and opening range", "N216 on three slots with "
            "the two breakouts least like Camarilla.", _CAMS + "; N203's rolling model (0.25 out); and N22's 15-minute "
            "opening-range breakouts" + _ITM + ".", 3, _storm("N38", "N217a"), _storm("N203", "N217b"),
            _storm("N22", "N217c", -0.5), _put("N217d"), _put("N217e", "10:30"), _put("N217f", "11:00")),
    _shared("N218", "Calm-day short puts, stormy-day Camarilla and Keltner", "N216 with N142, one of the highest R per "
            "slot, as the second breakout.", _CAMS + "; and N142's Keltner EMA30 breakouts" + _ITM + ".", 2,
            _storm("N38", "N218a"), _storm("N142", "N218b", -0.5), _put("N218c"), _put("N218d", "10:30")),
    _shared("N219", "Calm-day short puts, stormy-day Camarilla, z-score and rolling model", "N216 on three slots with the "
            "rolling model.", _CAMS + "; N23's z-score momentum" + _ITM + "; and N203's rolling model (0.25 out).", 3,
            _storm("N38", "N219a"), _storm("N23", "N219b", -0.5), _storm("N203", "N219c"), _put("N219d"),
            _put("N219e", "10:30"), _put("N219f", "11:00")),
    _shared("N220", "Calm-day short puts, stormy-day Camarilla and stop-and-reverse", "N216 with N03, which follows the first "
            "half hour and flips when it is wrong.", _CAMS + "; and N03's stop-and-reverse" + _ITM + ".", 2,
            _storm("N38", "N220a"), _storm("N03", "N220b", -0.5), _put("N220c"), _put("N220d", "10:30")),
    _shared("N221", "Calm-day short puts, stormy-day Camarilla and rolling model", "N216 with the rolling model as the second "
            "breakout.", _CAMS + "; and N203's rolling model" + _ITM + ".", 2,
            _storm("N38", "N221a"), _storm("N203", "N221b", -0.5), _put("N221c"), _put("N221d", "10:30")),
    _shared("N222", "Calm-day short puts, stormy-day Camarilla, z-score and Keltner", "N216 on three slots with N142.",
            _CAMS + "; N23's z-score momentum and N142's Keltner EMA30 breakouts, both" + _ITM + ".", 3,
            _storm("N38", "N222a"), _storm("N23", "N222b", -0.5), _storm("N142", "N222c", -0.5), _put("N222d"),
            _put("N222e", "10:30"), _put("N222f", "11:00")),
    _shared("N223", "Calm-day short puts, stormy-day Camarilla, z-score and rolling model in the money", "N219 with the "
            "steadier in-the-money option on the rolling model.", _CAMS + "; N23's z-score momentum and N203's rolling "
            "model, both" + _ITM + ".", 3, _storm("N38", "N223a"), _storm("N23", "N223b", -0.5),
            _storm("N203", "N223c", -0.5), _put("N223d"), _put("N223e", "10:30"), _put("N223f", "11:00")),
    _shared("N224", "Camarilla every day, calm-day short puts, stormy-day rolling model", "N171 rebuilt: its breakouts, "
            "short puts for the strangles, and a breakout in an idle slot.", "Every session: N38's Camarilla breakouts "
            "(0.25 out). On stormy sessions: N203's rolling model (0.25 out).", 3,
            _PIV("N224a"), _storm("N203", "N224b"), _put("N224c"), _put("N224d", "10:30")),
    _shared("N225", "Camarilla every day, calm-day short puts, stormy-day z-score", "N224 with z-score momentum in the idle "
            "slot.", "Every session: N38's Camarilla breakouts (0.25 out). On stormy sessions: N23's z-score momentum"
            + _ITM + ".", 3, _PIV("N225a"), _storm("N23", "N225b", -0.5), _put("N225c"), _put("N225d", "10:30")),
]

# ---------------------------------------------------------------- round 15: passes before R (2026-12-21)
# Rules from the quant literature and the trading-platform libraries that no earlier round used.

def dual_thrust(d, spec, n=4, k=0.5):
    """Michael Chalek's Dual Thrust: range = max(highest high - lowest close, highest close - lowest low) of the last n
    sessions. A close above the 09:30 open + k x range is a long, below the open - k x range a short; out back through the
    open. Re-arms between the two lines."""
    H, L, Cl = (pd.Series(x[:, 0]) for x in _prior_day(d))
    top, low = H.rolling(n).max() - Cl.rolling(n).min(), Cl.rolling(n).max() - L.rolling(n).min()
    rng, O, C, J, win = np.maximum(top, low).values[:, None], d["O"][:, None], d["C"], d["J"], _win(d, spec)
    with np.errstate(invalid="ignore"):
        hi, lo = O + k * rng, O - k * rng
        return dict(long=win & (C > hi), short=win & (C < lo), inside=(J >= 0) & (C <= hi) & (C >= lo),
                    atr=_g(d, d["atr5"]), exit_long=(J >= 0) & (C < O), exit_short=(J >= 0) & (C > O))


def r_breaker(d, spec, setup=0.35, brk=0.25):
    """R-Breaker's trend side, from the previous session's high, low and close: sell setup = H + setup (C - L), buy setup
    = L - setup (H - C), and break lines brk x their distance beyond them. A close past a break line follows it; out on a
    close back through the prior close. (Its other side, fading a failed setup, added nothing here.)"""
    H, L, Cl = _prior_day(d)
    s_set, b_set = H + setup * (Cl - L), L - setup * (H - Cl)
    up, dn = s_set + brk * (s_set - b_set), b_set - brk * (s_set - b_set)
    C, J, win = d["C"], d["J"], _win(d, spec)
    with np.errstate(invalid="ignore"):
        return dict(long=win & (C > up), short=win & (C < dn), inside=(J >= 0) & (C <= up) & (C >= dn),
                    atr=_g(d, d["atr5"]), exit_long=(J >= 0) & (C < Cl), exit_short=(J >= 0) & (C > Cl))


def internal_bar_strength(d, spec, edge=0.2, at="10:00"):
    """Internal bar strength (Pagonidis 2013): (close - low) / (high - low) of the previous session. A close near its low
    (under edge) tends to be followed by a rise, near its high (over 1 - edge) by a fall; traded at `at`, once a day."""
    H, L, Cl = _prior_day(d)
    k, long, short = _slot(at), _empty(d), _empty(d)
    with np.errstate(divide="ignore", invalid="ignore"):
        ibs = ((Cl - L) / (H - L))[:, 0]
        long[:, k], short[:, k] = (d["J"][:, k] >= 0) & (ibs < edge), (d["J"][:, k] >= 0) & (ibs > 1 - edge)
    return dict(long=long, short=short, inside=_empty(d), atr=_g(d, d["atr5"]))


def cusum_events(d, spec, h=0.5):
    """Lopez de Prado's symmetric CUSUM filter (2018, ch. 2), from the 09:30 open: two running sums of 5-minute log
    returns, floored and capped at 0. When one passes h daily standard deviations (VXN), both restart and the move is an
    event: up opens a long and closes a short, down the reverse."""
    C, J = d["C"], d["J"]
    r = np.log(C / np.column_stack([d["O"], C[:, :-1]]))
    lim, up, dn = h * d["vol"] / np.sqrt(252), _empty(d), _empty(d)
    pos = neg = np.zeros(len(C))
    for k in range(E.SLOTS):
        x = np.nan_to_num(r[:, k])
        pos, neg = np.maximum(pos + x, 0), np.minimum(neg + x, 0)
        with np.errstate(invalid="ignore"):
            up[:, k], dn[:, k] = pos > lim, neg < -lim
        fired = up[:, k] | dn[:, k]
        pos, neg = np.where(fired, 0, pos), np.where(fired, 0, neg)
    win = _win(d, spec) & (J >= 0)
    return dict(long=win & up, short=win & dn, inside=_empty(d), atr=_g(d, d["atr5"]), exit_long=dn, exit_short=up)


@lru_cache(maxsize=4)
def _variance_ratio(n: int = 78, q: int = 6) -> np.ndarray:
    """Lo & MacKinlay's (1988) variance ratio on the last n M5 closes: the variance of q-candle returns over q times that
    of one-candle returns. Above 1 moves extend, below 1 they fade."""
    s = pd.Series(np.log(E.load()["c5"]))
    return (s.diff(q).rolling(n).var() / (q * s.diff().rolling(n).var())).values


# The user: rank by tests passed, not by R; ten more strategies, reusing winners and rules not used before. 76 variants
# were logged (Q640-Q719). At real put prices (realcheck.put_fit) selling puts earns next to nothing, while options bought
# half a move in the money earn the same at every price level. So these either sell no options at all (N231-N235) or keep
# a breakout on every day beside the calm-day puts (N226-N230). All ten pass recheck.py's five checks at all three price
# levels. Not kept: the same-half-hour effect (Heston, Korajczyk & Sadka 2010) lost money; a Keltner channel on
# Kaufman's KAMA and a Kalman-filter slope were weaker than what they would replace.
_R15 = "Round 15: tests passed before R"
_new = lambda key, name, fn, params=None, **spec: _m(key, name, fn, params, **{"offset": -0.5, **spec})
_DUAL = _new("DT", "Dual Thrust", dual_thrust, dict(k=0.3))
_as = lambda s, key, **spec: replace(s, key=key, spec=replace(s.spec, **spec))
_N23VR = lambda key: _storm("N23", key, -0.5, ("vr", 1.0))
_RULE = dict(
    cam="N38's Camarilla breakouts", z="N23's z-score momentum", roll="N203's rolling model", rev="N03's stop-and-reverse",
    zvr="N23's z-score momentum, only while the variance ratio of the last 78 candles (6-candle against 1-candle returns) "
        "is above 1", dual="Dual Thrust: a close beyond the 09:30 open +- 0.3 x the 4-session range, out back through the open",
    brk="R-Breaker's break lines from the previous session, out back through the prior close",
    cusum="a CUSUM filter: 5-minute returns summed since the last event pass half a daily standard deviation (VXN), out at "
          "the opposite event", ibs="internal bar strength at 10:00: a call after a close in the bottom fifth of the "
                                    "previous session's range, a put after one in the top fifth")


def _fifteen(key, name, idea, daily, storm, puts, slots, *members, source=_R15, note=""):
    """daily / storm: _RULE names with their strikes; puts: (times, moves out) of the calm-day short puts."""
    at = lambda xs: "; ".join(f"{_RULE[k]} ({'half a move in' if o < 0 else 'a quarter move out of'} the money)" for k, o in xs)
    rules = f"Every session: {at(daily)}."
    if puts:
        rules += (f" Stormy sessions (VXN's prior close at or above its 60-session median): {at(storm)}. Calm sessions: sell "
                  f"the put {puts[1]:g} expected moves out of the money at {puts[0]}, bought back at 2 x the credit or left to "
                  "expire.")
    return Strategy(key=key, name=f"{name} ({('two', 'three', 'four', 'five')[slots - 2]} slots)", source=source, idea=idea,
                    rules=rules + note, fn=None, spec=Spec(offset=0.25, exit_time="15:30", max_open=slots), members=members)


_CAM_IN = lambda key: _PIV(key, -0.5)
_N203_, _N03_ = (next(s for s in STRATEGIES if s.key == k) for k in ("N203", "N03"))
_NEAR = "10:00 and 10:30"
STRATEGIES += [
    _fifteen("N226", "Z-score with a variance ratio every day, calm-day puts, stormy-day Camarilla and rolling model",
             "One trending-market breakout every day; puts nearer the money, where real quotes are closer to the model.",
             [("zvr", -0.5)], [("cam", 0.25), ("roll", -0.5)], (_NEAR, 1.25), 3, _N23VR("N226a"), _storm("N38", "N226b"),
             _storm("N203", "N226c", -0.5), _put("N226d", offset=1.25), _put("N226e", "10:30", 1.25)),
    _fifteen("N227", "Two breakouts every day, calm-day puts, three stormy-day breakouts", "The widest mix: five slots busy "
             "on calm and stormy days alike.", [("cam", 0.25), ("zvr", -0.5)], [("roll", -0.5), ("dual", -0.5), ("rev", -0.5)],
             ("10:00, 10:30 and 11:00", 1.5), 5, _PIV("N227a"), _N23VR("N227b"), _storm("N203", "N227c", -0.5),
             _storm(_DUAL, "N227d", -0.5), _storm("N03", "N227e", -0.5), _put("N227f"), _put("N227g", "10:30"),
             _put("N227h", "11:00")),
    _fifteen("N228", "Camarilla and z-score every day, calm-day puts, stormy-day rolling model and stop-and-reverse",
             "N224's shape with every breakout in the money and a second one on every day.", [("cam", -0.5), ("zvr", -0.5)],
             [("roll", -0.5), ("rev", -0.5)], (_NEAR, 1.5), 4, _CAM_IN("N228a"), _N23VR("N228b"),
             _storm("N203", "N228c", -0.5), _storm("N03", "N228d", -0.5), _put("N228e"), _put("N228f", "10:30")),
    _fifteen("N229", "Camarilla and z-score every day, calm-day puts, stormy-day rolling model and Dual Thrust",
             "N228 with Dual Thrust on stormy days and puts nearer the money.", [("cam", -0.5), ("zvr", -0.5)],
             [("roll", -0.5), ("dual", -0.5)], (_NEAR, 1.25), 4, _CAM_IN("N229a"), _N23VR("N229b"),
             _storm("N203", "N229c", -0.5), _storm(_DUAL, "N229d", -0.5), _put("N229e", offset=1.25),
             _put("N229f", "10:30", 1.25)),
    _fifteen("N230", "Z-score and R-Breaker every day, calm-day puts, stormy-day Camarilla and rolling model",
             "The lowest drawdown: R-Breaker needs a bigger break than Camarilla, so it trades less.",
             [("zvr", -0.5), ("brk", -0.5)], [("cam", -0.5), ("roll", -0.5)], (_NEAR, 1.5), 4, _N23VR("N230a"),
             _new("N230b", "R-Breaker breaks", r_breaker), _storm("N38", "N230c", -0.5), _storm("N203", "N230d", -0.5),
             _put("N230e"), _put("N230f", "10:30")),
    _fifteen("N231", "Bought only: Camarilla, z-score, rolling model and Dual Thrust", "Four breakouts that disagree often, "
             "and no option sold.", [("cam", 0.25), ("zvr", -0.5), ("roll", -0.5), ("dual", -0.5)], [], None, 4,
             _PIV("N231a"), _N23VR("N231b"), _as(_N203_, "N231c", offset=-0.5), _as(_DUAL, "N231d")),
    _fifteen("N232", "Bought only: Camarilla and z-score", "The two best breakouts in the money, and nothing else.",
             [("cam", -0.5), ("zvr", -0.5)], [], None, 2, _CAM_IN("N232a"), _N23VR("N232b")),
    _fifteen("N233", "Bought only: Camarilla, CUSUM, stop-and-reverse and internal bar strength", "A momentum pair beside a "
             "reversal rule on the previous day's close.", [("cam", -0.5), ("cusum", -0.5), ("rev", -0.5), ("ibs", -0.5)],
             [], None, 4, _CAM_IN("N233a"), _new("N233b", "CUSUM events", cusum_events, rearm="always"),
             _as(_N03_, "N233c", offset=-0.5), _new("N233d", "internal bar strength", internal_bar_strength, rearm="once")),
    _fifteen("N234", "Bought only: Camarilla, Dual Thrust and rolling model", "Yesterday's close, today's open and a fitted "
             "model: three different anchors.", [("cam", -0.5), ("dual", -0.5), ("roll", -0.5)], [], None, 3,
             _CAM_IN("N234a"), _as(_DUAL, "N234b"), _as(_N203_, "N234c", offset=-0.5)),
    _fifteen("N235", "Bought only: R-Breaker, z-score and rolling model", "N234's idea with R-Breaker's wider lines and the "
             "variance ratio.", [("brk", -0.5), ("zvr", -0.5), ("roll", -0.5)], [], None, 3,
             _new("N235a", "R-Breaker breaks", r_breaker), _N23VR("N235b"), _as(_N203_, "N235c", offset=-0.5)),
]

# ---------------------------------------------------------------- round 16: option buying first (2026-12-22)
# Signals no earlier round used, and breakouts taken only in the afternoon.

def _held(d, spec, up, down, leave_up, leave_down):
    """Trades while a condition holds: up opens a long, down a short; re-armed once neither does; out on leave_*."""
    on, win = d["J"] >= 0, _win(d, spec)
    return dict(long=win & up, short=win & down, inside=on & ~up & ~down, atr=_g(d, d["atr5"]), exit_long=on & leave_up,
                exit_short=on & leave_down)


def _overnight(d):
    """High and low from 18:00 the evening before to 09:30, per session (column vectors); NaN under five hours of candles."""
    H, L = np.full((2, len(d["days"]), 1), np.nan)
    a, b = np.searchsorted(d["e5"], d["day0"] - 6 * 60 + 5), np.searchsorted(d["e5"], d["day0"] + 570, "right")
    for i in np.flatnonzero(b - a > 60):
        H[i], L[i] = d["h5"][a[i]:b[i]].max(), d["l5"][a[i]:b[i]].min()
    return H, L


def overnight_range(d, spec):
    """The Globex range: a close above the overnight high is a long, below the overnight low a short; out on a close back
    through the range's midpoint."""
    (H, L), C = _overnight(d), d["C"]
    with np.errstate(invalid="ignore"):
        return _held(d, spec, C > H, C < L, C < (H + L) / 2, C > (H + L) / 2)


def signed_jump(d, spec, edge=0.35, z_in=0.5):
    """Signed jump variation (Barndorff-Nielsen, Kinnebrock & Shephard 2010; Patton & Sheppard 2015) since the open: the
    squared 5-minute rises minus the squared falls, over their sum. Beyond edge, with the price more than z_in daily
    standard deviations (VXN) from the open the same way, it is followed; out when its sign turns."""
    r = np.nan_to_num(np.log(d["C"] / np.column_stack([d["O"], d["C"][:, :-1]])))
    up, down = np.cumsum(np.where(r > 0, r * r, 0), axis=1), np.cumsum(np.where(r < 0, r * r, 0), axis=1)
    x, z = (up - down) / (up + down + 1e-14), z_move(d)
    with np.errstate(invalid="ignore"):
        return _held(d, spec, (x > edge) & (z > z_in), (x < -edge) & (z < -z_in), x < 0, x > 0)


SCAN = (12, 18, 24, 36, 48, 78)


@lru_cache(maxsize=1)
def _scan() -> np.ndarray:
    """Trend scanning looking back: over the windows in SCAN, the fitted line's t-statistic with the largest size. Each t is
    divided by sqrt(window), since a longer window's t is larger for the same trend."""
    y = pd.Series(np.log(E.load()["c5"]))
    x, best = pd.Series(np.arange(len(y), dtype=float)), np.zeros(len(y))
    for n in SCAN:
        r = y.rolling(n).corr(x).values
        with np.errstate(divide="ignore", invalid="ignore"):
            t = np.nan_to_num(r * np.sqrt((n - 2) / np.maximum(1 - r * r, 1e-6)) / np.sqrt(n))
        best = np.where(np.abs(t) > np.abs(best), t, best)
    return best


def trend_scan(d, spec, t_in=2.0):
    """Lopez de Prado's trend scanning (2020) as an entry: the strongest line of the last 12 to 78 candles past t_in, with
    the move since the open the same way; out when the strongest line changes direction."""
    x, z = _g(d, _scan()), z_move(d)
    with np.errstate(invalid="ignore"):
        return _held(d, spec, (x > t_in) & (z > 0), (x < -t_in) & (z < 0), x < 0, x > 0)


def _broken(d) -> np.ndarray:
    """Levels the close is beyond, those above minus those below, of eight: the previous session's range, Camarilla H4 / L4,
    the overnight range, one daily standard deviation from the open, Dual Thrust at 0.3, the 15-minute opening range, a
    Keltner band (EMA30, 2 ATR14), and the Alpha158 vote past 0.5."""
    C, O, z, ema = d["C"], d["O"][:, None], z_move(d), pd.Series(d["c5"]).ewm(span=30, adjust=False).mean()
    H, L, P = _prior_day(d)
    h, l, c = (pd.Series(x[:, 0]).rolling(4) for x in (H, L, P))
    rng = 0.3 * np.maximum(h.max() - c.min(), c.max() - l.min()).values[:, None]
    first = np.isin(np.arange(E.SLOTS), range(3))
    ih, il = (f(np.where(first, _g(d, d[k]), fill), axis=1)[:, None] for f, k, fill in
              ((np.nanmax, "h5", -np.inf), (np.nanmin, "l5", np.inf)))
    mid, band, vote, (oh, ol) = _g(d, ema.values), 2 * _g(d, d["atr5"]), _g(d, _vote()), _overnight(d)
    pairs = ((H, L), (P + 0.55 * (H - L), P - 0.55 * (H - L)), (oh, ol), (O + rng, O - rng), (ih, il), (mid + band, mid - band))
    with np.errstate(invalid="ignore"):
        n = sum((C > hi).astype(int) - (C < lo) for hi, lo in pairs)
        return n + (z > 1) - (z < -1) + (vote > 0.5) - (vote < -0.5)


def consensus(d, spec, need=6, leave=1):
    """Breakout rules voting: at least `need` of _broken's eight levels broken one way is followed; out when no more than
    `leave` are left."""
    n = _broken(d).astype(int)
    return _held(d, spec, n >= need, n <= -need, n <= leave, n >= -leave)


# The user: ten more that pass the video's four tests, high R, at least five of them in the top 5, buying calls and puts
# where possible. 93 variants were logged (Q720-Q812). What the search found:
#   1. Of 13 signals tried on their own (half a move in the money, real call and put quotes), signed jumps (+227R),
#      six-of-eight consensus (+213R) and the overnight range (+207R) made money every year. Trend scanning did well too.
#   2. Most breakouts earned 1.3 to 2.8 times as much a trade from 13:00 as from 10:00 to 11:00, so afternoon-only
#      copies were tried; Camarilla's (Sharpe 2.2 on one slot) moves little with the morning signals.
#   3. Morning and afternoon signals sharing slots raise R a slot without more options open at once.
# Not kept: a lunch-range breakout, directional change, a three-speed CTA trend, analogue days (nearest neighbours) and a
# swing-high break were weaker; five-session highs and the intraday tug of war made next to nothing; stopping for the day
# after a loss would have cost R, because re-entries are among the better trades. The first N243 (Q801: z-score, Dual
# Thrust, afternoon Camarilla and the overnight range, +254R) failed the walk-forward at 45% and was replaced by Q761.
_R16 = "Round 16: option buying first, morning and afternoon"
_CAP = (" The slots are shared: a signal that finds them all taken is skipped, and its rule waits until that skipped trade "
        "would have closed.")
_late = lambda s, key: _as(s, key, window_start="13:00")
_JUMP, _LEV, _NIGHT, _TREND = (_new("x", n, f) for n, f in (("signed jump variation", signed_jump), ("consensus of levels",
                               consensus), ("overnight range", overnight_range), ("trend scanning", trend_scan)))
_PM = ", entries from 13:00 only"
_RULE.update(
    jump="signed jump variation: since the open, the squared 5-minute rises minus the squared falls, over their sum, pass 0.35 "
         "with the price half a daily standard deviation (VXN) the same way, out when the sign turns",
    lev="consensus: six of eight levels broken one way (the previous session's range, Camarilla, the overnight range, one daily "
        "standard deviation from the open, Dual Thrust, the 15-minute opening range, a Keltner band, the Alpha158 vote), out "
        "when at most one is left",
    night="the overnight range (18:00 to 09:30): a close outside it, out back through its midpoint",
    trend="trend scanning: the strongest fitted line of the last 12 to 78 candles has a t-statistic over 2 x the square root of "
          "its length, with the move since the open the same way, out when the strongest line changes direction")
_RULE.update({f"{k}_pm": _RULE[k] + _PM for k in ("cam", "dual", "night", "lev", "trend")})


def _sixteen(key, name, idea, daily, storm, slots, *members):
    """_fifteen with slots shared by more members than there are; storm: also sell the two calm-day puts, 1.25 moves out."""
    puts = (_put(f"{key}p"), _put(f"{key}q", "10:30")) if storm else ()
    return _fifteen(key, name, idea, daily, storm, (_NEAR, 1.25) if storm else None, slots, *members,
                    *(_as(m, m.key, offset=1.25) for m in puts), source=_R16, note=_CAP if len(members) > slots or puts else "")


_IN = lambda *ks: [(k, -0.5) for k in ks]
STRATEGIES += [
    _sixteen("N236", "Z-score and afternoon Camarilla, calm-day puts, three stormy-day breakouts", "One breakout for the "
             "morning, one for the afternoon; on stormy days three more compete for the puts' slots.", _IN("zvr", "cam_pm"),
             _IN("jump", "roll", "dual"), 3, _N23VR("N236a"), _late(_CAM_IN("x"), "N236b"), _storm(_JUMP, "N236c", -0.5),
             _storm("N203", "N236d", -0.5), _storm(_DUAL, "N236e", -0.5)),
    _sixteen("N237", "Z-score and afternoon Camarilla, calm-day puts, stormy-day stop-and-reverse and rolling model", "N236 "
             "with N03, whose re-entries are its best trades.", _IN("zvr", "cam_pm"), _IN("rev", "roll"), 3,
             _N23VR("N237a"), _late(_CAM_IN("x"), "N237b"), _storm("N03", "N237c", -0.5), _storm("N203", "N237d", -0.5)),
    _sixteen("N238", "Z-score and afternoon Camarilla, calm-day puts, stormy-day signed jumps and consensus", "N236 with the "
             "two best new signals on stormy days.", _IN("zvr", "cam_pm"), _IN("jump", "lev"), 3,
             _N23VR("N238a"), _late(_CAM_IN("x"), "N238b"), _storm(_JUMP, "N238c", -0.5), _storm(_LEV, "N238d", -0.5)),
    _sixteen("N239", "Signed jumps and afternoon Camarilla, calm-day puts, stormy-day rolling model and Dual Thrust", "N236 "
             "with signed jumps every day instead of the z-score.", _IN("jump", "cam_pm"), _IN("roll", "dual"), 3,
             _as(_JUMP, "N239a"), _late(_CAM_IN("x"), "N239b"), _storm("N203", "N239c", -0.5), _storm(_DUAL, "N239d", -0.5)),
    _sixteen("N240", "Z-score, afternoon Camarilla and Dual Thrust, calm-day puts, stormy-day signed jumps and rolling model",
             "The steadiest of the five: a fourth slot and a second afternoon breakout.", _IN("zvr", "cam_pm", "dual_pm"),
             _IN("jump", "roll"), 4, _N23VR("N240a"), _late(_CAM_IN("x"), "N240b"), _late(_DUAL, "N240c"),
             _storm(_JUMP, "N240d", -0.5), _storm("N203", "N240e", -0.5)),
    _sixteen("N241", "Bought only: z-score, signed jumps, afternoon Camarilla and overnight range", "Two morning signals and two "
             "afternoon ones, three open at most.", _IN("zvr", "jump", "cam_pm", "night_pm"), [], 3, _N23VR("N241a"),
             _as(_JUMP, "N241b"), _late(_CAM_IN("x"), "N241c"), _late(_NIGHT, "N241d")),
    _sixteen("N242", "Bought only: z-score, signed jumps, afternoon Camarilla and trend scanning", "N241 with a trend measure "
             "that needs no price level.", _IN("zvr", "jump", "cam_pm", "trend_pm"), [], 3, _N23VR("N242a"),
             _as(_JUMP, "N242b"), _late(_CAM_IN("x"), "N242c"), _late(_TREND, "N242d")),
    _sixteen("N243", "Bought only: z-score, signed jumps and afternoon Camarilla", "The core of N241, N242 and N244 with a slot "
             "for each signal: less R, smaller drawdowns.", _IN("zvr", "jump", "cam_pm"), [], 3, _N23VR("N243a"),
             _as(_JUMP, "N243b"), _late(_CAM_IN("x"), "N243c")),
    _sixteen("N244", "Bought only: z-score, signed jumps, afternoon consensus and Camarilla", "The consensus only acts when most "
             "breakouts agree, which keeps bad days smaller.", _IN("zvr", "jump", "lev_pm", "cam_pm"), [], 3,
             _N23VR("N244a"), _as(_JUMP, "N244b"), _late(_LEV, "N244c"), _late(_CAM_IN("x"), "N244d")),
    _sixteen("N245", "Bought only: z-score, afternoon Camarilla, Dual Thrust and rolling model", "The buy-only mix least like "
             "the other four, with the fitted model in it.", _IN("zvr", "cam_pm", "dual", "roll"), [], 3, _N23VR("N245a"),
             _late(_CAM_IN("x"), "N245b"), _as(_DUAL, "N245c"), _as(_N203_, "N245d", offset=-0.5)),
]

# ---------------------------------------------------------------- round 17: better buying (2026-12-24)
# Signals no earlier round used: a faster signed variation, market-profile acceptance, and meta-labelling.

def fresh_variation(d, spec, half=6, edge=0.4, z_in=0.5):
    """signed_jump on recent candles: the squared 5-minute rises and falls since the open, each weighted with a half-life
    of `half` candles. Follow a balance beyond edge when the move from the open exceeds z_in standard deviations
    for the elapsed session (VXN) in the same direction. Exit back through the open."""
    r = np.nan_to_num(np.log(d["C"] / np.column_stack([d["O"], d["C"][:, :-1]])))
    ew = lambda a: pd.DataFrame(a).T.ewm(halflife=half, adjust=False).mean().T.values
    up, down = ew(np.where(r > 0, r * r, 0)), ew(np.where(r < 0, r * r, 0))
    x, z = (up - down) / (up + down + 1e-14), z_move(d)
    with np.errstate(invalid="ignore"):
        return _held(d, spec, (x > edge) & (z > z_in), (x < -edge) & (z < -z_in), z < 0, z > 0)


def acceptance(d, spec, share=0.85, z_in=0.5):
    """Acceptance (Market Profile): at least `share` of today's 5-minute closes above both the 09:30 open and the prior
    close, with the price more than z_in daily standard deviations (VXN) above the open, is a long; the mirror a short; out
    on a close back past the farther of the two."""
    C, hi, lo = d["C"], np.fmax(d["O"], d["P"])[:, None], np.fmin(d["O"], d["P"])[:, None]
    n, z = np.arange(1, E.SLOTS + 1), z_move(d)
    with np.errstate(invalid="ignore"):
        up, down = np.cumsum(C > hi, axis=1) / n, np.cumsum(C < lo, axis=1) / n
        return _held(d, spec, (up > share) & (z > z_in), (down > share) & (z < -z_in), C < hi, C > lo)


def _state(d) -> tuple[np.ndarray, np.ndarray]:
    """What meta_label's model sees at each close: nine measures with a direction, and five without one."""
    (H, L, P), C, O, k = _prior_day(d), d["C"], d["O"][:, None], SLOT_MIN - 570
    unit, v, z = d["vol"][:, None] / np.sqrt(252), pd.Series(d["vol"]), z_move(d)
    before = np.column_stack([np.repeat(O, 24, axis=1), C])

    def recent(n):  # the last n candles' move over the move VXN priced for them
        gone = d["tau"][np.maximum(k - 5 * n, 0)] - d["tau"][k]
        return np.log(C / before[:, 24 - n:24 - n + E.SLOTS]) / (d["vol"][:, None] * np.sqrt(gone))
    with np.errstate(divide="ignore", invalid="ignore"):
        way = [z, recent(6), recent(12), recent(24), np.log(O / P) / unit, np.log(C / P) / unit, np.log(C / H) / unit,
               np.log(C / L) / unit, _g(d, _vote())]
        how = [np.log(np.maximum(d["rv_q"][:, k], 1e-3)), _g(d, _variance_ratio()), session_er(d),
               (v / v.rolling(60).median().shift(1)).values[:, None], k / 390.0]
    return tuple(np.stack([np.clip(np.broadcast_to(x, C.shape), -5, 5) for x in xs], -1) for xs in (way, how))


def meta_label(d, spec, on="z-score", level=0.7, train=504, lam=0.3, p_in=0.05):
    """Lopez de Prado's meta-labelling (2018, ch. 3): a breakout rule says which way, and a model says whether to act. The
    rule is the z-score past `level` or Camarilla's lines at `level` x the range. A ridge regression, refitted at each
    month's first session on that rule's own signals (10:00-15:00) of the `train` sessions before it, predicts how far
    QQQ goes on to 15:30, in the move VXN prices for the time left; the signal is taken when it predicts over p_in."""
    day = replace(spec, window_start="09:35", window_end="15:59")
    s = (zscore_momentum(d, day, every=5, z_in=level, first="09:35", last="15:55") if on == "z-score"
         else pivots(d, day, kind="camarilla", width=level))
    side, (way, how) = s["long"].astype(int) - s["short"], _state(d)
    X = np.concatenate([way * side[..., None], how], -1)
    left = np.sqrt(np.maximum(d["tau"][SLOT_MIN - 570] - d["tau"][360], 1e-9))
    with np.errstate(invalid="ignore"):
        y = np.clip(side * np.log(d["C"][:, [_slot("15:30")]] / d["C"]) / (d["vol"][:, None] * left), -3, 3)
    use = (side != 0) & np.isfinite(X).all(-1) & np.isfinite(y) & (SLOT_MIN >= 600) & (SLOT_MIN <= 900)
    month = np.asarray(d["days"].to_period("M").astype(str))
    starts, ok = np.flatnonzero(np.r_[True, month[1:] != month[:-1]]), _empty(d)
    for a, b in zip(starts, np.r_[starts[1:], len(month)]):
        past = slice(max(a - train, 0), a)
        A, t = X[past][use[past]], y[past][use[past]]
        if a < 240 or len(t) < 300:  # a year of sessions first
            continue
        mu, sd = A.mean(0), A.std(0) + 1e-9
        Z = (A - mu) / sd
        w = np.linalg.solve(Z.T @ Z + lam * len(Z) * np.eye(Z.shape[1]), Z.T @ (t - t.mean()))
        ok[a:b] = ((np.nan_to_num(X[a:b]) - mu) / sd) @ w + t.mean() > p_in
    win = _win(d, spec)
    return dict(s, long=s["long"] & ok & win, short=s["short"] & ok & win)


# The user: ten more strategies built from the winners and survivors that pass the video's four tests, buying options before
# selling them, until one enters the top 5. 105 variants were logged (Q813-Q917). What the search found:
#   1. Fresh variation is the best single buying signal so far (+282R at real call and put prices; signed jumps, its
#      whole-session parent, +227R). Two speeds of the z-score, the session Aroon and range growth did well too, but move
#      with it.
#   2. The z-score, afternoon Camarilla and afternoon fresh variation are the best three to share slots, sold puts or not.
#   3. One calm-day put instead of two makes more at real put prices but fails this repository's own Sharpe bar on the model.
# Not kept: signals only on sessions already moving more than VXN priced, a TWAP band, a weekly anchor, a ridge on random
# Fourier features (Kelly, Malamud & Zhou 2024), the variance ratio on signals other than the z-score, and later exits.
_R17 = "Round 17: better buying, from the winners and survivors"
_FRESH, _ACCEPT = _new("x", "fresh variation", fresh_variation), _new("x", "acceptance", acceptance)
_META = lambda key, on="z-score", level=0.7: _new(key, f"meta-labelled {on}", meta_label, dict(on=on, level=level))
_RULE.update(
    fresh="fresh variation: the squared 5-minute rises minus the squared falls since the open, weighted with a 30-minute "
          "half-life, over their sum, pass 0.4 with the move from the open over half a standard deviation for the elapsed "
          "session (VXN) in the same direction, out back through the open",
    accept="acceptance: at least 85% of today's 5-minute closes beyond both the 09:30 open and the prior close, with the price "
           "half a daily standard deviation (VXN) the same way, out on a close back past the farther of the two",
    metaz="the z-score past 0.7, taken only when a ridge regression on that rule's own signals of the last 504 sessions, "
          "refitted monthly, expects the move to go on (meta-labelling), out back through the open",
    metac="Camarilla breakouts, taken only when a ridge regression on that rule's own signals of the last 504 sessions, "
          "refitted monthly, expects the move to go on (meta-labelling)")
_RULE.update({f"{k}_pm": _RULE[k] + _PM for k in ("fresh", "accept", "metac")})
_seventeen = lambda *a: replace(_sixteen(*a), source=_R17)
STRATEGIES += [
    _seventeen("N246", "Z-score, afternoon Camarilla and fresh variation, calm-day puts, stormy-day acceptance and rolling "
               "model", "N236 with a third buying signal every day and two steadier ones on stormy days.",
               _IN("zvr", "cam_pm", "fresh_pm"), _IN("accept", "roll"), 3, _N23VR("N246a"), _late(_CAM_IN("x"), "N246b"),
               _late(_FRESH, "N246c"), _storm(_ACCEPT, "N246d", -0.5), _storm("N203", "N246e", -0.5)),
    _seventeen("N247", "Z-score, afternoon Camarilla and acceptance, calm-day puts, stormy-day fresh variation and rolling "
               "model", "N246 with acceptance and fresh variation changing places.", _IN("zvr", "cam_pm", "accept_pm"),
               _IN("fresh", "roll"), 3, _N23VR("N247a"), _late(_CAM_IN("x"), "N247b"), _late(_ACCEPT, "N247c"),
               _storm(_FRESH, "N247d", -0.5), _storm("N203", "N247e", -0.5)),
    _seventeen("N248", "Z-score, afternoon Camarilla and fresh variation, calm-day puts, stormy-day rolling model",
               "N246 without acceptance: fewer trades and the highest Sharpe ratio on the model.", _IN("zvr", "cam_pm", "fresh_pm"),
               _IN("roll"), 3, _N23VR("N248a"), _late(_CAM_IN("x"), "N248b"), _late(_FRESH, "N248c"),
               _storm("N203", "N248d", -0.5)),
    _seventeen("N249", "Z-score, afternoon Camarilla and fresh variation, calm-day puts, stormy-day signed jumps and rolling "
               "model", "A fourth slot for buying: the smallest share of sold options of the five.",
               _IN("zvr", "cam_pm", "fresh_pm"), _IN("jump", "roll"), 4, _N23VR("N249a"), _late(_CAM_IN("x"), "N249b"),
               _late(_FRESH, "N249c"), _storm(_JUMP, "N249d", -0.5), _storm("N203", "N249e", -0.5)),
    _seventeen("N250", "Meta-labelled z-score and afternoon Camarilla, calm-day puts, stormy-day stop-and-reverse and rolling "
               "model", "N237 with a model choosing among the z-score's signals instead of the variance ratio.",
               _IN("metaz", "cam_pm"), _IN("rev", "roll"), 3, _META("N250a"), _late(_CAM_IN("x"), "N250b"),
               _storm("N03", "N250c", -0.5), _storm("N203", "N250d", -0.5)),
    _seventeen("N251", "Bought only: z-score, afternoon Camarilla and fresh variation", "The three best together on two slots.",
               _IN("zvr", "cam_pm", "fresh_pm"), [], 2, _N23VR("N251a"), _late(_CAM_IN("x"), "N251b"),
               _late(_FRESH, "N251c")),
    _seventeen("N252", "Bought only: z-score, signed jumps, afternoon Camarilla and fresh variation", "N241 with fresh "
               "variation instead of the overnight range.", _IN("zvr", "jump", "cam_pm", "fresh_pm"), [], 3,
               _N23VR("N252a"), _as(_JUMP, "N252b"), _late(_CAM_IN("x"), "N252c"), _late(_FRESH, "N252d")),
    _seventeen("N253", "Bought only: fresh variation, z-score, afternoon Camarilla and Dual Thrust", "N245 with fresh "
               "variation all day instead of the fitted model.", _IN("fresh", "zvr", "cam_pm", "dual_pm"), [], 3,
               _as(_FRESH, "N253a"), _N23VR("N253b"), _late(_CAM_IN("x"), "N253c"), _late(_DUAL, "N253d")),
    _seventeen("N254", "Bought only: z-score, acceptance and afternoon Camarilla", "N251 with acceptance all day.",
               _IN("zvr", "accept", "cam_pm"), [], 2, _N23VR("N254a"), _as(_ACCEPT, "N254b"), _late(_CAM_IN("x"), "N254c")),
    _seventeen("N255", "Bought only: fresh variation, z-score, afternoon acceptance, meta-labelled Camarilla and overnight range",
               "The widest buy-only mix: five rules on four slots.",
               _IN("fresh", "zvr", "accept_pm", "metac_pm", "night_pm"), [], 4, _as(_FRESH, "N255a"), _N23VR("N255b"),
               _late(_ACCEPT, "N255c"), _late(_META("x", "Camarilla", 1.1), "N255d"), _late(_NIGHT, "N255e")),
]

# ---------------------------------------------------------------- round 18: no z-score, no Camarilla (2026-12-24)
# Every rule here measures "away from the open" in noise areas, not in standard deviations, and none reads a Camarilla line.

def _away(d, k=0.5):
    """Closes more than k noise areas above and below the 09:30 open; a noise area is the mean |move since the open| at that
    clock time over the last 14 sessions (Zarattini, Aziz & Barbon 2024)."""
    m, O, C = _noise(14) * k, d["O"][:, None], d["C"]
    with np.errstate(invalid="ignore"):
        return C > O * (1 + m), C < O * (1 - m)


def _m5_returns(d) -> np.ndarray:
    return np.nan_to_num(np.log(d["C"] / np.column_stack([d["O"], d["C"][:, :-1]])))


def _fading(a: np.ndarray, half: float) -> np.ndarray:
    """Each session's running mean of a, weighted with a half-life of `half` candles."""
    return pd.DataFrame(a.astype(float)).T.ewm(halflife=half, adjust=False).mean().T.values


def _so_far(d) -> tuple[np.ndarray, np.ndarray]:
    """The session's high and low up to each candle."""
    return np.fmax.accumulate(_g(d, d["h5"]), axis=1), np.fmin.accumulate(_g(d, d["l5"]), axis=1)


def noise_variation(d, spec, half=6, edge=0.4, k=0.5):
    """fresh_variation without its z-score: the squared 5-minute rises minus the squared falls since the open, weighted with
    a half-life of `half` candles, over their sum. Beyond edge, with the price k noise areas from the open the same way, it is
    followed; out when the price is back through the open."""
    r, (up, down), C, O = _m5_returns(d), _away(d, k), d["C"], d["O"][:, None]
    a, b = _fading(np.where(r > 0, r * r, 0), half), _fading(np.where(r < 0, r * r, 0), half)
    x = (a - b) / (a + b + 1e-14)
    with np.errstate(invalid="ignore"):
        return _held(d, spec, (x > edge) & up, (x < -edge) & down, C < O, C > O)


def hawkes_jumps(d, spec, half=6, edge=0.5, k=0.5, look=20):
    """A Hawkes process' two intensities: a 5-minute move larger than its clock slot's median |move| of the last `look`
    sessions is a jump, and the count of up and of down jumps decays with a half-life of `half` candles. When one side leads
    by edge of their sum and the price is k noise areas from the open the same way, it is followed; out through the open."""
    r, (up, down), C, O = _m5_returns(d), _away(d, k), d["C"], d["O"][:, None]
    usual = pd.DataFrame(np.abs(r)).rolling(look).median().shift(1).values
    with np.errstate(invalid="ignore"):
        a, b = _fading(r > usual, half), _fading(r < -usual, half)
        x = (a - b) / (a + b + 1e-9)
        return _held(d, spec, (x > edge) & up, (x < -edge) & down, C < O, C > O)


def crabel_stretch(d, spec, n=10, k=2.0):
    """Crabel's stretch (1990): the n-session mean of the smaller of high - open and open - low, as a share of the open. A
    close k stretches above the open is a long, below it a short; out back through the open."""
    (H, L), C, O = _so_far(d), d["C"], d["O"][:, None]
    x = np.minimum(H[:, -1] - d["O"], d["O"] - L[:, -1]) / d["O"]
    s = k * pd.Series(x).rolling(n).mean().shift(1).values[:, None]
    with np.errstate(invalid="ignore"):
        return _held(d, spec, C > O * (1 + s), C < O * (1 - s), C < O, C > O)


def value_area(d, spec, share=0.7, bins=40):
    """Market Profile's value area: the band of prices around yesterday's busiest one that holds `share` of its 5-minute
    closes, grown one of `bins` steps at a time towards the busier side. A close above it is a long, below it a short; out on
    a close back through its middle."""
    C, hi, lo = d["C"], *np.full((2, len(d["C"]), 1), np.nan)
    for i in range(1, len(C)):
        x = C[i - 1][np.isfinite(C[i - 1])]
        if len(x) < 60:
            continue
        n, edges = np.histogram(x, bins=bins)
        a = b = int(n.argmax())
        got = n[a]
        while got < share * len(x):
            up, down = n[b + 1] if b + 1 < bins else -1, n[a - 1] if a else -1
            a, b, got = (a, b + 1, got + up) if up >= down else (a - 1, b, got + down)
        hi[i], lo[i] = edges[b + 1], edges[a]
    with np.errstate(invalid="ignore"):
        return _held(d, spec, C > hi, C < lo, C < (hi + lo) / 2, C > (hi + lo) / 2)


def noise_acceptance(d, spec, share=0.85, k=0.5):
    """acceptance without its z-score: at least `share` of today's 5-minute closes beyond both the 09:30 open and the prior
    close, with the price k noise areas from the open the same way; out back past the farther of the two."""
    C, hi, lo, (up, down) = d["C"], np.fmax(d["O"], d["P"])[:, None], np.fmin(d["O"], d["P"])[:, None], _away(d, k)
    n = np.arange(1, E.SLOTS + 1)
    with np.errstate(invalid="ignore"):
        a, b = np.cumsum(C > hi, axis=1) / n, np.cumsum(C < lo, axis=1) / n
        return _held(d, spec, (a > share) & up, (b > share) & down, C < hi, C > lo)


# The user: ten more from published quant and options ideas, none of them using a z-score or Camarilla, with at least one in
# the top 5. 144 variants were logged (Q918-Q1061). What the search found:
#   1. Fresh variation loses nothing without its z-score: half a noise area from the open does the same job (+290R).
#   2. The seven breakouts checked earned two to four times as much a trade in the least choppy quarter of candles. Taking entries
#      only under Dreiss' own trending line for his Choppiness Index, 38.2, raised the Sharpe ratio of seven of eight signals.
#   3. Crabel's stretch, a Hawkes jump count and yesterday's value area are good breakouts that no earlier round used.
# R-Breaker made the best mixes (up to +250R) but was left out: it also draws its lines from yesterday's high, low and close,
# and its afternoon trades move with Camarilla's (daily correlation 0.76).
# Not kept: Vortex, Ehlers' super smoother, Shiryaev-Roberts drift detection, the session Aroon, a range extension, the
# efficiency ratio, the signature's Levy area, a TWAP trail, ADX, the 20-session trend, a z-free consensus and ridge models.
_R18 = "Round 18: no z-score and no Camarilla"
_TREND38, _WITH_GAP = ("chop", 38.2), ("gap", 0)
_VARY, _HAWK, _STRETCH, _VALUE, _STAY = (_new("x", n, f) for n, f in (
    ("signed variation beyond the noise area", noise_variation), ("Hawkes jumps", hawkes_jumps),
    ("Crabel stretch", crabel_stretch), ("value area", value_area), ("acceptance beyond the noise area", noise_acceptance)))
_KELT = _as(next(s for s in STRATEGIES if s.key == "N115"), "x", offset=-0.5)
_T38 = lambda s, key="x": _storm(s, key, -0.5, _TREND38)
_TR = ", only while the Choppiness Index of the last 14 candles is under 38.2"
_RULE.update(
    vary="signed variation: the squared 5-minute rises minus the squared falls since the open, weighted with a 30-minute "
         "half-life, over their sum, pass 0.4 with the price half a noise area (the mean move since the open at that time over "
         "14 sessions) the same way, out back through the open",
    hawk="Hawkes jumps: 5-minute moves over their usual size count as jumps that fade with a 30-minute half-life; one side leads "
         "by half of their sum with the price half a noise area the same way, out back through the open",
    stretch="Crabel's stretch: a close beyond the 09:30 open +- twice the 10-session mean of the smaller of high - open and "
            "open - low, out back through the open",
    value="the value area: a close outside the prices that held 70% of yesterday's 5-minute closes, out back through its middle",
    stay="acceptance: at least 85% of today's 5-minute closes beyond both the 09:30 open and the prior close, with the price "
         "half a noise area the same way, out on a close back past the farther of the two",
    kelt="a Keltner channel: a close beyond EMA30 +- 2 x ATR14, out back through the EMA30")
_RULE.update({f"{k}_38": _RULE[k] + _TR for k in ("vary", "hawk", "stretch", "value", "stay", "kelt", "night")})
_RULE.update({f"{k}_pm": _RULE[k] + _PM for k in ("vary", "stretch", "value_38", "kelt_38")})
_RULE["vary_38_gap"] = _RULE["vary_38"] + " and only the way of the overnight gap"
_eighteen = lambda *a: replace(_sixteen(*a), source=_R18)
STRATEGIES += [
    _eighteen("N256", "Signed variation, afternoon stretch, value area and Keltner, calm-day puts, stormy-day Hawkes jumps",
              "N257 with a fourth buying signal sharing the slots.", _IN("vary_38", "stretch_pm", "value_38_pm", "kelt_38_pm"),
              _IN("hawk_38"), 3, _T38(_VARY, "N256a"), _late(_STRETCH, "N256b"), _late(_T38(_VALUE), "N256c"),
              _late(_T38(_KELT), "N256d"), _storm(_T38(_HAWK), "N256e", -0.5)),
    _eighteen("N257", "Signed variation, afternoon stretch and value area, calm-day puts, stormy-day Hawkes jumps",
              "Three anchors that differ: today's candles, today's open and yesterday's busiest prices.",
              _IN("vary_38", "stretch_pm", "value_38_pm"), _IN("hawk_38"), 3, _T38(_VARY, "N257a"), _late(_STRETCH, "N257b"),
              _late(_T38(_VALUE), "N257c"), _storm(_T38(_HAWK), "N257d", -0.5)),
    _eighteen("N258", "Signed variation twice and afternoon value area, calm-day puts, stormy-day stretch",
              "N257 with the stretch moved to stormy days and signed variation again in the afternoon.",
              _IN("vary_38", "vary_pm", "value_38_pm"), _IN("stretch_38"), 3, _T38(_VARY, "N258a"), _late(_VARY, "N258b"),
              _late(_T38(_VALUE), "N258c"), _storm(_T38(_STRETCH), "N258d", -0.5)),
    _eighteen("N259", "Hawkes jumps, afternoon stretch and value area, calm-day puts, stormy-day signed variation",
              "N257 with its two morning signals changing places.", _IN("hawk_38", "stretch_pm", "value_38_pm"), _IN("vary_38"),
              3, _T38(_HAWK, "N259a"), _late(_STRETCH, "N259b"), _late(_T38(_VALUE), "N259c"),
              _storm(_T38(_VARY), "N259d", -0.5)),
    _eighteen("N260", "Signed variation twice, calm-day puts, stormy-day overnight range", "The simplest: one signal, and one "
              "more on stormy days.", _IN("vary_38", "vary_pm"), _IN("night_38"), 3, _T38(_VARY, "N260a"),
              _late(_VARY, "N260b"), _storm(_T38(_NIGHT), "N260c", -0.5)),
    _eighteen("N261", "Stretch, afternoon signed variation and value area, calm-day puts, stormy-day Hawkes jumps",
              "N257 with the stretch in the morning and signed variation in the afternoon.",
              _IN("stretch_38", "vary_pm", "value_38_pm"), _IN("hawk_38"), 3, _T38(_STRETCH, "N261a"), _late(_VARY, "N261b"),
              _late(_T38(_VALUE), "N261c"), _storm(_T38(_HAWK), "N261d", -0.5)),
    _eighteen("N262", "Bought only: signed variation, afternoon stretch and value area", "N257's buying side alone.",
              _IN("vary_38", "stretch_pm", "value_38_pm"), [], 2, _T38(_VARY, "N262a"), _late(_STRETCH, "N262b"),
              _late(_T38(_VALUE), "N262c")),
    _eighteen("N263", "Bought only: signed variation, overnight range, afternoon stretch and Keltner", "Two signals from the "
              "morning on and two for the afternoon.", _IN("vary_38", "night_38", "stretch_pm", "kelt_38_pm"), [], 3,
              _T38(_VARY, "N263a"), _T38(_NIGHT, "N263b"), _late(_STRETCH, "N263c"), _late(_T38(_KELT), "N263d")),
    _eighteen("N264", "Bought only: signed variation, acceptance, afternoon stretch and value area", "N262 with acceptance and "
              "a third slot: smaller drawdowns.", _IN("vary_38", "stay_38", "stretch_pm", "value_38_pm"), [], 3,
              _T38(_VARY, "N264a"), _T38(_STAY, "N264b"), _late(_STRETCH, "N264c"), _late(_T38(_VALUE), "N264d")),
    _eighteen("N265", "Bought only: signed variation with the gap, acceptance, stop-and-reverse and afternoon stretch",
              "The mix with the highest Sharpe ratio of the four.", _IN("vary_38_gap", "stay_38", "rev", "stretch_pm"), [], 3,
              _storm(_T38(_VARY), "N265a", -0.5, _WITH_GAP), _T38(_STAY, "N265b"), _as(_N03_, "N265c", offset=-0.5),
              _late(_STRETCH, "N265d")),
]

# ---------------------------------------------------------------- round 19: a checklist, buying only (2026-12-25)

def gap_go(d, spec, gap=0.2):
    """Gap and go: the session opened more than gap x the previous range away from the prior close, half of that gap is still
    open, and a close is beyond the first 15 minutes the gap's way. Out once half the gap is filled."""
    (H, L, P), (hi, lo), C, O = _prior_day(d), _so_far(d), d["C"], d["O"][:, None]
    half = (O + P) / 2
    with np.errstate(invalid="ignore"):
        up, down = O - P > gap * (H - L), P - O > gap * (H - L)
        return _held(d, spec, up & (C > hi[:, [2]]) & (C > half), down & (C < lo[:, [2]]) & (C < half), C < half, C > half)


# The user: at least ten more, until one is in the top 5, none selling an option to open, none with a z-score or Camarilla.
# 63 variants were logged (Q1062-Q1124). What the search found:
#   1. Four things at entry decide what a breakout earns: a trending tape, the overnight gap, the 20-session trend, and a
#      session no more volatile so far than VXN priced. With none or one of them the ten signals averaged about nothing, with
#      all four +0.2R to +0.6R a trade. So the checklist (_gate "checks") buys only when enough of them hold.
#   2. Requiring three of four makes a signal steadier but trades half as often, so it works best as a second signal beside a
#      trending-tape one: the two overlap when most conditions agree, and that is when a second slot pays.
# N267, N268 and N270 entered the top 5. N266 and N269 are not ranked: on the model 5.3% and 5.2% of whole-day shuffles fall past
# 15%, over the 5% allowed (the scan, on a tenth of the shuffles, had passed them).
# Not kept: buying the dip of a trend day at the session's average price, the last half hour's push, fading a failed break of
# yesterday's or the overnight range, and a tight first hour. The checklist did not help the value area.
_R19 = "Round 19: a checklist before buying"
_CHECKS = lambda need: ("checks", (need, 38.2, 20, 1.0))
_GAP = _new("x", "gap and go", gap_go)
_ask = lambda s, need, key="x": _storm(s, key, -0.5, _CHECKS(need))
_LIST = (", only while at least {} of four things favour the trade: the Choppiness Index of the last 14 candles is under 38.2, the "
         "session opened with a gap its way, the prior close is on its side of the 20-session mean, and the session has been no more "
         "volatile so far than VXN priced")
_RULE["gap"] = ("gap and go: the session opened over a fifth of yesterday's range away from the prior close, and a close is beyond "
                "the first 15 minutes the gap's way, out once half the gap is filled")
_RULE.update({f"{k}_ask{n}": _RULE[k] + _LIST.format(w) for k in ("vary", "stretch", "stay", "rev", "gap") for n, w in ((2, "two"), (3, "three"))})
_nineteen = lambda *a: replace(_sixteen(*a), source=_R19)
_REV3 = lambda key: _ask(_N03_, 3, key)
STRATEGIES += [
    _nineteen("N266", "Signed variation, checklist stretch and afternoon stretch", "One signal for a trending tape, one for a day "
              "with most things in its favour, one for the afternoon.", _IN("vary_38", "stretch_ask3", "stretch_pm"), [], 2,
              _T38(_VARY, "N266a"), _ask(_STRETCH, 3, "N266b"), _late(_STRETCH, "N266c")),
    _nineteen("N267", "Hawkes jumps, checklist stretch and afternoon signed variation", "N266 with the other two of the best three "
              "signals.", _IN("hawk_38", "stretch_ask3", "vary_pm"), [], 2, _T38(_HAWK, "N267a"), _ask(_STRETCH, 3, "N267b"),
              _late(_VARY, "N267c")),
    _nineteen("N268", "Signed variation, checklist stop-and-reverse and afternoon stretch", "N266 with the first half hour's "
              "direction, the signal least like the others.", _IN("vary_38", "rev_ask3", "stretch_pm"), [], 2,
              _T38(_VARY, "N268a"), _REV3("N268b"), _late(_STRETCH, "N268c")),
    _nineteen("N269", "Signed variation, checklist acceptance and afternoon stretch", "N266 with acceptance, which trades least.",
              _IN("vary_38", "stay_ask3", "stretch_pm"), [], 2, _T38(_VARY, "N269a"), _ask(_STAY, 3, "N269b"),
              _late(_STRETCH, "N269c")),
    _nineteen("N270", "Signed variation twice, checklist stop-and-reverse, afternoon stretch and value area", "Signed variation takes "
              "a second slot when three of the four things agree.", _IN("vary_38", "vary_ask3", "rev_ask3", "stretch_pm", "value_38_pm"),
              [], 3, _T38(_VARY, "N270a"), _ask(_VARY, 3, "N270b"), _REV3("N270c"), _late(_STRETCH, "N270d"),
              _late(_T38(_VALUE), "N270e")),
    _nineteen("N271", "Signed variation, checklist stop-and-reverse and afternoon Dual Thrust", "N268 with a rarer afternoon signal: "
              "smaller drawdowns.", _IN("vary_38", "rev_ask3", "dual_pm"), [], 2, _T38(_VARY, "N271a"), _REV3("N271b"),
              _late(_DUAL, "N271c")),
    _nineteen("N272", "Checklist signed variation and stop-and-reverse, afternoon stretch and signed variation", "The checklist "
              "alone, without the trending-tape rule.", _IN("vary_ask2", "rev_ask3", "stretch_pm", "vary_pm"), [], 3,
              _ask(_VARY, 2, "N272a"), _REV3("N272b"), _late(_STRETCH, "N272c"), _late(_VARY, "N272d")),
    _nineteen("N273", "Stretch, checklist stop-and-reverse and afternoon signed variation", "N268 with its two breakouts changing "
              "places.", _IN("stretch_38", "rev_ask3", "vary_pm"), [], 2, _T38(_STRETCH, "N273a"), _REV3("N273b"),
              _late(_VARY, "N273c")),
    _nineteen("N274", "Checklist signed variation, stretch and stop-and-reverse, afternoon signed variation", "Every morning signal "
              "goes through the checklist.", _IN("vary_ask2", "stretch_ask3", "rev_ask3", "vary_pm"), [], 3,
              _ask(_VARY, 2, "N274a"), _ask(_STRETCH, 3, "N274b"), _REV3("N274c"), _late(_VARY, "N274d")),
    _nineteen("N275", "Signed variation, checklist gap and go and stop-and-reverse, afternoon stretch", "The steadiest of the ten.",
              _IN("vary_38", "gap_ask2", "rev_ask3", "stretch_pm"), [], 3, _T38(_VARY, "N275a"), _ask(_GAP, 2, "N275b"),
              _REV3("N275c"), _late(_STRETCH, "N275d")),
]

# ---------------------------------------------------------------- round 20: other kinds of entry, held patiently (2026-12-25)
# None of these entries is used by a strategy ranked before this round. All but the fade are held until the price is back
# through the 09:30 open, whatever their own exit was.

def _through_open(d, spec, up, down):
    """Bought on the day's side of the open while up / down hold, sold once the price is back through it."""
    C, O = d["C"], d["O"][:, None]
    with np.errstate(invalid="ignore"):
        return _held(d, spec, up & (C > O), down & (C < O), C < O, C > O)


def patient(d, spec, of, **kw):
    """Another rule's entries (`of`), with _through_open's exit instead of its own."""
    s = of(d, spec, **kw)
    return _through_open(d, spec, s["long"], s["short"])


def straight_hour(d, spec, n=60, er=0.3):
    """Kaufman's efficiency ratio on one-minute closes: the net move of the last n minutes over the path they took, above er."""
    c = pd.Series(d["c1"].astype(float))
    x = (c.diff(n) / c.diff().abs().rolling(n).sum()).values
    at = np.searchsorted(d["t1"], d["day0"][:, None] + E.FIRST_SLOT + 5 * np.arange(E.SLOTS)) - 1  # the minute that ends the slot
    x = np.where(d["J"] >= 0, x[at.clip(min=0)], np.nan)
    with np.errstate(invalid="ignore"):
        return _through_open(d, spec, x > er, x < -er)


def noise_break(d, spec, k=1.0, look=14):
    """Zarattini, Aziz & Barbon's noise-area break, looked at on every candle: a close beyond the higher (lower) of the open and
    the prior close by k noise areas."""
    m = _noise(look) * k
    with np.errstate(invalid="ignore"):
        return _through_open(d, spec, d["C"] > np.fmax(d["O"], d["P"])[:, None] * (1 + m), d["C"] < np.fmin(d["O"], d["P"])[:, None] * (1 - m))


def round_strikes(d, spec, step=5.0, clear=0.1):
    """Round strikes, where option interest gathers: a close more than clear x step past the next multiple of `step` dollars
    above the open, or below it."""
    O = d["O"][:, None]
    with np.errstate(invalid="ignore"):
        return _through_open(d, spec, d["C"] > (np.ceil(O / step) + clear) * step, d["C"] < (np.floor(O / step) - clear) * step)


def range_edge(d, spec, grow=1.0, loc=0.85, look=14):
    """A session wider so far than grow x its mean width at this time over `look` sessions, with the close in the outer
    1 - loc of it."""
    H, L = _so_far(d)
    w = (H - L) / d["O"][:, None]
    with np.errstate(divide="ignore", invalid="ignore"):
        wide, x = w > grow * pd.DataFrame(w).rolling(look).mean().shift(1).values, (d["C"] - L) / (H - L)
        return _through_open(d, spec, wide & (x > loc), wide & (x < 1 - loc))


def stacked(d, spec, fast=9):
    """Four timeframes in line: the averages of fast, 3, 12 and 36 x fast candles (about the 5, 15, 60 and 180-minute charts) in
    order, each moving the same way over 3 candles, with the price beyond the fastest."""
    c = pd.Series(d["c5"])
    e = [c.ewm(span=fast * k, adjust=False).mean() for k in (1, 3, 12, 36)]
    line = lambda s: np.logical_and.reduce([s * (c - e[0]) > 0, *(s * (a - b) > 0 for a, b in zip(e, e[1:])), *(s * x.diff(3) > 0 for x in e)])
    return _through_open(d, spec, _g(d, line(1)) > 0.5, _g(d, line(-1)) > 0.5)


def streak(d, spec, n=3, at="10:00"):
    """n lower closes in a row buy a call at `at`, n higher ones a put: a fade of the last days, once a session."""
    x, k = pd.Series(d["P"]).diff(), _slot(at)
    long, short, ok = _empty(d), _empty(d), d["J"][:, k] >= 0
    long[:, k], short[:, k] = ok & ((x < 0).rolling(n).sum() == n), ok & ((x > 0).rolling(n).sum() == n)
    return dict(long=long, short=short, inside=_empty(d), atr=_g(d, d["atr5"]))


# The user: ten more of other kinds than the last round's, from research and from what kept working in earlier tests. 115 variants
# were logged (Q1125-Q1239). What the search found:
#   1. Patience pays. Sixteen rules were run with their own exit and held until back through the open; fourteen made more held,
#      among them Donchian (+55R to +237R), Elder impulse (+26R to +253R) and MACD (-4R to +143R).
#   2. The popular indicators alone (MACD, RSI, ADX, Heikin-Ashi, Ichimoku, Parabolic SAR) and the daily bounces (RSI(2), a VXN
#      stretch) made little or nothing, as in round 3.
#   3. The noise-area break with three of the checklist's four things has the best Sharpe ratio of any single bought signal (2.47).
#   4. Fading three closes one way is weak alone (+61R) but wins on other days than breakouts do, so it lifts a mix.
# Not kept: flags, an inside day, last week's levels, Renko bricks, the European morning, a wide candle, an open drive.
# Q1219 (+279R) and Q1236 (+274R) were dropped before the official run: at 20,000 shuffles 5.1% and 5.5% of whole-day orders
# fall past 15% on the model.
_R20 = "Round 20: other entries, held patiently"
_LINE, _NOISE_B, _ROUND, _EDGE, _STACK = (_new("x", n, f) for n, f in (
    ("straight hour", straight_hour), ("noise-area break", noise_break), ("round strikes", round_strikes),
    ("range edge", range_edge), ("four timeframes", stacked)))
_DONCH, _ELDER = _new("x", "Donchian, held", patient, dict(of=donchian)), _new("x", "Elder impulse, held", patient, dict(of=elder_impulse))
_FADE = lambda key: _new(key, "three-day fade", streak, dict(at="10:00"), window_start="10:00", window_end="10:01", rearm="once")
_HOLD = ", out back through the open"
_RULE.update(
    line="a straight hour: the net move of the last 60 one-minute closes is over 0.3 of the path they took, on that side of the open" + _HOLD,
    noise="the noise-area break: a close past the farther of the open and the prior close by the mean move since the open at that "
          "time over 14 sessions" + _HOLD,
    round="round strikes: a close $0.50 past the next multiple of $5 above or below the open" + _HOLD,
    edge="the range's edge: a session wider so far than its 14-session mean at that time, with the close in its outer 15%" + _HOLD,
    stack="four timeframes in line: EMA9, 27, 108 and 324 in order and all moving one way over three candles, the price beyond the "
          "first and on that side of the open" + _HOLD,
    donch="Donchian: a close beyond the last 20 candles' high or low, on that side of the open" + _HOLD,
    elder="Elder's impulse: EMA13 and the MACD histogram both turn one way, on that side of the open" + _HOLD,
    fade="a three-day fade: at 10:00 a call after three lower closes in a row, a put after three higher ones, sold at 15:30")
_RULE.update({f"{k}_38": _RULE[k] + _TR for k in ("edge", "stack", "donch", "elder")})
_RULE.update(noise_ask3=_RULE["noise"] + _LIST.format("three"), noise_pm=_RULE["noise"] + _PM, round_pm=_RULE["round"] + _PM,
             round_ask2_pm=_RULE["round"] + _LIST.format("two") + _PM)
_twenty = lambda *a: replace(_sixteen(*a), source=_R20)
_NOISE3 = lambda key: _ask(_NOISE_B, 3, key)
_ROUND2 = lambda key: _late(_ask(_ROUND, 2), key)
STRATEGIES += [
    _twenty("N276", "Straight hour, checklist noise break, afternoon round strikes and three-day fade", "N277 with a fade that wins "
            "on other days.", _IN("line", "noise_ask3", "round_ask2_pm", "fade"), [], 2, _as(_LINE, "N276a"), _NOISE3("N276b"),
            _ROUND2("N276c"), _FADE("N276d")),
    _twenty("N277", "Straight hour, checklist noise break and afternoon round strikes", "A clean trend, a move out of the noise and "
            "a level options care about.", _IN("line", "noise_ask3", "round_ask2_pm"), [], 2, _as(_LINE, "N277a"),
            _NOISE3("N277b"), _ROUND2("N277c")),
    _twenty("N278", "Donchian held, checklist noise break and afternoon round strikes", "N277 with the oldest channel rule, held.",
            _IN("donch_38", "noise_ask3", "round_pm"), [], 2, _T38(_DONCH, "N278a"), _NOISE3("N278b"), _late(_ROUND, "N278c")),
    _twenty("N279", "Four timeframes, checklist noise break, afternoon round strikes and noise break", "Every timeframe agrees, or "
            "the day has left its noise area.", _IN("stack_38", "noise_ask3", "round_pm", "noise_pm"), [], 2,
            _T38(_STACK, "N279a"), _NOISE3("N279b"), _late(_ROUND, "N279c"), _late(_NOISE_B, "N279d")),
    _twenty("N280", "Donchian held, checklist noise break, afternoon round strikes and three-day fade", "N278 with the fade.",
            _IN("donch_38", "noise_ask3", "round_ask2_pm", "fade"), [], 2, _T38(_DONCH, "N280a"), _NOISE3("N280b"),
            _ROUND2("N280c"), _FADE("N280d")),
    _twenty("N281", "Straight hour, checklist noise break and afternoon noise break", "Two ideas only.",
            _IN("line", "noise_ask3", "noise_pm"), [], 2, _as(_LINE, "N281a"), _NOISE3("N281b"), _late(_NOISE_B, "N281c")),
    _twenty("N282", "Range edge, checklist noise break and afternoon round strikes", "N277 with a day already wider than usual.",
            _IN("edge_38", "noise_ask3", "round_pm"), [], 2, _T38(_EDGE, "N282a"), _NOISE3("N282b"), _late(_ROUND, "N282c")),
    _twenty("N283", "Range edge, checklist noise break, afternoon noise break and three-day fade", "Smaller drawdowns, less R.",
            _IN("edge_38", "noise_ask3", "noise_pm", "fade"), [], 2, _T38(_EDGE, "N283a"), _NOISE3("N283b"),
            _late(_NOISE_B, "N283c"), _FADE("N283d")),
    _twenty("N284", "Elder impulse held, checklist noise break, afternoon round strikes and noise break", "An indicator that made "
            "nothing with its own exit.", _IN("elder_38", "noise_ask3", "round_ask2_pm", "noise_pm"), [], 2,
            _T38(_ELDER, "N284a"), _NOISE3("N284b"), _ROUND2("N284c"), _late(_NOISE_B, "N284d")),
    _twenty("N285", "Four timeframes, checklist noise break, afternoon round strikes and three-day fade", "The highest Sharpe ratio "
            "of the ten.", _IN("stack_38", "noise_ask3", "round_ask2_pm", "fade"), [], 2, _T38(_STACK, "N285a"), _NOISE3("N285b"),
            _ROUND2("N285c"), _FADE("N285d")),
]

# ---------------------------------------------------------------- round 21: two morning and two afternoon signals
# Q1240-Q1339 reuse earlier entries without changing their thresholds. As in N251, the first two signals to fire
# take the slots. The order below breaks ties when several signals arrive on the same candle.
_R21_BOOKS = dict(vary_38=_T38(_VARY), zvr=_N23VR("x"), hawk_38=_T38(_HAWK), line=_LINE,
                  noise_ask3=_NOISE3("x"), stretch_ask3=_ask(_STRETCH, 3), cam_pm=_late(_CAM_IN("x"), "x"),
                  fresh_pm=_late(_FRESH, "x"), vary_pm=_late(_VARY, "x"), round_ask2_pm=_ROUND2("x"))


def _round21(key, trial, name, first, second, last):
    books = (first, second, "cam_pm", last)
    members = [_as(_R21_BOOKS[b], key + suffix) for b, suffix in zip(books, "abcd")]
    idea = "Add a breakout requiring three of four checks before the afternoon signals compete for the two slots."
    return replace(_sixteen(key, name, idea, _IN(*books), [], 2, *members), source=f"Round 21, {trial}")


STRATEGIES += [
    _round21("N286", "Q1310", "Signed variation, checklist noise break, afternoon Camarilla and fresh variation",
             "vary_38", "noise_ask3", "fresh_pm"),
    _round21("N287", "Q1306", "Z-score, checklist noise break, afternoon Camarilla and fresh variation",
             "zvr", "noise_ask3", "fresh_pm"),
    _round21("N288", "Q1334", "Z-score, checklist noise break, afternoon Camarilla and signed variation",
             "zvr", "noise_ask3", "vary_pm"),
    _round21("N289", "Q1311", "Signed variation, checklist noise break, afternoon Camarilla and round strikes",
             "vary_38", "noise_ask3", "round_ask2_pm"),
    _round21("N290", "Q1316", "Hawkes jumps, checklist noise break, afternoon Camarilla and fresh variation",
             "hawk_38", "noise_ask3", "fresh_pm"),
    _round21("N291", "Q1307", "Z-score, checklist stretch, afternoon Camarilla and fresh variation",
             "zvr", "stretch_ask3", "fresh_pm"),
    _round21("N292", "Q1318", "Hawkes jumps, checklist noise break, afternoon Camarilla and round strikes",
             "hawk_38", "noise_ask3", "round_ask2_pm"),
    _round21("N293", "Q1313", "Signed variation, checklist stretch, afternoon Camarilla and round strikes",
             "vary_38", "stretch_ask3", "round_ask2_pm"),
    _round21("N294", "Q1327", "Straight hour, checklist noise break, afternoon Camarilla and round strikes",
             "line", "noise_ask3", "round_ask2_pm"),
    _round21("N295", "Q1319", "Hawkes jumps, checklist stretch, afternoon Camarilla and fresh variation",
             "hawk_38", "stretch_ask3", "fresh_pm"),
]

# ---------------------------------------------------------------- round 22: 1-minute microstructure, bipower, DeMark, held to exit
# Q1340-Q1607 tested 24 new causal signal families, hold-to-exit (removing the open-stop whipsaw on capped-risk long options),
# regime filters, and 2-slot portfolios. Key findings:
#   1. Holding long 0DTE options to exit_time without stopping out back through the open preserves convexity on recoveries
#      (m1_signed_var: +254.6R SR 2.19 -> +277.5R SR 2.49; m1_bipower in trends: +291.4R SR 2.63, a new single-signal record).
#   2. 1-minute OHLC/return signals (consecutive-bar bipower, open-close body variance, skewness, dual-EWMA acceleration)
#      outperform 5-minute equivalents and combine with Tom DeMark's asymmetric pivot (corr 0.50) at lower drawdown.
#   3. Using the engine's original 15:55 exit on the lowest-drawdown mix (N296) pushes Sharpe to 3.08 and +346.9R per slot.

def _m1_on_slots(d, vals: np.ndarray) -> np.ndarray:
    """Value of a 1-minute series at the last minute starting strictly before each M5 slot close (causal)."""
    at = np.searchsorted(d["t1"], d["day0"][:, None] + E.FIRST_SLOT + 5 * np.arange(E.SLOTS)) - 1
    return np.where(d["J"] >= 0, vals[at.clip(min=0)], np.nan)


def _m1_rets(d) -> np.ndarray:
    c = d["c1"].astype(float)
    r = np.zeros_like(c)
    r[1:] = np.log(c[1:] / c[:-1])
    return np.where(np.r_[99, np.diff(d["t1"])] <= 2, np.nan_to_num(r), 0.0)


def _exit_mode(d, spec, up, down, hold: bool):
    C, O = d["C"], d["O"][:, None]
    with np.errstate(invalid="ignore"):
        if hold:
            return _held(d, spec, up & (C > O), down & (C < O), _empty(d), _empty(d))
        return _through_open(d, spec, up, down)


def m1_bipower(d, spec, half=30, edge=0.35, k=0.5, hold=True):
    """Signed consecutive-bar 1-minute bipower energy (Barndorff-Nielsen & Shephard 2004): EWMA of r_t * r_{t-1} on
    same-sign adjacent minutes, suppressing isolated single-bar spikes. Beyond edge and k noise areas from the open."""
    r = _m1_rets(d)
    rp = np.r_[0.0, r[:-1]]
    pos = pd.Series(np.where((r > 0) & (rp > 0), r * rp, 0.0)).ewm(halflife=half, adjust=False).mean().values
    neg = pd.Series(np.where((r < 0) & (rp < 0), r * rp, 0.0)).ewm(halflife=half, adjust=False).mean().values
    x, (up, dn) = _m1_on_slots(d, (pos - neg) / (pos + neg + 1e-16)), _away(d, k)
    with np.errstate(invalid="ignore"):
        return _exit_mode(d, spec, (x > edge) & up, (x < -edge) & dn, hold)


def m1_body_var(d, spec, half=30, edge=0.35, k=0.5, hold=True):
    """Signed 1-minute open-to-close body variance (removes close-to-close bid-ask bounce): EWMA of squared up bodies
    minus down bodies over their sum, beyond edge and k noise areas from the open."""
    r = np.nan_to_num(np.log(d["c1"].astype(float) / np.maximum(d["o1"].astype(float), 1e-9)))
    a = pd.Series(np.where(r > 0, r * r, 0.0)).ewm(halflife=half, adjust=False).mean().values
    b = pd.Series(np.where(r < 0, r * r, 0.0)).ewm(halflife=half, adjust=False).mean().values
    x, (up, dn) = _m1_on_slots(d, (a - b) / (a + b + 1e-16)), _away(d, k)
    with np.errstate(invalid="ignore"):
        return _exit_mode(d, spec, (x > edge) & up, (x < -edge) & dn, hold)


def m1_signed_var(d, spec, half=30, edge=0.35, k=0.5, hold=True):
    """Signed 1-minute close-to-close realized variance: EWMA of squared up returns minus down returns over their sum,
    beyond edge and k noise areas from the open."""
    r = _m1_rets(d)
    a = pd.Series(np.where(r > 0, r * r, 0.0)).ewm(halflife=half, adjust=False).mean().values
    b = pd.Series(np.where(r < 0, r * r, 0.0)).ewm(halflife=half, adjust=False).mean().values
    x, (up, dn) = _m1_on_slots(d, (a - b) / (a + b + 1e-16)), _away(d, k)
    with np.errstate(invalid="ignore"):
        return _exit_mode(d, spec, (x > edge) & up, (x < -edge) & dn, hold)


def m1_skew(d, spec, half=30, edge=0.6, k=0.5, hold=True):
    """1-minute EWMA realized skewness: m3 / m2^(3/2), capturing asymmetric directional sweep flow beyond k noise areas."""
    s = pd.Series(_m1_rets(d))
    m2 = s.pow(2).ewm(halflife=half, adjust=False).mean().values
    m3 = s.pow(3).ewm(halflife=half, adjust=False).mean().values
    with np.errstate(divide="ignore", invalid="ignore"):
        sk = _m1_on_slots(d, m3 / np.maximum(m2, 1e-16) ** 1.5)
    up, dn = _away(d, k)
    with np.errstate(invalid="ignore"):
        return _exit_mode(d, spec, (sk > edge) & up, (sk < -edge) & dn, hold)


def m1_accel(d, spec, fast=15, slow=60, edge=0.3, k=0.5, hold=True):
    """1-minute dual-EWMA return velocity: sum of fast and slow EWMA returns over slow EWMA std, beyond k noise areas."""
    s = pd.Series(_m1_rets(d))
    f, sl = s.ewm(halflife=fast, adjust=False).mean(), s.ewm(halflife=slow, adjust=False).mean()
    z = _m1_on_slots(d, ((f + sl) / (s.ewm(halflife=slow, adjust=False).std() + 1e-8)).values)
    up, dn = _away(d, k)
    with np.errstate(invalid="ignore"):
        return _exit_mode(d, spec, (z > edge) & up, (z < -edge) & dn, hold)


def realized_skew(d, spec, half=6, edge=0.75, k=0.5, hold=True):
    """5-minute EWMA realized skewness since the open: m3 / m2^(3/2), beyond edge and k noise areas from the open."""
    r = _m5_returns(d)
    m2, m3 = _fading(r * r, half), _fading(r * r * r, half)
    up, dn = _away(d, k)
    with np.errstate(divide="ignore", invalid="ignore"):
        sk = m3 / np.maximum(m2, 1e-14) ** 1.5
        return _exit_mode(d, spec, (sk > edge) & up, (sk < -edge) & dn, hold)


def noise_close_ratio(d, spec, n=6, k=0.5, hold=True):
    """Sustained acceptance: all of the last n five-minute closes sit beyond k noise areas from the open."""
    up, dn = _away(d, k)
    u_ok = pd.DataFrame(up.astype(float)).T.rolling(n).mean().T.values >= 1.0
    d_ok = pd.DataFrame(dn.astype(float)).T.rolling(n).mean().T.values >= 1.0
    return _exit_mode(d, spec, u_ok, d_ok, hold)


def demark_break(d, spec, hold=False):
    """Tom DeMark's asymmetric pivot breakout (weights prior high/low/close by whether the prior session closed up or down):
    X = H+2L+C if red, 2H+L+C if green, H+L+2C if flat; R1 = X/2 - L, S1 = X/2 - H."""
    H, L, P = _prior_day(d)
    O_prev = np.r_[np.nan, d["O"][:-1]][:, None]
    with np.errstate(invalid="ignore"):
        X = np.where(P < O_prev, H + 2 * L + P, np.where(P > O_prev, 2 * H + L + P, H + L + 2 * P))
        return _exit_mode(d, spec, d["C"] > X / 2 - L, d["C"] < X / 2 - H, hold)


_R22 = "Round 22: 1-minute microstructure, bipower, DeMark pivots and hold-to-exit"
_M1BP = _new("x", "M1 bipower energy", m1_bipower)
_M1BV = _new("x", "M1 body variance", m1_body_var)
_M1SV = _new("x", "M1 signed variance", m1_signed_var)
_M1SK = _new("x", "M1 realized skewness", m1_skew)
_M1AC = _new("x", "M1 return velocity", m1_accel)
_RSK = _new("x", "realized skewness", realized_skew)
_NCR = _new("x", "sustained noise acceptance", noise_close_ratio)
_DM = _new("x", "DeMark pivot break", demark_break)
_HELD_NOTE = ", held to the exit time"
_RULE.update(
    m1bp="1-minute signed bipower energy: EWMA (30-min half-life) of same-sign adjacent 1-minute return products passes 0.35 "
         "with the price half a noise area from the open" + _HELD_NOTE,
    m1bv="1-minute signed body variance: EWMA (30-min half-life) of squared up minus down open-to-close bodies passes 0.35 "
         "with the price half a noise area from the open" + _HELD_NOTE,
    m1sv="1-minute signed realized variance: EWMA (30-min half-life) of squared up minus down 1-minute returns passes 0.35 "
         "with the price half a noise area from the open" + _HELD_NOTE,
    m1sk="1-minute realized skewness: EWMA (30-min half-life) m3/m2^1.5 passes 0.6 with the price half a noise area from the open"
         + _HELD_NOTE,
    m1ac="1-minute return velocity: (fast 15-min + slow 60-min EWMA return) / slow EWMA std passes 0.3 with the price half a "
         "noise area from the open" + _HELD_NOTE,
    rsk="5-minute realized skewness: EWMA (6-bar half-life) m3/m2^1.5 passes 0.75 with the price half a noise area from the open"
        + _HELD_NOTE,
    ncr="sustained noise acceptance: six consecutive 5-minute closes beyond half a noise area from the open" + _HELD_NOTE,
    dm="Tom DeMark's asymmetric pivot breakout (R1 = X/2 - L, S1 = X/2 - H), out back through the open",
)
_RULE.update({
    "m1bp_38": _RULE["m1bp"] + _TR,
    "m1bp_38_am": _RULE["m1bp"] + _TR + ", entries 10:00-13:00",
    "m1bv_am": _RULE["m1bv"] + ", entries 10:00-13:00",
    "m1bv_pm": _RULE["m1bv"] + _PM,
    "m1sv_pm": _RULE["m1sv"] + _PM,
    "m1sk_pm": _RULE["m1sk"] + _PM,
    "m1sk_ask3": _RULE["m1sk"] + _LIST.format("three"),
    "m1ac_ask3": _RULE["m1ac"] + _LIST.format("three"),
    "rsk_pm": _RULE["rsk"] + _PM,
    "ncr_pm": _RULE["ncr"] + _PM,
    "dm_pm": _RULE["dm"] + _PM,
})
_R22_BOOKS = dict(
    m1bp_38=_T38(_M1BP),
    m1bp_38_am=_as(_T38(_M1BP), "x", window_end="13:00"),
    m1bv=_M1BV,
    m1bv_am=_as(_M1BV, "x", window_end="13:00"),
    m1bv_pm=_late(_M1BV, "x"),
    m1sv_pm=_late(_M1SV, "x"),
    m1sk_pm=_late(_M1SK, "x"),
    m1sk_ask3=_ask(_M1SK, 3),
    m1ac_ask3=_ask(_M1AC, 3),
    rsk_pm=_late(_RSK, "x"),
    ncr_pm=_late(_NCR, "x"),
    dm_pm=_late(_DM, "x"),
    noise_ask3=_NOISE3("x"),
    cam_pm=_late(_CAM_IN("x"), "x"),
    fresh_pm=_late(_FRESH, "x"),
)


def _round22(key, trial, name, idea, books, exit_time="15:30"):
    members = [_as(_R22_BOOKS[b], key + chr(97 + i), exit_time=exit_time) for i, b in enumerate(books)]
    note = _CAP + (f" All positions close by {exit_time}." if exit_time != "15:30" else "")
    s = _fifteen(key, name, idea, _IN(*books), [], None, 2, *members, source=f"{_R22}, {trial}", note=note)
    return replace(s, spec=replace(s.spec, exit_time=exit_time))


STRATEGIES += [
    _round22("N296", "Q1594", "M1 bipower, checklist noise break, afternoon Camarilla and M1 body variance",
             "Pair 1-minute jump-free bipower energy in trends with the checklist noise break and afternoon body variance, held to 15:55.",
             ("m1bp_38", "noise_ask3", "cam_pm", "m1bv_pm"), exit_time="15:55"),
    _round22("N297", "Q1596", "M1 bipower, checklist noise break, afternoon Camarilla and DeMark pivots",
             "Add Tom DeMark's asymmetric pivot as a second afternoon level beside Camarilla, held to 15:55.",
             ("m1bp_38", "noise_ask3", "cam_pm", "dm_pm"), exit_time="15:55"),
    _round22("N298", "Q1595", "M1 bipower, checklist noise break, afternoon Camarilla and M1 signed variance",
             "N296 with close-to-close 1-minute signed variance in place of body variance, held to 15:55.",
             ("m1bp_38", "noise_ask3", "cam_pm", "m1sv_pm"), exit_time="15:55"),
    _round22("N299", "Q1600", "M1 bipower, checklist noise break, afternoon Camarilla, fresh variation and M1 body variance",
             "Five orthogonal rules competing for two slots with the standard 15:30 exit.",
             ("m1bp_38", "noise_ask3", "cam_pm", "fresh_pm", "m1bv_pm")),
    _round22("N300", "Q1607", "Morning M1 bipower and M1 body variance, afternoon Camarilla and realized skewness",
             "Non-overlapping 10:00-13:00 morning 1-minute rules handing off to afternoon Camarilla and 5-minute skewness.",
             ("m1bp_38_am", "m1bv_am", "cam_pm", "rsk_pm")),
    _round22("N301", "Q1597", "M1 bipower, checklist noise break, afternoon Camarilla, DeMark pivots and M1 body variance",
             "Five rules competing for two slots, adding DeMark pivots beside Camarilla and M1 body variance.",
             ("m1bp_38", "noise_ask3", "cam_pm", "dm_pm", "m1bv_pm")),
    _round22("N302", "Q1593", "M1 bipower, checklist noise break, afternoon Camarilla and sustained noise acceptance",
             "Six consecutive closes past half a noise area confirm sustained afternoon acceptance.",
             ("m1bp_38", "noise_ask3", "cam_pm", "ncr_pm")),
    _round22("N303", "Q1589", "M1 bipower, checklist noise break, afternoon Camarilla and M1 skewness",
             "Pair bipower energy with 1-minute realized skewness for low whole-day shuffle drawdown.",
             ("m1bp_38", "noise_ask3", "cam_pm", "m1sk_pm")),
    _round22("N304", "Q1585", "M1 bipower, checklist M1 skewness, afternoon DeMark pivots and realized skewness",
             "All-new strategy using no Camarilla, z-score, noise break, fresh/signed variation or round strikes.",
             ("m1bp_38", "m1sk_ask3", "dm_pm", "rsk_pm")),
    _round22("N305", "Q1586", "M1 bipower, checklist M1 return velocity, afternoon DeMark pivots and M1 body variance",
             "All-new strategy with ultra-low drawdown and zero prior ranked signals.",
             ("m1bp_38", "m1ac_ask3", "dm_pm", "m1bv_pm")),
]

# ---------------------------------------------------------------- round 23: selective multi-horizon & Yang-Zhang signals
# Q1608-Q1679 screened 12 new causal signal families strictly blind on 2020-Nov 2026 (no Dec 2026 peeking) focused on
# high profit factor, low churn, and low whole-day shuffle drawdown:
#   - m1_tsmom_z in trends: +302.4R on 1 slot, SR 2.61 (highest-R single buy-only rule so far).
#   - m1_tripower in trends: +285.3R, SR 2.60, PF 1.77.
#   - Yang-Zhang volatility breakout (yz_break) in trends: +237.1R, SR 2.59, PF 2.01 (743 trades).
#   - m1_downside_ratio (+276.1R, SR 2.47) and m1_er_multi (+293.3R unfiltered) also stood out.

def m1_er_multi(d, spec, er_in=0.25, hold=True):
    """Average signed Kaufman efficiency ratio across 30-, 60-, and 120-minute 1-minute windows."""
    c = pd.Series(d["c1"].astype(float))
    ad = c.diff().abs()
    x = _m1_on_slots(d, sum((c.diff(n) / ad.rolling(n).sum()).values for n in (30, 60, 120)) / 3.0)
    with np.errstate(invalid="ignore"):
        return _exit_mode(d, spec, x > er_in, x < -er_in, hold)


def m1_tripower(d, spec, half=30, edge=0.35, k=0.5, hold=True):
    """Signed 3-consecutive same-sign 1-minute return energy (EWMA of |r_t r_{t-1} r_{t-2}|^(2/3)), beyond k noise areas."""
    r = _m1_rets(d)
    r1, r2 = np.r_[0.0, r[:-1]], np.r_[0.0, 0.0, r[:-2]]
    e = np.abs(r * r1 * r2) ** (2 / 3)
    pos = pd.Series(np.where((r > 0) & (r1 > 0) & (r2 > 0), e, 0.0)).ewm(halflife=half, adjust=False).mean().values
    neg = pd.Series(np.where((r < 0) & (r1 < 0) & (r2 < 0), e, 0.0)).ewm(halflife=half, adjust=False).mean().values
    x, (up, dn) = _m1_on_slots(d, (pos - neg) / (pos + neg + 1e-16)), _away(d, k)
    with np.errstate(invalid="ignore"):
        return _exit_mode(d, spec, (x > edge) & up, (x < -edge) & dn, hold)


def m1_tsmom_z(d, spec, z_in=0.8, hold=True):
    """Average volatility-normalized 1-minute time-series momentum z-score across 15-, 30-, 60-, and 120-minute horizons."""
    c = pd.Series(np.log(d["c1"].astype(float)))
    sig = pd.Series(_m1_rets(d)).rolling(120, min_periods=30).std().values + 1e-8
    z = _m1_on_slots(d, sum(c.diff(n).values / (sig * np.sqrt(n)) for n in (15, 30, 60, 120)) / 4.0)
    with np.errstate(invalid="ignore"):
        return _exit_mode(d, spec, z > z_in, z < -z_in, hold)


def m1_downside_ratio(d, spec, half=45, edge=0.25, k=0.5, hold=True):
    """Log ratio of upside to downside EWMA 1-minute realized variance, beyond k noise areas from the open."""
    r = _m1_rets(d)
    su = pd.Series(np.where(r > 0, r * r, 0.0)).ewm(halflife=half, adjust=False).mean().values
    sd = pd.Series(np.where(r < 0, r * r, 0.0)).ewm(halflife=half, adjust=False).mean().values
    with np.errstate(divide="ignore", invalid="ignore"):
        lr = _m1_on_slots(d, np.log((su + 1e-16) / (sd + 1e-16)))
    up, dn = _away(d, k)
    with np.errstate(invalid="ignore"):
        return _exit_mode(d, spec, (lr > edge) & up, (lr < -edge) & dn, hold)


def yz_break(d, spec, n=14, k=1.2, hold=True):
    """Yang-Zhang (2000) volatility breakout: close beyond the open by k * sqrt(elapsed fraction) * n-session YZ daily vol."""
    H, L, P = _prior_day(d)
    O_prev, P_prev = np.r_[np.nan, d["O"][:-1]], np.r_[np.nan, P[:-1, 0]]
    with np.errstate(divide="ignore", invalid="ignore"):
        o_ret, c_ret = pd.Series(np.log(O_prev / P_prev)), pd.Series(np.log(P[:, 0] / O_prev))
        rs = pd.Series(np.log(H[:, 0] / P[:, 0]) * np.log(H[:, 0] / O_prev) +
                       np.log(L[:, 0] / P[:, 0]) * np.log(L[:, 0] / O_prev))
        kk = 0.34 / (1.34 + (n + 1) / (n - 1))
        yz = np.sqrt(np.maximum(o_ret.rolling(n).var() + kk * c_ret.rolling(n).var() +
                                (1 - kk) * rs.rolling(n).mean(), 1e-10)).shift(1).values[:, None]
        frac = np.sqrt((SLOT_MIN - 570) / 390.0)
        return _exit_mode(d, spec, d["C"] > d["O"][:, None] * np.exp(k * yz * frac),
                          d["C"] < d["O"][:, None] * np.exp(-k * yz * frac), hold)


def prior_range_mid_break(d, spec, k=0.6, hold=True):
    """Close beyond the previous session's midpoint +- k * previous session range."""
    H, L, _ = _prior_day(d)
    mid, rng = (H + L) / 2, H - L
    with np.errstate(invalid="ignore"):
        return _exit_mode(d, spec, d["C"] > mid + k * rng, d["C"] < mid - k * rng, hold)


_R23 = "Round 23: selective multi-horizon, tripower and Yang-Zhang signals (screened blind to Dec 2026)"
_ER3 = _new("x", "multi-horizon M1 ER", m1_er_multi)
_TRI = _new("x", "M1 tripower energy", m1_tripower)
_TZ = _new("x", "M1 multi-horizon TSMOM", m1_tsmom_z)
_DR = _new("x", "M1 upside/downside variance ratio", m1_downside_ratio)
_YZ = _new("x", "Yang-Zhang breakout", yz_break)
_PRM = _new("x", "prior-range midpoint break", prior_range_mid_break)
_RULE.update(
    er3="multi-horizon M1 efficiency ratio: mean of 30-, 60-, and 120-minute ER passes 0.25" + _HELD_NOTE,
    tri="1-minute tripower energy: EWMA (30-min half-life) of 3-bar same-sign |r_t r_{t-1} r_{t-2}|^(2/3) passes 0.35 "
        "with the price half a noise area from the open" + _HELD_NOTE,
    tz="1-minute multi-horizon TSMOM: mean volatility-normalized z-score over 15, 30, 60, and 120 minutes passes 0.8" + _HELD_NOTE,
    dr="1-minute upside/downside variance ratio: log ratio of EWMA (45-min half-life) up to down squared returns passes 0.25 "
       "with the price half a noise area from the open" + _HELD_NOTE,
    yz="Yang-Zhang breakout: close beyond the open by 1.2 * sqrt(elapsed session share) * 14-session Yang-Zhang volatility" + _HELD_NOTE,
    prm="prior-range midpoint break: close beyond yesterday's midpoint +- 0.6 * yesterday's range" + _HELD_NOTE,
)
_RULE.update({
    "er3_ask3": _RULE["er3"] + _LIST.format("three"),
    "tri_38": _RULE["tri"] + _TR,
    "tri_ask3": _RULE["tri"] + _LIST.format("three"),
    "tz_38": _RULE["tz"] + _TR,
    "dr_38": _RULE["dr"] + _TR,
    "yz_38": _RULE["yz"] + _TR,
    "prm_pm": _RULE["prm"] + _PM,
})
_R23_BOOKS = dict(
    er3_ask3=_ask(_ER3, 3),
    tri_38=_T38(_TRI),
    tri_ask3=_ask(_TRI, 3),
    tz_38=_T38(_TZ),
    dr_38=_T38(_DR),
    yz_38=_T38(_YZ),
    prm_pm=_late(_PRM, "x"),
    m1bp_38=_T38(_M1BP),
    m1bv_pm=_late(_M1BV, "x"),
    noise_ask3=_NOISE3("x"),
    noise_pm=_late(_NOISE_B, "x"),
    round_ask2_pm=_ROUND2("x"),
    line=_LINE,
    stack_38=_T38(_STACK),
    rev_ask3=_REV3("x"),
)


def _round23(key, trial, name, idea, books, exit_time="15:30"):
    members = [_as(_R23_BOOKS[b], key + chr(97 + i), exit_time=exit_time) for i, b in enumerate(books)]
    note = _CAP + (f" All positions close by {exit_time}." if exit_time != "15:30" else "")
    s = _fifteen(key, name, idea, _IN(*books), [], None, 2, *members, source=f"{_R23}, {trial}", note=note)
    return replace(s, spec=replace(s.spec, exit_time=exit_time))


STRATEGIES += [
    _round23("N306", "Q1670", "M1 tripower, checklist noise break, afternoon round strikes and noise break",
             "3-bar same-sign 1-minute energy with selective noise/round-strike afternoon entries, held to 15:55.",
             ("tri_38", "noise_ask3", "round_ask2_pm", "noise_pm"), exit_time="15:55"),
    _round23("N307", "Q1664", "M1 bipower, checklist noise break, afternoon round strikes and noise break",
             "Replace Camarilla with round strikes and noise break to cut churn and drawdown.",
             ("m1bp_38", "noise_ask3", "round_ask2_pm", "noise_pm")),
    _round23("N308", "Q1648", "M1 TSMOM, checklist noise break, afternoon round strikes and noise break",
             "Pair the highest-R single rule (multi-horizon 1-minute TSMOM) with selective afternoon noise/round strikes.",
             ("tz_38", "noise_ask3", "round_ask2_pm", "noise_pm")),
    _round23("N309", "Q1649", "M1 upside/downside variance ratio, checklist noise break, afternoon round strikes and noise break",
             "Log ratio of upside to downside 1-minute variance paired with selective noise/round-strike levels.",
             ("dr_38", "noise_ask3", "round_ask2_pm", "noise_pm")),
    _round23("N310", "Q1652", "M1 tripower, checklist M1 ER, afternoon prior-range midpoint and M1 body variance",
             "All-new combination using zero previously ranked signals.",
             ("tri_38", "er3_ask3", "prm_pm", "m1bv_pm")),
    _round23("N311", "Q1677", "Straight hour, checklist M1 tripower and afternoon noise break",
             "Minimal 3-rule mix adding 3-bar tripower confirmation beside straight hour.",
             ("line", "tri_ask3", "noise_pm")),
    _round23("N312", "Q1663", "Yang-Zhang breakout, checklist noise break, afternoon round strikes and noise break",
             "Overnight-adjusted Yang-Zhang volatility breakout with ultra-low drawdown and PF 1.82.",
             ("yz_38", "noise_ask3", "round_ask2_pm", "noise_pm")),
    _round23("N313", "Q1665", "M1 bipower, checklist noise break and afternoon noise break",
             "Minimal 3-rule mix with 0.6% model day-shuffle drawdown and PF 1.82.",
             ("m1bp_38", "noise_ask3", "noise_pm")),
    _round23("N314", "Q1676", "Four timeframes, checklist M1 tripower, afternoon round strikes and noise break",
             "Swap checklist noise break for checklist M1 tripower beside N279's four-timeframe rule.",
             ("stack_38", "tri_ask3", "round_ask2_pm", "noise_pm")),
    _round23("N315", "Q1674", "M1 tripower, checklist stop-and-reverse and afternoon noise break",
             "Combine 3-bar tripower with stop-and-reverse confirmation and afternoon noise break.",
             ("tri_38", "rev_ask3", "noise_pm")),
]

# ---------------------------------------------------------------- round 24: external quant/repo signals & ITM -0.25
# Q1680-Q1866 screened 32 new causal signals (microstructure pressure, external adaptive filters, Hurst exponent,
# ORB+noise fusion, realized-vol bursts, Woodie/Fib/3-day pivots) strictly blind on 2020-Nov 2026 (no Dec 2026 peeking).
# Key findings:
#   - m1_cmo (Chande Momentum Oscillator) unfiltered: +294.4R on 1 slot, SR 2.43.
#   - m1_frama (Ehlers FRAMA) in trends: +283.5R, SR 2.55; m1_quadpower in trends: +275.7R, SR 2.53.
#   - m1_hurst_trend (H > 0.54): +272.6R, PF 1.77, +35R in 2026; m1_rv_break_ask3: SR 2.66, PF 1.96 (no VXN/noise area).
#   - Shifting ultra-low-drawdown mixes from offset -0.50 to -0.25 lifts R/slot by ~20-25% while keeping dd_d < 4.2%.

def m1_cmo(d, spec, n=60, edge=25.0, k=0.5, hold=True):
    """Chande Momentum Oscillator on 1-minute closes: 100 * (sum up - sum down) / (sum up + sum down), beyond k noise areas."""
    diff = pd.Series(d["c1"].astype(float)).diff()
    su, sd = diff.clip(lower=0).rolling(n).sum(), (-diff.clip(upper=0)).rolling(n).sum()
    with np.errstate(divide="ignore", invalid="ignore"):
        cmo = _m1_on_slots(d, (100.0 * (su - sd) / (su + sd + 1e-12)).values)
    up, dn = _away(d, k)
    with np.errstate(invalid="ignore"):
        return _exit_mode(d, spec, (cmo > edge) & up, (cmo < -edge) & dn, hold)


def m1_frama(d, spec, n=32, k=0.5, hold=True):
    """Ehlers Fractal Adaptive Moving Average on 1-minute OHLC bars, adapting alpha to local fractal dimension D."""
    half = max(1, n // 2)
    h, l, c = pd.Series(d["h1"].astype(float)), pd.Series(d["l1"].astype(float)), d["c1"].astype(float)
    n1 = (h.rolling(half).max() - l.rolling(half).min()) / half
    n2 = (h.shift(half).rolling(half).max() - l.shift(half).rolling(half).min()) / half
    n3 = (h.rolling(2 * half).max() - l.rolling(2 * half).min()) / (2 * half)
    with np.errstate(divide="ignore", invalid="ignore"):
        D = (np.log(n1 + n2) - np.log(n3)) / np.log(2.0)
    alpha = np.clip(np.exp(-4.6 * (np.clip(np.nan_to_num(D.values, nan=1.5), 1.0, 2.0) - 1.0)), 0.01, 1.0)
    frama = np.empty_like(c)
    frama[0] = c[0]
    for i in range(1, len(c)):  # shortcut: plain causal loop over M1 array (~1s)
        frama[i] = alpha[i] * c[i] + (1.0 - alpha[i]) * frama[i - 1]
    slope = pd.Series(frama).diff(10).values
    ug = _m1_on_slots(d, ((c > frama) & (slope > 0)).astype(float)) > 0.5
    dg = _m1_on_slots(d, ((c < frama) & (slope < 0)).astype(float)) > 0.5
    up, dn = _away(d, k)
    return _exit_mode(d, spec, ug & up, dg & dn, hold)


def m1_hurst_trend(d, spec, win=120, h_min=0.54, k=0.6, hold=True):
    """Causal rescaled-variance Hurst exponent on 1-minute returns: 0.5 * ln(Var(8m) / Var(1m)) / ln(8) > h_min."""
    r = pd.Series(_m1_rets(d))
    v1 = r.rolling(win, min_periods=40).var()
    v8 = r.rolling(8).sum().rolling(win, min_periods=40).var()
    with np.errstate(divide="ignore", invalid="ignore"):
        hg = _m1_on_slots(d, (0.5 * np.log(np.maximum(v8 / (v1 + 1e-16), 1e-12)) / np.log(8.0)).values)
    up, dn = _away(d, k)
    with np.errstate(invalid="ignore"):
        return _exit_mode(d, spec, (hg > h_min) & up, (hg > h_min) & dn, hold)


def orb_noise(d, spec, ib="10:00", k=0.75, hold=True):
    """Opening-range breakout fused with noise-area bands (Tok6Flow0/orb-noise-bands inspired)."""
    kk = _slot(ib)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        H = np.nanmax(_g(d, d["h5"])[:, :kk + 1], axis=1)[:, None]
        L = np.nanmin(_g(d, d["l5"])[:, :kk + 1], axis=1)[:, None]
    after = (np.arange(E.SLOTS) > kk)[None, :]
    up, dn = _away(d, k)
    with np.errstate(invalid="ignore"):
        return _exit_mode(d, spec, after & (d["C"] > H) & up, after & (d["C"] < L) & dn, hold)


def m1_gamma_late(d, spec, fast=15, slow=120, vr_mult=1.25, k=0.5, hold=True):
    """Intraday volatility-burst continuation (ndx-0dte-gamma-imbalance inspired): fast/slow 1m std ratio > vr_mult."""
    r = pd.Series(_m1_rets(d))
    rv_spike = _m1_on_slots(d, (r.rolling(fast, min_periods=5).std() / (r.rolling(slow, min_periods=30).std() + 1e-8)).values)
    burst = _m1_on_slots(d, r.rolling(fast, min_periods=5).sum().values)
    up, dn = _away(d, k)
    with np.errstate(invalid="ignore"):
        return _exit_mode(d, spec, (rv_spike > vr_mult) & (burst > 0) & up, (rv_spike > vr_mult) & (burst < 0) & dn, hold)


def m1_rv_break(d, spec, look=120, z_in=1.2, hold=True):
    """Self-normalizing 1-minute realized-volatility breakout (no VXN, no 14-day noise area)."""
    sig = _m1_on_slots(d, pd.Series(_m1_rets(d)).rolling(look, min_periods=30).std().values + 1e-8)
    with np.errstate(divide="ignore", invalid="ignore"):
        z = np.log(d["C"] / d["O"][:, None]) / (sig * np.sqrt((SLOT_MIN - 570)[None, :]))
        return _exit_mode(d, spec, z > z_in, z < -z_in, hold)


def m1_quadpower(d, spec, half=30, edge=0.35, k=0.5, hold=True):
    """Signed 4-consecutive same-sign 1-minute return energy (EWMA of sqrt(|r_t r_{t-1} r_{t-2} r_{t-3}|)), beyond k noise areas."""
    r = _m1_rets(d)
    r1, r2, r3 = np.r_[0.0, r[:-1]], np.r_[0.0, 0.0, r[:-2]], np.r_[0.0, 0.0, 0.0, r[:-3]]
    e = np.sqrt(np.abs(r * r1 * r2 * r3))
    pos = pd.Series(np.where((r > 0) & (r1 > 0) & (r2 > 0) & (r3 > 0), e, 0.0)).ewm(halflife=half, adjust=False).mean().values
    neg = pd.Series(np.where((r < 0) & (r1 < 0) & (r2 < 0) & (r3 < 0), e, 0.0)).ewm(halflife=half, adjust=False).mean().values
    x, (up, dn) = _m1_on_slots(d, (pos - neg) / (pos + neg + 1e-16)), _away(d, k)
    with np.errstate(invalid="ignore"):
        return _exit_mode(d, spec, (x > edge) & up, (x < -edge) & dn, hold)


def prev_close_bp(d, spec, half=30, edge=0.35, k=0.75, hold=True):
    """Signed 1-minute bipower energy anchored to the prior session close (captures gap-and-trend sessions)."""
    r = _m1_rets(d)
    rp = np.r_[0.0, r[:-1]]
    pos = pd.Series(np.where((r > 0) & (rp > 0), r * rp, 0.0)).ewm(halflife=half, adjust=False).mean().values
    neg = pd.Series(np.where((r < 0) & (rp < 0), r * rp, 0.0)).ewm(halflife=half, adjust=False).mean().values
    x, m, P = _m1_on_slots(d, (pos - neg) / (pos + neg + 1e-16)), _noise(14) * k, d["P"][:, None]
    with np.errstate(invalid="ignore"):
        up, dn = (x > edge) & (d["C"] > P * (1 + m)), (x < -edge) & (d["C"] < P * (1 - m))
        if hold:
            return _held(d, spec, up, dn, _empty(d), _empty(d))
        return _held(d, spec, up, dn, d["C"] < P, d["C"] > P)


def m1_persist(d, spec, half=30, edge=0.25, k=0.5, hold=True):
    """Sign-transition persistence: EWMA of same-sign up minus down 1m moves over same-sign plus alternating moves."""
    r = _m1_rets(d)
    rp = np.r_[0.0, r[:-1]]
    same_up = pd.Series(np.where((r > 0) & (rp > 0), np.abs(r), 0.0)).ewm(halflife=half, adjust=False).mean().values
    same_dn = pd.Series(np.where((r < 0) & (rp < 0), np.abs(r), 0.0)).ewm(halflife=half, adjust=False).mean().values
    alt = pd.Series(np.where(r * rp < 0, np.abs(r), 0.0)).ewm(halflife=half, adjust=False).mean().values
    x, (up, dn) = _m1_on_slots(d, (same_up - same_dn) / (same_up + same_dn + alt + 1e-12)), _away(d, k)
    with np.errstate(invalid="ignore"):
        return _exit_mode(d, spec, (x > edge) & up, (x < -edge) & dn, hold)


def woodie_break(d, spec, hold=True):
    """Woodie's pivot breakout (weights prior close twice: W = (H + L + 2C) / 4; R1 = 2W - L, S1 = 2W - H)."""
    H, L, P = _prior_day(d)
    W = (H + L + 2 * P) / 4
    with np.errstate(invalid="ignore"):
        return _exit_mode(d, spec, d["C"] > 2 * W - L, d["C"] < 2 * W - H, hold)


_R24 = "Round 24: external quant/repo signals and -0.25 ITM strikes (screened blind to Dec 2026)"
_CMO = _new("x", "M1 Chande momentum", m1_cmo)
_FRAMA = _new("x", "M1 Ehlers FRAMA", m1_frama)
_HURST = _new("x", "M1 Hurst persistence", m1_hurst_trend)
_ORBN = _new("x", "ORB + noise bands", orb_noise)
_GAM = _new("x", "M1 vol-burst continuation", m1_gamma_late)
_RVB = _new("x", "M1 realized-vol breakout", m1_rv_break)
_QP = _new("x", "M1 quadpower energy", m1_quadpower)
_PCBP = _new("x", "prior-close M1 bipower", prev_close_bp)
_PRS = _new("x", "M1 sign persistence", m1_persist)
_WOD = _new("x", "Woodie pivot break", woodie_break)
_RULE.update(
    cmo="1-minute Chande Momentum Oscillator (60-min window) passes 25 with the price half a noise area from the open" + _HELD_NOTE,
    frama="Ehlers Fractal Adaptive Moving Average (32-min) rising with price beyond it and half a noise area from the open" + _HELD_NOTE,
    hurst="1-minute rescaled-variance Hurst exponent (120-min) above 0.54 with the price 0.6 noise areas from the open" + _HELD_NOTE,
    orbn="opening-range breakout (09:30-10:00) fused with 0.75 noise areas from the open" + _HELD_NOTE,
    gam="1-minute volatility-burst continuation: 15-min std > 1.25 * 120-min std in the burst's direction, half a noise area from the open" + _HELD_NOTE,
    rvb="1-minute realized-volatility breakout: move from open exceeds 1.2 * trailing 120-min std * sqrt(elapsed minutes)" + _HELD_NOTE,
    qp="1-minute quadpower energy: EWMA (30-min half-life) of 4-bar same-sign sqrt(|r_t r_{t-1} r_{t-2} r_{t-3}|) passes 0.35 beyond half a noise area" + _HELD_NOTE,
    pcbp="prior-close anchored 1-minute bipower: EWMA (30-min) passes 0.35 with price 0.75 noise areas from yesterday's close" + _HELD_NOTE,
    prs="1-minute sign persistence: EWMA (30-min) of same-sign minus opposite-sign runs normalized by total activity passes 0.25 beyond half a noise area" + _HELD_NOTE,
    wod="Woodie's pivot breakout (W = (H + L + 2C) / 4; R1 = 2W - L, S1 = 2W - H)" + _HELD_NOTE,
)
_RULE.update({
    "cmo_38": _RULE["cmo"] + _TR,
    "frama_38": _RULE["frama"] + _TR,
    "hurst_pm": _RULE["hurst"] + _PM,
    "orbn_pm": _RULE["orbn"] + _PM,
    "gam_pm": _RULE["gam"] + _PM,
    "rvb_ask3": _RULE["rvb"] + _LIST.format("three"),
    "qp_38": _RULE["qp"] + _TR,
    "pcbp_38": _RULE["pcbp"] + _TR,
    "prs_ask3": _RULE["prs"] + _LIST.format("three"),
    "prs_pm": _RULE["prs"] + _PM,
    "wod_pm": _RULE["wod"] + _PM,
})
_R24_BOOKS = dict(
    cmo_38=_T38(_CMO),
    frama_38=_T38(_FRAMA),
    hurst=_HURST,
    hurst_pm=_late(_HURST, "x"),
    orbn_pm=_late(_ORBN, "x"),
    gam_pm=_late(_GAM, "x"),
    rvb_ask3=_ask(_RVB, 3),
    qp_38=_T38(_QP),
    pcbp_38=_T38(_PCBP),
    prs_ask3=_ask(_PRS, 3),
    prs_pm=_late(_PRS, "x"),
    wod_pm=_late(_WOD, "x"),
    noise_ask3=_NOISE3("x"),
    noise_pm=_late(_NOISE_B, "x"),
    round_ask2_pm=_ROUND2("x"),
    cam_pm=_late(_CAM_IN("x"), "x"),
    rev_ask3=_REV3("x"),
    stack_38=_T38(_STACK),
)


def _round24(key, trial, name, idea, books, exit_time="15:30", offset=-0.5):
    members = [_as(_R24_BOOKS[b], key + chr(97 + i), exit_time=exit_time, offset=offset) for i, b in enumerate(books)]
    note = _CAP + (f" All positions close by {exit_time}." if exit_time != "15:30" else "")
    s = _fifteen(key, name, idea, [(b, offset) for b in books], [], None, 2, *members, source=f"{_R24}, {trial}", note=note)
    if offset == -0.25:
        s = replace(s, rules=s.rules.replace("half a move in", "a quarter move in"))
    return replace(s, spec=replace(s.spec, exit_time=exit_time, offset=offset))


STRATEGIES += [
    _round24("N316", "Q1844", "Prior-close M1 bipower, checklist M1 RV breakout, afternoon Hurst and M1 sign persistence",
             "All-new mix pairing prior-close bipower with self-normalizing RV breakout, Hurst persistence and sign runs.",
             ("pcbp_38", "rvb_ask3", "hurst_pm", "prs_pm"), offset=-0.25),
    _round24("N317", "Q1846", "M1 Chande momentum, checklist M1 sign persistence, afternoon Hurst and Woodie pivots",
             "All-new mix combining Chande Momentum Oscillator, run persistence, Hurst and Woodie's pivot breakout.",
             ("cmo_38", "prs_ask3", "hurst_pm", "wod_pm"), offset=-0.25),
    _round24("N318", "Q1848", "M1 Hurst persistence, checklist M1 RV breakout and afternoon noise break",
             "Minimal 3-rule mix pairing Hurst persistence (+35R in 2026) with VXN-free realized-vol breakout.",
             ("hurst", "rvb_ask3", "noise_pm"), offset=-0.25),
    _round24("N319", "Q1850", "M1 Ehlers FRAMA, checklist stop-and-reverse and afternoon Hurst persistence",
             "Ehlers Fractal Adaptive Moving Average paired with stop-and-reverse and afternoon Hurst persistence.",
             ("frama_38", "rev_ask3", "hurst_pm"), offset=-0.25),
    _round24("N320", "Q1783", "M1 quadpower, checklist M1 RV breakout, afternoon Hurst and M1 vol-burst continuation",
             "All-new 0.5-ITM mix with 4-bar same-sign energy, RV breakout, Hurst and late volatility-burst continuation.",
             ("qp_38", "rvb_ask3", "hurst_pm", "gam_pm"), offset=-0.5),
    _round24("N321", "Q1856", "M1 Chande momentum, checklist noise break, afternoon Camarilla and Hurst persistence",
             "Highest-Sharpe buy-only mix (3.10 blind): Chande Momentum Oscillator with afternoon Camarilla and Hurst, held to 15:55.",
             ("cmo_38", "noise_ask3", "cam_pm", "hurst_pm"), exit_time="15:55", offset=-0.5),
    _round24("N322", "Q1851", "M1 Hurst persistence, checklist noise break, afternoon round strikes and noise break",
             "Morning Hurst persistence paired with round strikes and noise break at -0.25 ITM.",
             ("hurst", "noise_ask3", "round_ask2_pm", "noise_pm"), offset=-0.25),
    _round24("N323", "Q1861", "Four timeframes, checklist M1 sign persistence, afternoon round strikes and noise break",
             "Swap tripower for 1-minute sign-transition persistence beside N279's four-timeframe rule at -0.25 ITM.",
             ("stack_38", "prs_ask3", "round_ask2_pm", "noise_pm"), offset=-0.25),
    _round24("N324", "Q1862", "M1 Chande momentum, checklist noise break and afternoon noise break",
             "Minimal 3-rule Chande Momentum Oscillator mix at -0.25 ITM.",
             ("cmo_38", "noise_ask3", "noise_pm"), offset=-0.25),
    _round24("N325", "Q1778", "M1 Ehlers FRAMA, checklist M1 RV breakout, afternoon Hurst and ORB+noise bands",
             "All-new 0.5-ITM mix combining FRAMA, RV breakout, Hurst and opening-range noise-band fusion.",
             ("frama_38", "rvb_ask3", "hurst_pm", "orbn_pm"), offset=-0.5),
]

# ---------------------------------------------------------------- round 25: trend tests from statistics and signal processing
# The user: ten more, with signals from anywhere, at least one of them in the top 5 at 16 of 19. 168 variants were logged
# (Q2500-Q2667), all on January 2020 - November 2026, and N326-N335 were committed before their December 2026 was looked at.
# Thresholds were set by how often a signal fires, not by what it earned. What the search found:
#   1. Every one of these trend tests earns +150R to +280R alone, because each buys the same thing: a day already going one way.
#   2. The Dickey-Fuller test for explosive prices and the overnight range broken the night's way make the calmest mixes.
#   3. A strike a quarter move in the money instead of half adds about a quarter to R and takes some off the Sharpe ratio: it is
#      leverage, not a better signal.
#   4. With a coin choosing call or put these entries still make 30% to 40% of their R on this model: it prices options a
#      little under what QQQ then did.
# Not kept: Ehlers' Trendflex and the nearest-neighbour model of similar past days, the weakest two in a mix.

@njit(cache=True)
def _tau(c, n):
    """Kendall's tau of the last n values against time: rising pairs minus falling pairs, over all pairs."""
    out, s, pairs = np.full(len(c), np.nan), 0.0, n * (n - 1) / 2
    for t in range(len(c)):
        for j in range(max(0, t - n + 1), t):
            s += np.sign(c[t] - c[j])
        if t >= n:
            for j in range(t - n + 1, t):
                s -= np.sign(c[j] - c[t - n])
        if t >= n - 1:
            out[t] = s / pairs
    return out


def kendall(d, spec, n=60, tau=0.55, k=0.5, hold=True):
    """Mann (1945) and Kendall's trend test on the last n one-minute closes: rising pairs less falling pairs over all pairs."""
    x, (up, dn) = _m1_on_slots(d, _tau(d["c1"].astype(np.float64), n)), _away(d, k)
    with np.errstate(invalid="ignore"):
        return _exit_mode(d, spec, (x > tau) & up, (x < -tau) & dn, hold)


def _m1_z(d, look=120) -> np.ndarray:
    """One-minute returns over their own exponentially weighted deviation up to the minute before."""
    r = _m1_rets(d)
    sd = np.sqrt(pd.Series(r * r).ewm(halflife=look, adjust=False).mean().shift(1).values)
    return np.clip(np.nan_to_num(r / (sd + 1e-7)), -4, 4)


@njit(cache=True)
def _wonham(z, drift, stay):
    """Log-odds that the hidden drift is +drift rather than -drift a minute, when it lasts `stay` minutes on average."""
    out, x, p = np.empty(len(z)), 0.0, 1 - 1 / stay
    for t in range(len(z)):
        e = np.exp(x)
        x = np.log((p * e + 1 - p) / ((1 - p) * e + p)) + 2 * drift * z[t]
        out[t] = x
    return out


def regime_filter(d, spec, drift=0.1, stay=120.0, p_in=0.75, k=0.5, hold=True):
    """Dai, Zhang & Zhu (2010), trend following under regime switching: a Wonham filter's probability that the hidden
    trend is up (down) passes p_in."""
    x, (up, dn) = _m1_on_slots(d, _wonham(_m1_z(d), drift, stay)), _away(d, k)
    edge = np.log(p_in / (1 - p_in))
    with np.errstate(invalid="ignore"):
        return _exit_mode(d, spec, (x > edge) & up, (x < -edge) & dn, hold)


@njit(cache=True)
def _glr(z, n_min, n_max):
    """The largest and the smallest drift t-statistic over every window of n_min to n_max minutes that ends now."""
    hi, lo = np.zeros(len(z)), np.zeros(len(z))
    for t in range(n_max, len(z)):
        s = 0.0
        for j in range(n_max):
            s += z[t - j]
            if j + 1 >= n_min:
                x = s / np.sqrt(j + 1)
                hi[t], lo[t] = max(hi[t], x), min(lo[t], x)
    return hi, lo


def change_point(d, spec, n_min=20, n_max=240, t_in=2.2, k=0.5, hold=True):
    """Siegmund & Venkatraman's (1995) generalised likelihood ratio: the drift since the most likely change point, among all
    n_min to n_max minutes back, is t_in deviations from none, and larger than the best drift the other way."""
    hi, lo = (_m1_on_slots(d, x) for x in _glr(_m1_z(d), n_min, n_max))
    up, dn = _away(d, k)
    with np.errstate(invalid="ignore"):
        return _exit_mode(d, spec, (hi > t_in) & (hi > -lo) & up, (lo < -t_in) & (-lo > hi) & dn, hold)


@njit(cache=True)
def _holt(y, a, b):
    out, lev, slope = np.zeros(len(y)), y[0], 0.0
    for t in range(1, len(y)):
        new = lev + slope + a * (y[t] - lev - slope)
        slope += b * (new - lev - slope)
        lev = new
        out[t] = slope
    return out


def kalman_slope(d, spec, a=0.1, b=0.02, t_in=0.09, k=0.5, hold=True):
    """A local linear trend's steady-state Kalman filter (Harvey 1989; Holt's level and slope) on the summed, scaled
    one-minute returns: the slope, in deviations a minute, passes t_in."""
    x, (up, dn) = _m1_on_slots(d, _holt(np.cumsum(_m1_z(d)), a, b)), _away(d, k)
    with np.errstate(invalid="ignore"):
        return _exit_mode(d, spec, (x > t_in) & up, (x < -t_in) & dn, hold)


@njit(cache=True)
def _sadf(y, at, n_min, n_max):
    """Per index in `at`: the largest Dickey-Fuller t-statistic over windows of n_min to n_max candles that end there."""
    out = np.full(len(at), np.nan)
    for i in range(len(at)):
        t = at[i]
        if t < n_max + 1:
            continue
        best, sx, sd, sxx, sxd, sdd = -np.inf, 0.0, 0.0, 0.0, 0.0, 0.0
        for m in range(1, n_max + 1):
            x, dy = y[t - m] - y[t], y[t - m + 1] - y[t - m]
            sx, sd, sxx, sxd, sdd = sx + x, sd + dy, sxx + x * x, sxd + x * dy, sdd + dy * dy
            if m >= n_min:
                vx, cxd, vd = sxx - sx * sx / m, sxd - sx * sd / m, sdd - sd * sd / m
                if vx > 0:
                    b = cxd / vx
                    s2 = (vd - b * cxd) / (m - 2)
                    if s2 > 0:
                        best = max(best, b / np.sqrt(s2 / vx))
        out[i] = best
    return out


def explosive(d, spec, n_min=12, n_max=78, t_in=0.4, k=0.5, hold=True):
    """Phillips, Wu & Yu's (2011) test for explosive prices: the supremum of Dickey-Fuller t-statistics over windows of
    n_min to n_max candles passes t_in, taken the way of the move since the open."""
    J = d["J"]
    x = np.full(J.shape, np.nan)
    x[J >= 0] = _sadf(np.log(d["c5"]).astype(np.float64), J[J >= 0].astype(np.int64), n_min, n_max)
    up, dn = _away(d, k)
    with np.errstate(invalid="ignore"):
        return _exit_mode(d, spec, (x > t_in) & up, (x > t_in) & dn, hold)


def _session_m1(d) -> np.ndarray:
    """(session, minute after 09:30) closes: column j closes at 09:31 + j. Gaps keep the last price."""
    i = np.searchsorted(d["day0"], d["t1"], "right") - 1
    pos = d["t1"] - d["day0"][i.clip(min=0)] - 570
    ok = (i >= 0) & (pos >= 0) & (pos < 390)
    m = np.full((len(d["day0"]), 390), np.nan)
    m[i[ok], pos[ok]] = d["c1"][ok]
    return pd.DataFrame(m).T.ffill().T.values


_AT_SLOT = 5 * np.arange(E.SLOTS) + 4  # the column of _session_m1 whose minute ends the slot


def records(d, spec, n=60, need=8, k=0.5, hold=True):
    """Record statistics (Wergen 2013): one-minute closes at a new session high in the last n minutes, less those at a new low."""
    m = _session_m1(d)
    x = np.nan_to_num(m, nan=-np.inf), np.nan_to_num(m, nan=np.inf)
    hi, lo = np.maximum.accumulate(x[0], axis=1), np.minimum.accumulate(x[1], axis=1)
    net = np.zeros(m.shape)
    net[:, 1:] = (hi[:, 1:] > hi[:, :-1]) * 1.0 - (lo[:, 1:] < lo[:, :-1]) * 1.0
    c = np.cumsum(net, axis=1)
    c[:, n:] = c[:, n:] - c[:, :-n].copy()
    x, (up, dn) = np.where(d["J"] >= 0, c[:, _AT_SLOT], np.nan), _away(d, k)
    with np.errstate(invalid="ignore"):
        return _exit_mode(d, spec, (x >= need) & up, (x <= -need) & dn, hold)


def pain_ratio(d, spec, ratio=1.5, k=0.5, hold=True):
    """The day's gain over its pain (Magdon-Ismail & Atiya's 2004 Calmar scaling, inside one session): the move since the
    open over the worst one-minute pullback against it so far."""
    m = np.log(_session_m1(d) / d["O"][:, None])
    m0 = np.nan_to_num(m)
    fall = np.maximum.accumulate(np.maximum.accumulate(np.maximum(m0, 0), axis=1) - m0, axis=1)
    rise = np.maximum.accumulate(m0 - np.minimum.accumulate(np.minimum(m0, 0), axis=1), axis=1)
    on, (up, dn) = d["J"] >= 0, _away(d, k)
    with np.errstate(invalid="ignore"):
        a = on & (m > ratio * fall)[:, _AT_SLOT]
        b = on & (-m > ratio * rise)[:, _AT_SLOT]
        return _exit_mode(d, spec, a & up, b & dn, hold)


def ordinal(d, spec, half=30, edge=0.1, k=0.5, hold=True):
    """Bandt & Pompe's (2002) ordinal patterns: the faded share of three one-minute closes in rising order less that in
    falling order."""
    r = np.sign(_m1_rets(d))
    p = np.r_[0.0, r[:-1]]
    x = _m1_on_slots(d, pd.Series(1.0 * ((r > 0) & (p > 0)) - 1.0 * ((r < 0) & (p < 0))).ewm(halflife=half, adjust=False).mean().values)
    up, dn = _away(d, k)
    with np.errstate(invalid="ignore"):
        return _exit_mode(d, spec, (x > edge) & up, (x < -edge) & dn, hold)


def twap_ride(d, spec, n=12, k=0.5, hold=True):
    """Zarattini & Aziz's (2023) VWAP trend rule without volume: the last n candles all closed on one side of the session's
    average price so far."""
    m, C = _session_m1(d), d["C"]
    avg = (np.nancumsum(m, axis=1) / np.arange(1, 391))[:, _AT_SLOT]
    run = lambda a: pd.DataFrame(a.astype(float)).T.rolling(n).sum().T.values == n
    up, dn = _away(d, k)
    with np.errstate(invalid="ignore"):
        return _exit_mode(d, spec, run(C > avg) & up, run(C < avg) & dn, hold)


def implied_move(d, spec, k=0.45, hold=True):
    """The straddle's break-even: a close further from the open than k of the day's move that VXN priced the evening before.
    The line does not widen with the clock."""
    C, O, m = d["C"], d["O"][:, None], (k * d["vol"] / np.sqrt(252))[:, None]
    with np.errstate(invalid="ignore"):
        return _exit_mode(d, spec, C > O * (1 + m), C < O * (1 - m), hold)


def overnight_agrees(d, spec, clear=0.0, hold=True):
    """The overnight range, broken the way the night itself went (09:30 open against the prior close)."""
    (H, L), O, P, C = _overnight(d), d["O"][:, None], d["P"][:, None], d["C"]
    w = clear * (H - L)
    with np.errstate(invalid="ignore"):
        return _exit_mode(d, spec, (C > H + w) & (O > P), (C < L - w) & (O < P), hold)


_R25 = "Round 25: trend tests from statistics and signal processing (screened blind to Dec 2026)"
_NEAR_OPEN = ", with the price half a noise area from the open the same way" + _HELD_NOTE
_RULE.update(
    ken="Kendall's tau of the last 60 one-minute closes against time passes 0.55" + _NEAR_OPEN,
    reg="a two-state Wonham filter on one-minute returns gives the up (down) trend over 75%" + _NEAR_OPEN,
    chg="the drift since the likeliest change point of the last 20 to 240 minutes is over 2.2 deviations from none" + _NEAR_OPEN,
    kal="a Kalman filter's slope of the last one-minute returns passes 0.09 deviations a minute" + _NEAR_OPEN,
    exp="the largest Dickey-Fuller t-statistic over the last 12 to 78 candles passes 0.4, so prices are explosive" + _NEAR_OPEN,
    rec="at least 8 more one-minute closes at a new session high than at a new low in the last hour (the mirror for puts)" + _NEAR_OPEN,
    pain="the move since the open is over 1.5 times its worst pullback so far" + _NEAR_OPEN,
    ord="three one-minute closes in rising order outnumber falling ones by a faded 10% of minutes" + _NEAR_OPEN,
    twap="the last 12 candles all closed on one side of the session's average price" + _NEAR_OPEN,
    impl="a close beyond the open by 0.45 of the day's move VXN priced the evening before" + _HELD_NOTE,
    ovn="a close beyond the 18:00-09:30 range on the side the session opened from the prior close" + _HELD_NOTE,
)
_RULE.update({f"{k}_38": _RULE[k] + _TR for k in ("exp", "ovn", "reg", "ord")})
_RULE.update({f"{k}_ask3": _RULE[k] + _LIST.format("three") for k in ("exp", "pain", "ken", "ovn", "twap")})
_RULE.update({f"{k}_pm": _RULE[k] + _PM for k in ("impl", "chg", "rec", "kal")})
_R25_SIGNALS = dict(ken=kendall, reg=regime_filter, chg=change_point, kal=kalman_slope, exp=explosive, rec=records, pain=pain_ratio,
                    ord=ordinal, twap=twap_ride, impl=implied_move, ovn=overnight_agrees)


def _r25_book(name):
    signal, *how = name.split("_")
    m = _new("x", signal, _R25_SIGNALS[signal])
    flow = lambda m: _storm(m, "x", -0.5, ("flow", 0.3))
    return {"38": _T38, "ask3": lambda m: _ask(m, 3), "pm": lambda m: _late(m, "x"), "fask": lambda m: flow(_ask(m, 3)),
            "fpm": lambda m: flow(_late(m, "x")), "fnoon": lambda m: flow(_as(m, "x", window_start="12:00"))}[how[0]](m)


def _round25(key, trial, name, idea, books, slots=2, offset=-0.25):
    members = [_as(_r25_book(b), key + chr(97 + i), offset=offset) for i, b in enumerate(books)]
    s = _fifteen(key, name, idea, [(b, offset) for b in books], [], None, slots, *members, source=f"{_R25}, {trial}", note=_CAP)
    rules = s.rules.replace("half a move in", "a quarter move in") if offset == -0.25 else s.rules
    return replace(s, rules=rules, spec=replace(s.spec, offset=offset))


STRATEGIES += [
    _round25("N326", "Q2623", "Overnight break, checklist explosive prices, afternoon implied move and change point",
             "A level, a bubble test and a drift test: three different reasons to call it a trend day.",
             ("ovn_38", "exp_ask3", "impl_pm", "chg_pm")),
    _round25("N327", "Q2647", "Overnight break, regime filter, checklist explosive prices, afternoon implied move and change point",
             "N326 with a hidden-trend filter and a third slot.",
             ("ovn_38", "reg_38", "exp_ask3", "impl_pm", "chg_pm"), slots=3),
    _round25("N328", "Q2649", "Explosive prices, checklist Kendall trend and afternoon change point",
             "Three trend tests from statistics, none of which draws a line on the chart.", ("exp_38", "ken_ask3", "chg_pm")),
    _round25("N329", "Q2644", "Explosive prices, checklist pain ratio and afternoon change point",
             "The checklist signal asks for a smooth day instead of a strong one.", ("exp_38", "pain_ask3", "chg_pm")),
    _round25("N330", "Q2650", "Explosive prices, checklist overnight break and afternoon records",
             "Afternoon entries only while new session highs or lows keep coming.", ("exp_38", "ovn_ask3", "rec_pm")),
    _round25("N331", "Q2656", "Overnight break, checklist explosive prices and afternoon Kalman slope",
             "The lowest drawdown of the ten at the nearer strike.", ("ovn_38", "exp_ask3", "kal_pm")),
    _round25("N332", "Q2655", "Overnight break, checklist pain ratio, afternoon change point and records",
             "No explosive-price test at all.", ("ovn_38", "pain_ask3", "chg_pm", "rec_pm")),
    _round25("N333", "Q2659", "Explosive prices, checklist average-price ride and afternoon change point",
             "Zarattini & Aziz's VWAP rule, without the volume this data lacks.", ("exp_38", "twap_ask3", "chg_pm")),
    _round25("N334", "Q2561", "Regime filter, checklist explosive prices, afternoon implied move and change point",
             "The best mix at the usual strike, half a move in the money.", ("reg_38", "exp_ask3", "impl_pm", "chg_pm"), offset=-0.5),
    _round25("N335", "Q2593", "Ordinal patterns, checklist explosive prices, afternoon implied move and change point",
             "N334 with a signal that reads only the order of closes, never their size.",
             ("ord_38", "exp_ask3", "impl_pm", "chg_pm"), offset=-0.5),
]

# ---------------------------------------------------------------- round 26: signals from public trading repositories
# The user: twenty more, from well-researched repositories, modified as needed, until one is in the top 5 at 16 of 19. 475 variants
# were logged (Q2668-Q3142), all on January 2020 - November 2026, and N336-N355 were committed before their December 2026 was looked at;
# five controls came after (Q3143-Q3147).
# Every rule was written again for five-minute decisions on QQQ, without volume. The twenty are the highest R of a list drawn up by rule:
# under 4.4% of whole-day shuffles past 15% at every price level, a lead signal at most three times, no lead and checklist pair twice.
# What the search found:
#   1. Most of the money is in the shared rules, not in the signals. No signal at all, only half a noise area from the open on a
#      trending tape, made +281R (Q2765); the best of 24 signals in its place made +283R (Q2709).
#   2. In a mix the signals lower the drawdowns, not raise the return. The three gates with no signal made +378R, but 24% of whole-day
#      shuffles fell past 15% (Q3137); picky signals on the checklist and in the afternoon bring that to 3%. N336 with its lead
#      signal left out made +351R (Q3139) against +348R with it.
#   3. The repositories' own tests are weaker than their claims. Vilkov's 0DTE package no longer finds a strategy with a positive net
#      Sharpe ratio, and two replications of the noise-area breakout found little left of it after 2024.
#   4. The first version of the irreversibility signal (rows named irr_) mixed up its patterns; it was corrected and screened again
#      (irrev_) before the choice was made. The correction cost R.
# Not kept: LazyBear's WaveTrend, MAMA, Ehlers' continuation index, a market profile, a 90-minute window break and AkiyamaQuant's pullback.

@njit(cache=True)
def _fitted_lines(y, n):
    """Slope and next value of the tightest line under (rows 0, 1) and over (2, 3) the n values before each candle: through the
    value furthest from the regression line, as near its slope as the others allow."""
    out, mid, sxx = np.full((4, len(y)), np.nan), (n - 1) / 2, n * (n * n - 1) / 12
    for t in range(n, len(y)):
        w = y[t - n:t]
        mean, b = w.mean(), 0.0
        for i in range(n):
            b += (i - mid) * w[i] / sxx
        off = np.array([w[i] - mean - b * (i - mid) for i in range(n)])
        for row, p in ((0, off.argmin()), (2, off.argmax())):
            num, den, low, high = 0.0, 0.0, -np.inf, np.inf
            for i in range(n):
                if i != p:
                    g = (w[i] - w[p]) / (i - p)
                    num += (i - p) * (w[i] - w[p])
                    den += (i - p) ** 2
                    if (row == 0) == (i > p):
                        high = min(high, g)
                    else:
                        low = max(low, g)
            slope = min(max(num / den, low), high)
            out[row, t], out[row + 1, t] = slope, w[p] + slope * (n - p)
    return out


def _with_day(d, spec, up, down, k, hold):
    """A signal taken only with the price k noise areas from the open its way."""
    far_up, far_down = _away(d, k)
    return _exit_mode(d, spec, up & far_up, down & far_down, hold)


def _past(d, spec, x, edge, k, hold):
    with np.errstate(invalid="ignore"):
        return _with_day(d, spec, x > edge, x < -edge, k, hold)


_ema = lambda x, n: pd.Series(x).ewm(span=n, adjust=False).mean().values
_minute_of_slot = lambda d: (np.searchsorted(d["t1"], d["day0"][:, None] + E.FIRST_SLOT + 5 * np.arange(E.SLOTS)) - 1).clip(min=0)


def trendline_break(d, spec, n=60, k=0.5, hold=True):
    """neurotrader888/TrendLineAutomation: the last close to leave the channel between the support and resistance lines fitted
    to the n candles before it left on this side."""
    y = np.log(d["c5"]).astype(float)
    lines = _fitted_lines(y, n)
    with np.errstate(invalid="ignore"):
        side = pd.Series(np.where(y > lines[3], 1.0, np.where(y < lines[1], -1.0, np.nan))).ffill().values
    return _past(d, spec, _g(d, side), 0.5, k, hold)


def rising_channel(d, spec, n=48, rise=1.0, k=0.5, hold=True):
    """The same two lines as a trend: over the n candles both climb (fall) more than `rise` standard deviations."""
    y = np.log(d["c5"]).astype(float)
    lines, sd = _fitted_lines(y, n), pd.Series(np.r_[0, np.diff(y)]).rolling(n).std().values * np.sqrt(n)
    with np.errstate(invalid="ignore", divide="ignore"):
        low, high = lines[0] * n / sd, lines[2] * n / sd
        return _with_day(d, spec, _g(d, np.fmin(low, high)) > rise, _g(d, np.fmax(low, high)) < -rise, k, hold)


def range_burst(d, spec, half=6, over=1.25, k=0.5, hold=True):
    """neurotrader888/VolatilityHawkes: candle ranges over their usual size at that clock time (14 sessions), decaying with a
    half-life of `half` candles, pass `over`; the direction is the move since they were last usual."""
    r, C = _g(d, np.log(d["h5"] / d["l5"])), d["C"]
    usual = pd.DataFrame(r).shift(1).rolling(14, min_periods=10).mean().values
    x = pd.DataFrame(np.nan_to_num(r / usual, nan=1.0)).T.ewm(halflife=half, adjust=False).mean().T.values
    calm = pd.DataFrame(np.column_stack([d["O"], np.where(x < 1, C, np.nan)])).T.ffill().T.values[:, 1:]
    with np.errstate(invalid="ignore"):
        return _with_day(d, spec, (x > over) & (C > calm), (x > over) & (C < calm), k, hold)


@njit(cache=True)
def _one_way(c, at, n):
    """Kullback-Leibler divergence between the order patterns of three closes over n minutes and the same minutes reversed."""
    out = np.full(len(at), np.nan)
    for q in range(len(at)):
        t = at[q]
        if t >= n + 2:
            f, g = np.full(8, 0.5), np.full(8, 0.5)
            for i in range(t - n + 1, t + 1):
                x, y, z = c[i - 2], c[i - 1], c[i]
                f[(x < y) + 2 * (y < z) + 4 * (x < z)] += 1
                g[(z < y) + 2 * (y < x) + 4 * (z < x)] += 1
            out[q] = (f * np.log(f / g)).sum() / n
    return out


def irreversible(d, spec, n=60, edge=0.2, k=0.5, hold=True):
    """neurotrader888/TimeSeriesReversibility: the last n minutes look different played backwards, so something other than noise
    drives them; followed the way they went."""
    at = _minute_of_slot(d)
    x = np.where(d["J"] >= 0, _one_way(d["c1"].astype(np.float64), at.ravel(), n).reshape(at.shape), np.nan)
    r = _m1_on_slots(d, pd.Series(_m1_rets(d)).rolling(n).sum().values)
    with np.errstate(invalid="ignore"):
        return _with_day(d, spec, (x > edge) & (r > 0), (x > edge) & (r < 0), k, hold)


def rsi_pca(d, spec, train=504, q=0.8, pcs=3, k=0.5, hold=True):
    """neurotrader888/RSI-PCA: RSI of 2 to 24 candles, their first `pcs` principal components, a regression on the move to
    15:30, fitted every 21 sessions on the `train` before. Followed above (below) the q (1 - q) quantile of its own forecasts."""
    X = np.stack([np.nan_to_num(_g(d, _rsi(d["c5"].astype(float), n)), nan=50.0) for n in range(2, 25)], -1)
    C, live = d["C"], d["J"][:, 6:66] >= 0
    with np.errstate(invalid="ignore"):
        y = np.log(C[:, [_slot("15:30")]] / C) / (d["vol"][:, None] / np.sqrt(252))
    out = np.zeros(C.shape)
    for s in range(train + 30, len(C), 21):
        A, B = X[s - train:s, 6:66][live[s - train:s]], y[s - train:s, 6:66][live[s - train:s]]
        A, B = A[np.isfinite(B)], B[np.isfinite(B)]
        mean, V = A.mean(axis=0), np.linalg.eigh(np.cov(A, rowvar=False))[1][:, ::-1][:, :pcs]
        w = V @ np.linalg.lstsq((A - mean) @ V, B, rcond=None)[0]
        fitted, now = (A - mean) @ w, (X[s:s + 21] - mean) @ w
        out[s:s + 21] = (now > np.quantile(fitted, q)) * 1.0 - (now < np.quantile(fitted, 1 - q)) * 1.0
    return _past(d, spec, np.where(d["J"] >= 0, out, np.nan), 0.5, k, hold)


def carver_breakout(d, spec, f_in=12.0, k=0.5, hold=True):
    """Robert Carver's breakout rule (pysystemtrade): where the close stands in its 20, 40, 80 and 160-candle range, smoothed,
    scaled to forecasts of 10 on average, averaged and capped at 20."""
    p = pd.Series(d["c5"].astype(float))
    parts = [(40 * (p - (hi + lo) / 2) / (hi - lo)).ewm(span=n // 4).mean() * s for n, s in ((20, 0.67), (40, 0.70), (80, 0.73), (160, 0.74))
             for hi, lo in ((p.rolling(n).max(), p.rolling(n).min()),)]
    return _past(d, spec, _g(d, np.clip(sum(parts).values / 4 * 1.1, -20, 20)), f_in, k, hold)


def carver_trend(d, spec, f_in=10.0, k=0.5, hold=True):
    """Carver's normalised momentum: four pairs of averages (8 / 32 to 64 / 256 minutes) of the price with every minute's move
    divided by its volatility, scaled, averaged and capped at 20."""
    p = np.cumsum(_m1_z(d))
    parts = [np.clip((_ema(p, f) - _ema(p, 4 * f)) * s, -20, 20) for f, s in ((8, 5.3), (16, 3.75), (32, 2.65), (64, 1.87))]
    return _past(d, spec, _m1_on_slots(d, np.clip(sum(parts) / 4 * 1.2, -20, 20)), f_in, k, hold)


def carver_accel(d, spec, fast=16, a_in=1.5, k=0.5, hold=True):
    """Carver's acceleration rule: the 16 / 64-minute normalised trend less itself 16 minutes ago."""
    p = np.cumsum(_m1_z(d))
    trend = _ema(p, fast) - _ema(p, 4 * fast)
    return _past(d, spec, _m1_on_slots(d, trend - np.r_[np.zeros(fast), trend[:-fast]]), a_in, k, hold)


def waddah(d, spec, sens=150.0, fast=20, slow=40, n=20, k=0.5, hold=True):
    """Waddah Attar Explosion (jesse-ai/jesse): the MACD line's last step, times `sens`, is wider than the Bollinger Bands."""
    c = d["c5"].astype(float)
    step = np.r_[0, np.diff(_ema(c, fast) - _ema(c, slow))] * sens
    with np.errstate(invalid="ignore", divide="ignore"):
        return _past(d, spec, _g(d, step / (4 * pd.Series(c).rolling(n).std().values)), 1.0, k, hold)


@njit(cache=True)
def _lagged(u):
    v = np.zeros(len(u))
    for i in range(3, len(u)):
        v[i] = u[i] + 0.5 * (v[i - 1] - v[i - 3])
    return v


def damiani(d, spec, thr=1.4, k=0.5, hold=True):
    """Damiani Volatmeter (jesse-ai/jesse): 13 against 40-candle true range is over thr less the ratio of the 20 to the
    100-candle deviation, so the market is awake; the day's direction."""
    c = pd.Series(d["c5"].astype(float))
    before = c.shift(1).fillna(c.iloc[0])
    tr = pd.Series(np.fmax(d["h5"], before) - np.fmin(d["l5"], before))
    atr = lambda n: tr.ewm(alpha=1 / n, adjust=False).mean()
    x = _g(d, _lagged((atr(13) / atr(40)).values) - (thr - c.rolling(20).std() / c.rolling(100).std()).values)
    with np.errstate(invalid="ignore"):
        return _with_day(d, spec, x > 0, x > 0, k, hold)


@njit(cache=True)
def _phase(c, n):
    """Ehlers' correlation angle: the phase of the last n closes against one full cosine and sine wave, never turning back."""
    out, wave = np.zeros(len(c)), 2 * np.pi * np.arange(n) / n
    cos, sin = np.cos(wave), -np.sin(wave)
    for t in range(n, len(c)):
        w = c[t - n + 1:t + 1][::-1] - c[t - n + 1:t + 1].mean()
        a, b = (w * cos).sum(), (w * sin).sum()
        x = 90.0 if b == 0 else 90 + np.degrees(np.arctan(a / b)) - 180 * (b > 0)
        out[t] = out[t - 1] if x < out[t - 1] and out[t - 1] - x < 270 else x
    return out


def market_state(d, spec, n=20, thr=9.0, run=3, k=0.5, hold=True):
    """Ehlers' market state (lavs9/quantwave): for `run` candles the phase angle turned by under thr degrees, so there is a
    trend and no cycle; down while the angle is negative."""
    a = _phase(d["c5"].astype(np.float64), n)
    state = np.where(np.abs(np.r_[99, np.diff(a)]) < thr, np.where(a < 0, -1.0, 1.0), 0.0)
    return _past(d, spec, _g(d, pd.Series(state).rolling(run).mean().values), 0.99, k, hold)


@njit(cache=True)
def _high_pass(p, n):
    a = np.exp(-1.414 * np.pi / n)
    c2, c3 = 2 * a * np.cos(1.414 * np.pi / n), -a * a
    out = np.zeros(len(p))
    for i in range(3, len(p)):
        out[i] = (1 + c2 - c3) / 4 * (p[i] - 2 * p[i - 1] + p[i - 2]) + c2 * out[i - 1] + c3 * out[i - 2]
    return out


def precision_trend(d, spec, slow=250, fast=40, t_in=2.0, k=0.5, hold=True):
    """Ehlers' precision trend (lavs9/quantwave): the gap between a slow and a fast high-pass filter is over t_in average candle
    ranges and still widening."""
    p = d["c5"].astype(np.float64)
    trend = _high_pass(p, slow) - _high_pass(p, fast)
    x, wider = _g(d, trend / d["atr5"]), _g(d, np.r_[0, np.diff(trend)])
    with np.errstate(invalid="ignore"):
        return _with_day(d, spec, (x > t_in) & (wider > 0), (x < -t_in) & (wider < 0), k, hold)


def gap_momentum(d, spec, n=40, sig=20, k=0.8, hold=True):
    """Kaufman's gap momentum (lavs9/quantwave): the sum of the last n sessions' gaps up over that of the gaps down, averaged
    over sig sessions, rose (fell) today."""
    gap = pd.Series(np.nan_to_num(d["O"] / d["P"] - 1))
    ratio = gap.clip(lower=0).rolling(n).sum() / ((-gap).clip(lower=0).rolling(n).sum() + 1e-9)
    turn = np.broadcast_to(ratio.rolling(sig).mean().diff().values[:, None], d["C"].shape)
    return _past(d, spec, turn, 0.0, k, hold)


def patient_noise(d, spec, k=1.0, span=100, bars=4):
    """blackswan-quants/intraday-momentum, Strategy 4: the noise-area breakout on the right side of a `span`-minute average, sold
    only once `bars` closes in a row are back inside the area or the session's average price."""
    C, m = d["C"], _noise(14) * k
    hi, lo = np.fmax(d["O"], d["P"])[:, None] * (1 + m), np.fmin(d["O"], d["P"])[:, None] * (1 - m)
    avg = (np.nancumsum(_session_m1(d), axis=1) / np.arange(1, 391))[:, _AT_SLOT]
    slow, run = _m1_on_slots(d, _ema(d["c1"].astype(float), span)), lambda a: pd.DataFrame(a * 1.0).T.rolling(bars).sum().T.values == bars
    with np.errstate(invalid="ignore"):
        return _held(d, spec, (C > hi) & (C > slow), (C < lo) & (C < slow), run(C < np.fmax(hi, avg)), run(C > np.fmin(lo, avg)))


def minute_break(d, spec, look=5, sma=20, body=0.0003, k=0.5, hold=True):
    """1797346220/qqq-trading-system: in the last five minutes, a one-minute close beyond the `look` minutes before it with a body
    over 0.03%, then another candle its way beyond the sma-minute average."""
    o, h, l, c = (pd.Series(d[x].astype(float)) for x in ("o1", "h1", "l1", "c1"))
    b, mean, before = (c - o) / o, c.rolling(sma).mean(), c.shift(1)
    up = (before > h.shift(2).rolling(look).max()) & (c > mean) & (b > 0) & (b.shift(1) > body)
    down = (before < l.shift(2).rolling(look).min()) & (c < mean) & (b < 0) & (b.shift(1) < -body)
    lately = lambda a: _m1_on_slots(d, a.astype(float).rolling(5).max().values) > 0
    return _with_day(d, spec, lately(up), lately(down), k, hold)


@njit(cache=True)
def _lempel_ziv(s, at, n):
    """Lempel-Ziv (1976) complexity of the last n symbols, over its value for coin flips: phrases never seen before."""
    out = np.full(len(at), np.nan)
    for q in range(len(at)):
        if at[q] < n:
            continue
        b, i, words = s[at[q] - n + 1:at[q] + 1], 0, 0
        while i < n:
            size, seen = 1, True
            while seen and i + size <= n:
                seen = False
                for j in range(i):
                    if (b[j:j + size] == b[i:i + size]).all():
                        seen = True
                        break
                size += seen
            words, i = words + 1, i + size
        out[q] = words * np.log2(n) / n
    return out


def low_entropy(d, spec, n=60, low=1.12, lean=0.1, k=0.5, hold=True):
    """Entropy features (hudson-and-thames/mlfinlab, after Lopez de Prado 2018): the last n minutes' ups and downs repeat
    themselves (Lempel-Ziv complexity under `low`) and lean one way by more than `lean`."""
    r, at = np.sign(_m1_rets(d)), _minute_of_slot(d)
    x = _lempel_ziv((r > 0).astype(np.int8), at.ravel(), n).reshape(at.shape)
    m = _m1_on_slots(d, pd.Series(r).rolling(n).mean().values)
    with np.errstate(invalid="ignore"):
        return _with_day(d, spec, (x < low) & (m > lean), (x < low) & (m < -lean), k, hold)


@njit(cache=True)
def _kama(p, n):
    out = p.copy()
    for i in range(n, len(p)):
        path = np.abs(np.diff(p[i - n:i + 1])).sum()
        speed = (abs(p[i] - p[i - n]) / path if path > 0 else 0.0) * (2 / 3 - 2 / 31) + 2 / 31
        out[i] = out[i - 1] + speed * speed * (p[i] - out[i - 1])
    return out


def kama_slope(d, spec, n=10, look=6, s_in=0.25, k=0.5, hold=True):
    """Kaufman's adaptive average (jesse-ai/jesse), which moves only when the price goes somewhere, rose by s_in average candle
    ranges a candle over `look` candles."""
    x = _kama(d["c5"].astype(np.float64), n)
    return _past(d, spec, _g(d, (x - np.r_[np.full(look, np.nan), x[:-look]]) / look / d["atr5"]), s_in, k, hold)


@njit(cache=True)
def _sight(y, at, n):
    """Of the last n values, those the newest can see over a falling path less those it can see over a rising one."""
    out = np.full(len(at), np.nan)
    for q in range(len(at)):
        t = at[q]
        if t >= n:
            top, bottom, below, above = -np.inf, np.inf, 0, 0
            for j in range(1, n):
                g = (y[t - j] - y[t]) / j
                if g > top:
                    top, above = g, above + 1
                if g < bottom:
                    bottom, below = g, below + 1
            out[q] = below - above
    return out


def visibility(d, spec, n=120, need=6, k=0.5, hold=True):
    """Visibility graph (Lacasa et al. 2008; neurotrader888/TimeSeriesVisibilityGraphs): the last close is linked to at least `need` more of the n minutes
    before it in the graph seen from below than in the one seen from above: after a dip or a slowing rise on an up day."""
    at = _minute_of_slot(d)
    x = _sight(np.log(d["c1"]).astype(np.float64), at.ravel(), n).reshape(at.shape)
    return _past(d, spec, np.where(d["J"] >= 0, x, np.nan), need - 0.5, k, hold)


_R26_SIGNALS = dict(
    tline=trendline_break, chan=rising_channel, burst=range_burst, irr=irreversible, rpca=rsi_pca, cbrk=carver_breakout, ctrd=carver_trend,
    cacc=carver_accel, wad=waddah, dam=damiani, mst=market_state, prec=precision_trend, gapm=gap_momentum, pnoise=patient_noise,
    mbrk=minute_break, lz=low_entropy, kama=kama_slope, vis=visibility)


_R26 = "Round 26: signals from public trading repositories (screened blind to Dec 2026)"
_RULE.update(
    tline="the last close to leave the channel between the support and resistance lines of the 60 candles before it left upward" + _NEAR_OPEN,
    chan="the support and the resistance line of the last 48 candles both climb over one standard deviation" + _NEAR_OPEN,
    burst="candle ranges over their usual size at that clock time, with a 30-minute half-life, pass 1.25, in the direction moved since "
          "they were last usual" + _NEAR_OPEN,
    irr="the order patterns of the last 60 one-minute closes differ from the same hour reversed by over 0.2 (Kullback-Leibler), the "
        "hour's way" + _NEAR_OPEN,
    rpca="a regression on three principal components of the RSI of 2 to 24 candles, refitted every 21 sessions on the 504 before, "
         "forecasts in its own top fifth" + _NEAR_OPEN,
    cbrk="Carver's breakout forecast over 20, 40, 80 and 160 candles passes 12 of 20" + _NEAR_OPEN,
    ctrd="Carver's normalised momentum forecast (8 / 32 to 64 / 256 minutes) passes 10 of 20" + _NEAR_OPEN,
    cacc="Carver's acceleration, the 16 / 64-minute normalised trend less itself 16 minutes ago, passes 1.5" + _NEAR_OPEN,
    wad="Waddah Attar Explosion: 150 times the MACD line's last step is wider than the Bollinger Bands" + _NEAR_OPEN,
    dam="Damiani's volatmeter says the market is awake (threshold 1.4)" + _NEAR_OPEN,
    mst="Ehlers' market state: the correlation angle turned under 9 degrees a candle for three candles" + _NEAR_OPEN,
    prec="Ehlers' precision trend: a 250 less a 40-candle high-pass filter is over 2 average candle ranges and widening" + _NEAR_OPEN,
    gapm="Kaufman's gap momentum: 40 sessions of gaps up over gaps down, averaged over 20 sessions, rose today, with the price 0.8 "
         "noise areas from the open the same way" + _HELD_NOTE,
    pnoise="a close beyond the noise area and the 100-minute average, out after four closes in a row back inside the area or the "
           "session's average price",
    mbrk="within five minutes, a one-minute close with a body over 0.03% beyond the five minutes before it, then another candle its "
         "way beyond the 20-minute average" + _NEAR_OPEN,
    lz="the Lempel-Ziv complexity of the last 60 minutes' ups and downs is under 1.12 and they lean one way by over 10%" + _NEAR_OPEN,
    kama="Kaufman's adaptive average rose over a quarter of an average candle range a candle for half an hour" + _NEAR_OPEN,
    vis="the visibility graph links the last close to at least 6 more of the 120 minutes before it from below than from above, as "
        "after a dip or a slowing rise" + _NEAR_OPEN,
)
_RULE.update({f"{k}_{how}": _RULE[k] + text for k in _R26_SIGNALS for how, text in (("38", _TR), ("ask3", _LIST.format("three")), ("pm", _PM))})
_R25_SIGNALS.update(_R26_SIGNALS)  # so that _r25_book finds them
_round26 = lambda key, trial, *a, **kw: replace(_round25(key, trial, *a, **kw), source=f"{_R26}, {trial}")

STRATEGIES += [
    _round26("N336", "Q2989", "Carver trend, checklist rising channel and afternoon Kaufman average",
             "Carver's futures trend rule, a channel for days with more in their favour, a slow average for the afternoon.",
             ("ctrd_38", "chan_ask3", "kama_pm")),
    _round26("N337", "Q3075", "Trendline break, checklist rising channel and afternoon time irreversibility",
             "Two readings of the same fitted lines, and an afternoon test of whether the hour looks different backwards.",
             ("tline_38", "chan_ask3", "irr_pm")),
    _round26("N338", "Q2984", "Damiani volatmeter, checklist rising channel and afternoon Kaufman average",
             "A volatility gate that only says the market is awake, with two trend filters beside it.",
             ("dam_38", "chan_ask3", "kama_pm")),
    _round26("N339", "Q3083", "Visibility graph, checklist rising channel and afternoon time irreversibility and low entropy",
             "Three signals that read the shape of the path instead of its size, and one channel.",
             ("vis_38", "chan_ask3", "irr_pm", "lz_pm")),
    _round26("N340", "Q3043", "Trendline break, checklist Carver breakout and afternoon Kaufman average",
             "A line on the chart, a position in the range and an adaptive average.",
             ("tline_38", "cbrk_ask3", "kama_pm")),
    _round26("N341", "Q3078", "Trendline break, checklist range burst and afternoon time irreversibility",
             "A trendline, or a burst of range on a good day.",
             ("tline_38", "burst_ask3", "irr_pm")),
    _round26("N342", "Q3091", "Ehlers precision trend, checklist time irreversibility and afternoon Kaufman average",
             "Ehlers' newest trend filter with the irreversibility test on the checklist.",
             ("prec_38", "irr_ask3", "kama_pm")),
    _round26("N343", "Q3084", "One-minute break, checklist rising channel and afternoon time irreversibility",
             "The QQQ 0DTE system's own entry, kept to trending tapes and given two partners.",
             ("mbrk_38", "chan_ask3", "irr_pm")),
    _round26("N344", "Q3039", "RSI-PCA model, checklist patient noise break and afternoon Kaufman average",
             "A model fitted walk-forward, with a patient exit on the checklist signal.",
             ("rpca_38", "pnoise_ask3", "kama_pm")),
    _round26("N345", "Q3094", "Ehlers precision trend, checklist Carver breakout and afternoon time irreversibility",
             "Ehlers in the morning, Carver on the checklist.",
             ("prec_38", "cbrk_ask3", "irr_pm")),
    _round26("N346", "Q3097", "Kaufman gap momentum, Waddah Attar, checklist Kaufman average and afternoon time irreversibility",
             "Overnight gaps as momentum beside a volatility explosion, on three slots.",
             ("gapm_38", "wad_38", "kama_ask3", "irr_pm"), slots=3),
    _round26("N347", "Q2961", "Kaufman gap momentum, Ehlers precision trend, checklist Ehlers market state and afternoon Carver acceleration",
             "Gap momentum, a filter, a phase angle and an acceleration: four different clocks.",
             ("gapm_38", "prec_38", "mst_ask3", "cacc_pm"), slots=3),
    _round26("N348", "Q2963", "Visibility graph, one-minute break, checklist low entropy and afternoon Kaufman average",
             "One-minute signals only, but for the afternoon average.",
             ("vis_38", "mbrk_38", "lz_ask3", "kama_pm"), slots=3),
    _round26("N349", "Q3096", "Ehlers precision trend, checklist range burst and afternoon time irreversibility",
             "N342 with a burst of range on the checklist.",
             ("prec_38", "burst_ask3", "irr_pm")),
    _round26("N350", "Q3116", "Time irreversibility, checklist low entropy and afternoon Kaufman average",
             "Irreversibility first, repetition second, an adaptive average last.",
             ("irr_38", "lz_ask3", "kama_pm")),
    _round26("N351", "Q2887", "Ehlers market state, checklist low entropy and afternoon Kaufman average",
             "Ehlers' phase angle with repetition on the checklist.",
             ("mst_38", "lz_ask3", "kama_pm")),
    _round26("N352", "Q3117", "One-minute break, time irreversibility, checklist visibility graph and afternoon low entropy",
             "One-minute signals only, on three slots.",
             ("mbrk_38", "irr_38", "vis_ask3", "lz_pm"), slots=3),
    _round26("N353", "Q2969", "One-minute break, visibility graph, checklist Ehlers market state and afternoon Kaufman gap momentum",
             "The one-minute entry and the visibility graph share the trending tapes; gaps take the afternoon.",
             ("mbrk_38", "vis_38", "mst_ask3", "gapm_pm"), slots=3),
    _round26("N354", "Q3112", "Kaufman gap momentum, checklist time irreversibility and afternoon Carver trend",
             "Gap momentum with a trend measured in minutes for the afternoon.",
             ("gapm_38", "irr_ask3", "ctrd_pm")),
    _round26("N355", "Q2968", "Visibility graph, Kaufman gap momentum, checklist Kaufman average and afternoon Carver acceleration",
             "The lowest R of the twenty before December was looked at.",
             ("vis_38", "gapm_38", "kama_ask3", "cacc_pm"), slots=3),
]

# ---------------------------------------------------------------- round 27: the option itself, and the shape of the path
# The user: at least ten more, new kinds of quant and options signals first, until one is in the top 5 at 17 of 20. 559 variants were
# logged (Q3148-Q3706): 16 signals under three gates, then 503 mixes in two fixed stages, then controls. All on January 2020 - November 2026,
# and N356-N368 were committed before their December 2026 was looked at. Thresholds were set by how often a signal fires, not by what it
# earned. The thirteen are the whole list a rule drew up: under 4.4% of whole-day shuffles past 15% at every price level, a profit when
# sold after ten minutes, over +324R a slot, highest R first, a lead signal at most three times, no lead and checklist pair twice.
# What the search found:
#   1. Once more the shared rules earn the money and the signals calm it. N356 without its lead signal made +388R against +384R, but 7.6%
#      of whole-day shuffles fell past 15% instead of 4.0%; with no signal at all, +378R and 25.7%.
#   2. Afternoon entries are what loses the ten-minute hold: every afternoon signal alone is down after ten minutes. The change point and
#      bulk flow lose least, and a lead signal that catches a move speeding up makes up for them.
# Not kept: an hour-old option's own gain, canonical valuation, optimal transport, Wald's sequential test, multiplicative weights, the
# overnight / day-session tug of war and the Asia - Europe - New York relay. None was in a mix on the list.

_KEPT: dict = {}


def _once(d, make, *key):
    """make(), once a process for the loaded bars: seconds of work that a nudged strike or clock does not change."""
    if d is not E.load():
        return make()
    if key not in _KEPT:
        _KEPT[key] = make()
    return _KEPT[key]


def _path(d):
    """(session, minute after 09:30) prices 0 to 390: the 09:30 open, then each minute's close."""
    return np.column_stack([d["O"], _session_m1(d)])


def _atm_vol(d):
    """(session, minute after 09:30) -> the at-the-money volatility the engine prices an entry with."""
    k = np.arange(391)
    return d["vol"][:, None] * E.atm_m(570 + k) * E.rv_factor(d["rv_q"], k)


def _model_value(cp, S, K, tau, vol, ref):
    """The model's value before any fit to quotes, so that a signal is the same at all three price levels."""
    x = np.broadcast_arrays(*(np.asarray(a, float) for a in (S, K, tau, vol, ref)))
    S, K, tau, vol, ref = (a.ravel().copy() for a in x)
    ok = np.isfinite(S) & np.isfinite(vol) & np.isfinite(ref) & (S > 0) & (vol > 0)
    S, K, vol, ref = (np.where(ok, a, 1.0) for a in (S, K, vol, ref))
    v = E._prices(cp, S, K, tau, vol, 1.0, ref, E._constants()[0], np.zeros(0), np.zeros(0), np.zeros((1, 0)))
    return np.where(ok, v, np.nan).reshape(x[0].shape)


def straddle_momentum(d, spec, n=10, x_in=0.1, k=0.5, hold=True):
    """Option momentum (Heston, Jones, Khorram, Li & Mo 2023) by the clock (Da, Goyenko & Zhang): at-the-money straddles bought at this
    time of day and sold at 15:30 made over x_in on average over the last n sessions, so owning options is being paid. The side is
    the day's."""
    px, vol, m, end = _path(d), _atm_vol(d), SLOT_MIN - 570, 360
    K, ref = np.round(px[:, m]), d["O"][:, None]
    paid, got = (sum(_model_value(c, px[:, t], K, d["tau"][t], vol[:, t], ref) for c in (1, -1)) for t in (m, [end]))
    with np.errstate(invalid="ignore", divide="ignore"):
        r = np.where(m < end, got / paid - 1, np.nan)
        x = pd.DataFrame(r).rolling(n, min_periods=n // 2).mean().shift(1).values
        return _with_day(d, spec, x > x_in, x > x_in, k, hold)


def gamma_rent(d, spec, n=60, pays=1.5, k=0.5, hold=True):
    """Gamma against theta: the variance QQQ realised over the last n minutes (or since the open) is over `pays` times what the option's
    own volatility charges for those minutes. The side is the day's."""
    y, vol, m1 = np.log(_path(d)), _atm_vol(d), SLOT_MIN - 570
    m0 = np.maximum(m1 - n, 0)
    rv = np.column_stack([np.zeros(len(y)), np.nancumsum(np.diff(y, axis=1) ** 2, axis=1)])
    with np.errstate(invalid="ignore", divide="ignore"):
        x = (rv[:, m1] - rv[:, m0]) / (vol[:, m1] ** 2 * (d["tau"][m0] - d["tau"][m1]))
        return _with_day(d, spec, x > pays, x > pays, k, hold)


def breakeven_pace(d, spec, need=3.0, k=0.5, hold=True):
    """The day's move so far, carried on at the same pace on the option's own clock until 15:30, is over `need` times the time value that
    the option a quarter move in the money costs now."""
    px, vol, m, tau = _path(d), _atm_vol(d), SLOT_MIN - 570, d["tau"]
    S, ref = px[:, m], d["O"][:, None]
    em = vol[:, m] * np.sqrt(tau[m])
    with np.errstate(invalid="ignore", divide="ignore"):
        ahead = (S - px[:, [0]]) * np.maximum(tau[m] - tau[360], 0) / (tau[0] - tau[m])
        call, put = np.round(S * (1 - 0.25 * em)), np.round(S * (1 + 0.25 * em))
        up = ahead > need * (_model_value(1, S, call, tau[m], vol[:, m], ref) - np.maximum(S - call, 0))
        down = -ahead > need * (_model_value(-1, S, put, tau[m], vol[:, m], ref) - np.maximum(put - S, 0))
        return _with_day(d, spec, up, down, k, hold)


def levy_area(d, spec, n=60, a_in=0.1, k=0.5, hold=True):
    """The second level of the path signature (Lyons; Chevyrev & Kormilitsin 2016): the area between the last n minutes of scaled returns
    and their chord, in standard deviations. Above a_in the gain came late: the move is speeding up."""
    y = pd.Series(np.cumsum(_m1_z(d)))
    x = ((y + y.shift(n)) / 2 - y.rolling(n).mean()) / np.sqrt(n)
    return _past(d, spec, _m1_on_slots(d, x.values), a_in, k, hold)


@njit(cache=True)
def _pairs_norm(y, at, p):
    """Per row and position in `at`: the p-norm of all swings so far but the largest, each turning point paired by persistence (a
    smaller swing inside a larger one closes first)."""
    out, st = np.full((y.shape[0], len(at)), np.nan), np.empty(y.shape[1] + 2)
    for i in range(y.shape[0]):
        if not np.isfinite(y[i, 0]):
            continue
        st[0], top, closed, q = y[i, 0], 1, 0.0, 0
        for t in range(1, y.shape[1]):
            x = y[i, t]
            if np.isfinite(x) and x != st[top - 1]:
                if top >= 2 and (st[top - 1] - st[top - 2]) * (x - st[top - 1]) > 0:
                    st[top - 1] = x
                else:
                    st[top] = x
                    top += 1
                while top >= 4:
                    a, b, c = abs(st[top - 3] - st[top - 4]), abs(st[top - 2] - st[top - 3]), abs(st[top - 1] - st[top - 2])
                    if b > a or b > c:
                        break
                    closed += b ** p
                    st[top - 3] = st[top - 1]
                    top -= 2
            while q < len(at) and at[q] == t:
                big, rest = 0.0, 0.0
                for j in range(1, top):
                    big = max(big, abs(st[j] - st[j - 1]))
                    rest += abs(st[j] - st[j - 1]) ** p
                out[i, q] = max(closed + rest - big ** p, 0.0) ** (1 / p)
                q += 1
    return out


def persistence(d, spec, ratio=1.0, p=2.0, k=0.5, hold=True):
    """Persistent homology (after Gidea & Katz 2018): the move since the open is over `ratio` times the p-norm of every smaller swing since
    the open, turning points paired by persistence."""
    y, m = np.log(_path(d)), SLOT_MIN - 570
    with np.errstate(invalid="ignore", divide="ignore"):
        x = (y[:, m] - y[:, [0]]) / _pairs_norm(y, m, p)
    return _past(d, spec, np.where(d["J"] >= 0, x, np.nan), ratio, k, hold)


@njit(cache=True)
def _bocpd(z, hazard, prior, size):
    """Adams & MacKay's recursion for a drift with a N(0, prior) start and unit noise: the drift expected now, averaged over every run
    length up to `size` minutes since the last change."""
    p, s, out = np.zeros(size), np.zeros(size), np.empty(len(z))
    var = 1 / (1 / prior + np.arange(size))
    p[0] = 1.0
    for t in range(len(z)):
        new, sums, change = np.zeros(size), np.zeros(size), 0.0
        for r in range(size):
            if p[r] > 1e-12:
                v, e = 1 + var[r], z[t] - var[r] * s[r]
                w = p[r] * np.exp(-0.5 * e * e / v) / np.sqrt(v)
                change += w * hazard
                new[min(r + 1, size - 1)] += w * (1 - hazard)
        new[0] = change
        sums[1:] = s[:-1] + z[t]
        p, s = new / new.sum(), sums
        out[t] = (p * var * s).sum()
    return out


def bayes_change(d, spec, every=120.0, prior=0.02, m_in=0.06, k=0.5, hold=True):
    """Bayesian online change-point detection (Adams & MacKay 2007) on scaled one-minute returns, changes expected once in `every` minutes:
    the drift expected now, over all the places the last change could have been, passes m_in deviations a minute."""
    x = _once(d, lambda: _m1_on_slots(d, _bocpd(_m1_z(d), 1 / every, prior, 301)), "bocpd", every, prior)
    return _past(d, spec, x, m_in, k, hold)


def _ssa(y, L, comps, ahead):
    """Each row of y embedded in L lags: its `comps` strongest components carried on `ahead` steps by their linear recurrence."""
    X = np.lib.stride_tricks.sliding_window_view(y, L, axis=1)
    U = np.linalg.eigh(np.einsum("mij,mik->mjk", X, X))[1][:, :, -comps:]
    last = np.einsum("mjc,mkc,mk->mj", U, U, X[:, -1])
    now, step = last[:, -1], np.einsum("mjc,mc->mj", U[:, :-1], U[:, -1]) / (1 - (U[:, -1] ** 2).sum(1))[:, None]
    for _ in range(ahead):
        last = np.column_stack([last[:, 1:], (step * last[:, 1:]).sum(1)])
    return last[:, -1] - now


def spectrum(d, spec, n=60, L=20, comps=2, ahead=6, f_in=0.5, k=0.5, hold=True):
    """Singular spectrum analysis (Golyandina, Nekrutkin & Zhigljavsky 2001): the strongest `comps` components of the last n candles, carried
    on `ahead` candles by their own recurrence, rise over f_in average candle ranges."""
    def forecast():
        c, f = np.log(d["c5"].astype(np.float64)), np.full(d["J"].shape, np.nan)
        at = d["J"][d["J"] >= n].astype(np.int64)
        w = c[at[:, None] + np.arange(-n + 1, 1)]
        parts = [_ssa(x - x[:, :1], L, comps, ahead) for x in np.array_split(w, len(w) // 4096 + 1)]
        f[d["J"] >= n] = np.concatenate(parts) / (d["atr5"][at] / d["c5"][at])
        return f
    return _past(d, spec, _once(d, forecast, "ssa", n, L, comps, ahead), f_in, k, hold)


def last_zero(d, spec, p_in=0.2, k=0.5, hold=True):
    """Levy's arcsine law: QQQ last crossed its open so early that a random walk would have done so with a chance under p_in."""
    px, m = _path(d), SLOT_MIN - 570
    with np.errstate(invalid="ignore"):
        side = np.sign(px - px[:, [0]])
        up, down = (2 / np.pi * np.arcsin(np.sqrt(np.maximum.accumulate(np.where(side != s, np.arange(391), 0), axis=1)[:, m] / m)) for s in (1, -1))
    return _with_day(d, spec, up < p_in, down < p_in, k, hold)


def bulk_flow(d, spec, n=60, edge=0.1, k=0.5, hold=True):
    """Bulk volume classification (Easley, Lopez de Prado & O'Hara 2012), each minute's range standing in for its volume: the share bought
    less the share sold over the last n minutes passes `edge`."""
    share = np.array([math.erf(x / math.sqrt(2)) for x in np.linspace(-4, 4, 8001)])[np.round((_m1_z(d) + 4) * 1000).astype(int)]
    w = (d["h1"] - d["l1"]) / d["c1"]
    a, b = (pd.Series(x).rolling(n).sum().values for x in (share * w, w))
    return _past(d, spec, _m1_on_slots(d, a / (b + 1e-12)), edge, k, hold)


_R27_SIGNALS = dict(smom=straddle_momentum, rent=gamma_rent, pace=breakeven_pace, levy=levy_area, homo=persistence, bocp=bayes_change,
                    ssa=spectrum, zero=last_zero, bvc=bulk_flow)
_R27 = "Round 27: the option itself and the shape of the path (screened blind to Dec 2026)"
_RULE.update(
    smom="at-the-money straddles bought at this time of day and sold at 15:30 made over 10% on average over the last 10 sessions, taken the "
         "day's way" + _NEAR_OPEN,
    rent="QQQ's realised variance over the last 60 minutes is over 1.5 times what the option's volatility charges for them, taken the day's "
         "way" + _NEAR_OPEN,
    pace="the day's move, carried on at its pace until 15:30 on the option's clock, is over 3 times the option's time value" + _NEAR_OPEN,
    levy="the path signature's area between the last 60 minutes and their chord passes 0.1 standard deviations, so the move is speeding "
         "up" + _NEAR_OPEN,
    homo="the move since the open is larger than the root sum of squares of every smaller swing since the open, turning points paired by "
         "persistence" + _NEAR_OPEN,
    bocp="Bayesian online change-point detection expects a drift over 0.06 deviations a minute" + _NEAR_OPEN,
    ssa="the two strongest spectral components of the last 60 candles, carried on half an hour, rise over half an average candle "
        "range" + _NEAR_OPEN,
    zero="QQQ last crossed its open so early that a random walk would have with a chance under 20% (the arcsine law)" + _NEAR_OPEN,
    bvc="bulk volume classification, a minute's range standing in for volume, puts the last hour's buying 10% ahead of its "
        "selling" + _NEAR_OPEN,
)
_RULE.update({f"{k}_{how}": _RULE[k] + text for k in _R27_SIGNALS for how, text in (("38", _TR), ("ask3", _LIST.format("three")), ("pm", _PM))})
_R25_SIGNALS.update(_R27_SIGNALS)  # so that _r25_book finds them
_round27 = lambda key, trial, *a, **kw: replace(_round25(key, trial, *a, **kw), source=f"{_R27}, {trial}")

STRATEGIES += [
    _round27("N356", "Q3448", "Path signature, checklist persistence and afternoon bulk flow",
             "A move that is speeding up, a day without deep swings, and an afternoon with buyers ahead of sellers.",
             ("levy_38", "homo_ask3", "bvc_pm")),
    _round27("N357", "Q3489", "Bayesian change point, checklist arcsine law and afternoon bulk flow",
             "A drift weighed over every place it could have begun, on days that left their open early.",
             ("bocp_38", "zero_ask3", "bvc_pm")),
    _round27("N358", "Q3475", "Persistence, checklist singular spectrum and afternoon bulk flow",
             "The swings say the path is clean, the spectrum says where it is heading.",
             ("homo_38", "ssa_ask3", "bvc_pm")),
    _round27("N359", "Q3528", "Persistence, checklist straddle momentum and afternoon bulk flow",
             "A clean path, or a good day in a fortnight that has paid option buyers.",
             ("homo_38", "smom_ask3", "bvc_pm")),
    _round27("N360", "Q3541", "Persistence, checklist break-even pace and afternoon bulk flow",
             "A clean path, or a move fast enough to pay for the option's time value three times.",
             ("homo_38", "pace_ask3", "bvc_pm")),
    _round27("N361", "Q3307", "Bayesian change point, checklist gamma rent and afternoon Bayesian change point",
             "One drift test morning and afternoon, and a second slot when QQQ moves more than the option charges for.",
             ("bocp_38", "rent_ask3", "bocp_pm")),
    _round27("N362", "Q3580", "Straddle momentum, checklist persistence and afternoon bulk flow",
             "Option momentum leads; the path and the flow confirm.",
             ("smom_38", "homo_ask3", "bvc_pm")),
    _round27("N363", "Q3567", "Path signature, checklist arcsine law and afternoon bulk flow",
             "N356 with the arcsine law on the checklist.",
             ("levy_38", "zero_ask3", "bvc_pm")),
    _round27("N364", "Q3554", "Straddle momentum, checklist break-even pace and afternoon bulk flow",
             "Two rules that read the option's price, and one for the afternoon.",
             ("smom_38", "pace_ask3", "bvc_pm")),
    _round27("N365", "Q3322", "Singular spectrum, checklist gamma rent and afternoon Bayesian change point",
             "A forecast from the path's own cycles, and a gamma check on good days.",
             ("ssa_38", "rent_ask3", "bocp_pm")),
    _round27("N366", "Q3511", "Break-even pace, checklist persistence and afternoon singular spectrum",
             "The option's break-even leads; the spectrum takes the afternoon.",
             ("pace_38", "homo_ask3", "ssa_pm")),
    _round27("N367", "Q3589", "Gamma rent, checklist persistence and afternoon singular spectrum",
             "Buys only while QQQ is moving more than the option charges for.",
             ("rent_38", "homo_ask3", "ssa_pm")),
    _round27("N368", "Q3251", "Gamma rent, checklist singular spectrum and afternoon Bayesian change point",
             "N367 with the spectrum and the change point trading places.",
             ("rent_38", "ssa_ask3", "bocp_pm")),
]

# ---------------------------------------------------------------- round 28: bets, clocks and filters (2027-01-01)
# The user: at least ten more that only buy, kinds of signal not tried here yet, until one is in the top 5. 257 variants were logged
# (Q3707-Q3963), all on January 2020 - November 2026, and N369-N380 were committed before their December 2026 was looked at. Each signal
# has one threshold, set by how often it fires (on for 16% to 56% of the slots), not by what it earned. Three stages: the
# signals alone under the three gates; every mix of three from the best four of each gate by Sharpe and by shuffled days; then every
# lead and checklist pair in front of the afternoon L1 trend filter, the only afternoon signal that kept the ten-minute hold.
# The twelve are all the mixes with at most 5% of 20,000 whole-day shuffles past 15% at every price level and a profit after ten minutes.
# What the search found:
#   1. The conformal bettor is the best lead so far: alone on trending tapes it makes +346R on one slot with 8% of whole-day shuffles past
#      15%; the same rule with no signal makes +370R with 26%.
#   2. Again the signals do not add return. N369 without its lead makes +375R too (Q3958), but 11.2% of shuffles fall past 15%, not 4.7%.
# Not kept: a Mann-Whitney test, MiniRocket's convolutions with a ridge regression, and Lorentzian neighbours of the option's own payoff.

_MINS = SLOT_MIN - 570  # minutes since 09:30 at each slot's close


@njit(cache=True)
def _exchange(z, reset, w):
    """Two conformal CUSUMs: each minute's rank among the w before it is a p-value, and a bettor mixing all power bets multiplies his stake;
    the stake never falls under 1 and starts again at each open. Up less down, in logs."""
    out, up, dn = np.zeros(len(z)), 0.0, 0.0
    for t in range(w, len(z)):
        if reset[t]:
            up = dn = 0.0
        more = 0.0
        for j in range(t - w, t):
            more += 1.0 if z[j] > z[t] else 0.5 if z[j] == z[t] else 0.0
        p = (more + 0.5) / (w + 1)
        for q, s in ((p, 1), (1 - p, -1)):
            l = np.log(q)
            b = np.log((1 - q + q * l) / (q * l * l)) if q < 0.999 else -0.69
            if s > 0:
                up = max(up, 0.0) + b
            else:
                dn = max(dn, 0.0) + b
        out[t] = max(up, 0.0) - max(dn, 0.0)
    return out


def conformal(d, spec, w=390, edge=0.25, k=0.5, hold=True):
    """A conformal test martingale (Vovk et al. 2021, as a CUSUM): a bettor wagers that one-minute returns have shifted up (or down) against
    the w before them, using only their ranks. His winnings on one side lead the other by `edge` in logs."""
    def bets():
        m = d["t1"] - d["day0"][(np.searchsorted(d["day0"], d["t1"], "right") - 1).clip(min=0)]
        return _m1_on_slots(d, _exchange(_m1_z(d), m == 570, int(w)))
    return _past(d, spec, _once(d, bets, "conformal", w), edge, k, hold)


@njit(cache=True)
def _tv_last(y, lam):
    """Last value of argmin 0.5 |y - x|^2 + lam * sum |x[i+1] - x[i]|: the taut string through the tube of half-width lam around
    the running sum, followed to its end."""
    n = len(y)
    s = np.zeros(n + 1)
    for i in range(n):
        s[i + 1] = s[i] + y[i]
    at, h = 0, 0.0  # the knot the string leaves from
    while True:
        lo, hi, jl, jh, done = -np.inf, np.inf, at, at, True
        for j in range(at + 1, n + 1):
            w = lam if j < n else 0.0
            a, b = (s[j] - w - h) / (j - at), (s[j] + w - h) / (j - at)
            if a > hi:    # the tube has left the string above: it bends up where the upper side held it
                h, at, done = s[jh] + lam, jh, False
                break
            if b < lo:
                h, at, done = s[jl] - lam, jl, False
                break
            if a >= lo:
                lo, jl = a, j
            if b <= hi:
                hi, jh = b, j
        if done:
            return (s[n] - h) / (n - at)


@njit(cache=True)
def _tv_grid(z, at, lam):
    out = np.full((z.shape[0], len(at)), np.nan)
    for i in range(z.shape[0]):
        if np.isfinite(z[i, 0]):
            for q in range(len(at)):
                out[i, q] = _tv_last(z[i, :at[q] + 1], lam)
    return out


def l1_trend(d, spec, lam=8.0, m_in=0.1, k=0.5, hold=True):
    """L1 trend filtering (Kim, Koh, Boyd & Gorinevsky 2009): the session's log price fitted with straight lines and as few bends as a
    penalty of `lam` deviations allows (Condat's total-variation solver on the returns). The last line's drift passes m_in."""
    def fit():
        i = np.searchsorted(d["day0"], d["t1"], "right") - 1
        pos = d["t1"] - d["day0"][i.clip(min=0)] - 570
        ok = (i >= 0) & (pos >= 0) & (pos < 390)
        z = np.zeros((len(d["day0"]), 390)); z[i[ok], pos[ok]] = _m1_z(d)[ok]
        z[~np.isfinite(d["O"])] = np.nan
        return _tv_grid(z, _AT_SLOT, float(lam))
    return _past(d, spec, np.where(d["J"] >= 0, _once(d, fit, "tv", lam), np.nan), m_in, k, hold)


def drift_burst(d, spec, mean=30, var=150, t_in=0.75, k=0.5, hold=True):
    """The drift burst statistic (Christensen, Oomen & Reno 2022): the session's one-minute returns averaged with an exponential
    kernel of `mean` minutes over their deviation under a wider one of `var` minutes. Beyond t_in the drift outruns the noise."""
    r = pd.DataFrame(np.diff(np.log(_path(d)), axis=1).T)
    q, m = mean / (1 + mean), np.arange(1, 391)[:, None]
    n = ((1 - q ** m) / (1 - q)) ** 2 * (1 - q * q) / (1 - q ** (2 * m))  # effective minutes under the mean's kernel
    with np.errstate(invalid="ignore", divide="ignore"):
        x = (r.ewm(com=mean).mean() * np.sqrt(n / (r * r).ewm(com=var).mean())).T.values
    return _past(d, spec, np.where(d["J"] >= 0, x[:, _AT_SLOT], np.nan), t_in, k, hold)


@njit(cache=True)
def _dc(px, at, size, steps):
    """Mean state of directional-change clocks at len(steps) thresholds (size x step): +1 after an upturn of that size, -1 after a
    downturn, 0 before the first."""
    out = np.full((px.shape[0], len(at)), np.nan)
    for i in range(px.shape[0]):
        if not (np.isfinite(px[i, 0]) and np.isfinite(size[i])):
            continue
        tot = np.zeros(px.shape[1])
        for g in steps:
            w, hi, lo, st = size[i] * g, px[i, 0], px[i, 0], 0
            for t in range(px.shape[1]):
                p = px[i, t]
                if st <= 0 and p >= lo + w:
                    st, hi = 1, p
                elif st >= 0 and p <= hi - w:
                    st, lo = -1, p
                hi, lo = max(hi, p), min(lo, p)
                tot[t] += st
        for q in range(len(at)):
            out[i, q] = tot[at[q]] / len(steps)
    return out


def intrinsic_time(d, spec, small=0.08, edge=0.6, k=0.5, hold=True):
    """Directional-change intrinsic time (Glattfelder, Dupuis & Olsen 2011; Golub et al. 2018): eight clocks that tick when QQQ turns by
    `small`, small x 1.41, ... x 11.3 of a daily deviation (VXN). Their average state passes `edge`: turns of nearly every size
    point one way."""
    y, steps = np.log(_path(d)), small * 2 ** (np.arange(8) / 2)
    x = _dc(y, _MINS, d["vol"] / np.sqrt(252), steps)
    return _past(d, spec, np.where(d["J"] >= 0, x, np.nan), edge, k, hold)


@njit(cache=True)
def _gaps(H, L):
    """Open fair value gaps so far: the unfilled height of every three-candle gap up, less that of every gap down."""
    out = np.zeros(H.shape)
    for i in range(H.shape[0]):
        up, dn = np.zeros((H.shape[1], 2)), np.zeros((H.shape[1], 2))
        for t in range(H.shape[1]):
            h, l = H[i, t], L[i, t]
            if np.isfinite(h):
                for s in range(t):
                    if up[s, 1] > up[s, 0]:
                        up[s, 1] = min(up[s, 1], max(l, up[s, 0]))
                    if dn[s, 1] > dn[s, 0]:
                        dn[s, 0] = max(dn[s, 0], min(h, dn[s, 1]))
                if t >= 2 and l > H[i, t - 2]:
                    up[t] = H[i, t - 2], l
                if t >= 2 and h < L[i, t - 2]:
                    dn[t] = h, L[i, t - 2]
            out[i, t] = (up[:, 1] - up[:, 0]).sum() - (dn[:, 1] - dn[:, 0]).sum()
    return out


def fair_gaps(d, spec, edge=1.0, k=0.5, hold=True):
    """The fair value gaps of smart-money charts: three candles whose first and third do not overlap leave a gap. The session's gaps still
    unfilled one way, less those the other way, add up to over `edge` average candle ranges."""
    g = lambda a: E.on_grid(d, a)
    with np.errstate(invalid="ignore", divide="ignore"):
        return _past(d, spec, _gaps(g(d["h5"]), g(d["l5"])) / g(d["atr5"]), edge, k, hold)


def wavelet(d, spec, n=60, ratio=1.0, k=0.5, hold=True):
    """Haar wavelets without decimation (Percival & Walden 2000): over the last n minutes the 16 and 32-minute details carry over `ratio`
    times the energy a random walk would give them next to the 2 to 8-minute ones, and the slow details point one way."""
    y, c, e = pd.Series(np.log(d["c1"].astype(float))), [], []
    c = [y] + [y.rolling(2 ** j).mean() for j in range(1, 7)]
    w = [c[j - 1] - c[j] for j in range(1, 7)]
    for j in range(1, 7):
        m = 2 ** (j - 1)
        e.append((w[j - 1] ** 2).rolling(n).mean() / ((2 * m * m + 1) / (12 * m)))  # 1 for every j under a random walk
    x = (e[4] + e[5]) / 2 / ((e[0] + e[1] + e[2]) / 3 + 1e-16) * np.sign(w[4] + w[5])
    return _past(d, spec, _m1_on_slots(d, x.values), ratio, k, hold)


def digital(d, spec, p_in=0.9, k=0.5, hold=True):
    """A digital option struck at the 09:30 open: at the option's own volatility, the chance that QQQ closes on the side of the open it is on
    now is over p_in."""
    z, px, vol = NormalDist().inv_cdf(p_in), _path(d), _atm_vol(d)
    with np.errstate(invalid="ignore", divide="ignore"):
        x = np.log(px[:, _MINS] / px[:, [0]]) / (vol[:, _MINS] * np.sqrt(d["tau"][_MINS]))
    return _past(d, spec, np.where(d["J"] >= 0, x, np.nan), z, k, hold)


def _months(d):
    m = d["days"].year.values * 12 + d["days"].month.values
    return m - m[0]


def _ahead(d):
    """(session, slot) the move from the slot to 15:30 over the deviation VXN's clock gives it: what the two learned signals predict."""
    px, tau = _path(d), d["tau"]
    with np.errstate(invalid="ignore", divide="ignore"):
        y = np.log(px[:, [360]] / px[:, _MINS]) / (d["vol"][:, None] * np.sqrt(tau[_MINS] - tau[360]))
    return np.where(_MINS < 360, y, np.nan)


def _ridge_ahead(d, F, lam, train, first=5, last=66):
    """Each month, a ridge regression of _ahead on F (session, slot, feature) fitted to the `train` months before it predicts that month."""
    y, mon = _ahead(d)[:, first:last], _months(d)
    F = F[:, first:last]
    ok = np.isfinite(y) & np.isfinite(F).all(2) & d["tradable"][:, None]
    p, n = F.shape[2], mon[-1] + 1
    S, B, M, V, N = np.zeros((n, p, p)), np.zeros((n, p)), np.zeros((n, p)), np.zeros(n), np.zeros(n)
    for g in range(n):
        a = ok & (mon == g)[:, None]
        X, t = F[a].astype(np.float64), np.clip(y[a], -3, 3)
        S[g], B[g], M[g], V[g], N[g] = X.T @ X, X.T @ t, X.sum(0), t.sum(), len(t)
    out = np.full(d["J"].shape, np.nan)
    for g in range(12, n):
        w = slice(max(0, g - train), g)
        c = N[w].sum()
        mu, my = M[w].sum(0) / c, V[w].sum() / c
        C = S[w].sum(0) / c - np.outer(mu, mu)
        sd = np.sqrt(np.diag(C)) + 1e-9
        beta = np.linalg.solve(C / np.outer(sd, sd) + lam * np.eye(p), (B[w].sum(0) / c - mu * my) / sd) / sd
        i = np.flatnonzero(mon == g)
        out[i, first:last] = np.where(ok[i] | np.isfinite(F[i]).all(2), (F[i] - mu) @ beta, np.nan)  # no intercept: no bias to either side
    return out


def reservoir(d, spec, size=80, leak=0.3, lam=1.0, train=24, f_in=0.05, k=0.5, hold=True):
    """An echo state network (Jaeger 2001): a fixed random recurrent network driven by the session's candles (move, size, distance from the
    open and the gap), with only its readout fitted: a ridge regression refitted every month. It predicts the move to 15:30."""
    def states():
        rng = np.random.default_rng(7)
        W = rng.normal(size=(size, size)) * (rng.random((size, size)) < 0.1)
        W *= 0.9 / np.abs(np.linalg.eigvals(W)).max()
        day = d["vol"] / np.sqrt(252)
        with np.errstate(invalid="ignore", divide="ignore"):
            r = np.log(d["C"] / np.column_stack([d["O"], d["C"][:, :-1]])) / day[:, None] * 8
            u = np.stack([r, np.abs(r) - 0.7, np.log(d["C"] / d["O"][:, None]) / day[:, None], np.broadcast_to((np.log(d["O"] / d["P"]) / day)[:, None], r.shape)], 2)
        u = np.clip(np.nan_to_num(u), -3, 3)
        Win, x, out = rng.normal(size=(4, size)) * 0.5, np.zeros((len(u), size)), np.empty((*u.shape[:2], size), np.float32)
        for t in range(u.shape[1]):
            x = (1 - leak) * x + leak * np.tanh(x @ W + u[:, t] @ Win)
            out[:, t] = x
        return out
    F = _once(d, states, "esn", size, leak)
    x = _once(d, lambda: _ridge_ahead(d, F, lam, int(train)), "esn fit", size, leak, lam, train)
    return _past(d, spec, np.where(d["J"] >= 0, x, np.nan), f_in, k, hold)


def functional(d, spec, comps=3, train=504, f_in=0.02, k=0.5, hold=True):
    """Functional time series (Shang 2017): past sessions as curves, their `comps` main shapes up to this time of day, and a regression of
    what came after on how much of each shape the session had, refitted every month on `train` sessions. Applied to today's
    curve it forecasts the move to 15:30 in daily deviations."""
    def forecast():
        day = d["vol"] / np.sqrt(252)
        with np.errstate(invalid="ignore", divide="ignore"):
            X = np.log(d["C"][:, :72] / d["O"][:, None]) / day[:, None]  # to 15:30
        ok, mon, out = np.isfinite(X).all(1) & d["tradable"], _months(d), np.full(d["J"].shape, np.nan)
        for g in range(12, mon[-1] + 1):
            i = np.flatnonzero((mon == g) & np.isfinite(X).any(1))
            tr = np.flatnonzero(ok & (mon < g))[-int(train):]
            for s in range(5, 66):
                A, y = X[tr, :s + 1], X[tr, 71] - X[tr, s]
                mu = A.mean(0)
                V = np.linalg.eigh((A - mu).T @ (A - mu))[1][:, -int(comps):]
                Z = (A - mu) @ V
                out[i, s] = (X[i, :s + 1] - mu) @ V @ np.linalg.lstsq(Z, y - y.mean(), rcond=None)[0]
        return out
    return _past(d, spec, np.where(d["J"] >= 0, _once(d, forecast, "fts", comps, train), np.nan), f_in, k, hold)


_R28_SIGNALS = dict(conf=conformal, l1=l1_trend, burst=drift_burst, intr=intrinsic_time, fvg=fair_gaps, wave=wavelet, digi=digital, esn=reservoir,
                    fts=functional)
_R28 = "Round 28: bets, clocks and filters (screened blind to Dec 2026)"
_RULE.update(
    conf="a conformal test martingale: a bettor on one-minute returns shifting up, by their rank among the 390 before, leads the bettor on "
         "down by 0.25 in logs" + _NEAR_OPEN,
    l1="the last line of an L1 trend filter on the session's one-minute returns climbs over 0.1 deviations a minute" + _NEAR_OPEN,
    burst="the drift burst statistic, the last half hour's drift over the session's noise, passes 0.75" + _NEAR_OPEN,
    intr="eight directional-change clocks, ticking at turns of 0.08 to 0.9 daily deviations, point one way on average by over 0.6" + _NEAR_OPEN,
    fvg="the session's unfilled fair value gaps up, less those down, add up to over one average candle range" + _NEAR_OPEN,
    wave="over the last hour the 16 and 32-minute Haar wavelet details carry more energy than a random walk would give them next to the 2 to "
         "8-minute ones, and point the same way" + _NEAR_OPEN,
    digi="at the option's own volatility, the chance of a close on this side of the open is over 90%" + _NEAR_OPEN,
    esn="an echo state network fed the session's candles, its readout refitted monthly on the last 24 months, predicts a move to 15:30 of "
        "over 0.05 deviations" + _NEAR_OPEN,
    fts="a functional forecast, from the three main shapes of the last 504 sessions' curves, adds over 0.02 daily deviations by 15:30" + _NEAR_OPEN,
)
_RULE.update({f"{k}_{how}": _RULE[k] + text for k in _R28_SIGNALS for how, text in (("38", _TR), ("ask3", _LIST.format("three")), ("pm", _PM))})
_R25_SIGNALS.update(_R28_SIGNALS)  # so that _r25_book finds them
_round28 = lambda key, trial, *a, **kw: replace(_round25(key, trial, *a, **kw), source=f"{_R28}, {trial}")

STRATEGIES += [
    _round28("N369", "Q3807", "Conformal bets, checklist drift burst and afternoon L1 trend",
             "Ranks that have shifted, or a drift that outruns its noise on a good day, and a fitted line for the afternoon.",
             ("conf_38", "burst_ask3", "l1_pm")),
    _round28("N370", "Q3802", "Conformal bets, checklist intrinsic time and afternoon L1 trend",
             "Ranks that have shifted, or turns of every size pointing one way.", ("conf_38", "intr_ask3", "l1_pm")),
    _round28("N371", "Q3812", "Conformal bets, checklist fair value gaps and afternoon L1 trend",
             "The chart pattern of smart-money traders, kept to good days.", ("conf_38", "fvg_ask3", "l1_pm")),
    _round28("N372", "Q3821", "Conformal bets, checklist functional forecast and afternoon L1 trend",
             "The day's curve so far, continued as past curves of its shape went on.", ("conf_38", "fts_ask3", "l1_pm")),
    _round28("N373", "Q3943", "Conformal bets, checklist wavelet trend and afternoon L1 trend",
             "A good day whose slow waves outweigh its fast ones.", ("conf_38", "wave_ask3", "l1_pm")),
    _round28("N374", "Q3781", "Fair value gaps, checklist conformal bets and afternoon L1 trend",
             "N371 with its first two signals changing places.", ("fvg_38", "conf_ask3", "l1_pm")),
    _round28("N375", "Q3816", "Conformal bets, checklist digital odds and afternoon L1 trend",
             "The checklist signal asks the option's price whether the day is decided.", ("conf_38", "digi_ask3", "l1_pm")),
    _round28("N376", "Q3946", "Conformal bets, checklist echo state network and afternoon L1 trend",
             "A small recurrent network on good days.", ("conf_38", "esn_ask3", "l1_pm")),
    _round28("N377", "Q3829", "Echo state network, checklist conformal bets and afternoon L1 trend",
             "N376 with its first two signals changing places: less return, a higher Sharpe ratio.", ("esn_38", "conf_ask3", "l1_pm")),
    _round28("N378", "Q3825", "Echo state network, checklist intrinsic time and afternoon L1 trend",
             "A forecast first, turns of every size second.", ("esn_38", "intr_ask3", "l1_pm")),
    _round28("N379", "Q3848", "Echo state network, checklist functional forecast and afternoon L1 trend",
             "Two forecasts refitted walk-forward and a fitted line.", ("esn_38", "fts_ask3", "l1_pm")),
    _round28("N380", "Q3940", "Functional forecast, checklist echo state network and afternoon L1 trend",
             "N379 with its two forecasts changing places: the lowest R of the twelve.", ("fts_38", "esn_ask3", "l1_pm")),
]

# ---------------------------------------------------------------- round 29: where leveraged funds must trade (2027-01-02)
# The user: at least ten more that only buy, kinds of signal not tried here yet, until a new one is in the top 5. 952 variants were
# logged (Q3964-Q4915), all on January 2020 - November 2026, and N381-N392 were committed before their December 2026 was looked at.
# Fourteen signals, each at one threshold set by how often it fires (on for a quarter to half of the slots). What the search found, in order:
#   1. The move since the prior close, in the trade's favour, is the best single filter found here: alone on trending tapes it makes
#      +270R on one slot with 0.8% of whole-day shuffles past 15% (round 28's best lead: +346R and 8.6%).
#   2. The same mixes at the money fail: about 8% more R, three to four times the shuffles past 15%.
#   3. As a gate on the other signals ("flow", at half the threshold) it costs morning entries R, but takes 60% to 80% off the shuffles past
#      15% of most afternoon ones for 4% to 24% of their R. Gated entries can start at noon.
#   4. Two slots then hold four books: the flow signal, a second lead, a checklist signal and one gated late signal.
#   5. Once more most signals buy steadiness, not return (controls Q4915-Q4920). With no signal in place of the flow N381 makes +388R, but
#      21% of shuffles fall past 15% instead of 4%. Only its checklist signal adds R (+14R); the late one gets it through the ten-minute hold.
# The twelve are the highest R of a list drawn up by rule: signals of this round only, at most 5% of 20,000 whole-day shuffles past 15% at every
# price level, a profit after ten minutes, a second lead at most three times, no second lead and checklist pair twice.
# Not kept: isotonic regression, boosted stumps on the option's own payoff, Williams' Alligator and the move without its best candles.

_seen = lambda d, x: np.where(d["J"] >= 0, x, np.nan)  # only where the slot has a candle


def rebalance(d, spec, x_in=0.6, k=0.5, hold=True):
    """Leveraged funds (Cheng & Madhavan 2009): they must trade the day's way before the close, in proportion to the move since the prior
    close. That move is over x_in of a daily deviation (VXN)."""
    with np.errstate(invalid="ignore", divide="ignore"):
        return _past(d, spec, np.log(d["C"] / d["P"][:, None]) / (d["vol"][:, None] / np.sqrt(252)), x_in, k, hold)


def one_touch(d, spec, p_in=0.8, k=0.5, hold=True):
    """A one-touch option at the session's high (low): by the reflection principle, at the option's own volatility, the chance that QQQ
    trades through it again before 15:30 is 2 N(-distance). Over p_in on the day's side."""
    px, vol, tau = _path(d), _atm_vol(d), d["tau"]
    hi, lo, S = np.fmax.accumulate(px, axis=1)[:, _MINS], np.fmin.accumulate(px, axis=1)[:, _MINS], px[:, _MINS]
    z = -NormalDist().inv_cdf(p_in / 2)
    with np.errstate(invalid="ignore", divide="ignore"):
        em = vol[:, _MINS] * np.sqrt(np.maximum(tau[_MINS] - tau[360], 0))
        return _with_day(d, spec, _seen(d, np.log(hi / S) / em) < z, _seen(d, np.log(S / lo) / em) < z, k, hold)


def long_memory(d, spec, order=0.4, n=390, t_in=1.1, k=0.5, hold=True):
    """Fractional differentiation (Hosking 1981; Lopez de Prado 2018): the log price differenced `order` times instead of once, so that old
    minutes fade by a power law, over n minutes of scaled returns. Its size in deviations passes t_in."""
    v = np.cumprod(np.r_[1.0, (np.arange(1, n) - order) / np.arange(1, n)])  # (1 - L)^order of the price = (1 - L)^(order - 1) of returns
    x = np.convolve(_m1_z(d), v)[:len(d["c1"])] / np.sqrt((v * v).sum())
    return _past(d, spec, _m1_on_slots(d, x), t_in, k, hold)


@njit(cache=True)
def _rwi(h, l, a, n_max):
    out = np.full(len(h), np.nan)
    for t in range(n_max + 14, len(h)):
        up = dn = 0.0
        for n in range(2, n_max + 1):
            s = a[t] * np.sqrt(n)
            up, dn = max(up, (h[t] - l[t - n]) / s), max(dn, (h[t - n] - l[t]) / s)
        out[t] = up if up > dn else -dn
    return out


def random_walk_index(d, spec, n=64, x_in=1.6, k=0.5, hold=True):
    """Poulos' Random Walk Index (1991): the largest move to this candle's high from the low 2 to n candles back, over what a random walk
    covers in that time (average range x the square root of the candles), against the same for lows."""
    x = _rwi(d["h5"].astype(np.float64), d["l5"].astype(np.float64), d["atr5"].astype(np.float64), int(n))
    return _past(d, spec, _g(d, x), x_in, k, hold)


def day_body(d, spec, share=0.7, k=0.5, hold=True):
    """Alpha #101 of Kakushadze's 101 Formulaic Alphas (2016), (close - open) / (high - low), on the session so far."""
    (H, L), O = _so_far(d), d["O"][:, None]
    with np.errstate(invalid="ignore"):
        return _past(d, spec, (d["C"] - O) / (H - L + 0.001), share, k, hold)


@njit(cache=True)
def _dfa(z, at, n):
    """Detrended fluctuation exponent of the n values before each place: the slope of log fluctuation on log box size (5, 10, 20, 40, 60)."""
    sizes = np.array([5, 10, 20, 40, 60])
    lx = np.log(sizes / sizes[0])
    out = np.full(at.shape, np.nan)
    for i in range(at.shape[0]):
        for q in range(at.shape[1]):
            e = at[i, q] + 1
            if e < n:
                continue
            y, ly = np.cumsum(z[e - n:e] - z[e - n:e].mean()), np.empty(len(sizes))
            for g in range(len(sizes)):
                s = sizes[g]
                mid, sxx, sse = (s - 1) / 2, s * (s * s - 1) / 12, 0.0
                for b in range(n // s):
                    w = y[b * s:(b + 1) * s]
                    m, c = w.mean(), 0.0
                    for j in range(s):
                        c += (j - mid) * w[j]
                    sse += ((w - m) ** 2).sum() - c * c / sxx
                ly[g] = 0.5 * np.log(sse / (n // s * s) + 1e-12)
            out[i, q] = ((lx - lx.mean()) * (ly - ly.mean())).sum() / ((lx - lx.mean()) ** 2).sum()
    return out


def fluctuation(d, spec, n=240, h_in=0.55, k=0.5, hold=True):
    """Detrended fluctuation analysis (Peng et al. 1994) of the last n one-minute returns: an exponent over h_in means that moves go on for
    longer than a random walk's. The side is the day's."""
    x = _once(d, lambda: _dfa(_m1_z(d), _minute_of_slot(d).astype(np.int64), int(n)), "dfa", n)
    with np.errstate(invalid="ignore"):
        x = _seen(d, x) > h_in
        return _with_day(d, spec, x, x, k, hold)


def td_setup(d, spec, back=4, need=5, k=0.5, hold=True):
    """DeMark's setup count, read as a trend: at least `need` candles in a row closed above the close `back` candles earlier."""
    c = d["c5"].astype(float)
    s = np.sign(c - np.r_[np.full(int(back), np.nan), c[:-int(back)]])
    start = np.r_[True, s[1:] != s[:-1]]
    run = np.arange(len(s)) - np.maximum.accumulate(np.where(start, np.arange(len(s)), 0)) + 1
    return _past(d, spec, _g(d, np.nan_to_num(s) * run), need - 0.5, k, hold)


def kernel_line(d, spec, h=8, alpha=8.0, s_in=0.15, k=0.5, hold=True):
    """The Nadaraya-Watson line with a rational quadratic kernel, a popular TradingView trend filter (jdehorty): each candle's average of the
    closes before it, weighted (1 + age^2 / (2 alpha h^2))^-alpha. It climbs by over s_in average ranges a candle."""
    w = (1 + np.arange(6 * int(h)) ** 2 / (2 * alpha * h * h)) ** -alpha
    c = d["c5"].astype(float)
    y = np.convolve(c - c[0], w)[:len(c)] / w.sum()
    return _past(d, spec, _g(d, np.r_[np.nan, np.diff(y)] / d["atr5"]), s_in, k, hold)


@njit(cache=True)
def _back_to(cum, y, at, size):
    """The log move over the stretch before each place in which squared returns add up to size[i]."""
    out = np.full(at.shape, np.nan)
    for i in range(at.shape[0]):
        for q in range(at.shape[1]):
            e = at[i, q]
            a = np.searchsorted(cum, cum[e] - size[i], "right") - 1
            if a > 0 and np.isfinite(size[i]):
                out[i, q] = y[e] - y[a]
    return out


def variance_clock(d, spec, share=0.15, t_in=1.0, k=0.5, hold=True):
    """Dambis, Dubins & Schwarz (1965): on a clock that runs with realised variance every continuous price is a random walk. The move over the
    last `share` of a daily variance (VXN), however many minutes that took, is over t_in of its deviation."""
    r = _m1_rets(d)
    size = share * d["vol"] ** 2 / 252
    x = _back_to(np.cumsum(r * r), np.cumsum(r), _minute_of_slot(d).astype(np.int64), size) / np.sqrt(size)[:, None]
    return _past(d, spec, _seen(d, x), t_in, k, hold)


def _expected_drift(Y, ahead):
    """Each row of Y, scaled one-minute returns: a drift with a Gaussian-process prior (squared exponential, size 0.05 to 0.2, memory 15 to 60
    minutes) under unit noise, the pair with the highest marginal likelihood taken, or no drift at all if that is likelier. What it
    expects over the next `ahead` minutes, over the deviation of that forecast."""
    n = Y.shape[1]
    t, best, out = np.arange(n + ahead), -n / 2 * np.log((Y * Y).sum(1)), np.zeros(len(Y))
    for size in (0.05, 0.1, 0.2):
        for memory in (15.0, 30.0, 60.0):
            K = size ** 2 * np.exp(-0.5 * ((t[:, None] - t) / memory) ** 2)
            A, to = K[:n, :n] + np.eye(n), K[:n, n:].sum(1)
            inv = np.linalg.inv(A)
            fit = -n / 2 * np.log(np.einsum("ij,ij->i", Y @ inv, Y)) - 0.5 * np.linalg.slogdet(A)[1]
            sd = np.sqrt(K[n:, n:].sum() - to @ inv @ to + ahead)
            out, best = np.where(fit > best, Y @ inv @ to / sd, out), np.maximum(fit, best)
    return out


def drift_process(d, spec, n=90, ahead=30, t_in=0.1, k=0.5, hold=True):
    """Gaussian process regression (Rasmussen & Williams 2006) on the last n scaled one-minute returns: the drift _expected_drift sees over the
    next `ahead` minutes passes t_in."""
    def forecast():
        at = _minute_of_slot(d)
        return _expected_drift(np.lib.stride_tricks.sliding_window_view(_m1_z(d), n)[(at - n + 1).clip(min=0).ravel()], ahead).reshape(at.shape)
    return _past(d, spec, _seen(d, _once(d, forecast, "gp", n, ahead)), t_in, k, hold)


_R29_SIGNALS = dict(rebal=rebalance, touch=one_touch, frac=long_memory, rwi=random_walk_index, body=day_body, dfa=fluctuation, td=td_setup,
                    kern=kernel_line, vclk=variance_clock, gp=drift_process)
_R29 = "Round 29: where leveraged funds must trade (screened blind to Dec 2026)"
_RULE.update(
    rebal="the move since the prior close, which leveraged funds must follow before today's close, is over 0.6 daily deviations" + _NEAR_OPEN,
    touch="at the option's own volatility, the chance of a new session high before 15:30 (a low for puts) is over 80%" + _NEAR_OPEN,
    frac="the log price differenced 0.4 times, so that old minutes fade slowly, is over 1.1 deviations up" + _NEAR_OPEN,
    rwi="Poulos' Random Walk Index over 2 to 64 candles is above 1.6 on the upside and higher than on the downside" + _NEAR_OPEN,
    body="the session's body, close less open over high less low, is over 0.7 (Alpha #101)" + _NEAR_OPEN,
    dfa="detrended fluctuation analysis of the last four hours gives an exponent over 0.55, taken the day's way" + _NEAR_OPEN,
    td="five or more candles in a row closed above the close four candles earlier (DeMark's setup count)" + _NEAR_OPEN,
    kern="a rational quadratic kernel's average of past closes climbs over 0.15 average ranges a candle" + _NEAR_OPEN,
    vclk="the move over the last 0.15 of a daily variance, however long that took, is over its own deviation" + _NEAR_OPEN,
    gp="Gaussian process regression on the last 90 minutes expects a drift over 0.1 of its uncertainty in the next 30" + _NEAR_OPEN,
)
_FUNDS = ", only while the move since the prior close is already over 0.3 daily deviations the trade's way"
_RULE.update({f"{k}_{how}": _RULE[k] + text for k in _R29_SIGNALS for how, text in (("38", _TR), ("ask3", _LIST.format("three")), ("pm", _PM),
              ("fask", _LIST.format("three") + _FUNDS), ("fpm", _PM + _FUNDS), ("fnoon", ", entries from 12:00 only" + _FUNDS))})
_R25_SIGNALS.update(_R29_SIGNALS)  # so that _r25_book finds them
_round29 = lambda key, trial, *a, **kw: replace(_round25(key, trial, *a, **kw), source=f"{_R29}, {trial}")

STRATEGIES += [
    _round29("N381", "Q4830", "Rebalancing flow, Random Walk Index, gated checklist fluctuation exponent and afternoon gated Gaussian process drift",
             "Poulos' index finds the trend, the flow says who must follow it.",
             ("rebal_38", "rwi_38", "dfa_fask", "gp_fpm")),
    _round29("N382", "Q4825", "Rebalancing flow, kernel line, checklist day's body and afternoon gated Gaussian process drift",
             "A popular chart line beside the flow.",
             ("rebal_38", "kern_38", "body_ask3", "gp_fpm")),
    _round29("N383", "Q4898", "Rebalancing flow, long memory, gated checklist fluctuation exponent and noon gated Random Walk Index",
             "Old minutes count a little, and the flow a lot.",
             ("rebal_38", "frac_38", "dfa_fask", "rwi_fnoon")),
    _round29("N384", "Q4819", "Rebalancing flow, kernel line, gated checklist fluctuation exponent and afternoon rebalancing flow",
             "A popular chart line beside the flow.",
             ("rebal_38", "kern_38", "dfa_fask", "rebal_pm")),
    _round29("N385", "Q4883", "Rebalancing flow, variance clock, gated checklist fluctuation exponent and noon gated Random Walk Index",
             "Trends measured on a clock that runs with volatility.",
             ("rebal_38", "vclk_38", "dfa_fask", "rwi_fnoon")),
    _round29("N386", "Q4901", "Rebalancing flow, long memory, checklist fluctuation exponent and afternoon gated Gaussian process drift",
             "Old minutes count a little, and the flow a lot.",
             ("rebal_38", "frac_38", "dfa_ask3", "gp_fpm")),
    _round29("N387", "Q4866", "Rebalancing flow, one-touch odds, gated checklist fluctuation exponent and afternoon gated Gaussian process drift",
             "The option's own odds of a new extreme, beside the flow.",
             ("rebal_38", "touch_38", "dfa_fask", "gp_fpm")),
    _round29("N388", "Q4836", "Rebalancing flow, Random Walk Index, checklist day's body and afternoon gated Gaussian process drift",
             "Poulos' index finds the trend, the flow says who must follow it.",
             ("rebal_38", "rwi_38", "body_ask3", "gp_fpm")),
    _round29("N389", "Q4857", "Rebalancing flow, Gaussian process drift, gated checklist fluctuation exponent and afternoon rebalancing flow",
             "A drift estimated with its own doubt, beside the flow.",
             ("rebal_38", "gp_38", "dfa_fask", "rebal_pm")),
    _round29("N390", "Q4849", "Rebalancing flow, DeMark setup, checklist day's body and afternoon gated Gaussian process drift",
             "A count traders use to call an end, read as a sign that the move goes on.",
             ("rebal_38", "td_38", "body_ask3", "gp_fpm")),
    _round29("N391", "Q4843", "Rebalancing flow, DeMark setup, gated checklist fluctuation exponent and afternoon rebalancing flow",
             "A count traders use to call an end, read as a sign that the move goes on.",
             ("rebal_38", "td_38", "dfa_fask", "rebal_pm")),
    _round29("N392", "Q4890", "Rebalancing flow, variance clock, checklist fluctuation exponent and afternoon rebalancing flow",
             "Trends measured on a clock that runs with volatility.",
             ("rebal_38", "vclk_38", "dfa_ask3", "rebal_pm")),
]

assert len({s.key for s in STRATEGIES}) == len(STRATEGIES) == 392
# The user's rule since 24 December 2026: no strategy may sell a call or a put to open. Those up to N265 that do are history.
assert all(s.only_buys for s in STRATEGIES[265:]), "a new strategy sells an option to open"
