"""The quant scorecard video's four tests as the video words them, on every strategy that only buys options, and the ranking
the README uses. Writes results/recheck.json.
Run after scorecard.py:  python recheck.py , or  python recheck.py N149 ...  (these in full whatever their first checks say),
then  python recheck.py --rest  to place the strategies too weak for the ranking below it (results/recheck_rest.json).

Only buying (the user's rule, 24 December 2026): a strategy may buy calls and puts and then sell them, and nothing else. One
with any playbook that sells an option to open is not checked or ranked.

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
The ranking (the user's rule, 21 December 2026: passes before R): six checks at each of the three price levels, plus two more
at real call and put quotes (the user's rules, 30 December 2026):

  19 latest two weeks     : positive R per slot over UNSEEN_WEEKS (Dec 14-25, 2026; the Dec 24 early close and the Dec 25
                            holiday are not traded). Strategies failing it cannot appear on the top 10 list (`top10`)
  20 ten-minute hold      : the same calls and puts, each sold HOLD minutes after it was bought instead of at the strategy's
                            own exit, still make money after costs over the whole period

Ties go to R a slot at real call and put quotes. The first checks need one run each, so every strategy gets them;
the nudges and the walk-forward need hundreds, so only strategies that pass at least SHORT of those 12 go on (one that passes
fewer cannot reach the top 10).
Also the sessions after 30 November 2026 in the price file: no strategy was chosen or tested on them.
"""
from __future__ import annotations

import inspect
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
REST = E.ROOT / "results" / "recheck_rest.json"  # the buy-only strategies left out of it: key -> [checks passed, R a slot], best first
UNSEEN_WEEKS = ("2026-12-14", "2026-12-25")  # 19th check: must earn positive R/slot over the latest two full weeks
HOLD = 10  # 20th check: minutes each option is held before it is sold
TOTAL_CHECKS = 20
NAMES = {ST.pivots: "Camarilla", ST.zscore_momentum: "z-score", ST.keltner: "Keltner", ST.rolling_model: "rolling model",
         ST.initial_balance: "opening range", ST.reverse_general: "stop-and-reverse", ST.dual_thrust: "Dual Thrust",
         ST.r_breaker: "R-Breaker", ST.cusum_events: "CUSUM", ST.internal_bar_strength: "bar strength",
         ST.signed_jump: "signed jumps", ST.consensus: "consensus", ST.overnight_range: "overnight range",
         ST.trend_scan: "trend scanning", ST.fresh_variation: "fresh variation", ST.acceptance: "acceptance",
         ST.meta_label: "meta-labelling", ST.noise_variation: "signed variation", ST.hawkes_jumps: "Hawkes jumps",
         ST.crabel_stretch: "Crabel stretch", ST.value_area: "value area", ST.noise_acceptance: "acceptance", ST.gap_go: "gap and go", ST.straight_hour: "straight hour", ST.noise_break: "noise-area break",
         ST.round_strikes: "round strikes", ST.range_edge: "range edge", ST.stacked: "four timeframes", ST.streak: "three-day fade",
         ST.donchian: "Donchian", ST.elder_impulse: "Elder impulse",
         ST.m1_bipower: "M1 bipower", ST.m1_body_var: "M1 body variance", ST.m1_signed_var: "M1 signed variance",
         ST.m1_skew: "M1 skewness", ST.m1_accel: "M1 velocity", ST.realized_skew: "realized skewness",
         ST.noise_close_ratio: "noise acceptance", ST.demark_break: "DeMark pivot",
         ST.m1_er_multi: "multi-horizon M1 ER", ST.m1_tripower: "M1 tripower", ST.m1_tsmom_z: "M1 TSMOM",
         ST.m1_downside_ratio: "M1 variance ratio", ST.yz_break: "Yang-Zhang breakout", ST.prior_range_mid_break: "prior midpoint",
         ST.m1_cmo: "M1 Chande momentum", ST.m1_frama: "M1 Ehlers FRAMA", ST.m1_hurst_trend: "M1 Hurst",
         ST.orb_noise: "ORB+noise", ST.m1_gamma_late: "M1 vol burst", ST.m1_rv_break: "M1 RV breakout",
         ST.m1_quadpower: "M1 quadpower", ST.prev_close_bp: "prior-close bipower", ST.m1_persist: "M1 sign persistence",
         ST.woodie_break: "Woodie pivot",
         ST.kendall: "Kendall trend", ST.regime_filter: "regime filter", ST.change_point: "change point", ST.kalman_slope: "Kalman slope",
         ST.explosive: "explosive prices", ST.records: "records", ST.pain_ratio: "pain ratio",
         ST.ordinal: "ordinal patterns", ST.twap_ride: "average-price ride", ST.implied_move: "implied move",
         ST.overnight_agrees: "overnight break",
         ST.trendline_break: "trendline break", ST.rising_channel: "rising channel", ST.range_burst: "range burst",
         ST.irreversible: "time irreversibility", ST.rsi_pca: "RSI-PCA model", ST.carver_breakout: "Carver breakout",
         ST.carver_trend: "Carver trend", ST.carver_accel: "Carver acceleration", ST.waddah: "Waddah Attar",
         ST.damiani: "Damiani volatmeter", ST.market_state: "Ehlers market state", ST.precision_trend: "Ehlers precision trend",
         ST.gap_momentum: "Kaufman gap momentum", ST.patient_noise: "patient noise break", ST.minute_break: "one-minute break",
         ST.low_entropy: "low entropy", ST.kama_slope: "Kaufman average",
         ST.visibility: "visibility graph",
         ST.straddle_momentum: "straddle momentum", ST.gamma_rent: "gamma rent", ST.breakeven_pace: "break-even pace",
         ST.levy_area: "path signature", ST.persistence: "persistence", ST.bayes_change: "Bayesian change point",
         ST.spectrum: "singular spectrum", ST.last_zero: "arcsine law", ST.bulk_flow: "bulk flow",
         ST.conformal: "conformal bets", ST.l1_trend: "L1 trend", ST.drift_burst: "drift burst", ST.intrinsic_time: "intrinsic time",
         ST.fair_gaps: "fair value gaps", ST.wavelet: "wavelet trend", ST.digital: "digital odds", ST.reservoir: "echo state network",
         ST.functional: "functional forecast",
         ST.rebalance: "rebalancing flow", ST.one_touch: "one-touch odds", ST.long_memory: "long memory", ST.random_walk_index: "Random Walk Index",
         ST.day_body: "day's body", ST.fluctuation: "fluctuation exponent", ST.td_setup: "DeMark setup", ST.kernel_line: "kernel line",
         ST.variance_clock: "variance clock", ST.drift_process: "Gaussian process drift"}
