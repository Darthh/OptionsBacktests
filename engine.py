"""QQQ naked-option backtest engine: signals on 5-minute candles, trades in single same-day (0DTE) options.

Definitions carried over from NasdaqBacktests and OptionsBacktests:
  Sessions : full NYSE sessions only; a session missing more than 5 of its 390 cash minutes is not traded
  Signals  : on completed M5 candles (slot k closes at 09:35 + 5k), overnight history included in indicators
  Entry    : at the open of the minute that starts when the signal candle closes
  Exits    : the exit time, a reversal signal, a stop or trail on QQQ, or the option's own stop or target
  Position : one at a time (a portfolio's playbooks each trade on their own)

What is traded (Spec.sell, Spec.pair):
  bought : a call on a long signal, a put on a short signal
  sold   : a put on a long signal, a call on a short signal, sold naked
  pair   : a call and a put together (a straddle at offset 0, a strangle beyond); the signal only times the entry
1R:
  bought : the premium paid, costs included: the most a trade can lose
  sold   : the loss at the option stop, (stop - 1) x credit + both sides' costs. A sold option has no capped loss:
           a jump through the stop in one minute loses more than 1R, and the engine fills it there

Option prices are modelled, with OptionsBacktests' calibration (no historical intraday option quotes are used):
  QQQ options expiring the same day, $1 strikes, Black-Scholes with zero rates and dividends,
  at-the-money volatility = the previous session's VXN close x ATM_M at that time of day x iv_mult, with a
  smile on each side of spot. Time runs on a business clock measured on 2019-2023 bars (data/vol_profile.json):
  a session holds intraday_share of a day's variance, front-loaded after the open, so variance left at minute t
  = vol^2 / 252 x intraday_share x remaining[t]. ATM_M, the smile, sticky strike and the same-day factor were
  fitted to 9,544 real OPRA 0DTE quotes by OptionsBacktests' calibrate.py.
  Costs per option and side: half the bid/ask plus commission and fees.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import pickle
import shutil
from dataclasses import asdict, dataclass, replace
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

ROOT = Path(__file__).parent
# the bars come from OptionsBacktests' data folder (or Nasdaq-QQQ-Options-Data's rebuild.py, which writes it)
DATA = Path(os.environ.get("QQQ_DATA") or (ROOT / "data" if (ROOT / "data" / "qqq_m1.pkl").exists()
                                          else ROOT.parent / "OptionsBacktests" / "data"))
M1_FILE = DATA / "qqq_m1.pkl"
DAILY_FILE = DATA / "daily.csv"
PROFILE_FILE = ROOT / "data" / "vol_profile.json"
CACHE = ROOT / "data" / "cache"  # prepared bars and finished runs; git-ignored, safe to delete
SLOTS = 78                 # M5 closes from 09:35 to 16:00
FIRST_SLOT = 9 * 60 + 35   # minute of day of slot 0's close
CLOSE = 16 * 60            # 0DTE QQQ options stop trading and expire at 16:00
MIN_CASH_MINUTES = 385
# Fitted by OptionsBacktests' calibrate.py on real QQQ 0DTE quotes (OPRA, 96 sessions Nov 2025 - Jun 2026):
ATM_M = {600: 0.791, 660: 0.736, 720: 0.708, 780: 0.680, 840: 0.633, 885: 0.658}  # ATM vol / VXN by minute of day
SMILE_CALL, SMILE_PUT = 0.159, 0.192  # leg vol / ATM vol = 1 + c max(|z| - z0, 0)^2, z = ln(K/S) / (ATM vol sqrt(t))
CALL_Z0 = 1.0  # the call wing stays flat for one move unit, then rises; the put wing rises from the money
PRICE_FIT = None  # opt-in (taus, zs, ratios): time value x real/model by time left and strike (realcheck.opra_fit)
SMILE_ZMAX_CALL, SMILE_ZMAX_PUT = 2.20, 1.40  # past these the wing stops steepening (strike-arbitrage limit)
STICKY = 0.25  # the smile is centred on spot^(1 - STICKY) x open^STICKY
RV_K, RV_BETA = 1.096, 0.343  # 0DTE vol x RV_K q^RV_BETA, q = variance realised since 09:30 / VXN's clock by then


@dataclass(frozen=True)
class Spec:
    # entries
    window_start: str = "09:40"
    window_end: str = "15:00"
    rearm: str = "inside"       # inside: after a close back inside the strategy's band (NasdaqBacktests)
                                # always: on the next signal; once: one trade a session
    # exits on the underlying
    stop_atr: float = 0.0       # initial stop, x ATR14 of M5 candles; 0 = none (directional trades only)
    trail_atr: float = 0.0      # trail behind the post-entry extreme, x current ATR14; 0 = none
    exit_time: str = "15:55"    # "16:00" holds to expiry
    # what is traded
    sell: bool = False          # False: buy the option; True: sell it naked
    pair: bool = False          # a call and a put together (straddle / strangle)
    offset: float = 0.0         # strike this many expected moves out of the money (+) or in it (-), rounded to $1
    # exits on the option's value, as multiples of its value at entry, checked on each minute's worst and best price
    stop: float = 0.0           # bought: below 1 (0.5 = lose half); sold: above 1 (3 = option worth 3x the credit),
                                # required for sold options because it defines 1R; 0 = none
    target: float = 0.0         # bought: above 1 (2 = doubled); sold: below 1 (0.2 = 80% of the credit kept); 0 = none
    time_stop: int = 0          # minutes: an option still worth less than its entry this long after entry is closed
                                # at that minute's open (a "time stop"); 0 = none
    max_open: int = 0           # portfolios only: at most this many options open across all playbooks; a signal
                                # that finds every slot taken is skipped (earlier playbooks win ties); 0 = no cap
    min_value: float = 0.05     # skip an option (or pair) worth less than this
    # market model
    iv_mult: float = 1.0        # on top of the calibrated level
    smile: float = 1.0          # scales the calibrated smile; 0 = flat volatility across strikes
    half_spread: float = 0.01   # $ per option per side: QQQ options quote in pennies
    fee: float = 0.40           # $ per contract per side: commission + exchange and regulatory fees
    random_seed: int = -1       # >= 0: random direction at each signal (control run)


def _minute(hhmm: str) -> int:
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


# ---------------------------------------------------------------- option model

@njit(cache=True)
def _call(S, K, tau, vol):
    sq = vol * math.sqrt(tau)
    if not sq > 1e-9:
        return max(S - K, 0.0)
    d1 = (math.log(S / K) + 0.5 * sq * sq) / sq
    cdf = lambda x: 0.5 * math.erfc(-x / math.sqrt(2.0))
    return S * cdf(d1) - K * cdf(d1 - sq)


def call(S, K, tau, vol) -> float:
    """Black-Scholes value of one call at zero rates."""
    return _call(float(S), float(K), float(tau), float(vol))


def rv_factor(q, k):
    """Volatility multiplier for a session that has realised q times its expected variance k minutes in."""
    return np.where(k >= 10, RV_K * np.clip(np.nan_to_num(q, nan=1.0), 0.2, 5.0) ** RV_BETA, 1.0)


def atm_m(minute_of_day):
    """At-the-money volatility as a share of VXN at this time of day; flat before 10:00 and after 14:45."""
    return np.interp(minute_of_day, list(ATM_M), list(ATM_M.values()))


@njit(cache=True)
def _interp(x, xs, ys):
    """np.interp for one x."""
    if x <= xs[0]:
        return ys[0]
    for j in range(1, len(xs)):
        if x <= xs[j]:
            return ys[j - 1] + (ys[j] - ys[j - 1]) * (x - xs[j - 1]) / (xs[j] - xs[j - 1])
    return ys[-1]


@njit(cache=True)
def _moves(S, K, tau, vol):
    """ln(K / S) in move units (vol x sqrt(tau)); 0 when undefined."""
    x, em = math.log(K / S), vol * math.sqrt(tau)
    z = x / em if em > 0 else (0.0 if x == 0 else math.copysign(math.inf, x))
    return 0.0 if math.isnan(z) else z


@njit(cache=True)
def _price(cp, S, K, tau, vol, smile, open_px, wing, taus, zs, ratios):
    """Value of one option: a call if cp = 1, a put if cp = -1. The smile multiplies vol by 1 + c x^2 and is centred on
    spot^(1 - STICKY) x open^STICKY, or on spot when open_px is 0. wing and the fit: _constants()."""
    c_put, c_call, cap_put, cap_call, call_z0, sticky = wing
    tau = max(tau, 0.0)
    z = min(max(_moves(S ** (1 - sticky) * open_px ** sticky if open_px != 0 else S, K, tau, vol), -4.0), 4.0)
    if z < 0:
        x = min(-z, cap_put)
        leg = vol * (1 + smile * c_put * x * x)
    else:
        x = max(min(z, cap_call) - call_z0, 0.0)
        leg = vol * (1 + smile * c_call * x * x)
    c = _call(S, K, tau, leg)
    if len(taus):  # scale the time value (the same for the call and put at a strike) as real quotes did
        z, t = _moves(S, K, tau, vol), min(max(tau, taus[0]), taus[-1])
        j = min(max(np.searchsorted(taus, t) - 1, 0), len(taus) - 2)
        w = (t - taus[j]) / (taus[j + 1] - taus[j])
        inner = max(S - K, 0.0)
        c = inner + (c - inner) * (_interp(z, zs, ratios[j]) * (1 - w) + _interp(z, zs, ratios[j + 1]) * w)
    return max(c if cp > 0 else c - S + K, 0.0)  # puts by put-call parity at zero rates


@njit(cache=True)
def _prices(cp, S, K, tau, vol, smile, open_px, wing, taus, zs, ratios):
    out = np.empty(len(S))
    for i in range(len(S)):
        out[i] = _price(cp, S[i], K[i], tau[i], vol[i], smile, open_px[i], wing, taus, zs, ratios)
    return out


def _constants() -> tuple:
    """The model constants as the compiled code takes them, read at each call because verify.model() changes them.
    PRICE_FIT is (time left, strike in move units, ratios); outside its range the nearest ratio is used, so with
    realcheck.opra_fit, which saw calls only, strikes below the money take the at-the-money ratio; put_fit adds them."""
    wing = tuple(map(float, (SMILE_PUT, SMILE_CALL, SMILE_ZMAX_PUT, SMILE_ZMAX_CALL, CALL_Z0, STICKY)))
    fit = PRICE_FIT if PRICE_FIT is not None else ((), (), ((),))
    return wing, *(np.array(x, float) for x in fit)


def option(cp, S, K, tau, vol, smile=1.0, open_px=None):
    """Value of one option at strike K: a call if cp = 1, a put if cp = -1. Takes numbers or arrays."""
    x = np.broadcast_arrays(*(np.asarray(a, float) for a in (S, K, tau, vol, 0.0 if open_px is None else open_px)))
    S, K, tau, vol, ref = (a.ravel().copy() for a in x)
    return _prices(cp, S, K, tau, vol, float(smile), ref, *_constants()).reshape(x[0].shape)


def side_cost(spec: Spec) -> float:
    """Dollars per option per side (per share, like the option price)."""
    return spec.half_spread + spec.fee / 100


def legs_for(side: int, spec: Spec) -> tuple[int, ...]:
    """The options traded on a signal: +1 call, -1 put."""
    if spec.pair:
        return (1, -1)
    return (-side,) if spec.sell else (side,)


# ---------------------------------------------------------------- data

def full_sessions(start, end) -> pd.DatetimeIndex:
    import pandas_market_calendars as mcal
    sch = mcal.get_calendar("XNYS").schedule(start_date=start, end_date=end)
    o = sch.market_open.dt.tz_convert("America/New_York")
    c = sch.market_close.dt.tz_convert("America/New_York")
    full = (o.dt.hour == 9) & (o.dt.minute == 30) & (c.dt.hour == 16) & (c.dt.minute == 0)
    return pd.DatetimeIndex(sch.index[full])


def prepare() -> dict:
    m1 = pd.read_pickle(M1_FILE)  # pickle is safe here: written locally by OptionsBacktests' fetch_data.py
    daily = pd.read_csv(DAILY_FILE, index_col=0, parse_dates=True)
    g = m1.resample("5min", label="right", closed="left")
    m5 = pd.DataFrame({"open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(),
                       "close": g["close"].last(), "n": g["close"].count()})
    m5 = m5[m5["n"] > 0]

    to_min = lambda idx: (idx.values.astype("datetime64[m]").astype(np.int64))
    t1, e5 = to_min(m1.index), to_min(m5.index)
    days = full_sessions(m1.index[0].normalize() + pd.Timedelta(days=1), m1.index[-1].normalize())
    day0 = days.values.astype("datetime64[m]").astype(np.int64)
    slot_end = day0[:, None] + FIRST_SLOT + 5 * np.arange(SLOTS)[None, :]
    pos = np.searchsorted(e5, slot_end).clip(max=len(e5) - 1)
    J = np.where(e5[pos] == slot_end, pos, -1)                       # M5 index per (day, slot)
    C = np.where(J >= 0, m5["close"].values[J.clip(min=0)], np.nan)  # slot closes
    open_t = day0 + 9 * 60 + 30
    p = np.searchsorted(t1, open_t).clip(max=len(t1) - 1)
    O = np.where(t1[p] == open_t, m1["open"].values[p], np.nan)      # 09:30 open
    P = np.r_[np.nan, C[:-1, -1]]                                     # previous full session's 16:00 close
    rth_n = np.searchsorted(t1, day0 + CLOSE) - np.searchsorted(t1, open_t)
    vol = daily["vxn"].shift(1).reindex(days).values / 100            # VXN at the previous session's close
    prof = json.loads(PROFILE_FILE.read_text())
    tau = prof["intraday_share"] * np.asarray(prof["remaining"]) / 252  # variance-years left, by minute after 09:30
    out = dict(days=days, day0=day0, J=J, O=O, P=P, C=C, move=np.abs(C / O[:, None] - 1.0), rth_n=rth_n, vol=vol,
               tradable=(rth_n >= MIN_CASH_MINUTES) & np.isfinite(vol),
               t1=t1, o1=m1["open"].values, h1=m1["high"].values, l1=m1["low"].values, c1=m1["close"].values,
               e5=e5, o5=m5["open"].values, h5=m5["high"].values, l5=m5["low"].values, c5=m5["close"].values,
               n5=m5["n"].values, tau=tau, m5_of_m1=np.searchsorted(e5, (t1 // 5) * 5 + 5))
    out["atr5"] = atr(out)  # ATR14 of M5 candles, for stops and trails
    out["rv_q"] = realised_q(out)
    return out


def realised_q(d: dict) -> np.ndarray:
    """(session, minute after 09:30) -> variance realised since the open over what VXN's clock expected by then."""
    t1, o1, c1, tau = d["t1"], d["o1"], d["c1"], d["tau"]
    q = np.full((len(d["days"]), 391), np.nan)
    for i, day0 in enumerate(d["day0"]):
        a, b = np.searchsorted(t1, day0 + 570), np.searchsorted(t1, day0 + CLOSE)
        if b - a < 30 or not np.isfinite(d["vol"][i]):
            continue
        px = np.full(391, np.nan)
        px[0] = o1[a]
        px[t1[a:b] - day0 - 570 + 1] = c1[a:b]  # px[k] = price k minutes after 09:30
        px = pd.Series(px).ffill().values
        rv = np.r_[0.0, np.cumsum(np.diff(np.log(px)) ** 2)]
        with np.errstate(divide="ignore", invalid="ignore"):
            q[i] = rv / (d["vol"][i] ** 2 * (tau[0] - tau))
    return q