# the numbers inside each breakout's rule: (+-20%, or a step in minutes)
NUMBERS = {ST.pivots: dict(width=0.2), ST.zscore_momentum: dict(z_in=0.2, every=5), ST.keltner: dict(ema=0.2, mult=0.2),
           ST.rolling_model: dict(z_in=0.2, train=0.2, lam=0.2, every=5), ST.initial_balance: dict(ib=5),
           ST.reverse_general: dict(band_mult=0.2, lookback=0.2, every=10), ST.dual_thrust: dict(k=0.2, n=0.2),
           ST.r_breaker: dict(setup=0.2, brk=0.2), ST.cusum_events: dict(h=0.2), ST.internal_bar_strength: dict(edge=0.2),
           ST.signed_jump: dict(edge=0.2, z_in=0.2), ST.consensus: dict(need=1, leave=1), ST.trend_scan: dict(t_in=0.2),
           ST.fresh_variation: dict(half=0.2, edge=0.2, z_in=0.2), ST.acceptance: dict(share=0.1, z_in=0.2),  # 0.85 + 20% is over 1
           ST.meta_label: dict(level=0.2, train=0.2, lam=0.2, p_in=0.9),  # p_in from about 0 to twice as high
           ST.noise_variation: dict(half=0.2, edge=0.2, k=0.2), ST.hawkes_jumps: dict(half=0.2, edge=0.2, k=0.2, look=0.2),
           ST.crabel_stretch: dict(n=0.2, k=0.2), ST.value_area: dict(share=0.2, bins=0.2),
           ST.noise_acceptance: dict(share=0.1, k=0.2), ST.gap_go: dict(gap=0.2),
           ST.straight_hour: dict(n=0.2, er=0.2), ST.noise_break: dict(k=0.2, look=0.2), ST.round_strikes: dict(step=0.2, clear=0.2),
           ST.range_edge: dict(grow=0.2, loc=0.1, look=0.2), ST.stacked: dict(fast=0.2), ST.streak: dict(n=1),
           ST.donchian: dict(n=0.2), ST.elder_impulse: dict(ema=0.2),
           ST.m1_bipower: dict(half=0.2, edge=0.2, k=0.2), ST.m1_body_var: dict(half=0.2, edge=0.2, k=0.2),
           ST.m1_signed_var: dict(half=0.2, edge=0.2, k=0.2), ST.m1_skew: dict(half=0.2, edge=0.2, k=0.2),
           ST.m1_accel: dict(fast=0.2, slow=0.2, edge=0.2, k=0.2), ST.realized_skew: dict(half=0.2, edge=0.2, k=0.2),
           ST.noise_close_ratio: dict(n=1, k=0.2),
           ST.m1_er_multi: dict(er_in=0.2), ST.m1_tripower: dict(half=0.2, edge=0.2, k=0.2),
           ST.m1_tsmom_z: dict(z_in=0.2), ST.m1_downside_ratio: dict(half=0.2, edge=0.2, k=0.2),
           ST.yz_break: dict(n=0.2, k=0.2), ST.prior_range_mid_break: dict(k=0.2),
           ST.m1_cmo: dict(n=0.2, edge=0.2, k=0.2), ST.m1_frama: dict(n=0.2, k=0.2),
           ST.m1_hurst_trend: dict(win=0.2, h_min=0.1, k=0.2), ST.orb_noise: dict(ib=5, k=0.2),
           ST.m1_gamma_late: dict(fast=0.2, slow=0.2, vr_mult=0.2, k=0.2), ST.m1_rv_break: dict(look=0.2, z_in=0.2),
           ST.m1_quadpower: dict(half=0.2, edge=0.2, k=0.2), ST.prev_close_bp: dict(half=0.2, edge=0.2, k=0.2),
           ST.m1_persist: dict(half=0.2, edge=0.2, k=0.2),
           ST.kendall: dict(n=0.2, tau=0.2, k=0.2), ST.regime_filter: dict(drift=0.2, stay=0.2, p_in=0.1, k=0.2),  # 0.75 + 20% is 0.9
           ST.change_point: dict(n_min=0.2, n_max=0.2, t_in=0.2, k=0.2), ST.kalman_slope: dict(a=0.2, b=0.2, t_in=0.2, k=0.2),
           ST.explosive: dict(n_min=0.2, n_max=0.2, t_in=0.2, k=0.2), ST.records: dict(n=0.2, need=0.2, k=0.2),
           ST.pain_ratio: dict(ratio=0.2, k=0.2), ST.ordinal: dict(half=0.2, edge=0.2, k=0.2), ST.twap_ride: dict(n=0.2, k=0.2),
           ST.implied_move: dict(k=0.2),
           ST.trendline_break: dict(n=0.2, k=0.2), ST.rising_channel: dict(n=0.2, rise=0.2, k=0.2),
           ST.range_burst: dict(half=0.2, over=0.1, k=0.2), ST.irreversible: dict(n=0.2, edge=0.2, k=0.2),  # 1 is a usual range
           ST.rsi_pca: dict(train=0.2, q=0.1, pcs=1, k=0.2), ST.carver_breakout: dict(f_in=0.2, k=0.2),
           ST.carver_trend: dict(f_in=0.2, k=0.2), ST.carver_accel: dict(fast=0.2, a_in=0.2, k=0.2), ST.waddah: dict(sens=0.2, k=0.2),
           ST.damiani: dict(thr=0.2, k=0.2), ST.market_state: dict(n=0.2, thr=0.2, run=1, k=0.2),
           ST.precision_trend: dict(slow=0.2, fast=0.2, t_in=0.2, k=0.2), ST.gap_momentum: dict(n=0.2, sig=0.2, k=0.2),
           ST.patient_noise: dict(k=0.2, span=0.2, bars=1), ST.minute_break: dict(look=1, sma=0.2, body=0.2, k=0.2),
           ST.low_entropy: dict(n=0.2, low=0.05, lean=0.2, k=0.2),  # 1 is a coin's
           ST.kama_slope: dict(n=0.2, look=0.2, s_in=0.2, k=0.2), ST.visibility: dict(n=0.2, need=0.2, k=0.2),
           ST.straddle_momentum: dict(n=0.2, x_in=0.2, k=0.2), ST.gamma_rent: dict(n=0.2, pays=0.2, k=0.2),
           ST.breakeven_pace: dict(need=0.2, k=0.2), ST.levy_area: dict(n=0.2, a_in=0.2, k=0.2),
           ST.persistence: dict(ratio=0.2, p=0.2, k=0.2), ST.bayes_change: dict(every=0.2, prior=0.2, m_in=0.2, k=0.2),
           ST.spectrum: dict(n=0.2, L=0.2, comps=1, ahead=0.2, f_in=0.2, k=0.2), ST.last_zero: dict(p_in=0.2, k=0.2),
           ST.bulk_flow: dict(n=0.2, edge=0.2, k=0.2),
           ST.conformal: dict(w=0.2, edge=0.2, k=0.2), ST.l1_trend: dict(lam=0.2, m_in=0.2, k=0.2),
           ST.drift_burst: dict(mean=0.2, var=0.2, t_in=0.2, k=0.2), ST.intrinsic_time: dict(small=0.2, edge=0.2, k=0.2),
           ST.fair_gaps: dict(edge=0.2, k=0.2), ST.wavelet: dict(n=0.2, ratio=0.2, k=0.2), ST.digital: dict(p_in=0.05, k=0.2),  # 0.9 + 20% is over 1
           ST.reservoir: dict(size=0.2, leak=0.2, lam=0.2, train=0.2, f_in=0.2, k=0.2), ST.functional: dict(comps=1, train=0.2, f_in=0.2, k=0.2),
           ST.rebalance: dict(x_in=0.2, k=0.2), ST.one_touch: dict(p_in=0.2, k=0.2), ST.long_memory: dict(order=0.2, n=0.2, t_in=0.2, k=0.2),
           ST.random_walk_index: dict(n=0.2, x_in=0.2, k=0.2), ST.day_body: dict(share=0.2, k=0.2),
           ST.fluctuation: dict(n=0.2, h_in=0.1, k=0.2),  # 0.5 is a random walk's
           ST.td_setup: dict(back=1, need=1, k=0.2), ST.kernel_line: dict(h=0.2, alpha=0.2, s_in=0.2, k=0.2),
           ST.variance_clock: dict(share=0.2, t_in=0.2, k=0.2), ST.drift_process: dict(n=0.2, ahead=0.2, t_in=0.2, k=0.2)}
DEFAULTS = {ST.pivots: dict(width=1.1), ST.keltner: dict(mult=2.0), ST.reverse_general: dict(lookback=14),
            ST.rolling_model: dict(z_in=1.0, train=252, lam=0.1, every=30), ST.dual_thrust: dict(n=4),
            ST.r_breaker: dict(setup=0.35, brk=0.25), ST.cusum_events: dict(h=0.5), ST.internal_bar_strength: dict(edge=0.2),
            ST.signed_jump: dict(edge=0.35, z_in=0.5), ST.consensus: dict(need=6, leave=1), ST.trend_scan: dict(t_in=2.0),
            ST.fresh_variation: dict(half=6, edge=0.4, z_in=0.5), ST.acceptance: dict(share=0.85, z_in=0.5),
            ST.meta_label: dict(train=504, lam=0.3, p_in=0.05), ST.noise_variation: dict(half=6, edge=0.4, k=0.5),
            ST.hawkes_jumps: dict(half=6, edge=0.5, k=0.5, look=20), ST.crabel_stretch: dict(n=10, k=2.0),
            ST.value_area: dict(share=0.7, bins=40), ST.noise_acceptance: dict(share=0.85, k=0.5), ST.gap_go: dict(gap=0.2),
            ST.straight_hour: dict(n=60, er=0.3), ST.noise_break: dict(k=1.0, look=14), ST.round_strikes: dict(step=5.0, clear=0.1),
            ST.range_edge: dict(grow=1.0, loc=0.85, look=14), ST.stacked: dict(fast=9), ST.streak: dict(n=3),
            ST.donchian: dict(n=20), ST.elder_impulse: dict(ema=13),
            ST.m1_bipower: dict(half=30, edge=0.35, k=0.5), ST.m1_body_var: dict(half=30, edge=0.35, k=0.5),
            ST.m1_signed_var: dict(half=30, edge=0.35, k=0.5), ST.m1_skew: dict(half=30, edge=0.6, k=0.5),
            ST.m1_accel: dict(fast=15, slow=60, edge=0.3, k=0.5), ST.realized_skew: dict(half=6, edge=0.75, k=0.5),
            ST.noise_close_ratio: dict(n=6, k=0.5),
            ST.m1_er_multi: dict(er_in=0.25), ST.m1_tripower: dict(half=30, edge=0.35, k=0.5),
            ST.m1_tsmom_z: dict(z_in=0.8), ST.m1_downside_ratio: dict(half=45, edge=0.25, k=0.5),
            ST.yz_break: dict(n=14, k=1.2), ST.prior_range_mid_break: dict(k=0.6),
            ST.m1_cmo: dict(n=60, edge=25.0, k=0.5), ST.m1_frama: dict(n=32, k=0.5),
            ST.m1_hurst_trend: dict(win=120, h_min=0.54, k=0.6), ST.orb_noise: dict(ib="10:00", k=0.75),
            ST.m1_gamma_late: dict(fast=15, slow=120, vr_mult=1.25, k=0.5), ST.m1_rv_break: dict(look=120, z_in=1.2),
            ST.m1_quadpower: dict(half=30, edge=0.35, k=0.5), ST.prev_close_bp: dict(half=30, edge=0.35, k=0.75),
            ST.m1_persist: dict(half=30, edge=0.25, k=0.5),
            ST.kendall: dict(n=60, tau=0.55, k=0.5), ST.regime_filter: dict(drift=0.1, stay=120.0, p_in=0.75, k=0.5),
            ST.change_point: dict(n_min=20, n_max=240, t_in=2.2, k=0.5), ST.kalman_slope: dict(a=0.1, b=0.02, t_in=0.09, k=0.5),
            ST.explosive: dict(n_min=12, n_max=78, t_in=0.4, k=0.5), ST.records: dict(n=60, need=8, k=0.5),
            ST.pain_ratio: dict(ratio=1.5, k=0.5), ST.ordinal: dict(half=30, edge=0.1, k=0.5), ST.twap_ride: dict(n=12, k=0.5),
            ST.implied_move: dict(k=0.45),
            ST.trendline_break: dict(n=60, k=0.5), ST.rising_channel: dict(n=48, rise=1.0, k=0.5),
            ST.range_burst: dict(half=6, over=1.25, k=0.5), ST.irreversible: dict(n=60, edge=0.2, k=0.5),
            ST.rsi_pca: dict(train=504, q=0.8, pcs=3, k=0.5), ST.carver_breakout: dict(f_in=12.0, k=0.5),
            ST.carver_trend: dict(f_in=10.0, k=0.5), ST.carver_accel: dict(fast=16, a_in=1.5, k=0.5), ST.waddah: dict(sens=150.0, k=0.5),
            ST.damiani: dict(thr=1.4, k=0.5), ST.market_state: dict(n=20, thr=9.0, run=3, k=0.5),
            ST.precision_trend: dict(slow=250, fast=40, t_in=2.0, k=0.5), ST.gap_momentum: dict(n=40, sig=20, k=0.8),
            ST.patient_noise: dict(k=1.0, span=100, bars=4), ST.minute_break: dict(look=5, sma=20, body=0.0003, k=0.5),
            ST.low_entropy: dict(n=60, low=1.12, lean=0.1, k=0.5),
            ST.kama_slope: dict(n=10, look=6, s_in=0.25, k=0.5), ST.visibility: dict(n=120, need=6, k=0.5),
            ST.straddle_momentum: dict(n=10, x_in=0.1, k=0.5), ST.gamma_rent: dict(n=60, pays=1.5, k=0.5),
            ST.breakeven_pace: dict(need=3.0, k=0.5), ST.levy_area: dict(n=60, a_in=0.1, k=0.5),
            ST.persistence: dict(ratio=1.0, p=2.0, k=0.5), ST.bayes_change: dict(every=120.0, prior=0.02, m_in=0.06, k=0.5),
            ST.spectrum: dict(n=60, L=20, comps=2, ahead=6, f_in=0.5, k=0.5), ST.last_zero: dict(p_in=0.2, k=0.5),
            ST.bulk_flow: dict(n=60, edge=0.1, k=0.5),
            ST.conformal: dict(w=390, edge=0.25, k=0.5), ST.l1_trend: dict(lam=8.0, m_in=0.1, k=0.5),
            ST.drift_burst: dict(mean=30, var=150, t_in=0.75, k=0.5), ST.intrinsic_time: dict(small=0.08, edge=0.6, k=0.5),
            ST.fair_gaps: dict(edge=1.0, k=0.5), ST.wavelet: dict(n=60, ratio=1.0, k=0.5), ST.digital: dict(p_in=0.9, k=0.5),
            ST.reservoir: dict(size=80, leak=0.3, lam=1.0, train=24, f_in=0.05, k=0.5), ST.functional: dict(comps=3, train=504, f_in=0.02, k=0.5),
            ST.rebalance: dict(x_in=0.6, k=0.5), ST.one_touch: dict(p_in=0.8, k=0.5), ST.long_memory: dict(order=0.4, n=390, t_in=1.1, k=0.5),
            ST.random_walk_index: dict(n=64, x_in=1.6, k=0.5), ST.day_body: dict(share=0.7, k=0.5), ST.fluctuation: dict(n=240, h_in=0.55, k=0.5),
            ST.td_setup: dict(back=4, need=5, k=0.5), ST.kernel_line: dict(h=8, alpha=8.0, s_in=0.15, k=0.5),
            ST.variance_clock: dict(share=0.15, t_in=1.0, k=0.5), ST.drift_process: dict(n=90, ahead=30, t_in=0.1, k=0.5)}