_PREP: dict | None = None


@lru_cache(maxsize=1)
def _cache_folder() -> Path:
    """data/cache/<stamp>, where the stamp changes with this file, strategies.py or the price files, so nothing stale is
    ever read; folders from earlier stamps are deleted."""
    h = hashlib.sha256()
    for f in (Path(__file__), ROOT / "strategies.py", PROFILE_FILE):
        h.update(f.read_bytes())
    for f in (M1_FILE, DAILY_FILE):
        h.update(repr((str(f), f.stat().st_size, f.stat().st_mtime_ns)).encode())
    folder = CACHE / h.hexdigest()[:16]
    if not folder.exists():
        for old in CACHE.glob("*"):
            if old != folder:  # another worker may have made it since the check above
                shutil.rmtree(old, ignore_errors=True)  # a file some process still has open stays until next time
        folder.mkdir(parents=True, exist_ok=True)
    return folder


def load() -> dict:
    """prepare()'s arrays, built once and then memory-mapped, so parallel workers share one copy."""
    global _PREP
    if _PREP is None:
        bars = _cache_folder() / "bars"
        if not bars.exists():
            tmp = bars.with_name(f"bars-{os.getpid()}")
            tmp.mkdir()
            for k, v in prepare().items():
                np.save(tmp / f"{k}.npy", np.asarray(v))
            try:
                tmp.rename(bars)
            except OSError:  # another process finished first
                shutil.rmtree(tmp, ignore_errors=True)
                if not bars.exists():
                    raise
        d = {f.stem: np.asarray(np.load(f, mmap_mode="r")) for f in bars.glob("*.npy")}
        _PREP = dict(d, days=pd.DatetimeIndex(d["days"]))
    return _PREP