PRICES = ("model", "real_calls", "real_calls_and_puts")
CHECKS = ("nudged", "walk_forward", "shuffle_trades", "shuffle_days", "dsr_luck", "dsr_scorecard")
SHORT = 9  # of the 12 one-run checks (the last four, at three price levels)


def base_of(m):
    return m.params.get("of") or m.params.get("base", m.fn)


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
    if old is None:
        old = inspect.signature(base_of(m)).parameters[name].default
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
    if b in (ST.internal_bar_strength, ST.streak):  # one look a day
        name, old = "at", "10:00"
        if end == "end":
            return None
    elif b is ST.zscore_momentum:
        name, old = ("first", "10:00") if end == "start" else ("last", "15:00")
    elif b is ST.reverse_general:
        name, old, minutes = ("morning", "10:00", minutes) if end == "start" else ("last", m.params.get("last", "15:00"), minutes * 4)
    else:
        return variant(m, {end: minutes})
    return replace(m, params=dict(m.params, **{name: _hhmm(m.params.get(name, old), minutes)}))


def nudges(s) -> list[tuple[str, object]]:
    """Every setting of a strategy moved down and up on its own: (what moved, the strategy with it moved)."""
    out, plays = [], s.members or (s,)

    def add(label, which, change):
        for sign in (-1, 1):
            new = tuple(change(m, sign) if which(m) else m for m in plays)
            if all(m is not None for m in new) and new != plays:
                out.append((f"{label} {'down' if sign < 0 else 'up'}", replace(s, members=new) if s.members else new[0]))
    sold = lambda m: m.spec.sell
    add("VXN look-back 20%", lambda m: True, lambda m, x: _look_back(m, 1 + 0.2 * x))
    add("sold options: strike 0.25 moves", sold, lambda m, x: variant(m, dict(off=0.25 * x)))
    add("sold options: buy-back 20%", sold, lambda m, x: replace(m, spec=replace(m.spec, stop=round(m.spec.stop * (1 + 0.2 * x), 3))))
    add("sold options: time 15 minutes", sold, lambda m, x: variant(m, dict(start=15 * x)))
    for b in (m for m in plays if not m.spec.sell):
        this, name = (lambda m, b=b: m is b), NAMES.get(base_of(b), base_of(b).__name__)
        if sum(base_of(m) is base_of(b) for m in plays if not m.spec.sell) > 1:  # the same rule twice: say which one moved
            name += f" from {b.spec.window_start}" + (" on the checklist" if any(c == "checks" for c, _ in (b.params.get("calls") or ())) else "")
        add(f"{name}: strike 0.25 moves", this, lambda m, x: variant(m, dict(off=0.25 * x)))
        add(f"{name}: exit 25 minutes", this, lambda m, x: variant(m, dict(xshift=25 * x)))
        add(f"{name}: first entry", this, lambda m, x: _clock(m, "start", 15 * x))
        add(f"{name}: last signal", this, lambda m, x: _clock(m, "end", 15 * x))
        for n, step in NUMBERS.get(base_of(b), {}).items():
            add(f"{name}: {n}", this, lambda m, x, n=n, step=step: _number(m, n, step, x)[0])
        for g, label in (("day", "calls only on up days"), ("vr", "variance ratio"), ("chop", "Choppiness Index"), ("flow", "move since the prior close")):
            if any(c[0] == g for c in (b.params.get("calls") or ())):
                add(f"{name}: {label}", this, lambda m, x, g=g: replace(m, params=dict(m.params, **{side: tuple(
                    (c, round(a * (1 + 0.2 * x), 3)) if c == g else (c, a) for c, a in m.params.get(side, ()))
                    for side in ("calls", "puts")})))
        if any(c == "checks" for c, _ in (b.params.get("calls") or ())):  # its four numbers, one at a time
            for j, label in enumerate(("how many", "Choppiness Index", "trend sessions", "realised variance")):
                step = lambda a, x, j=j: tuple((v + x if j == 0 else round(v * (1 + 0.2 * x), 3) if j != 2 else round(v * (1 + 0.2 * x)))
                                               if i == j else v for i, v in enumerate(a))
                add(f"{name}: checklist, {label}", this, lambda m, x, step=step: replace(m, params=dict(m.params, **{side: tuple(
                    (c, step(a, x)) if c == "checks" else (c, a) for c, a in m.params[side]) for side in ("calls", "puts")})))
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