def _run_file(strategy, spec: Spec, start: str, end: str) -> Path | None:
    """Where a finished run of one playbook is kept: named by its signal, parameters, spec, window and the model
    constants. None for signals defined outside strategies.py, whose code the cache folder's stamp does not cover."""
    fns = [strategy.fn, *(v for v in strategy.params.values() if callable(v))]
    if any(f.__module__ != "strategies" for f in fns):
        return None
    params = sorted((k, v.__name__ if callable(v) else v) for k, v in strategy.params.items())
    wing, *fit = _constants()
    key = (strategy.fn.__name__, params, spec, start, end, wing, [x.tolist() for x in fit], ATM_M, RV_K, RV_BETA)
    return _cache_folder() / f"{hashlib.sha256(repr(key).encode()).hexdigest()[:32]}.pkl"


# ---------------------------------------------------------------- indicators shared by strategies

def atr(d: dict, period: int = 14) -> np.ndarray:
    """Simple-average true range of M5 candles (NasdaqBacktests' ATR14)."""
    h, l, prev_c = d["h5"], d["l5"], np.r_[np.nan, d["c5"][:-1]]
    tr = np.nanmax(np.vstack([h - l, np.abs(h - prev_c), np.abs(l - prev_c)]), axis=0)
    return pd.Series(tr).rolling(period).mean().values


def on_grid(d: dict, a: np.ndarray) -> np.ndarray:
    """An M5 series as a (session, slot) matrix."""
    J = d["J"]
    return np.where(J >= 0, a[J.clip(min=0)], np.nan)


def noise_m(d: dict, lookback: int = 14) -> np.ndarray:
    """Mean |close / 09:30 open - 1| at each clock slot over the last `lookback` sessions that have that slot."""
    mv = pd.DataFrame(d["move"])
    return np.column_stack([mv[j].dropna().rolling(lookback).mean().reindex(mv.index).ffill().shift(1).values
                            for j in mv])


def in_window(spec: Spec) -> np.ndarray:
    slot_min = FIRST_SLOT + 5 * np.arange(SLOTS)
    return (slot_min >= _minute(spec.window_start)) & (slot_min < _minute(spec.window_end))


# ---------------------------------------------------------------- simulation

def run(strategy, spec: Spec | None = None, start: str = "2024-01-01", end: str = "2026-11-30",
        keep_paths: bool = True) -> dict:
    """strategy.signals(d, spec) -> dict(long, short, inside, atr[, exit_long, exit_short, stop]): (session, slot)
    matrices. exit_long / exit_short, when given, close the trade at the minute after a flagged slot closes;
    stop, when given, is the underlying's stop price for a trade entered on that slot (instead of stop_atr).
    A strategy with members is a portfolio: each member trades on its own (so positions can overlap), and spec
    fields changed from the portfolio's own spec are applied to every member.
    Without paths, each playbook's finished run is kept on disk (_run_file), so a playbook shared by several strategies
    is simulated once."""
    if getattr(strategy, "members", ()):
        base, spec = strategy.spec, spec or strategy.spec
        diff = {f: getattr(spec, f) for f in asdict(spec) if getattr(spec, f) != getattr(base, f)}
        parts = [run(m, replace(m.spec, **diff), start, end, keep_paths) for m in strategy.members]
        for m, part in zip(strategy.members, parts):
            for t in part["trades"]:
                t["book"] = m.name  # which playbook opened it
        both = sorted((pair for part in parts for pair in zip(part["trades"], part["paths"])),
                      key=lambda tp: tp[0]["entry_t"])  # stable: at the same minute, earlier playbooks come first
        if spec.max_open > 0:
            # shortcut: a skipped trade leaves its playbook's later trades as simulated, as if it had been taken
            # (a blocked playbook might really re-arm sooner); simulate playbooks jointly if a cap ever decides a pick
            kept, ends = [], []
            for t, p in both:
                ends = [e for e in ends if e > t["entry_t"]]  # options still open when this one would enter
                if len(ends) < spec.max_open:
                    kept.append((t, p))
                    ends.append(t["exit_t"])
            both = kept
        return dict(spec=asdict(spec), trades=[t for t, _ in both], paths=[p for _, p in both])
    spec = spec or strategy.spec
    if spec.sell and spec.stop <= 1:
        raise ValueError("a sold option needs stop > 1: the stop defines 1R")
    file = None if keep_paths else _run_file(strategy, spec, start, end)
    if file is not None:
        try:
            return pickle.loads(file.read_bytes())  # pickle is safe here: written below, by this program
        except OSError:  # not stored yet, or another worker is storing it this moment (Windows denies the read)
            pass
    d = load()
    s = strategy.signals(d, spec)
    long_ok, short_ok, inside, atr_g = s["long"], s["short"], s["inside"], s["atr"]
    days = d["days"]
    lo, hi = np.searchsorted(days, pd.Timestamp(start)), np.searchsorted(days, pd.Timestamp(end), "right")
    rng = np.random.default_rng(spec.random_seed) if spec.random_seed >= 0 else None
    t1, model = d["t1"], _constants()
    k391 = np.arange(391)
    level = spec.iv_mult * atm_m(570 + k391)
    trades, paths = [], []
    for i in range(lo, hi):
        if not d["tradable"][i]:
            continue
        cand = np.flatnonzero(long_ok[i] | short_ok[i])
        if cand.size == 0:
            continue
        ins = np.flatnonzero(inside[i])
        day0 = d["day0"][i]
        vols = d["vol"][i] * level * rv_factor(d["rv_q"][i], k391)  # at-the-money volatility at each minute
        k, armed = 0, True
        while True:
            if armed:
                nxt = cand[cand >= k]
                if nxt.size == 0:
                    break
                k = nxt[0]
                T = day0 + FIRST_SLOT + 5 * k
                q0 = np.searchsorted(t1, T)
                if q0 >= len(t1) or t1[q0] != T:  # no quote in the minute after the signal: skip it
                    k += 1
                    continue
                side = 1 if long_ok[i, k] else -1
                if rng is not None:
                    side = 1 if rng.random() < 0.5 else -1
                ex = s.get("exit_long" if side == 1 else "exit_short")
                tr = _trade(side, q0, atr_g[i, k], day0, vols, d, spec, keep_paths,
                            None if ex is None else ex[i], s["stop"][i, k] if "stop" in s else None, d["O"][i], model)
                if tr is None:
                    k += 1
                    continue
                tr["day"] = i
                trades.append(tr)
                paths.append(tr.pop("path"))
                if spec.rearm == "once":
                    break
                k = int(np.ceil((tr["exit_t"] + 1 - day0 - FIRST_SLOT) / 5))  # first slot closing after the exit
                if k >= SLOTS:
                    break
                armed = spec.rearm == "always"
            else:
                nxt = ins[ins >= k]
                if nxt.size == 0:
                    break
                armed, k = True, nxt[0] + 1
    res = dict(spec=asdict(spec), trades=trades, paths=paths)
    if file is not None:
        tmp = file.with_suffix(f".{os.getpid()}")
        tmp.write_bytes(pickle.dumps(res))
        try:
            tmp.rename(file)  # whole or not at all
        except OSError:  # another worker finished the same run first (Windows will not replace a file in use)
            tmp.unlink(missing_ok=True)
    return res