def resold(trades: list[dict], at) -> np.ndarray:
    """R of the same bought options, each sold at the open of the first minute from at(trade) on, costs paid as in engine._pnl.
    shortcut: prices at Spec's default smile and iv_mult, as every ranked strategy trades; pass the spec in if one differs."""
    d, model, out = E.load(), E._constants(), []
    level = E.atm_m(570 + np.arange(391))
    for t in trades:
        i, (cps, Ks) = t["day"], zip(*t["legs"])
        q, vols = np.searchsorted(d["t1"], at(t)), d["vol"][i] * level * E.rv_factor(d["rv_q"][i], np.arange(391))
        V = E._value(float(d["o1"][q]), int(d["t1"][q]), int(d["day0"][i]), np.array(cps), np.array(Ks), d["tau"], vols, 1.0,
                     float(d["O"][i]), model)
        out.append(E._pnl(V, t["value"], t["risk"] - t["value"], t["risk"], False))  # a bought option risks its price and one cost
    return np.array(out)


def _base(a) -> dict:
    """Tests 3 and 4 and the unseen sessions, for one strategy at one set of prices."""
    key, const, sr_all, trials, every_run = a
    s, last = BY[key], str(E.load()["days"][-1].date())
    with model(**const):
        res = E.run(s, start=FULL[0], end=FULL[1], keep_paths=False)
        new = E.run(s, start=FULL[1], end=last, keep_paths=False)["trades"]
        weeks = E.run(s, start=UNSEEN_WEEKS[0], end=UNSEEN_WEEKS[1], keep_paths=False)["trades"]
        held = resold(res["trades"], lambda t: t["entry_t"] + HOLD)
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
                unseen=dict(to=last, trades=len(new), r_slot=round(sum(t["r"] for t in new) / n, 2)),
                unseen_weeks=dict(window=list(UNSEEN_WEEKS), trades=len(weeks), r_slot=round(sum(t["r"] for t in weeks) / n, 2)),
                hold=dict(minutes=HOLD, r_slot=round(float(held.sum()) / n, 2), win_rate=round(float((held > 0).mean()), 3)))