@njit(cache=True)
def _value(S, t, day0, cps, Ks, tau, vols, smile, open_px, model):
    """Value of the legs at price S and minute t; tau and vols are the session's, by minute after 09:30."""
    k, total = min(max(t - day0 - 570, 0), 390), 0.0
    for i in range(len(cps)):
        total += _price(cps[i], S, Ks[i], tau[k], vols[k], smile, open_px, *model)
    return total


@njit(cache=True)
def _pnl(V, V0, cost, risk, sell):
    """R of closing at value V, both sides' costs paid."""
    return (V0 - cost - (V + cost)) / risk if sell else (max(V - cost, 0.0) - V0 - cost) / risk


NO_EXITS = np.zeros(0, bool)
REASONS = ("time", "trail", "stop", "signal", "time stop", "option stop", "target", "expiry")


@njit(cache=True)
def _walk(bars, q0, day0, exit_t, side, pair, sell, legs, V0, cost, risk, stop, trail_atr, opt_stop, target, time_stop,
          expiry, exits, path):
    """One trade from its entry minute q0 to its exit: (S at exit, minute, option value there or NaN when it is still
    to be priced, index into REASONS, minutes marked). stop is QQQ's stop price; opt_stop and target multiply V0;
    exits flags the slots whose close ends the trade (empty: none); path takes the marks (empty: not kept)."""
    t1, o1, h1, l1, c1, m5_of_m1, atr5 = bars
    long, directional = side == 1, not pair
    extreme = -np.inf if long else np.inf
    reason, timed, last = 0, time_stop <= 0, min(np.searchsorted(t1, exit_t), len(t1) - 1)
    for q in range(q0, last + 1):
        t = t1[q]
        if directional and q > q0 and trail_atr > 0 and m5_of_m1[q] != m5_of_m1[q - 1]:  # an M5 candle closed
            new = extreme - side * trail_atr * atr5[m5_of_m1[q - 1]]
            if (long and new > stop) or (not long and new < stop):
                stop, reason = new, 1
        if t >= day0 + CLOSE:  # reached the close (or a data gap up to it): settle at the last price before it
            return c1[q - 1], day0 + CLOSE, np.nan, 7 if expiry else 0, q - q0
        if t >= exit_t:
            return o1[q], t, np.nan, 0, q - q0
        since = t - day0 - FIRST_SLOT  # the slot whose candle closed as this minute began
        if len(exits) and q > q0 and since % 5 == 0 and 0 <= since // 5 < SLOTS and exits[since // 5]:
            return o1[q], t, np.nan, 3, q - q0
        if not timed and t - t1[q0] >= time_stop:  # checked once, at the first minute past the limit
            timed = True
            v = _value(o1[q], t, day0, *legs)
            if (v > V0) if sell else (v < V0):
                return o1[q], t, v, 4, q - q0
        if directional and ((long and l1[q] <= stop) or (not long and h1[q] >= stop)):
            return min(stop, o1[q]) if long else max(stop, o1[q]), t, np.nan, 2 if reason == 0 else reason, q - q0
        if opt_stop > 0 or target > 0:
            # shortcut: a pair's worst price inside a minute can sit between its high and low (at a strike); the extremes
            # are used, which misses a straddle's intra-minute low when QQQ crosses the strike. Fine at minute bars.
            a, b = _value(h1[q], t + 1, day0, *legs), _value(l1[q], t + 1, day0, *legs)
            dear, cheap = max(a, b), min(a, b)
            if opt_stop > 0 and (dear >= opt_stop * V0 if sell else cheap <= opt_stop * V0):
                v = _value(o1[q], t, day0, *legs)  # a gap through the stop fills at the minute's open
                return o1[q], t, max(opt_stop * V0, v) if sell else min(opt_stop * V0, v), 5, q - q0
            if target > 0 and (cheap <= target * V0 if sell else dear >= target * V0):
                v = _value(o1[q], t, day0, *legs)
                return o1[q], t, min(target * V0, v) if sell else max(target * V0, v), 6, q - q0
        if len(path):
            path[q - q0] = _pnl(_value(c1[q], t + 1, day0, *legs), V0, cost, risk, sell)
        extreme = max(extreme, h1[q]) if long else min(extreme, l1[q])
    return c1[last], t1[last] + 1, np.nan, reason, last + 1 - q0


def _trade(side, q0, atr0, day0, vols, d, spec: Spec, keep_paths: bool, exit_row=None, stop=None, open_px=0.0,
           model=None) -> dict | None:
    """One trade entered at minute bar q0. vols: the session's at-the-money volatility by minute after 09:30."""
    t1, day0 = d["t1"], int(day0)
    t0, exit_t = int(t1[q0]), day0 + _minute(spec.exit_time)
    if t0 >= exit_t:  # a signal at or after the exit time is not traded
        return None
    S0, k0 = float(d["o1"][q0]), min(max(t0 - day0 - 570, 0), 390)
    em = S0 * vols[k0] * math.sqrt(d["tau"][k0])  # expected move to the close
    cps = legs_for(side, spec)
    Ks = [float(np.round(S0 + cp * spec.offset * em)) for cp in cps]
    legs = (np.array(cps), np.array(Ks), d["tau"], vols, float(spec.smile), float(open_px), model)
    V0 = _value(S0, t0, day0, *legs)
    if V0 < spec.min_value:
        return None
    cost, sell = len(cps) * side_cost(spec), spec.sell
    risk = (spec.stop - 1) * V0 + 2 * cost if sell else V0 + cost  # 1R
    if spec.pair or stop is None or not np.isfinite(stop):
        stop = S0 - side * spec.stop_atr * atr0 if not spec.pair and spec.stop_atr > 0 else -side * math.inf
    path = np.empty(391 if keep_paths else 0, np.float32)
    S_x, t_x, Vx, reason, n = _walk(tuple(d[k] for k in ("t1", "o1", "h1", "l1", "c1", "m5_of_m1", "atr5")), int(q0), day0,
                                    exit_t, side, spec.pair, sell, legs, V0, cost, risk, float(stop),
                                    float(spec.trail_atr), float(spec.stop), float(spec.target), spec.time_stop,
                                    spec.exit_time >= "16:00", exit_row if exit_row is not None else NO_EXITS, path)
    if math.isnan(Vx):
        Vx = _value(S_x, t_x, day0, *legs)
    if t_x >= day0 + CLOSE and Vx <= 0:  # worthless at expiry: nothing to close, no closing cost
        r = (-V0 - cost) / risk if not sell else (V0 - cost) / risk
    else:
        r = _pnl(Vx, V0, cost, risk, sell)
    return dict(side=side, legs=list(zip(cps, Ks)), sell=sell, entry_t=t0, exit_t=int(t_x), spot=S0, spot_exit=float(S_x),
                vol=float(vols[k0]), value=V0, risk=risk, exit_value=Vx, r=r, reason=REASONS[reason],
                path=path[:n].copy() if keep_paths else None)