def one_run_checks(row: dict) -> list[bool]:
    return [row["shuffle_trades"]["past"] <= 0.05, row["shuffle_days"]["past"] <= 0.05, row["dsr_luck"] >= 0.95,
            row["dsr_scorecard"] >= 0.95]


def main(also: list[str] = (), rest: bool = False) -> None:
    _spread()
    card, trials = json.loads(CARD.read_text()), json.loads(RESULTS.read_text())["meta"]["trials"]
    scored = [s.key for s in ST.STRATEGIES if s.only_buys]
    fits = [realcheck.opra_fit(), realcheck.put_fit()]
    prices = dict(zip(PRICES, ({}, *(dict(PRICE_FIT=(f["taus"], f["zs"], f["ratios"])) for f in fits))))
    one_year = np.array(json.loads((E.ROOT / "results" / "verify.json").read_text())["sr_all"])
    every_run = trials + 243 * len(card["strategies"])  # every neighbour the scorecard ran, counted as a try too
    workers = max(1, min(18, (os.cpu_count() or 8) - 4))
    with Pool(workers, initializer=_spread) as pool:
        rows = {}
        for p, const in prices.items():
            same = np.array(pool.map(_sharpe, [(s, const) for s in ST.STRATEGIES], chunksize=2))
            sr_all = dict(one_year=one_year, same_window=same)
            rows[p] = dict(zip(scored, pool.map(_base, [(k, const, sr_all, trials, every_run) for k in scored], chunksize=1)))
        first = {k: sum(sum(one_run_checks(rows[p][k])) for p in PRICES) for k in scored}
        keys = [k for k in scored if (first[k] >= SHORT) != rest or k in also]
        print(f"{len(scored)} strategies only buy; {len(keys)} go on to the nudges and the walk-forward:", " ".join(keys), flush=True)
        moved = {k: nudges(BY[k]) for k in keys}
        plan = [(k, label, s, p) for k in keys for label, s in moved[k] for p in PRICES]  # a worker keeps a signal for all three prices
        nets = pool.map(_net, [(s, prices[p]) for _, _, s, p in plan], chunksize=6)
    grids = {p: real_grids(keys, const) for p, const in prices.items()}
    out = {k: dict(name=BY[k].name, slots=slots(BY[k]), prices={}) for k in keys}
    for p in PRICES:
        for k in keys:
            row, mine = rows[p][k], [(label, round(v, 2)) for (kk, label, _, q), v in zip(plan, nets) if (kk, q) == (k, p)]
            won, low = sum(v > 0 for _, v in mine), min(mine, key=lambda x: x[1])
            row["nudged"] = dict(n=len(mine), profitable=won, lowest=low[1], lowest_setting=low[0], each=mine)
            row["walk_forward"] = walk_forward(grids[p][k])
            row["checks"] = dict(zip(CHECKS, [won >= 7 / 8 * len(mine), row["walk_forward"]["passed"], *one_run_checks(row)]))
            row["video"] = [row["checks"][c] for c in ("nudged", "walk_forward", "shuffle_trades", "dsr_luck")]
            out[k]["prices"][p] = row
            print(f"{p:20s} {k} {row['net_r_slot']:+7.1f}R SR {row['sharpe']:5.2f} | nudged {won}/{len(mine)} low {low[1]:+.0f} "
                  f"({low[0]}) | WFE {row['walk_forward']['efficiency']:.0%} | past 15%: trades {row['shuffle_trades']['past']:.1%} "
                  f"days {row['shuffle_days']['past']:.1%} | DSR luck {row['dsr_luck']} every run {row['dsr_luck_every_run']} same "
                  f"window {row['dsr_same_window']} scorecard {row['dsr_scorecard']} | {sum(row['checks'].values())}/6 | unseen "
                  f"{row['unseen']['r_slot']:+.1f}R in {row['unseen']['trades']}", flush=True)
    for k, o in out.items():
        quotes = o["prices"]["real_calls_and_puts"]
        o["unseen_weeks_passed"], o["hold_passed"] = quotes["unseen_weeks"]["r_slot"] > 0, quotes["hold"]["r_slot"] > 0
        o["passes"] = sum(sum(o["prices"][p]["checks"].values()) for p in PRICES) + o["unseen_weeks_passed"] + o["hold_passed"]
    ranking = sorted(keys, key=lambda k: (-out[k]["passes"], -out[k]["prices"]["real_calls_and_puts"]["net_r_slot"]))
    if rest:
        REST.write_text(json.dumps({k: [int(out[k]["passes"]), float(out[k]["prices"]["real_calls_and_puts"]["net_r_slot"])] for k in ranking}, indent=1))
        return
    top10 = [k for k in ranking if out[k]["unseen_weeks_passed"]][:10]
    print("ranking:", ", ".join(f"{k} {out[k]['passes']}/{TOTAL_CHECKS}" for k in ranking))
    print(f"top10 ({' to '.join(UNSEEN_WEEKS)} > 0):", ", ".join(f"{k} {out[k]['passes']}/{TOTAL_CHECKS}" for k in top10))
    OUT.write_text(json.dumps(dict(window=FULL, unseen_weeks=list(UNSEEN_WEEKS), hold=HOLD, total_checks=TOTAL_CHECKS,
                                   trials=trials, every_run=every_run, limit_pct=LIMIT_PCT, risk_pct=RISK_PCT,
                                   shuffles=SHUFFLES, checks=CHECKS, ranking=ranking, top10=top10,
                                   first_checks=first, strategies=out),
                              indent=1, default=lambda x: x.item()))


if __name__ == "__main__":
    main([k for k in sys.argv[1:] if k != "--rest"], "--rest" in sys.argv)