# ---------------------------------------------------------------- statistics

def to_frame(res: dict) -> pd.DataFrame:
    df = pd.DataFrame(res["trades"])
    if df.empty:
        return df
    for c in ("entry_t", "exit_t"):
        df[c] = pd.to_datetime(df[c].values.astype("datetime64[m]"))
    return df


def stats(res: dict, start: str | None = None, end: str | None = None) -> dict:
    df = to_frame(res)
    empty = dict(trades=0, net_r=0.0, pf=None, max_dd=0.0, win_rate=None, avg_win=None, avg_loss=None,
                 expectancy=None, avg_value=None, worst=None, best=None)
    if df.empty:
        return empty
    sel = np.ones(len(df), bool)
    if start:
        sel &= df["entry_t"] >= pd.Timestamp(start)
    if end:
        sel &= df["entry_t"] < pd.Timestamp(end) + pd.Timedelta(days=1)
    r = df.loc[sel, "r"].values
    if r.size == 0:
        return empty
    wins, losses = r[r > 0], r[r <= 0]
    out = dict(trades=int(r.size), net_r=float(r.sum()),
               pf=float(wins.sum() / -losses.sum()) if losses.sum() < 0 else None,
               win_rate=float(wins.size / r.size), avg_win=float(wins.mean()) if wins.size else None,
               avg_loss=float(-losses.mean()) if losses.size else None, expectancy=float(r.mean()),
               avg_value=float(df.loc[sel, "value"].mean()), worst=float(r.min()), best=float(r.max()))
    idx = np.flatnonzero(sel)
    out["max_dd"] = max_drawdown([res["trades"][i] for i in idx], [res["paths"][i] for i in idx])
    out["max_open"] = max_open([res["trades"][i] for i in idx])
    return out


def max_drawdown(trades, paths) -> float:
    """Peak-to-trough of equity in R, open trades marked at each minute's close; overlapping trades add up."""
    delta: dict[int, float] = {}
    for tr, path in zip(trades, paths):
        prev = 0.0
        for j, v in enumerate(path if path is not None else ()):  # path[j]: mark at the close of minute entry + j
            delta[tr["entry_t"] + j + 1] = delta.get(tr["entry_t"] + j + 1, 0.0) + float(v) - prev
            prev = float(v)
        delta[tr["exit_t"]] = delta.get(tr["exit_t"], 0.0) + tr["r"] - prev
    e = np.r_[0.0, np.cumsum([delta[t] for t in sorted(delta)])]
    return float(np.max(np.maximum.accumulate(e) - e))


def max_open(trades) -> int:
    """Most positions open at the same time."""
    ev = sorted([(t["entry_t"], 1) for t in trades] + [(t["exit_t"], -1) for t in trades], key=lambda x: (x[0], x[1]))
    return int(max(np.cumsum([e for _, e in ev]), default=0))


def yearly(res: dict) -> dict:
    df = to_frame(res)
    if df.empty:
        return {}
    return {int(y): float(v) for y, v in df.groupby(df["entry_t"].dt.year)["r"].sum().items()}


def daily_r(res: dict) -> pd.Series:
    """Net R per tradable session (zeros included), for Sharpe ratios and bootstraps."""
    d = load()
    days = d["days"][d["tradable"]]
    df = to_frame(res)
    s = pd.Series(0.0, index=days)
    if not df.empty:
        s = s.add(df.groupby(df["entry_t"].dt.normalize())["r"].sum(), fill_value=0.0)
    return s
