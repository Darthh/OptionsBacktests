# OptionsBacktests

**Can simple rules make money trading same-day (0DTE) QQQ options?** This repository tests 392 strategies minute by minute from January 2020 to November 2026. The ranking compares buy-only strategies by checks passed (20 total, including positive R over the latest two weeks and when every option is sold after 10 minutes), then by cumulative R per slot.

![Cumulative R per slot for N356, N369 and N370 under the model, call fit and call and put fit.](docs/assets/top3-equity.png)

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-22c3ab" alt="MIT license"></a>
  <img src="https://img.shields.io/badge/Python-%3E%3D3.10-333333" alt="Python 3.10 or newer">
  <img src="https://img.shields.io/badge/options-modelled%2C_calls_checked_on_real_quotes-22c3ab" alt="Option prices modelled, calls checked on real quotes">
  <img src="https://img.shields.io/badge/put_prices-unverified-dca94c" alt="Put prices unverified">
  <img src="https://img.shields.io/badge/status-research_only-dca94c" alt="Research only">
</p>

- **19th check (latest two weeks, Dec 14–25, 2026):** positive R per slot over eight full sessions (the Dec 24 early close and the Dec 25 holiday are not traded). A strategy that fails it cannot enter the top 10. 139 of the 143 fully checked buy-only strategies pass.
- **20th check (10-minute hold):** the same calls and puts, each sold 10 minutes after it was bought, still make money after costs from January 2020 to November 2026. 59 of 143 pass, most of them barely.
- **The leaders:** 56 strategies pass `17/20`, led by **N356 (`+384.12R`)** from round 27, **N369 (`+375.08R`)** and **N370 (`+368.52R`)** from round 28, then **N381 (`+366.71R`)** and **N382 (`+364.68R`)** from round 29. N383, N384, N385 and N386 are in the top 10 too.
- **Round 29** (`N381`–`N392`) starts from one idea: leveraged funds such as TQQQ must trade with the day's move, measured from yesterday's close, before today's close. That move is a signal in all twelve and a gate on most of their later entries. Nine more new signals stand beside it, from the Random Walk Index to a Gaussian process. All twelve score `15/18` on data to November 2026 (828 of 828 nudges profitable at each price level, walk-forward 54% to 69%). They were committed before December 2026 was looked at, and all twelve then passed both newest checks (`17/20`).
- **Round 28** (`N369`–`N380`) adds nine signals this repository had not used: a conformal test martingale, an L1 trend filter, the drift burst statistic, directional-change clocks, fair value gaps, a functional forecast, wavelets, a digital option's odds and an echo state network. All twelve score `15/18` on data to November 2026 (656 of 656 nudges profitable at each price level, walk-forward 60% to 81%). They were committed before December 2026 was looked at, and all twelve then passed both newest checks (`17/20`). As in rounds 26 and 27, the same rules with no signal earn as much with deeper drawdowns.
- **Round 27** (`N356`–`N368`) adds nine signals this repository had not used. Three read the option instead of QQQ's chart (whether straddles have been paying, whether QQQ moves more than the option charges for, whether the pace covers its time value); six read the shape of the path. All thirteen score `15/18` on data to November 2026 (706 of 706 nudges profitable at each price level, walk-forward 64% to 74%). They were committed before December 2026 was looked at. Eleven pass both newest checks; **N356** is #1 and N357 #9. As in round 26, the same rules with no signal earn as much with deeper drawdowns.
- **Round 26** (`N336`–`N355`) rebuilds 18 signals from public trading repositories. All twenty score `15/18` on data to November 2026 (1,186 of 1,186 nudges profitable at each price level, walk-forward 50.9% to 66.1%). They were committed before December 2026 was looked at; four passed Dec 21–25, and N342 and N343 led under the 19 checks of the time. On 20 checks the best are **N341** (#32) and N349 (#42). The same rules with no signal at all earn about as much, with deeper drawdowns.
- **Round 25** (`N326`–`N335`) uses 11 new signals taken from trend statistics and signal processing. All ten score `15/18` on data to November 2026 (594 of 594 nudges profitable at each price level, walk-forward 58.1% to 75.8%). They were committed before December 2026 was looked at; one, N332, passed Dec 21–25. On 20 checks the best are **N328** (**#18 overall**) and N329 (#30).
- **Round 24** (`N316`–`N325`) was screened blind to Dec 2026 using 10 new external quant/academic and microstructure signals (`m1_cmo`, `m1_frama`, `m1_hurst_trend`, `orb_noise`, `m1_gamma_late`, `m1_rv_break`, `m1_quadpower`, `prev_close_bp`, `m1_persist`, `woodie_break`). All 10 scored `15/18` (`586/586` nudges profitable, WFE `57.7%–77.4%`, `shuffle_days <= 4.3%`); **N324** and **N325** are #34 and #38 on 20 checks, **N321** set a new buy-only Sharpe record (`3.10`), and **N317** hit **`+371.61R`** (`16/20`, it fails the 10-minute hold).
- **Round 23** (`N306`–`N315`) was screened blind to Dec 2026 and added `m1_tsmom_z`, `m1_tripower`, `yz_break`, `m1_downside_ratio`, `m1_er_multi`, and `prior_range_mid_break`. The best on 20 checks is `N306` (#39).
- **Round 22** (`N296`–`N305`) reached `+346.86R` / SR `3.08` (`N296`), but all 10 missed Dec 21–25. On 20 checks the best is `N305` (#44).
- **The catalog** holds 392 strategies across 29 rounds. The deflated Sharpe test counts 4,324 trials.
- **[The ranking](#how-strategies-are-ranked) puts checks passed before R.** Six checks at three sets of option prices, the two-week check and the 10-minute hold make 20.
- **Only buying counts.** A ranked strategy buys calls and puts and then sells them, nothing else. The 75 strategies that sell an option to open are out of the ranking.
- **All 143 fully checked strategies pass every check except this repository's own strictest one, at every price level (`15/18` before the two newest checks).**
- **Long result lists show their top 10 (56 tie at `17/20`).** The full lists are in [`results/`](results), and every strategy's rules are in [`strategies.py`](strategies.py).

## Contents

- [How strategies are ranked](#how-strategies-are-ranked)
- [The top 3](#the-top-3)
- [The top 10](#the-top-10)
- [How they trade](#how-they-trade)
- [What it takes to run them](#what-it-takes-to-run-them)
- [The top 3 in detail](#the-top-3-in-detail)
- [The put prices](#the-put-prices)
- [The tests, and why](#the-tests-and-why)
- [Every check on the top 10](#every-check-on-the-top-10)
- [The quant scorecard](#the-quant-scorecard)
- [Round 12](#round-12)
- [Round 13: Qlib, RD-Agent, D-Tale and ArcticDB on the winners](#round-13-qlib-rd-agent-d-tale-and-arcticdb-on-the-winners)
- [Round 14: every slot working every day](#round-14-every-slot-working-every-day)
- [Round 15: checks passed before R](#round-15-checks-passed-before-r)
- [Round 16: option buying first](#round-16-option-buying-first)
- [Round 29: where leveraged funds must trade](#round-29-where-leveraged-funds-must-trade)
- [Round 28: bets, clocks and filters](#round-28-bets-clocks-and-filters)
- [Round 27: the option itself and the shape of the path](#round-27-the-option-itself-and-the-shape-of-the-path)
- [Round 26: signals from public repositories](#round-26-signals-from-public-repositories)
- [Round 25: trend tests from statistics](#round-25-trend-tests-from-statistics)
- [Round 24: external quant/repo signals and −0.25 ITM strikes](#round-24-external-quantrepo-signals-and-025-itm-strikes)
- [Round 23: selective multi-horizon, tripower and Yang-Zhang signals](#round-23-selective-multi-horizon-tripower-and-yang-zhang-signals)
- [Round 22: 1-minute microstructure, bipower, DeMark pivots and hold-to-exit](#round-22-1-minute-microstructure-bipower-demark-pivots-and-hold-to-exit)
- [Round 21, four signals, two slots](#round-21-four-signals-two-slots)
- [Round 20: other entries, held patiently](#round-20-other-entries-held-patiently)
- [Round 19: a checklist before buying](#round-19-a-checklist-before-buying)
- [Round 18: no z-score and no Camarilla](#round-18-no-z-score-and-no-camarilla)
- [Round 17: better buying](#round-17-better-buying)
- [Round 9: the highest R per slot](#round-9-the-highest-r-per-slot)
- [What round 9 changed](#what-round-9-changed)
- [All 11 survivors, January 2020 – November 2026](#all-11-survivors-january-2020--november-2026)
- [Round 9's top 3, exactly](#round-9s-top-3-exactly)
- [What it takes to run round 9's top 3](#what-it-takes-to-run-round-9s-top-3)
- [The verification suite](#the-verification-suite)
- [Round 9's results in detail](#round-9s-results-in-detail)
- [How a backtest runs](#how-a-backtest-runs)
- [The option model](#the-option-model)
- [Fills, costs and measurement](#fills-costs-and-measurement)
- [The first 160 strategies](#the-first-160-strategies)
- [How the survivors were found: rounds 1–8](#how-the-survivors-were-found-rounds-18)
- [What moved the results](#what-moved-the-results)
- [Dashboard and API](#dashboard-and-api)
- [Data](#data)
- [Repository map](#repository-map)
- [Getting started](#getting-started)
- [Commands](#commands)
- [Troubleshooting](#troubleshooting)
- [Limitations](#limitations)
- [Sources](#sources)
- [Contributing and license](#contributing-and-license)

## How strategies are ranked

1. **Only buy to open.** A strategy may buy calls and puts and sell them to close. The 75 historical strategies that sold options to open stay in the catalog and are excluded from the ranking.
2. **Count passes.** The ranking uses [six checks](#the-tests-and-why) at each of three price levels (18), plus two under the call and put fit. The **19th** is positive R per slot over the latest two weeks (**Dec 14–25, 2026**). The **20th** sells every option **10 minutes** after it was bought and asks for positive R over the whole period: same entries, strikes and costs, only the exit changes. The highest score to date is **17/20**. No buy-only strategy clears the stricter deflated Sharpe threshold.
3. **Top-10 gate.** Any strategy that fails the 19th check is excluded from the top 10 list (`top10` in [`results/recheck.json`](results/recheck.json)).
4. **Break ties with cumulative R per slot** under the call and put fit. One R is the premium paid for a trade including entry costs. A slot is room for one open position. Each new strategy's total R is divided by its slot count.

The **model** uses simulated option prices. Most QQQ minute bars are [scaled NAS100 prices](#data). The **call fit** adjusts them using same-day call quotes. The **call and put fit** also estimates put prices from [one-day puts at the close](#the-put-prices). All three simulate fills. The results measure risk units over the full period. Actual account returns depend on position sizing.

## The top 3

| January 2020 through November 2026 | **N356** | **N369** | **N370** |
| --- | --- | --- | --- |
| Morning signals from 10:00 ET | Path signature (`chop < 38.2`), checklist persistence | Conformal bets (`chop < 38.2`), checklist drift burst | Conformal bets (`chop < 38.2`), checklist intrinsic time |
| Afternoon signals from 13:00 ET | Bulk flow | L1 trend | L1 trend |
| Strike offset / slots | −0.25 ITM · 2 slots | −0.25 ITM · 2 slots | −0.25 ITM · 2 slots |
| **Checks passed** | **17/20** | **17/20** | **17/20** |
| **Latest two weeks, Dec 14–25, 2026 (call and put fit)** | **+1.07R** (13 trades) | **+0.40R** (12 trades) | **+0.65R** (13 trades) |
| **Every option sold after 10 minutes (call and put fit)** | **+5.57R** | **+4.90R** | **+4.89R** |
| R per slot, model | +359.15R | +351.38R | +344.79R |
| R per slot, call fit | +383.35R | +373.91R | +367.44R |
| **R per slot, call and put fit** | **+384.12R** | **+375.08R** | **+368.52R** |
| Sharpe ratio, model / call fit / call and put fit | 2.49 / 2.56 / 2.54 | 2.44 / 2.50 / 2.49 | 2.43 / 2.50 / 2.48 |
| Worst drawdown per slot, model | 13.68R | 14.54R | 13.41R |
| Trades and win rate, model | 2,312 · 46.1% | 2,188 · 45.7% | 2,157 · 45.8% |
| R per slot from 2023, call and put fit | +207.06R | +212.69R | +207.55R |

## The top 10

56 of the 143 fully checked buy-only strategies pass **17/20**: five of six checks at each price level, the two weeks of **Dec 14–25, 2026** and the 10-minute hold. The table shows the ten with the highest R. All ten had positive returns in every year including the partial 2026. Sharpe, walk-forward efficiency, drawdown frequencies and both new checks use the call and put fit; the number in brackets is how many trades the two weeks hold.

| Rank | Strategy | Checks | Model | Call fit | Call and put fit | Dec 14–25 | 10-minute hold | Sharpe | Walk-forward | Day shuffles past 15% |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | **N356** Path signature, checklist persistence and afternoon bulk flow (−0.25 ITM, 2 slots) | 17/20 | +359.15R | +383.35R | +384.12R | +1.07R (13) | +5.57R | 2.54 | 72.5% | 4.10% |
| 2 | **N369** Conformal bets, checklist drift burst and afternoon L1 trend (−0.25 ITM, 2 slots) | 17/20 | +351.38R | +373.91R | +375.08R | +0.40R (12) | +4.90R | 2.49 | 79.2% | 4.17% |
| 3 | **N370** Conformal bets, checklist intrinsic time and afternoon L1 trend (−0.25 ITM, 2 slots) | 17/20 | +344.79R | +367.44R | +368.52R | +0.65R (13) | +4.89R | 2.48 | 71.2% | 3.30% |
| 4 | **N381** Rebalancing flow, Random Walk Index, gated checklist fluctuation exponent and afternoon gated Gaussian process drift (−0.25 ITM, 2 slots) | 17/20 | +343.10R | +365.82R | +366.71R | +0.78R (14) | +2.67R | 2.79 | 58.8% | 3.01% |
| 5 | **N382** Rebalancing flow, kernel line, checklist day's body and afternoon gated Gaussian process drift (−0.25 ITM, 2 slots) | 17/20 | +340.77R | +363.57R | +364.68R | +0.12R (14) | +8.92R | 2.73 | 62.6% | 4.25% |
| 6 | **N383** Rebalancing flow, long memory, gated checklist fluctuation exponent and noon gated Random Walk Index (−0.25 ITM, 2 slots) | 17/20 | +341.59R | +363.25R | +364.16R | +1.39R (15) | +3.11R | 2.77 | 53.9% | 4.16% |
| 7 | **N384** Rebalancing flow, kernel line, gated checklist fluctuation exponent and afternoon rebalancing flow (−0.25 ITM, 2 slots) | 17/20 | +341.54R | +362.45R | +363.65R | +0.53R (13) | +0.24R | 2.83 | 66.4% | 2.53% |
| 8 | **N385** Rebalancing flow, variance clock, gated checklist fluctuation exponent and noon gated Random Walk Index (−0.25 ITM, 2 slots) | 17/20 | +342.24R | +362.92R | +363.62R | +1.65R (14) | +0.22R | 2.87 | 57.9% | 3.73% |
| 9 | **N357** Bayesian change point, checklist arcsine law and afternoon bulk flow (−0.25 ITM, 2 slots) | 17/20 | +339.41R | +362.94R | +363.41R | +0.64R (14) | +2.94R | 2.46 | 69.3% | 4.29% |
| 10 | **N386** Rebalancing flow, long memory, checklist fluctuation exponent and afternoon gated Gaussian process drift (−0.25 ITM, 2 slots) | 17/20 | +338.31R | +360.55R | +361.32R | +1.43R (15) | +3.98R | 2.77 | 59.0% | 4.11% |

The five with the highest R that fail one or both new checks, then the top five of 29 December, before the 10-minute hold counted (call and put fit). Only N318, N322, N358 and N365 fail the two weeks:

| Full rank | Strategy | Checks | Model | Call fit | Call and put fit | Dec 14–25 | 10-minute hold | Sharpe |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 57 | **N317** M1 Chande momentum, checklist M1 sign persistence, afternoon Hurst and Woodie pivots (−0.25 ITM) | 16/20 | +350.46R | +371.55R | +371.61R | +2.80R (13) | −11.50R | 2.82 |
| 143 | **N322** M1 Hurst persistence, checklist noise break, afternoon round strikes and noise break (−0.25 ITM) | 15/20 | +350.05R | +368.74R | +368.59R | −0.28R (15) | −1.67R | 2.63 |
| 58 | **N358** Persistence, checklist singular spectrum and afternoon bulk flow (−0.25 ITM) | 16/20 | +339.78R | +362.51R | +363.18R | −0.25R (13) | +0.18R | 2.72 |
| 59 | **N316** Prior-close M1 bipower, checklist M1 RV breakout, afternoon Hurst and M1 sign persistence (−0.25 ITM) | 16/20 | +340.46R | +361.13R | +361.62R | +1.28R (13) | −1.03R | 2.97 |
| 60 | **N327** Overnight break, regime filter, checklist explosive prices, afternoon implied move and change point (−0.25 ITM) | 16/20 | +334.28R | +354.86R | +355.43R | +1.72R (19) | −6.75R | 2.69 |
| 74 | **N342** Ehlers precision trend, checklist time irreversibility and afternoon Kaufman average (−0.25 ITM) | 16/20 | +315.22R | +336.05R | +336.87R | +2.13R (11) | −7.12R | 2.48 |
| 75 | **N343** One-minute break, checklist rising channel and afternoon time irreversibility (−0.25 ITM) | 16/20 | +313.67R | +336.06R | +336.21R | +2.95R (12) | −7.68R | 2.46 |
| 82 | **N332** Overnight break, checklist pain ratio, afternoon change point and records (−0.25 ITM) | 16/20 | +305.79R | +324.47R | +325.05R | +1.38R (10) | −3.83R | 2.69 |
| 84 | **N323** Four timeframes, checklist M1 sign persistence, afternoon round strikes and noise break (−0.25 ITM) | 16/20 | +306.41R | +323.73R | +323.01R | +2.14R (15) | −4.74R | 2.54 |
| 93 | **N350** Time irreversibility, checklist low entropy and afternoon Kaufman average (−0.25 ITM) | 16/20 | +292.16R | +312.76R | +313.37R | +2.80R (9) | −4.02R | 2.22 |

Returns are per slot. A higher return alone cannot displace a strategy that passes more checks, and failing the two weeks excludes a strategy from the top 10. See the [full ranking](results/recheck.json), and the [checks and R of the 174 strategies](results/recheck_rest.json) that pass fewer than 9 of the 12 first checks.

## How they trade

- **Buy to open, sell to close.** Buy a call when QQQ breaks out upwards and a put when it breaks down, from 10:00 to 15:00. Sell at 15:30. The top 10 target strikes a quarter of an expected move in the money, rounded to a dollar.
- **Each trade risks the premium and costs.** The simulation closes positions before expiration and assumes the closing order fills.
- **Slots are shared in the newest strategies.** Several rules compete for them, first come first served, so no more options are open than there are slots.
- **"In trends"** means the rule may only buy while the Choppiness Index of the last 14 candles is under 38.2, its usual line for a trending market (round 18).
- **"On the checklist"** means the rule may only buy while two or three of four things favour the trade (round 19): a trending market as above, an opening gap its way, yesterday's close on its side of the 20-session average, and a session no more volatile so far than VXN priced.
- **"Gated"** means the rule may only buy while QQQ's move since yesterday's close already points the trade's way by 0.3 of a daily standard deviation, so that leveraged funds will have to trade the same way before today's close (round 29).
- **Afternoon versions** of a rule only enter from 13:00, and **noon** ones from 12:00. Most breakouts earned 1.3 to 2.8 times as much a trade then as from 10:00 to 11:00.

| Rule | Buys when | Sells when |
| --- | --- | --- |
| Rebalancing flow | The move since yesterday's close is over 0.6 of a daily standard deviation, so leveraged funds must buy (sell, for puts) before today's close, and the price is half a noise area from the open the same way | At the exit time |
| Random Walk Index | The largest climb of the last 2 to 64 candles is over 1.6 times what a random walk covers in that time, and larger than the largest fall (the mirror for puts), half a noise area from the open the same way | At the exit time |
| Kernel line | A smooth average of past closes, popular on TradingView, climbs by over 0.15 average candle ranges a candle (falls for puts), half a noise area from the open the same way | At the exit time |
| Long memory | The price differenced 0.4 times, which lets old minutes fade slowly, is over 1.1 standard deviations up (down for puts), half a noise area from the open the same way | At the exit time |
| Variance clock | On a clock that runs faster when QQQ moves more, the last 0.15 of a day's variance carried the price over one standard deviation, and it is half a noise area from the open the same way | At the exit time |
| Gaussian process drift | A smooth drift fitted to the last 90 minutes, with its size and memory chosen by likelihood, is expected to go on for half an hour by over 0.1 of its uncertainty, half a noise area from the open the same way | At the exit time |
| One-touch odds | At the option's own volatility, the chance of a new high for the day before 15:30 (a low for puts) is over 80%, and the price is half a noise area from the open | At the exit time |
| DeMark setup | Five or more candles in a row closed above the close four candles earlier (below for puts), half a noise area from the open the same way | At the exit time |
| Fluctuation exponent | Detrended fluctuation analysis of the last four hours gives an exponent over 0.55, so moves go on for longer than a random walk's, and the price is half a noise area from the open | At the exit time |
| Day's body | The move since the open is over 70% of the day's range so far (WorldQuant's Alpha #101), half a noise area from the open the same way | At the exit time |
| Conformal bets | A bettor wagers that one-minute returns have shifted up against the 390 before them, using only their ranks, and another that they have shifted down. One is ahead by 0.25 in logs, and the price is half a noise area from the open the same way | At the exit time |
| L1 trend | The session's price is fitted with straight lines and as few bends as a penalty allows. The last line climbs by over 0.1 standard deviations a minute (falls for puts), half a noise area from the open the same way | At the exit time |
| Drift burst | The drift of about the last half hour, over the session's noise, passes 0.75, and the price is half a noise area from the open the same way | At the exit time |
| Intrinsic time | Eight clocks that tick when QQQ turns by 0.08 to 0.9 of a daily standard deviation point one way on average by over 0.6, and the price is half a noise area from the open the same way | At the exit time |
| Fair value gaps | Three candles whose first and third do not overlap leave a gap. The session's unfilled gaps one way, less those the other way, add up to over one average candle range, half a noise area from the open the same way | At the exit time |
| Functional forecast | The day's curve so far, described by the three main shapes of the last 504 sessions, forecasts a further move of over 0.02 daily deviations by 15:30, half a noise area from the open the same way | At the exit time |
| Wavelet trend | Over the last hour, slow waves of 16 and 32 minutes carry more energy than a random walk would give them next to the 2 to 8-minute ones, half a noise area from the open the same way | At the exit time |
| Digital odds | At the option's own volatility, the chance that QQQ closes on this side of its open is over 90%, and the price is half a noise area from the open | At the exit time |
| Echo state network | A small fixed random network reads the session's candles; its output, refitted each month on the last 24 months, predicts a further move of over 0.05 deviations by 15:30, half a noise area from the open the same way | At the exit time |
| Path signature | The area between the last 60 one-minute moves and their chord is over 0.1 standard deviations: the gain came late, so the move is speeding up. The price is half a noise area from the open the same way | At the exit time |
| Persistence | The move since the open is larger than the root sum of squares of every smaller swing since the open, and half a noise area from the open | At the exit time |
| Bayesian change point | Weighing every place the last change of drift could have been, the drift expected now is over 0.06 deviations a minute, and the price is half a noise area from the open the same way | At the exit time |
| Singular spectrum | The two strongest components of the last 60 candles, carried on for half an hour, rise by over half an average candle range (fall for puts), half a noise area from the open the same way | At the exit time |
| Arcsine law | QQQ last crossed its open so early that a random walk would have done so with a chance under 20%, and the price is half a noise area from the open | At the exit time |
| Bulk flow | Each minute's move, weighted by its range, is split into buying and selling; over the last hour one leads by 10%, and the price is half a noise area from the open the same way | At the exit time |
| Straddle momentum | Straddles bought at this time of day and sold at 15:30 made over 10% on average in the last 10 sessions, and the price is half a noise area from the open; the side is the day's | At the exit time |
| Gamma rent | QQQ's variance over the last hour is over 1.5 times what the option's volatility charges for it, and the price is half a noise area from the open; the side is the day's | At the exit time |
| Break-even pace | The day's move, carried on at its pace until 15:30, is over 3 times the option's time value, and the price is half a noise area from the open the same way | At the exit time |
| Camarilla | QQQ closes beyond yesterday's close ± 0.55 × yesterday's range | It closes back inside ± 0.275 × the range |
| Z-score momentum | Every 15 minutes the move since the open exceeds 0.6 standard deviations for that time of day and the variance ratio exceeds 1 | It is back through the opening price |
| Rolling forecast | A model refitted each month predicts a large move by 15:30 | The forecast changes sign |
| Dual Thrust | QQQ closes beyond the open ± 0.3 × the range of the last four sessions | It closes back through the open |
| R-Breaker | QQQ closes beyond yesterday's outer break lines | It closes back through yesterday's close |
| Stop-and-reverse | The first half hour's direction, then the other side if QQQ leaves its usual range against it | At that reversal |
| CUSUM | 5-minute moves in one direction add up to half a normal day's move | They add up to the same the other way |
| Signed jumps | Since the open, the squared 5-minute rises outweigh the squared falls by 35% of their sum, and the price is half a daily standard deviation up (the mirror for puts) | The balance changes sign |
| Consensus | Six of eight levels are broken the same way: yesterday's range, Camarilla, the overnight range, one daily standard deviation, Dual Thrust, the 15-minute opening range, a Keltner band and the Alpha158 vote | At most one is left |
| Overnight range | QQQ closes outside the range from 18:00 to 09:30 | It closes back through the middle of that range |
| Fresh variation | The signed-jump balance with recent candles counting most (a 30-minute half-life) passes 40%, and the price has moved over half a standard deviation for the elapsed session in that direction | It is back through the opening price |
| Acceptance | At least 85% of today's 5-minute closes are beyond both the open and yesterday's close, and the price has moved over half a standard deviation for the elapsed session in that direction | It closes back past the farther of the two |
| Meta-labelled rules | Z-score or Camarilla signals that a model expects to go on; it is refitted each month on how that rule's own signals did over the last two years | At the rule's own exit |
| Signed variation | Fresh variation without its standard deviation: the balance passes 40% and the price is half a noise area (the usual move since the open at that time of day) the same way | It is back through the opening price |
| Hawkes jumps | Unusually large 5-minute moves one way outnumber the other way by half of their sum, recent ones counting most, and the price is half a noise area the same way | It is back through the opening price |
| Crabel stretch | QQQ closes beyond the open by twice its usual smaller side: the 10-session average of the shorter distance from the open to the high or the low | It is back through the opening price |
| Value area | QQQ closes outside the prices that held 70% of yesterday's 5-minute closes | It closes back through their middle |
| Straight hour | The net move of the last 60 one-minute closes is over 0.3 of the path they took, and the price is that side of the open | It is back through the opening price |
| Noise-area break | QQQ closes past the farther of the open and yesterday's close by the usual move since the open at that time of day | It is back through the opening price |
| Round strikes | QQQ closes $0.50 past the next multiple of $5 above or below the open | It is back through the opening price |
| Range edge | The session is wider than usual for the time of day and QQQ closes in its outer 15% | It is back through the opening price |
| Four timeframes | Averages that stand for the 5, 15, 60 and 180-minute charts are in order and all moving one way | The price is back through the open |
| Donchian, held | QQQ closes beyond the high or low of the last 20 candles, on that side of the open | It is back through the opening price |
| Elder impulse, held | A 13-candle average and the MACD histogram both turn one way, on that side of the open | It is back through the opening price |
| Three-day fade | At 10:00, a call after three lower closes in a row, a put after three higher ones | At 15:30 |
| Gap and go | The session opened a fifth of yesterday's range or more away from the last close, and QQQ closes beyond the first 15 minutes the same way | Half of that gap is filled |
| Keltner | QQQ closes beyond its 30-candle average ± 2 average ranges | It closes back through the average |
| Trend scanning | The strongest fitted line of the last 12 to 78 candles is steep and agrees with the move since the open | The strongest line changes direction |
| Overnight break | QQQ closes outside the 18:00–09:30 range, on the side the session opened from yesterday's close | At the exit time |
| Pain ratio | The move since the open is over 1.5 times its worst pullback so far and half a noise area from the open | At the exit time |
| Change point | The drift since the likeliest change point of the last 20 to 240 minutes is over 2.2 deviations from none, and the price is half a noise area from the open the same way | At the exit time |
| Records | At least 8 more one-minute closes at a new session high than at a new low in the last hour (the mirror for puts), half a noise area from the open the same way | At the exit time |
| Ehlers precision trend | The gap between a 250 and a 40-candle high-pass filter is over 2 average candle ranges and still widening, and the price is half a noise area from the open the same way | At the exit time |
| Time irreversibility | The order patterns of the last 60 one-minute closes differ from the same hour played backwards by over 0.2, and the price is half a noise area from the open the way that hour went | At the exit time |
| Kaufman average | Kaufman's adaptive average rose over a quarter of an average candle range a candle for half an hour, half a noise area above the open (the mirror for puts) | At the exit time |
| One-minute break | Within five minutes, a one-minute close beyond the five minutes before it, then another candle its way beyond the 20-minute average, half a noise area from the open the same way | At the exit time |
| Rising channel | The lines fitted under and over the last 48 candles both climb by over one standard deviation (fall for puts), half a noise area from the open the same way | At the exit time |
| Low entropy | The ups and downs of the last 60 minutes repeat themselves (Lempel-Ziv complexity under 1.12) and lean one way by over 10%, half a noise area from the open the same way | At the exit time |
| Ehlers market state | A correlation phase angle turned by under 9 degrees a candle for three candles, half a noise area from the open the same way | At the exit time |
| Explosive prices | The strongest Dickey-Fuller statistic over the last 12 to 78 candles is above 0.4, a sign that moves are feeding on themselves, and the price is half a noise area from the open | At the exit time |
| Kendall trend | Of all pairs among the last 60 one-minute closes, the rising ones outnumber the falling ones by over 55% of the total, and the price is half a noise area from the open the same way | At the exit time |
| Trendline break | The last close to leave the channel fitted to the 60 candles before it left upwards (downwards for puts), and the price is half a noise area from the open the same way | At the exit time |
| Range burst | Recent candles are over 1.25 times their usual size for the time of day, and the price is half a noise area from the open the same way | At the exit time |
| M1 Chande momentum | Over the last 60 minutes, the one-minute rises outweigh the falls by 25% of their sum, and the price is half a noise area from the open the same way | At the exit time |
| M1 Ehlers FRAMA | The price is above a one-minute average that speeds up in trends, that average is rising, and the price is half a noise area from the open the same way | At the exit time |
| M1 RV breakout | The move since the open is over 1.2 standard deviations, measured from the last two hours of one-minute moves | At the exit time |
| M1 Hurst | Eight-minute moves of the last two hours are larger than independent one-minute moves would give (Hurst exponent above 0.54), and the price is 0.6 noise areas from the open the same way | At the exit time |
| ORB+noise | QQQ closes beyond the first half hour's range, 0.75 noise areas from the open the same way | At the exit time |
| M1 tripower, M1 quadpower | The energy of three (four) one-minute rises in a row outweighs that of falls by 35% of their sum, and the price is half a noise area from the open the same way | At the exit time |
| M1 vol burst | The last 15 minutes are over 1.25 times as volatile as the last two hours, and the price is half a noise area from the open the same way | At the exit time |
| Bar strength | At 10:00, a call if yesterday closed in the bottom fifth of its range, a put if in the top fifth | At 15:30 |

Exact rules and strikes for every strategy are in [`strategies.py`](strategies.py).

## What it takes to run them

The model runs each signal separately below, before the two-slot cap. The signals can compete for the same slot, so these counts exceed the portfolio totals.

| N356's signal | Trades | Won | Mean 1R per contract | Mean 1R in 2026 | Largest 1R | Mean premium |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Path signature in trends | 1014 | 45.4% | $146 | $253 | $779 | $145 |
| Persistence, 3 of 4 | 660 | 49.2% | $145 | $245 | $461 | $143 |
| Bulk flow from 13:00 | 998 | 44.6% | $96 | $157 | $365 | $94 |

## The top 3 in detail

### By year

| R per slot | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 to 30 Nov | Dec 14–25 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| N356, model | +53.6R | +36.2R | +77.2R | +64.9R | +70.2R | +36.2R | +20.9R | +1.01R |
| N356, call fit | +56.7R | +38.9R | +81.3R | +68.4R | +75.7R | +39.2R | +23.0R | +1.03R |
| N356, call and put fit | +56.8R | +38.8R | +81.5R | +68.6R | +76.3R | +39.0R | +23.2R | +1.07R |
| N369, model | +46.7R | +32.2R | +74.0R | +60.1R | +74.4R | +38.2R | +25.8R | +0.35R |
| N369, call fit | +49.4R | +34.8R | +78.0R | +63.0R | +79.9R | +41.1R | +27.8R | +0.36R |
| N369, call and put fit | +49.5R | +34.8R | +78.1R | +63.2R | +80.4R | +41.1R | +28.0R | +0.40R |
| N370, model | +44.3R | +30.5R | +76.6R | +61.6R | +74.2R | +35.6R | +22.1R | +0.59R |
| N370, call fit | +47.0R | +33.0R | +80.7R | +64.7R | +79.6R | +38.4R | +24.1R | +0.61R |
| N370, call and put fit | +47.1R | +33.0R | +80.8R | +64.9R | +80.2R | +38.3R | +24.2R | +0.65R |

### By period

| Period on the model | **N356** | **N369** | **N370** |
| --- | --- | --- | --- |
| 2020–2023 | +231.9R, PF 1.97, DD 10.6R, 1,344 trades | +213.0R, PF 1.90, DD 11.4R, 1,274 trades | +212.9R, PF 1.93, DD 11.5R, 1,251 trades |
| 2024–2025 | +106.4R, PF 1.78, DD 13.7R, 682 trades | +112.6R, PF 1.85, DD 14.5R, 650 trades | +109.8R, PF 1.84, DD 13.4R, 642 trades |
| 2026 to 30 Nov | +20.9R, PF 1.38, DD 13.0R, 286 trades | +25.8R, PF 1.55, DD 7.9R, 264 trades | +22.1R, PF 1.47, DD 9.1R, 264 trades |
| Jan 2020 – Nov 2026 | +359.1R, PF 1.83, DD 13.7R, 2,312 trades | +351.4R, PF 1.84, DD 14.5R, 2,188 trades | +344.8R, PF 1.85, DD 13.4R, 2,157 trades |

PF is profit factor. DD is the largest peak-to-trough loss per slot, marking open positions each minute.

### Robustness

| Model stress test, R per slot | **N356** | **N369** | **N370** |
| --- | --- | --- | --- |
| Base | +359.1R | +351.4R | +344.8R |
| $0.02 half spread, $0.65 fee | +327.4R | +323.3R | +316.7R |
| $0.05 half spread, $0.65 fee | +256.6R | +260.3R | +253.7R |
| Volatility 10% lower | +478.4R | +468.4R | +460.7R |
| Volatility 10% higher | +262.9R | +253.8R | +251.3R |
| Volatility 20% higher | +169.8R | +162.6R | +161.8R |
| One-day put wing, c = 0.06 | +360.2R | +353.1R | +346.4R |
| Flat smile | +360.7R | +353.8R | +347.1R |
| Exit by 15:00 | +234.6R | +251.4R | +246.2R |

All three remained profitable in every stress test above, and in every single year of each. All 243 settings of the grid were positive in every year for all three. The ranking also varies each signal’s own parameters separately.

### Walk-forward

For each year, select the highest-return setting over the prior three years and trade it for one year. The table shows average training R per slot per year → next-year R per slot under the call and put fit.

| Year | **N356** | **N369** | **N370** |
| --- | --- | --- | --- |
| 2023 | +84.5R → +72.3R | +74.1R → +75.6R | +73.3R → +78.1R |
| 2024 | +79.7R → +66.5R | +76.5R → +76.9R | +77.7R → +74.3R |
| 2025 | +90.3R → +57.9R | +90.3R → +53.1R | +89.5R → +40.9R |
| 2026 | +72.8R → +35.6R | +73.8R → +38.5R | +70.1R → +23.1R |
| **Efficiency** | 72.5% | 79.2% | 71.2% |

### Luck and fragility

| Model results | **N356** | **N369** | **N370** |
| --- | --- | --- | --- |
| Random directions at or above the strategy | 0 of 200 | 0 of 200 | 0 of 200 |
| Median of those random directions, R per slot | +134.2R | +139.6R | +134.3R |
| Weekly bootstrap, 95% interval per trade | +0.227R to +0.402R | +0.234R to +0.418R | +0.231R to +0.419R |
| R per slot without the best 5% of trades | +72.9R | +73.1R | +71.9R |
| Longest losing streak | 18 trades | 13 trades | 14 trades |
| Longest wait for a new high | 319 days | 210 days | 210 days |

### What could still sink them

- **Contract availability.** The backtest assumes a same-day contract every session. Cboe added [Monday and Wednesday QQQ expirations in 2021](https://cdn.cboe.com/resources/product_update/2021/Cboe-Exchanges-to-List-Monday-and-Wednesday-Expiring-Weekly-Options-on-QQQ.pdf) and announced [Tuesday and Thursday expirations in November 2022](https://cdn.cboe.com/resources/product_update/2022/Update-Cboe-Options-to-List-SPY-and-QQQ-Tuesday-and-Thursday-Expiring-Weekly-Options.pdf). The full-period ranking therefore includes hypothetical trades. The comparison from January 2023 uses the same model over 960 sessions after the rollout. Neither sample verifies individual contract listings or live fills.
- **Selection bias.** All 1,708 sessions through November 2026 were available during the search. The walk-forward test retunes parameters in historical order, but the choice of strategies still used the whole period.
- **The model's options are a little cheap.** Buying a call or a put by coin flip every session at 10:00, 11:00 or 13:00 makes +0.05R to +0.08R a trade under the call and put fit (12 seeds, 1,707 sessions), which real option buyers should not expect. At the strategies' own entries a coin flip keeps 42% (N356), 45% (N369) and 42% (N370) of their R. Only the rest comes from picking the direction. With volatility 20% higher, N369 makes +162.6R of its +351.4R on the model.
- **The signals are not where the money comes from.** Round 26 ran the shared rules with no signal at all: buy once QQQ is half a noise area from the open on a trending tape, hold to 15:30. That made +369.77R at the leaders' strike. The signals make the drawdowns smaller, not the return larger. Rounds 27 and 28 found the same: N356 without its lead signal makes +387.90R, and N369 without its own +375.47R ([round 28](#round-28-bets-clocks-and-filters)). In round 29 one of N381's four signals adds return, and with no signal for the rebalancing flow it would make +387.8R ([round 29](#round-29-where-leveraged-funds-must-trade)).
- **The order at the top means little.** N356 leads N369 by +9.0R; resampling weeks gives −29R to +47R (95% of cases).
- **The 19th check hardly filters.** It lets 139 of 143 through, mostly for one day: December 17 made +2.47R for each of the top three, more than the two weeks did. All of December 1–29 comes to +0.15R (N356, 25 trades), +0.62R (N369, 20) and +0.61R (N370, 22), close to nothing.
- **One day in 2024 carries weight too.** April 4, 2024 made +33.1R for each of the top three, the same two trades. Without it they stand at +351.1R, +342.0R and +335.5R.
- **The 20th check is close to a coin toss.** After 10 minutes N356 has made +5.57R per slot in seven years, or +0.005R a trade. Resampling its days gives −12R to +23R (90% of cases), above zero in 70%. For N369 it is 68% and for N370 69%. The money comes from holding for hours.
- **The shuffle check is close on the model.** With whole days shuffled, N356 falls past 15% in 4.70% of orders and N369 in 4.74%; the limit is 5%.
- **Slower returns.** From May 2025 through November 2026, the leaders earned +22.73R (N356), +34.81R (N369) and +29.35R (N370) per slot under the call and put fit. N356 once waited 319 days for a new high, N369 and N370 210.
- **Common exposure.** Daily returns among the top 10 correlate at 0.79 to 0.99 under the call and put fit, so ten names are close to one bet. Removing the best 5% of trades cuts most of the gains.

## The put prices

The real same-day quotes cover calls only, so "real call quotes" leaves far puts at about the model's price. [`realcheck.py`](realcheck.py) measures them from real bids and asks of one-day options at the close (382 sessions, 2024–2025):

| Expected moves from the price | 0.25 | 0.5 | 0.75 | 1 | 1.25 | 1.5 | 1.75 | 2 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Real one-day puts ÷ model | 0.98 | 0.98 | 0.91 | 0.79 | 0.63 | 0.54 | 0.52 | 0.55 |
| Real one-day calls ÷ model | 1.00 | 0.95 | 0.87 | 0.80 | 0.72 | 0.60 | 0.48 | 0.38 |
| Real same-day calls at 10:00 ÷ model | 0.94 | 0.89 | 0.83 | 0.69 | 0.63 | 0.47 | no quotes | no quotes |

- **The method works on calls.** One-day calls at the close land near the real same-day calls at 10:00, so its answer for puts deserves weight.
- **Bought options barely feel it.** The ranked strategies buy a quarter or half a move in the money, where real prices sit close to the model's. Their R at real call and put quotes is within 9% of the model's, and higher for all ten.
- **Sold options felt it badly.** Far puts really sold for 54% to 63% of the model's price. A calm-day short put makes +314R on the model and +41R at real put prices, and N171, the leader before round 14, falls from +320R to +33R a slot. The strategies that sold them are no longer ranked.
- **Real same-day put quotes are still missing.** They would settle what is left of the question.

## The tests, and why

The same six checks run at every price level (18), plus the latest two weeks (**Dec 14–25, 2026**) and the 10-minute hold, both under the call and put fit. These are the results under the call and put fit.

| Check | Pass condition | **N356** | **N369** | **N370** |
| --- | --- | --- | --- | --- |
| Nearby settings | At least 7 in 8 single-parameter changes earn positive R | 52 of 52 | 54 of 54 | 52 of 52 |
| Walk-forward | Next-year annualised returns reach 50% of training returns | 72.5% | 79.2% | 71.2% |
| Shuffled trades | At most 5% of 20,000 reshuffles exceed 15% drawdown | 0.03% | 0.03% | 0.03% |
| Shuffled days | Same limit, keeping trades on each day together | 4.10% | 4.17% | 3.30% |
| Deflated Sharpe against luck | Probability at least 0.95 against the expected best of 4,324 trials under the null | 1.000 | 1.000 | 1.000 |
| Deflated Sharpe against the catalog | Probability at least 0.95 using the spread of all 392 strategies’ 2024 Sharpe ratios | 0.001 (fail) | 0.001 (fail) | 0.001 (fail) |
| **Latest two weeks (19th check)** | Positive R per slot over Dec 14–25, 2026 (required for top 10) | **+1.07R (pass)** | **+0.40R (pass)** | **+0.65R (pass)** |
| **10-minute hold (20th check)** | Positive R per slot when every option is sold 10 minutes after it was bought | **+5.57R (pass)** | **+4.90R (pass)** | **+4.89R (pass)** |

The shuffle checks compound each trade’s return. With two slots, each option risks 0.5% of the simulated account (with three slots, 0.33%). The first three checks and the luck threshold come from kwaant’s [quant scorecard](#the-quant-scorecard). This repo adds the whole-day shuffle, the stricter Sharpe threshold, the two-week gate and the 10-minute hold. See [recheck.py](recheck.py) for the exact calculations.

## Every check on the top 10

All 317 buy-only strategies received four initial checks at each price level. The 143 that passed at least 9 of 12 qualified for the full tests. Of those 143, **139** earned positive R per slot over Dec 14–25, 2026, **59** make money when every option is sold after 10 minutes, and **56** reach `17/20`. For reproducibility, the [results file](results/recheck.json) records every qualifying strategy’s parameter changes, walk-forward years, both shuffle distributions’ 95th percentiles, and the results of both new checks.

**Model**

| Strategy | R per slot | Profitable changes | Walk-forward | Shuffled trades past 15% | Shuffled days past 15% | Sharpe probability, luck / catalog | Passed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **N356** | +359.15R | 52 of 52 | 71.8% | 0.03% | 4.70% | 1.000 / 0.000 | 5/6 |
| **N369** | +351.38R | 54 of 54 | 78.6% | 0.03% | 4.74% | 1.000 / 0.000 | 5/6 |
| **N370** | +344.79R | 52 of 52 | 74.5% | 0.03% | 3.84% | 1.000 / 0.000 | 5/6 |
| **N381** | +343.10R | 72 of 72 | 57.4% | 0.03% | 3.52% | 1.000 / 0.002 | 5/6 |
| **N382** | +340.77R | 70 of 70 | 61.5% | 0.05% | 4.96% | 1.000 / 0.001 | 5/6 |
| **N383** | +341.59R | 72 of 72 | 59.4% | 0.03% | 4.66% | 1.000 / 0.002 | 5/6 |
| **N384** | +341.54R | 68 of 68 | 65.4% | 0.03% | 2.99% | 1.000 / 0.003 | 5/6 |
| **N385** | +342.24R | 70 of 70 | 59.0% | 0.03% | 4.19% | 1.000 / 0.006 | 5/6 |
| **N357** | +339.41R | 52 of 52 | 68.6% | 0.08% | 4.81% | 0.999 / 0.000 | 5/6 |
| **N386** | +338.31R | 72 of 72 | 57.8% | 0.01% | 4.73% | 1.000 / 0.002 | 5/6 |

**Call fit**

| Strategy | R per slot | Profitable changes | Walk-forward | Shuffled trades past 15% | Shuffled days past 15% | Sharpe probability, luck / catalog | Passed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **N356** | +383.35R | 52 of 52 | 72.6% | 0.02% | 3.86% | 1.000 / 0.001 | 5/6 |
| **N369** | +373.91R | 54 of 54 | 79.2% | 0.02% | 3.96% | 1.000 / 0.001 | 5/6 |
| **N370** | +367.44R | 52 of 52 | 71.1% | 0.01% | 3.08% | 1.000 / 0.001 | 5/6 |
| **N381** | +365.82R | 72 of 72 | 58.8% | 0.03% | 2.82% | 1.000 / 0.005 | 5/6 |
| **N382** | +363.57R | 70 of 70 | 61.2% | 0.03% | 4.05% | 1.000 / 0.003 | 5/6 |
| **N383** | +363.25R | 72 of 72 | 56.6% | 0.01% | 3.96% | 1.000 / 0.005 | 5/6 |
| **N384** | +362.45R | 68 of 68 | 66.4% | 0.02% | 2.42% | 1.000 / 0.008 | 5/6 |
| **N385** | +362.92R | 70 of 70 | 57.9% | 0.02% | 3.54% | 1.000 / 0.014 | 5/6 |
| **N357** | +362.94R | 52 of 52 | 69.4% | 0.07% | 3.94% | 1.000 / 0.001 | 5/6 |
| **N386** | +360.55R | 72 of 72 | 59.0% | 0.00% | 3.84% | 1.000 / 0.005 | 5/6 |

**Call and put fit (includes the 19th and 20th checks)**

| Strategy | R per slot | Profitable changes | Walk-forward | Shuffled trades past 15% | Shuffled days past 15% | Sharpe probability, luck / catalog | Dec 14–25 | 10-minute hold | Passed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **N356** | +384.12R | 52 of 52 | 72.5% | 0.03% | 4.10% | 1.000 / 0.001 | +1.07R (13) | +5.57R | 7/8 (17/20) |
| **N369** | +375.08R | 54 of 54 | 79.2% | 0.03% | 4.17% | 1.000 / 0.001 | +0.40R (12) | +4.90R | 7/8 (17/20) |
| **N370** | +368.52R | 52 of 52 | 71.2% | 0.03% | 3.30% | 1.000 / 0.001 | +0.65R (13) | +4.89R | 7/8 (17/20) |
| **N381** | +366.71R | 72 of 72 | 58.8% | 0.03% | 3.01% | 1.000 / 0.005 | +0.78R (14) | +2.67R | 7/8 (17/20) |
| **N382** | +364.68R | 70 of 70 | 62.6% | 0.03% | 4.25% | 1.000 / 0.003 | +0.12R (14) | +8.92R | 7/8 (17/20) |
| **N383** | +364.16R | 72 of 72 | 53.9% | 0.02% | 4.16% | 1.000 / 0.004 | +1.39R (15) | +3.11R | 7/8 (17/20) |
| **N384** | +363.65R | 68 of 68 | 66.4% | 0.02% | 2.53% | 1.000 / 0.007 | +0.53R (13) | +0.24R | 7/8 (17/20) |
| **N385** | +363.62R | 70 of 70 | 57.9% | 0.03% | 3.73% | 1.000 / 0.013 | +1.65R (14) | +0.22R | 7/8 (17/20) |
| **N357** | +363.41R | 52 of 52 | 69.3% | 0.07% | 4.29% | 1.000 / 0.000 | +0.64R (14) | +2.94R | 7/8 (17/20) |
| **N386** | +361.32R | 72 of 72 | 59.0% | 0.00% | 4.11% | 1.000 / 0.004 | +1.43R (15) | +3.98R | 7/8 (17/20) |

- **Six later sessions.** The December 1–8, 2026 data was excluded from selection. Under the call and put fit, 17 of 47 fully checked strategies lost money, with returns ranging from −0.95R to +1.36R per slot. Six days cannot establish an edge.
- **Counting every grid row as another try** brings the total to 62,887. Under the call and put fit, all 10 of the top 10 still pass the luck threshold.

## The quant scorecard

[`scorecard.py`](scorecard.py) covers nine earlier entries and all 232 strategies from round 10 onward (241 in all), from January 2020 to November 2026, and writes [`results/scorecard.json`](results/scorecard.json). In detail:

| Test | Pass when |
| --- | --- |
| 1. Parameter sensitivity | The 8 settings next to the chosen one on its two main parameters: 7 or 8 of them make money. Keltner strategies: channel EMA ×0.8 / ×1 / ×1.2 × band −0.25 / 0 / +0.25 ATR. Strangles: strike −0.25 / 0 / +0.25 expected moves × buy-back stop −0.25 / 0 / +0.25 × the credit. Rounds 12–29 and mixes holding pivot, z-score or Alpha158 breakouts: strike × first entry −15 / 0 / +15 minutes, on every member. |
| 2. Walk-forward efficiency | Tune on 3 years (the best of the 243 neighbouring settings), trade the next, unseen year, for 2023–2026. R a year unseen ÷ R a year tuned is 50% or more. |
| 3. Monte Carlo reshuffle | The same trades in 20,000 random orders, at 1% of the account per option slot (so 1/3% an option when three can be open): at most 1 in 20 orders falls past a 15% drawdown (15R a slot). |
| 4. Deflated Sharpe ratio | At least 0.95, using the dispersion of all 392 strategies’ 2024 Sharpe ratios. The 4,324 trials include 20 original strategies, 3,939 logged variants and 365 strategies added after Round 2. The seven Round 2 picks are already in the logged variants. |

<p align="center">
  <img src="docs/assets/scorecard.png" alt="Sharpe ratios under the call fit for the ten highest-ranked buy-only strategies" width="900">
</p>

**Real quotes.** The model's option prices were checked against real 0DTE QQQ calls (the OPRA grid: 96 sessions, November 2025 to June 2026, 10:00 to 14:45). The model priced far-out calls too high early in the day: 1.5 expected moves out at 10:00, its bid was a median 1.7× the real *ask*.

`realcheck.opra_fit()` builds a table from those quotes: the median of the real mid ÷ the model's value, for each hour and each strike from at the money to 1.5 moves out. In real-quote mode (`engine.PRICE_FIT`), every option's time value is scaled by that table. That matches the real mid within ±5% in every hour and strike bucket, so a buyer pays about the real ask and a seller gets about the real bid.

Three limits:
- **Puts are unchecked.** The grid has calls only, so puts take the at-the-money ratio. [The put prices](#the-put-prices) shows why that matters.
- **One sample, every year.** The fit comes from seven months and is applied to every year from 2020.
- **Hours outside the grid are clamped.** Before 10:00 and after 14:45, the nearest hour's ratios are used.

### The top 10 by R: 2 of 4, on the model and at real quotes

The ten strategies with the most R per slot on the model outside the ones that pass: round 9's survivors and N212 (round 13, N149 with the Alpha158 vote).

| Strategy | R a slot (model) | Model: 1 · 2 · 3 · 4 | Model passed | Real quotes: R a slot | Real: 1. Sensitivity | 2. WFE | 3. Reshuffle past 15R (95th pct) | 4. DSR (Sharpe) | **Real quotes passed** |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| N149 One slot: three speeds, puts always, calls with the day | +519.4R | 8/8 · 63% · 100.0% · 0.000 | 2 of 4 | +567.9R | 8 of 8 | 66% | 100.0% (48.0R) | 0.000 (1.95) | 2 of 4 |
| N212 One slot: three speeds with the Alpha158 vote | +516.6R | 8/8 · 70% · 100.0% · 0.000 | 2 of 4 | +565.3R | 8 of 8 | 72% | 100.0% (48.4R) | 0.000 (1.94) | 2 of 4 |
| N142 Keltner EMA30: puts always, calls on clear up days | +513.5R | 8/8 · 60% · 100.0% · 0.000 | 2 of 4 | +558.4R | 8 of 8 | 76% | 100.0% (41.5R) | 0.000 (2.00) | 2 of 4 |
| N115 Keltner on EMA30 | +511.2R | 8/8 · 57% · 100.0% · 0.000 | 2 of 4 | +559.2R | 8 of 8 | 66% | 100.0% (48.0R) | 0.000 (1.89) | 2 of 4 |
| N145 Keltner EMA30: calls at 2.5 ATR, puts at 2 ATR | +510.1R | 8/8 · 70% · 100.0% · 0.000 | 2 of 4 | +553.5R | 8 of 8 | 70% | 100.0% (41.7R) | 0.000 (1.99) | 2 of 4 |
| N141 Keltner EMA30: puts always, calls with the day | +503.9R | 8/8 · 67% · 100.0% · 0.000 | 2 of 4 | +549.6R | 8 of 8 | 68% | 100.0% (45.8R) | 0.000 (1.94) | 2 of 4 |
| N146 Keltner EMA30: puts always, calls with the day and out of chop | +491.5R | 8/8 · 65% · 100.0% · 0.000 | 2 of 4 | +534.6R | 8 of 8 | 70% | 100.0% (45.4R) | 0.000 (1.90) | 2 of 4 |
| N148 One slot: three speeds, each with the day and out of chop | +466.5R | 8/8 · 77% · 100.0% · 0.000 | 2 of 4 | +508.3R | 8 of 8 | 68% | 100.0% (44.4R) | 0.000 (1.91) | 2 of 4 |
| N129 One slot: the three channel speeds, each with the day | +464.2R | 8/8 · 60% · 100.0% · 0.000 | 2 of 4 | +508.8R | 8 of 8 | 63% | 100.0% (47.7R) | 0.000 (1.86) | 2 of 4 |
| N126 Keltner on EMA30 with the day's direction | +451.0R | 8/8 · 60% · 100.0% · 0.000 | 2 of 4 | +493.3R | 8 of 8 | 62% | 100.0% (45.9R) | 0.000 (1.85) | 2 of 4 |

All ten pass the first two tests and fail the last two, on the model and at real prices alike (at real prices they make slightly more, because the model priced near-the-money calls about 6% dearer than the market):
- **The reshuffle fails on sizing, not edge.** Their worst 1 in 20 drawdowns are 41.5R to 48.4R a slot, so the 15% limit would hold at about 0.3% of the account a trade.
- **The deflated Sharpe fails.** Sharpe ratios of 1.85 to 2.00 are what the luckiest of 4,324 tries with no edge would show.

The round reports below show historical rankings and trial counts. Rounds 22–26 show the 19 checks of the time, with Dec 21–25 alone as the 19th; the tables above and rounds 27 to 29 show the current 20, with the ranks of rounds 27 and 28 as they stood then. The [current scorecard](results/scorecard.json) recalculates the deflated Sharpe probabilities with the enlarged catalog.

### Round 10: ten strategies built for the scorecard, on the model

The user's brief (16 December 2026): ten new strategies whose only goal is the four tests, with no kill line and no goal. 49 variants were scanned (Q401–Q449) and every one was logged to [`results/search.jsonl`](results/search.jsonl):

- **Keltner tweaks topped out near a 2.0 Sharpe.** That held through strikes, stops, filters and channel speeds.
- **Selling premium went further.** N18's calm-day short strangle moved against the breakouts (correlation −0.23). Moved further out with a tighter stop, it passed on the model at the time (365 tries); at round 20’s 1,174 tries none of the ten still does.
- **Nine of the ten are that strangle.** N168 runs N142 beside it.

| Strategy | R a slot (model) | Model: 1 · 2 · 3 · 4 | Model passed | Real quotes: R a slot | Real: 1. Sensitivity | 2. WFE | 3. Reshuffle past 15R (95th pct) | 4. DSR (Sharpe) | **Real quotes passed** |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| N161 Calm-day strangle 1.5 moves out, stop 1.5x | +322.6R | 8/8 · 114% · 0.2% · 0.689 | 3 of 4 | +203.0R | 7 of 8 | 138% | 4.7% (14.9R) | 0.001 (2.52) | 3 of 4 |
| N162 Calm-day strangle 1.5 moves out, stop 2x | +197.6R | 8/8 · 119% · 0.0% · 0.322 | 3 of 4 | +140.7R | 8 of 8 | 136% | 0.5% (11.5R) | 0.001 (2.49) | 3 of 4 |
| N163 Calm-day strangle 1.5 moves out, stop 1.75x | +249.6R | 8/8 · 122% · 0.1% · 0.569 | 3 of 4 | +181.8R | 8 of 8 | 116% | 0.6% (12.0R) | 0.009 (2.77) | 3 of 4 |
| N164 Calm-day strangle 1.25 moves out, stop 1.5x | +281.6R | 8/8 · 114% · 1.7% · 0.108 | 3 of 4 | +205.2R | 8 of 8 | 138% | 8.2% (16.1R) | 0.000 (2.42) | 2 of 4 |
| N165 Calm-VXN strangle 1.5 moves out, stop 1.5x, no band filter | +407.8R | 8/8 · 120% · 0.5% · 0.949 | 3 of 4 | +260.5R | 8 of 8 | 136% | 8.0% (15.9R) | 0.012 (2.84) | 2 of 4 |
| N166 Calm-day strangle 1.5 moves out, calm over 120 sessions | +309.6R | 8/8 · 99% · 0.2% · 0.576 | 3 of 4 | +197.8R | 7 of 8 | 111% | 5.0% (15.0R) | 0.001 (2.49) | 3 of 4 |
| N167 Calm-day strangles at 10:00 and 11:00 (two slots) | +293.5R | 8/8 · 145% · 0.0% · 0.950 | 3 of 4 | +175.6R | 8 of 8 | 162% | 0.0% (9.0R) | 0.003 (2.68) | 3 of 4 |
| N168 N142 and a calm-day strangle (two slots) | +418.0R | 8/8 · 97% · 4.5% · 0.034 | 3 of 4 | +380.7R | 8 of 8 | 75% | 14.8% (17.5R) | 0.001 (2.76) | 2 of 4 |
| N169 Calm-day strangle 1.75 moves out, stop 2x | +173.2R | 8/8 · 119% · 0.1% · 0.126 | 3 of 4 | +112.6R | 8 of 8 | 136% | 1.2% (12.5R) | 0.000 (2.09) | 3 of 4 |
| N170 Calm-day strangle 1.25 moves out, stop 1.75x | +218.3R | 8/8 · 122% · 0.4% · 0.080 | 3 of 4 | +140.5R | 8 of 8 | 116% | 6.0% (15.5R) | 0.000 (2.04) | 2 of 4 |

With calibrated prices, all ten fall below the deflated Sharpe threshold. Under a flat volatility smile every standalone strangle loses money. Wider spreads also eliminate most of the gains.

### Round 11: passing at real quotes

The user then asked to keep searching until a strategy passes at real quotes. Every variant was judged at those prices and logged:

- **15 strangle settings and mixes (Q450–Q464).** At real prices the best lone strangle is N165 (no band filter), with a Sharpe ratio of 2.84. That is not enough on its own.
- **20 lower-variance pieces and mixes (Q465–Q484).**
- **36 fixed mixes, scored offline (C…).** Each is no breakout or one of four, plus one or two strangles. Members that hold their own slots run independently, so a mix's trades are exactly its members' trades side by side.

Breakouts earn on days that run and strangles on days that don't. Two strangle times (10:00 and 10:30) plus one breakout family lifted the Sharpe ratio past 4 at real prices, and the extra slots cut each option's share of the risk. Five mixes were declared (N171–N175):

| Strategy | R a slot (model) | Model: 1 · 2 · 3 · 4 | Model passed | Real quotes: R a slot | Real: 1. Sensitivity | 2. WFE | 3. Reshuffle past 15R (95th pct) | 4. DSR (Sharpe) | **Real quotes passed** |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| N171 Camarilla breakouts and calm-day strangles at 10:00 and 10:30 (three slots) | +396.2R | 8/8 · 97% · 0.0% · 1.000 | **4 of 4** | +319.6R | 8 of 8 | 82% | 0.0% (8.4R) | 0.949 (4.27) | 3 of 4 |
| N172 Camarilla breakouts in the money and two strangles (three slots) | +283.5R | 8/8 · 103% · 0.0% · 1.000 | **4 of 4** | +222.9R | 8 of 8 | 90% | 0.0% (6.7R) | 0.873 (4.14) | 3 of 4 |
| N173 Z-score momentum in the money and two strangles (three slots) | +347.8R | 8/8 · 107% · 0.0% · 1.000 | **4 of 4** | +263.9R | 8 of 8 | 107% | 0.0% (7.4R) | 0.927 (4.24) | 3 of 4 |
| N174 Camarilla breakouts and a 10:30 strangle (two slots) | +390.4R | 8/8 · 81% · 0.4% · 0.892 | 3 of 4 | +349.1R | 8 of 8 | 63% | 1.7% (13.3R) | 0.318 (3.54) | 3 of 4 |
| N175 Calm-day strangles at 10:00 and 10:30 (two slots) | +397.5R | 8/8 · 121% · 0.0% · 0.998 | **4 of 4** | +259.9R | 8 of 8 | 134% | 0.0% (8.8R) | 0.136 (3.28) | 3 of 4 |

**N171, N172 and N173 passed all four tests in both pricing models when they were written.** At round 20’s 1,174 tries their deflated Sharpes at real quotes are 0.949, 0.873 and 0.927. N171 is Camarilla breakouts (round 3's N38) plus calm-VXN strangles at 10:00 and 10:30, three slots:
- **+319.6R a slot at real quotes** (+396.2R on the model).
- **Every year from 2020 to 2026 between +42R and +61R a slot** on the model.
- **A Sharpe ratio of 4.27 at real quotes**, and a worst 1 in 20 shuffled drawdown of 8.4R a slot.

What would sink them, from the verification suite (model prices, R a slot):
- **A flat smile is the weak spot.** N171 keeps +16.5R, N174 +106.0R, and N172 and N173 lose 29R and 37R. Real calls get *cheaper* further out, so this stress is harsher on calls than the market was. For puts nobody here has checked.
- **They survive wider spreads.** With $0.05 spreads and $0.65 fees (a fast market) they keep +30R to +84R; with $0.02, +183R to +269R.
- **The put wing matters.** With the put wing of one-day options at the close (c = 0.06), they keep +102R to +229R.
- **The edge is not one lucky direction.** None of 200 random-direction controls reached any of them.
- **N174 misses one test.** Its fitted walk-forward efficiency is 63% and, at round 20’s 1,174 tries, its deflated Sharpe is 0.318

**Execution risk.** The OPRA fit covers calls only, over seven months. Intraday bid and ask quotes for the puts, as well as achievable stop fills, remain unchecked.

The reshuffle drawdown is measured on closed trades in exit order. 2026 counts as 11/12 of a year in the walk-forward.

## Round 12

**Seven of 20 pass three tests under the OPRA fit. None pass four.** At 385 tries N194 alone passed all four on the original model. It combines a pullback trade with short strangles based on balanced pressure and clustered closes. With round 20’s 1,174 tries counted, its deflated Sharpe is 0.700 on the model and 0.001 under the OPRA fit, so it passes three on both. It also lost 31.67R per slot in the separate stress test with a $0.05 half spread and a $0.65 fee.

All 20 entries are kept in the results. The table shows cumulative R per slot from January 2020 through November 2026. The last column uses the original model with the higher costs above. The two scores count tests passed out of four.

**The top 10 of 20, by R a slot on the model.** Every result is in [`results/scorecard.json`](results/scorecard.json).

| ID | Rule or members | Slots | Model R | Score | OPRA fit R | Score | Higher costs R |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| N186 | Balanced pressure strangle | 1 | +265.50 | 3/4 | +176.20 | 3/4 | -28.69 |
| N187 | Clustered closes strangle | 1 | +233.73 | 3/4 | +125.16 | 2/4 | -81.67 |
| N189 | N177 + N183 | 1 | +217.42 | 2/4 | +137.10 | 2/4 | -62.40 |
| N184 | Falling range strangle | 1 | +207.51 | 3/4 | +150.51 | 3/4 | -35.61 |
| N188 | N176 + N182 | 1 | +196.72 | 2/4 | +147.55 | 2/4 | -18.41 |
| N183 | Two-way flow strangle | 1 | +181.17 | 3/4 | +92.08 | 2/4 | -69.42 |
| N194 | N180 + N186 + N187 | 3 | +176.61 | 3/4 | +112.35 | 3/4 | -31.67 |
| N191 | N184 + N185 | 2 | +174.39 | 3/4 | +112.03 | 3/4 | -49.17 |
| N192 | N176 + N184 + N187 | 3 | +163.17 | 3/4 | +111.16 | 3/4 | -33.06 |
| N182 | Centered range strangle | 1 | +148.46 | 3/4 | +89.72 | 2/4 | -36.52 |

### Rules and research

The [rules](strategies.py#L1949) use six completed five-minute bars and the preceding close at 10:30 or 11:00 New York time. A missing or incomplete bar cancels the entry. The short strangles also require the previous VXN close to fall below its preceding 60-session median.

- **N176–N181** buy a call or put half an expected move in the money and exit at 15:30.
- **N182–N187** sell a call and a put 1.5 expected moves out, with a stop at 1.5 times the credit and expiry at 16:00.
- **N188 and N189** each switch between mutually exclusive entries in one slot. **N190–N195** run their components independently.

The 243 settings vary the lookback (5, 6 or 7 bars), signal threshold (±0.10), strike (±0.25 expected moves), first entry (±15 minutes) and exit. The sensitivity test varies strike and first entry. The scorecard includes all 20 new trials. The verification archive retains each earlier round’s original trial count.

[Qlib Alpha158](https://github.com/microsoft/qlib/blob/v0.9.7/qlib/contrib/data/loader.py) supplied the price features. We stored versioned snapshots in [ArcticDB](https://github.com/man-group/ArcticDB) and used [D-Tale](https://github.com/man-group/dtale) to inspect 2019 feature distributions. [RD-Agent’s correlation routine](https://github.com/microsoft/RD-Agent/blob/484776c211e4fbbeef03e0ec00d6bbee7362a4f4/rdagent/scenarios/qlib/developer/factor_runner.py#L35-L44) checked overlap in the 12 entry calendars across 247 tradable sessions in 2019. N176 and N182 had an entry correlation of −0.37, and N177 and N183 had −0.47. The correlations measure how often the rules flag the same days.

The optional [research check](research_round12.py) reproduces those diagnostics and checks all 12 individual signals against Qlib. It ran offline with Python 3.11, pyqlib 0.9.7, ArcticDB 7.3.0, D-Tale 3.23.0 and the linked RD-Agent checkout on the Python path. Run `python research_round12.py` in that research environment. It writes snapshots under `data/round12`. The strategies and scorecard use the regular project dependencies.

## Round 13: Qlib, RD-Agent, D-Tale and ArcticDB on the winners

The user's brief (20 December 2026): 20 new strategies drawn from Microsoft's [Qlib](https://github.com/microsoft/qlib) and [RD-Agent](https://github.com/microsoft/RD-Agent) and Man Group's [ArcticDB](https://github.com/man-group/ArcticDB) and [D-Tale](https://github.com/man-group/dtale), some new on their own and some mixing new pieces with the winners. Round 12 was written at the same time by another agent with the same brief, so round 13 starts at N196.

**Three of the 20 passed all four tests at real quotes when they were written: N210, N211 and N214.** At round 20’s 1,174 tries N210 still does, and 8 pass all four on the model. N210 and N211 are near copies of earlier winners:
- **N210 is N171 and N211 is N173**, each with a vote of five Alpha158 factors as a filter on the breakout. The vote rarely disagrees with a breakout, so they correlate 0.99 and 1.0 day by day with their parents. RD-Agent's own rule drops a new factor that correlates 0.99 with a kept one; by it, both are duplicates.
- **N214 was the one new pass.** It swaps N171's Camarilla breakouts for Alpha158 range-position (RSV) breakouts half a move in the money, beside the same two strangles. Its deflated Sharpe at real quotes was 0.950, exactly on the line, and is 0.758 now.

The [rules](strategies.py#L2089), each with its idea and source, follow round 12's in `strategies.py`. What each repository gave:
- **Qlib.** The [Alpha158](https://github.com/microsoft/qlib/blob/main/qlib/contrib/data/loader.py) factor expressions (RSV, IMXD, CNTD, SUMD, KLEN, KSFT, RSQR, RESI) at its windows, on 5-minute candles with overnight history. Its `AverageEnsemble` (an equal-weight vote) and its rolling workflow: a ridge regression of the rest-of-session return on 16 features, refitted each month on the 252 sessions before it.
- **D-Tale.** Its outlier rule ([`calc_outlier_range`](https://github.com/man-group/dtale/blob/master/dtale/views.py): Tukey's fences, Q1 − 1.5 IQR and Q3 + 1.5 IQR), used as a breakout on the move since the open (N204) and to skip strangles on sessions whose gap or previous range is an outlier (N205).
- **RD-Agent.** Its factor loop: propose, code, test, keep what beats the best so far. Batch A (N196–N205) was written before any of it ran; batch B (N206–N215) after, from batch A's results at real quotes, mixing its best pieces with N171, N173 and N149.
- **ArcticDB.** No trading rule. [`snapshot.py`](snapshot.py) stores the 2,700,345 minute bars, 2,000 daily VXN rows and 75,282 OPRA quotes this round ran on in a versioned local library and pins them in the snapshot `round13`. [`results/snapshot.json`](results/snapshot.json) records each version and SHA-256 hash, so a later test can read back exactly these rows.

**The top 10 of 20, by R a slot on the model.** Every result is in [`results/scorecard.json`](results/scorecard.json).

| Strategy | R a slot (model) | Model: 1 · 2 · 3 · 4 | Model passed | Real quotes: R a slot | Real: 1. Sensitivity | 2. WFE | 3. Reshuffle past 15R (95th pct) | 4. DSR (Sharpe) | **Real quotes passed** |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| N212 One slot: three speeds with the Alpha158 vote | +516.6R | 8/8 · 70% · 100.0% · 0.000 | 2 of 4 | +565.3R | 8 of 8 | 72% | 100.0% (48.4R) | 0.000 (1.94) | 2 of 4 |
| **N210** Camarilla breakouts the Alpha158 vote agrees with, and two strangles (three slots) | +393.9R | 8/8 · 96% · 0.0% · 1.000 | **4 of 4** | +316.7R | 8 of 8 | 84% | 0.0% (8.2R) | 0.957 (4.30) | **4 of 4** |
| N205 Calm-VXN strangles at 10:00 and 10:30, outlier sessions skipped (two slots) | +383.2R | 8/8 · 122% · 0.0% · 0.996 | **4 of 4** | +248.9R | 8 of 8 | 135% | 0.0% (8.8R) | 0.088 (3.18) | 3 of 4 |
| N208 Alpha158 RSV breakouts and two calm-day strangles (three slots) | +377.5R | 8/8 · 94% · 0.0% · 0.998 | **4 of 4** | +301.9R | 8 of 8 | 93% | 0.2% (10.7R) | 0.411 (3.62) | 3 of 4 |
| N206 N171 plus the Qlib rolling model (four slots) | +364.9R | 8/8 · 87% · 0.0% · 0.992 | **4 of 4** | +318.9R | 8 of 8 | 62% | 0.0% (8.3R) | 0.588 (3.76) | 3 of 4 |
| N209 Qlib rolling model and two calm-day strangles (three slots) | +355.3R | 8/8 · 102% · 0.0% · 0.995 | **4 of 4** | +278.9R | 8 of 8 | 88% | 0.1% (9.8R) | 0.350 (3.56) | 3 of 4 |
| N215 Rolling model and RSV breakouts with two strangles (four slots) | +350.8R | 8/8 · 88% · 0.0% · 0.760 | 3 of 4 | +305.6R | 8 of 8 | 62% | 0.1% (9.8R) | 0.085 (3.27) | 3 of 4 |
| N211 Z-score momentum the vote agrees with, in the money, and two strangles (three slots) | +348.0R | 8/8 · 107% · 0.0% · 1.000 | **4 of 4** | +264.0R | 8 of 8 | 106% | 0.0% (7.4R) | 0.926 (4.24) | 3 of 4 |
| N213 The SOTA pool: Camarilla, z-score, rolling model and two strangles (five slots) | +341.6R | 8/8 · 85% · 0.0% · 0.938 | 3 of 4 | +309.4R | 8 of 8 | 67% | 0.0% (6.8R) | 0.447 (3.65) | 3 of 4 |
| N197 Alpha158 RSV: a close at the top of 60 candles | +337.3R | 8/8 · 36% · 100.0% · 0.000 | 1 of 4 | +385.9R | 8 of 8 | 48% | 100.0% (47.8R) | 0.000 (1.66) | 1 of 4 |

What batch A showed (real quotes, R a slot, January 2020 – November 2026):
- **Alpha158 factors trade like round 9's breakouts.** Alone they make +171R to +386R a slot with Sharpe ratios of 1.0 to 1.7, and every one loses 2026. They pass parameter sensitivity but fail the reshuffle and the deflated Sharpe.
- **The rolling model (N203) is the least like the old winners.** +316.7R a slot, Sharpe 1.58, correlation 0.44 with N149, but it loses 2021 and 2026.
- **Two ideas did not work.** The pullback to a straight line (N201) is about flat, and the Tukey breakout (N204) trades rarely and makes +16R.
- **D-Tale's outlier filter changed little.** N205's strangles track N175's at 0.98 and their Sharpe ratio is slightly lower (3.18 against 3.28).

What batch B showed: every mix is positive in every year at real quotes, with Sharpe ratios of 3.3 to 4.3. By RD-Agent's keep-the-best rule only N210 beats its parent, by 0.03 of Sharpe. Adding the rolling model to N171 or N173 (N206, N207) lowered the Sharpe ratio to 3.7–3.8 and the deflated Sharpe below 0.95. The vote did nothing for N149 (N212: 2 of 4, as before).

The same tests and limits as rounds 10–12 apply here: puts are priced by the model, the real-quote fit is seven months of calls, and every year from 2020 was seen while choosing batch B.

## Round 14: every slot working every day

The user's brief (21 December 2026): ten new strategies that pass all four tests on the model and at real quotes, with more R. 104 variants were logged (Q501–Q635). All ten declared strategies pass both:

| Strategy | Slots | R a slot, model | Real call quotes | Real call and put quotes | Losing years at put prices | Deflated Sharpe: model · real calls |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| **N216** Calm-day short puts, stormy-day Camarilla and z-score | 2 | +490.4R | +516.2R | +197.4R | 2023 (−0.4R) | 0.991 · 0.998 |
| **N217** Calm-day short puts, stormy-day Camarilla, rolling model and opening range | 3 | +487.5R | +514.1R | +199.8R | none | 0.988 · 0.997 |
| **N218** Calm-day short puts, stormy-day Camarilla and Keltner | 2 | +488.0R | +513.0R | +193.7R | 2023 (−0.1R) | 0.985 · 0.996 |
| **N219** Calm-day short puts, stormy-day Camarilla, z-score and rolling model | 3 | +483.3R | +508.8R | +193.6R | none | 0.996 · 0.999 |
| **N220** Calm-day short puts, stormy-day Camarilla and stop-and-reverse | 2 | +482.4R | +508.6R | +190.4R | none | 0.996 · 0.999 |
| **N221** Calm-day short puts, stormy-day Camarilla and rolling model | 2 | +471.0R | +494.2R | +175.0R | 2023 (−0.8R) | 0.999 · 1.000 |
| **N222** Calm-day short puts, stormy-day Camarilla, z-score and Keltner | 3 | +460.3R | +481.9R | +168.4R | none | 0.992 · 0.998 |
| **N223** Calm-day short puts, stormy-day Camarilla, z-score and rolling model in the money | 3 | +448.9R | +469.4R | +156.0R | none | 1.000 · 1.000 |
| **N224** Camarilla every day, calm-day short puts, stormy-day rolling model | 3 | +405.8R | +434.4R | +217.5R | none | 0.994 · 0.999 |
| **N225** Camarilla every day, calm-day short puts, stormy-day z-score | 3 | +384.3R | +409.6R | +194.8R | none | 0.996 · 0.999 |

What built them:
- **Idle slots.** The calm-day strangles of rounds 10–13 left their slots empty on stormy days (VXN at or above its 60-session median), which is when breakouts do best. Sharing the slots lifted R a slot from +320R (N171) to +516R at real call quotes.
- **Dropping the short call.** At real call quotes, selling the call 1.5 moves out lost money with every stop tried. Selling only the put earns more and holds up better at real put prices.
- **In-the-money breakouts.** An option half a move in the money makes the second breakout steadier.

What did not work, all at real call quotes:
- **More premium selling:** strangles sold again after a stop, profit targets, afternoon entries and stormy-day strangles.
- **Forecast filters:** selling only when options were dear against a HAR forecast of volatility.
- **Selling with the trend:** all 20 versions of selling an option in the direction of a breakout lost money.
- **Skipping Fed days** changed almost nothing.

The ten are close relatives: their daily results correlate at 0.71 to 0.98.

## Round 15: checks passed before R

The user's brief (21 December 2026): rank by checks passed instead of R, and try ten more strategies that reuse winners and quant rules not used before. 76 variants were logged (Q640–Q719).

| Strategy | Checks, of 18 | Sells puts | R a slot, model | Real calls | Real calls and puts | Worst year, any level | Scorecard: model · real calls |
| --- | ---: | --- | ---: | ---: | ---: | ---: | --- |
| **N226** Z-score with a variance ratio every day, calm-day puts, stormy-day Camarilla and rolling model | 17 | yes | +364.3R | +383.1R | +202.0R | +15.4R | 4 of 4 · 4 of 4 |
| **N227** Two breakouts every day, calm-day puts, three stormy-day breakouts | 17 | yes | +354.9R | +376.3R | +187.6R | +14.7R | 4 of 4 · 4 of 4 |
| **N228** Camarilla and z-score every day, calm-day puts, stormy-day rolling model and stop-and-reverse | 17 | yes | +308.4R | +325.9R | +169.3R | +15.4R | 4 of 4 · 4 of 4 |
| **N229** Camarilla and z-score every day, calm-day puts, stormy-day rolling model and Dual Thrust | 16 | yes | +294.3R | +309.4R | +175.5R | +15.8R | 4 of 4 · 4 of 4 |
| **N230** Z-score and R-Breaker every day, calm-day puts, stormy-day Camarilla and rolling model | 17 | yes | +286.8R | +301.1R | +143.9R | +12.3R | 4 of 4 · 4 of 4 |
| **N231** Bought only: Camarilla, z-score, rolling model and Dual Thrust | 15 | no | +222.5R | +244.3R | +242.8R | +2.1R | 3 of 4 · 3 of 4 |
| **N232** Bought only: Camarilla and z-score | 15 | no | +199.8R | +215.2R | +217.8R | +5.7R | 3 of 4 · 3 of 4 |
| **N233** Bought only: Camarilla, CUSUM, stop-and-reverse and internal bar strength | 15 | no | +172.1R | +192.2R | +195.5R | +0.3R | 3 of 4 · 3 of 4 |
| **N234** Bought only: Camarilla, Dual Thrust and rolling model | 15 | no | +176.9R | +192.3R | +194.4R | +4.0R | 3 of 4 · 3 of 4 |
| **N235** Bought only: R-Breaker, z-score and rolling model | 15 | no | +146.5R | +158.7R | +160.6R | +3.4R | 3 of 4 · 3 of 4 |

What built them:
- **Options bought in the money do not depend on the put wing.** Half a move in the money, the same breakouts make nearly the same R at all three price levels. N231 to N235 sell nothing.
- **Breakouts that disagree cut the drawdown.** One alone falls more than 15% too often; two to four together do not.
- **A variance-ratio filter** (Lo and MacKinlay) on the z-score trades only when moves have been extending. It cut that breakout's drawdown from 23% to 16%.
- **New rules that earned a place:** Dual Thrust, R-Breaker's break lines, López de Prado's CUSUM filter and internal bar strength.

What did not work:
- **The same half hour repeating from day to day** (Heston, Korajczyk and Sadka), which holds across single stocks, lost money on QQQ.
- **A Keltner channel on Kaufman's adaptive average** and **a Kalman-filter trend** were weaker than the rules they would replace.
- **R-Breaker's reversal side** added nothing.

## Round 16: option buying first

The user's brief (22 December 2026): ten more strategies that pass the video's four tests with high R, at least five of them in the top 5, buying calls and puts where possible. 93 variants were logged (Q720–Q812). All of the top 5 were new.

| Strategy | Checks, of 18 | Sells puts | R a slot, model | Real calls | Real calls and puts | Worst year, any level | Scorecard: model · real calls |
| --- | ---: | --- | ---: | ---: | ---: | ---: | --- |
| **N236** Z-score and afternoon Camarilla, calm-day puts, three stormy-day breakouts | 17 | yes | +381.0R | +399.7R | +225.9R | +21.1R | 4 of 4 · 4 of 4 |
| **N237** Z-score and afternoon Camarilla, calm-day puts, stormy-day stop-and-reverse and rolling model | 17 | yes | +373.1R | +391.7R | +218.3R | +19.6R | 4 of 4 · 4 of 4 |
| **N238** Z-score and afternoon Camarilla, calm-day puts, stormy-day signed jumps and consensus | 17 | yes | +370.8R | +388.6R | +214.7R | +20.9R | 4 of 4 · 4 of 4 |
| **N239** Signed jumps and afternoon Camarilla, calm-day puts, stormy-day rolling model and Dual Thrust | 17 | yes | +365.4R | +384.2R | +210.8R | +17.8R | 4 of 4 · 4 of 4 |
| **N240** Z-score, afternoon Camarilla and Dual Thrust, calm-day puts, stormy-day signed jumps and rolling model | 17 | yes | +327.2R | +342.9R | +211.4R | +14.5R | 4 of 4 · 4 of 4 |
| **N241** Bought only: z-score, signed jumps, afternoon Camarilla and overnight range | 15 | no | +245.1R | +262.8R | +264.9R | +4.4R | 3 of 4 · 3 of 4 |
| **N242** Bought only: z-score, signed jumps, afternoon Camarilla and trend scanning | 15 | no | +242.1R | +259.3R | +261.4R | +3.2R | 3 of 4 · 3 of 4 |
| **N243** Bought only: z-score, signed jumps and afternoon Camarilla | 15 | no | +197.6R | +212.5R | +214.5R | +5.8R | 3 of 4 · 3 of 4 |
| **N244** Bought only: z-score, signed jumps, afternoon consensus and Camarilla | 15 | no | +229.6R | +246.2R | +248.1R | +5.2R | 3 of 4 · 3 of 4 |
| **N245** Bought only: z-score, afternoon Camarilla, Dual Thrust and rolling model | 15 | no | +216.2R | +232.8R | +234.6R | +4.6R | 3 of 4 · 3 of 4 |

N236 to N240 buy on every day and sell two puts on calm days. N241 to N245 only buy.

The ten best signals on their own, at real call and put quotes:

| Signal, one slot, half a move in the money | R | Sharpe ratio | Trades | Worst year |
| --- | ---: | ---: | ---: | ---: |
| Signed jump variation 0.35 | +227R | 1.95 | 1,453 | +8R |
| Trend scanning, t 2.0 | +221R | 1.60 | 2,481 | −7R |
| Camarilla, entries from 13:00 | +219R | 2.24 | 1,038 | −2R |
| Overnight range, entries from 13:00 | +217R | 1.97 | 1,357 | −5R |
| Consensus, 4 of 8 levels | +214R | 1.61 | 2,363 | +10R |
| Consensus, 6 of 8 levels | +213R | 2.03 | 1,238 | +8R |
| Trend scanning, entries from 13:00 | +213R | 1.80 | 1,440 | −10R |
| Overnight range break | +207R | 1.63 | 1,826 | +2R |
| Consensus, 5 of 8 levels | +204R | 1.71 | 1,743 | +5R |
| Dual Thrust, entries from 13:00 | +174R | 1.98 | 737 | +2R |

What built them:
- **Afternoon entries.** Most breakouts earned 1.3 to 2.8 times as much a trade from 13:00 as from 10:00 to 11:00. Camarilla from 13:00 has the best Sharpe ratio of any single signal in the round and moves little with the morning z-score (correlation 0.30).
- **Shared slots.** Morning and afternoon signals compete for the same slots, which raises R a slot without more options open at once.
- **New signals that earned a place:** signed jump variation, a consensus of eight price levels, the overnight range and trend scanning.

What did not work:
- **Weaker than what they would replace:** a lunch-range breakout, directional change, a three-speed trend signal (Baz and others), analogue days (nearest neighbours) and swing-high breaks.
- **Failed a check:** z-score, Dual Thrust, afternoon Camarilla and the overnight range on three slots made +254R but kept only 45% of its tuned return on unseen years. It was the first N243; the simplest mix of the round, with the best walk-forward of the nine compared, took its place.
- **Next to nothing:** five-session highs and lows, and the intraday half of the overnight tug of war (Lou, Polk and Skouras).
- **Stopping for the day after a loss** would have cost R: re-entries are among the better trades.

## Round 29: where leveraged funds must trade

Twelve more strategies, all buying only. **952 variants** (`Q3964`–`Q4915`) were logged, all on January 2020 – November 2026. Fourteen signals this repository had not used each got one threshold, set by how often it fires (on for 25% to 46% of the slots) and never changed after its profit was seen. The list follows a rule: signals of this round only, at most 5% of 20,000 whole-day shuffles past 15% at all three price levels, a profit when sold after 10 minutes, highest R first, a second lead at most three times and no pair of second lead and checklist signal twice. They were committed before any December 2026 result was computed, and December was then run once. Five controls came after (`Q4916`–`Q4920`); they count as tries from the next round on.

Funds such as TQQQ and SQQQ promise a multiple of each day's return, so before the close they must buy after a rise and sell after a fall, in proportion to the move **since yesterday's close**. Every strategy of the round uses that move, as a signal and mostly as a gate too.

| Signal | Where it comes from |
| --- | --- |
| Rebalancing flow | Cheng & Madhavan (2009); [the Federal Reserve](https://www.federalreserve.gov/pubs/feds/2013/201348/201348pap.pdf) finds that it moves prices in the last hour |
| Random Walk Index | Poulos (1991) |
| Kernel line | [jdehorty's](https://www.tradingview.com/script/AWNvbPRM-Nadaraya-Watson-Rational-Quadratic-Kernel-Non-Repainting/) Nadaraya–Watson line, a popular TradingView trend filter |
| Long memory | Fractional differencing, Hosking (1981) and López de Prado (2018) |
| Variance clock | Dubins & Schwarz (1965): on the clock of its own variance, a price is a random walk |
| Gaussian process drift | Rasmussen & Williams (2006) |
| One-touch odds | The price of a one-touch option at the day's high or low, by the reflection principle |
| DeMark setup | DeMark (1994), read as a trend rather than an end |
| Fluctuation exponent | Detrended fluctuation analysis, Peng et al. (1994) |
| Day's body | Alpha #101 of [*101 Formulaic Alphas*](https://arxiv.org/abs/1601.00991), Kakushadze (2016) |

| Strategy | Trial | Rank | Checks | Model | Call fit | Call & put fit | Dec 14–25 | 10-minute hold | Sharpe |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **N381** Rebalancing flow, Random Walk Index, gated checklist fluctuation exponent and afternoon gated Gaussian process drift | Q4830 | 4 | 17/20 | +343.10R | +365.82R | +366.71R | +0.78R (14) | +2.67R | 2.79 |
| **N382** Rebalancing flow, kernel line, checklist day's body and afternoon gated Gaussian process drift | Q4825 | 5 | 17/20 | +340.77R | +363.57R | +364.68R | +0.12R (14) | +8.92R | 2.73 |
| **N383** Rebalancing flow, long memory, gated checklist fluctuation exponent and noon gated Random Walk Index | Q4898 | 6 | 17/20 | +341.59R | +363.25R | +364.16R | +1.39R (15) | +3.11R | 2.77 |
| **N384** Rebalancing flow, kernel line, gated checklist fluctuation exponent and afternoon rebalancing flow | Q4819 | 7 | 17/20 | +341.54R | +362.45R | +363.65R | +0.53R (13) | +0.24R | 2.83 |
| **N385** Rebalancing flow, variance clock, gated checklist fluctuation exponent and noon gated Random Walk Index | Q4883 | 8 | 17/20 | +342.24R | +362.92R | +363.62R | +1.65R (14) | +0.22R | 2.87 |
| **N386** Rebalancing flow, long memory, checklist fluctuation exponent and afternoon gated Gaussian process drift | Q4901 | 10 | 17/20 | +338.31R | +360.55R | +361.32R | +1.43R (15) | +3.98R | 2.77 |
| **N387** Rebalancing flow, one-touch odds, gated checklist fluctuation exponent and afternoon gated Gaussian process drift | Q4866 | 13 | 17/20 | +334.01R | +355.99R | +356.58R | +0.78R (14) | +2.78R | 2.83 |
| **N388** Rebalancing flow, Random Walk Index, checklist day's body and afternoon gated Gaussian process drift | Q4836 | 14 | 17/20 | +332.58R | +354.98R | +356.12R | +0.12R (14) | +10.46R | 2.70 |
| **N389** Rebalancing flow, Gaussian process drift, gated checklist fluctuation exponent and afternoon rebalancing flow | Q4857 | 15 | 17/20 | +334.62R | +354.82R | +355.97R | +0.77R (12) | +1.13R | 2.79 |
| **N390** Rebalancing flow, DeMark setup, checklist day's body and afternoon gated Gaussian process drift | Q4849 | 16 | 17/20 | +332.77R | +354.56R | +355.52R | +0.12R (14) | +9.79R | 2.69 |
| **N391** Rebalancing flow, DeMark setup, gated checklist fluctuation exponent and afternoon rebalancing flow | Q4843 | 17 | 17/20 | +334.35R | +354.44R | +355.47R | +0.53R (13) | +0.16R | 2.79 |
| **N392** Rebalancing flow, variance clock, checklist fluctuation exponent and afternoon rebalancing flow | Q4890 | 26 | 17/20 | +330.52R | +349.68R | +350.67R | +1.44R (13) | +1.96R | 2.84 |

- **The move since yesterday's close is the steadiest filter found so far.** Alone on trending tapes it makes +270.4R on one slot with 0.8% of whole-day shuffles past 15% on the model. Round 28's best lead made +345.7R with 8.6%.
- **As a gate it tames the afternoon.** Asking for half that move before an afternoon entry takes 60% to 80% off the shuffles past 15% for most signals, for 4% to 24% of their R. The Random Walk Index goes from 35.0% and +287.8R to 7.1% and +241.6R.
- **The signals still buy steadiness more than return.** Here each part of N381 in turn gives up its signal and keeps its gate:

| Mix at a quarter move in the money | R per slot, call and put fit | 10-minute hold | Day shuffles past 15%, model (2,000) |
| --- | ---: | ---: | ---: |
| No signal at all, gates only (`Q4920`) | +350.1R | −5.9R | 10.5% |
| N381 with no signal for the rebalancing flow (`Q4916`) | +387.8R | +6.3R | 21.3% |
| N381 with no signal for its second lead (`Q4915`) | +371.9R | +2.5R | 4.5% |
| N381 with no signal for its checklist part (`Q4917`) | +352.7R | −2.5R | 6.4% |
| N381 with no signal for its late part (`Q4918`) | +377.0R | −3.0R | 4.0% |
| **N381** | +366.7R | +2.7R | 3.7% |

  The rebalancing flow is what gets the mix through the shuffles. The fluctuation exponent on the checklist is the only one of the four that adds return. The late signal gets it through the 10-minute hold.
- **Four parts fill two slots better than three.** Without one of its parts N381 makes +296R to +347R, because the slots stand empty more often.
- **What did not work.** At the money the mixes of the first stage made about 8% more R with three to four times the shuffles past 15%, and none passed. One slot shared by three books reached +370.8R at a Sharpe ratio of 2.95, but lost 9.0R on the 10-minute hold.
- **This was a long search.** Ten stages, each designed after seeing the one before, on the same seven years that score the result. Only December was unseen.
- **Some are thinner than round 28's.** With volatility 20% higher, N382, N383, N387, N388 and N390 lose money in 2026. The other seven stay positive in every year of every stress test, as all twelve do in every other one. None of 200 random-direction runs reaches any of them.
- **Less hangs on one day.** April 4, 2024 is the best day of them all: +19.3R for N381, against +33.1R for N356 and N369. N381's daily returns correlate at 0.89 with N356's and 0.91 with N369's. The older leaders are at 0.95 with each other.
- **The walk-forward is weaker.** It keeps 54% to 69% of the tuned return under the call and put fit, where round 28 kept 62% to 81%. N383 is nearest the 50% limit.
- **December says little.** N382, N388 and N390 pass the two weeks with +0.12R, which is nothing. Over December 1–29 N381 made +0.23R and five of the twelve lost money.
- **Rank is weak evidence.** Across the 794 mixes at a quarter move in the money, ranks on 2020–2023 and on 2024 – November 2026 correlate at 0.31. N381 is 99th on the first and 83rd on the second.
- **They are close relatives.** All twelve share the rebalancing flow.
- **Some sizes come from the options market:** one-touch odds (N387) reads the option model's volatility, so it may lean on what the model prices wrongly. The rebalancing flow and the variance clock read VXN.
- **Not kept:** isotonic regression, boosted stumps trained on the option's own payoff (the weakest signal of the fourteen), Williams' Alligator, and the day's move without its best candles.

## Round 28: bets, clocks and filters

Twelve more strategies, all buying only, from kinds of signal this repository had not used. **257 variants** (`Q3707`–`Q3963`) were logged, all on January 2020 – November 2026: twelve signals and a no-signal control alone under the three gates, 211 mixes in two stages, and seven mixes with signals left out. Each signal got one threshold, set by how often it fires (on for 16% to 56% of the slots) and never changed after its profit was seen. The second stage was designed after seeing the first: only the L1 trend kept the 10-minute hold positive in the afternoon, so every remaining lead and checklist pair was tried in front of it. The list is every mix that had at most 5% of 20,000 whole-day shuffles past 15% at all three price levels and a profit when sold after 10 minutes. They were committed before any December 2026 result was computed, and December was then run once.

| Signal | Where it comes from |
| --- | --- |
| Conformal bets | Conformal test martingales, [Vovk et al. (2021)](https://arxiv.org/abs/2102.10439): a bettor who can only win if returns have changed |
| L1 trend | L1 trend filtering, Kim, Koh, Boyd & Gorinevsky (2009), solved on the returns with a [total-variation solver](https://hal.archives-ouvertes.fr/hal-00675043) |
| Drift burst | The test statistic of [Christensen, Oomen & Renò (2022)](https://arxiv.org/abs/2601.08974) |
| Intrinsic time | Directional-change clocks, [Glattfelder, Dupuis & Olsen (2011)](https://arxiv.org/abs/0809.1040) |
| Fair value gaps | The three-candle gap of "smart money" charts, popular on TradingView |
| Functional forecast | Intraday curves as functional time series, [Shang (2017)](https://openresearch-repository.anu.edu.au/items/f2955fe4-6eb1-4dac-bbec-8765c1527950) |
| Wavelet trend | Haar wavelets without decimation, Percival & Walden (2000) |
| Digital odds | The price of a digital option struck at the day's open |
| Echo state network | Reservoir computing, Jaeger (2001), with a readout refitted every month on past data |

| Strategy | Trial | Rank | Checks | Model | Call fit | Call & put fit | Dec 14–25 | 10-minute hold | Sharpe |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **N369** Conformal bets, checklist drift burst and afternoon L1 trend | Q3807 | 2 | 17/20 | +351.38R | +373.91R | +375.08R | +0.40R (12) | +4.90R | 2.49 |
| **N370** Conformal bets, checklist intrinsic time and afternoon L1 trend | Q3802 | 3 | 17/20 | +344.79R | +367.44R | +368.52R | +0.65R (13) | +4.89R | 2.48 |
| **N371** Conformal bets, checklist fair value gaps and afternoon L1 trend | Q3812 | 5 | 17/20 | +336.97R | +359.47R | +360.25R | +2.30R (12) | +1.45R | 2.44 |
| **N372** Conformal bets, checklist functional forecast and afternoon L1 trend | Q3821 | 10 | 17/20 | +330.37R | +351.53R | +352.39R | +1.53R (13) | +6.10R | 2.43 |
| **N373** Conformal bets, checklist wavelet trend and afternoon L1 trend | Q3943 | 11 | 17/20 | +328.45R | +350.44R | +351.42R | +1.46R (12) | +0.65R | 2.39 |
| **N374** Fair value gaps, checklist conformal bets and afternoon L1 trend | Q3781 | 15 | 17/20 | +326.11R | +347.59R | +348.36R | +2.49R (10) | +1.98R | 2.49 |
| **N375** Conformal bets, checklist digital odds and afternoon L1 trend | Q3816 | 16 | 17/20 | +325.13R | +347.23R | +347.76R | +1.02R (14) | +4.90R | 2.40 |
| **N376** Conformal bets, checklist echo state network and afternoon L1 trend | Q3946 | 19 | 17/20 | +320.26R | +341.19R | +341.96R | +1.19R (12) | +10.27R | 2.38 |
| **N377** Echo state network, checklist conformal bets and afternoon L1 trend | Q3829 | 21 | 17/20 | +310.10R | +329.58R | +330.26R | +1.64R (11) | +4.59R | 2.61 |
| **N378** Echo state network, checklist intrinsic time and afternoon L1 trend | Q3825 | 24 | 17/20 | +305.34R | +325.34R | +325.98R | +1.65R (13) | +0.27R | 2.58 |
| **N379** Echo state network, checklist functional forecast and afternoon L1 trend | Q3848 | 35 | 17/20 | +285.88R | +304.30R | +304.72R | +2.36R (13) | +0.96R | 2.48 |
| **N380** Functional forecast, checklist echo state network and afternoon L1 trend | Q3940 | 37 | 17/20 | +269.79R | +288.23R | +288.70R | +1.68R (13) | +3.23R | 2.43 |

- **The signals still add no return.** They make the drawdowns small enough to pass, as in rounds 26 and 27:

| Mix at a quarter move in the money | R per slot, call and put fit | 10-minute hold | Day shuffles past 15%, model (2,000) |
| --- | ---: | ---: | ---: |
| No signal, all three parts (`Q3873`) | +378.2R | −7.0R | 25.7% |
| N369 without its lead signal (`Q3958`) | +375.5R | +7.3R | 11.2% |
| N369 without its checklist signal (`Q3959`) | +367.0R | +3.2R | 5.2% |
| N369 without its afternoon signal (`Q3960`) | +395.4R | −10.3R | 12.1% |
| **N369** | +375.1R | +4.9R | 4.5% |

- **The conformal bettor is the steadiest lead found so far.** Alone on trending tapes it makes +345.7R on one slot with 8.6% of whole-day shuffles past 15% on the model. The same rule with no signal makes +369.8R with 29.8%.
- **The order among these mixes is mostly luck.** Ranked on 2020–2023 alone, N369 is 75th of the 211 mixes with three signals; on 2024 – November 2026 it is 4th. Across all of them, early and late ranks correlate at 0.03.
- **The 10-minute hold was screened, not predicted.** Every afternoon signal alone is down after 10 minutes; the L1 trend loses least (−15.9R). All twelve strategies use it, and 22% of the 211 mixes pass the hold.
- **They are close relatives.** All twelve share the afternoon signal, and seven share the lead.
- **One signal reads the model's own volatility:** digital odds (N375) may lean on what the model prices wrongly.
- **Not kept:** a Mann–Whitney test, [MiniRocket](https://arxiv.org/abs/2012.08791)'s convolutions with a ridge regression, and a Lorentzian nearest-neighbour vote on the option's own payoff. None was in a mix on the list. Dealer gamma was not tried: a [2026 Princeton thesis](https://theses-dissertations.princeton.edu/entities/publication/61115cd1-cb09-4a8b-9230-ff488fc2a386) finds little support for it as the cause of 0DTE volatility, and this data has no open interest.

## Round 27: the option itself and the shape of the path

Thirteen more strategies from signals this repository had not used. **559 variants** (`Q3148`–`Q3706`) were logged, all on January 2020 – November 2026: 16 signals and a no-signal control under three gates, 503 mixes in two stages fixed in advance, and five no-signal mixes. Thresholds were set by how often a signal fires, not by what it earned. The thirteen are the whole list a rule drew up: under 4.4% of whole-day shuffles past 15% at every price level (2,000 shuffles), a profit when sold after 10 minutes, over +324R a slot, a lead signal at most three times, no lead and checklist pair twice. They were committed before any December 2026 result was computed, and December was then run once.

| Signal | Where it comes from |
| --- | --- |
| Straddle momentum | Option momentum, Heston, Jones, Khorram, Li & Mo (2023), by time of day as in [Da, Goyenko & Zhang](https://www3.nd.edu/~zda/IntraOption.pdf) |
| Gamma rent | The option buyer's own sum: realised variance against the variance the option charges for |
| Break-even pace | The day's move extrapolated on the option's variance clock, against its time value |
| Path signature | The signature's second level (Lévy area), Chevyrev & Kormilitsin (2016) |
| Persistence | Topological data analysis, after Gidea & Katz (2018) |
| Bayesian change point | Adams & MacKay (2007) |
| Singular spectrum | Golyandina, Nekrutkin & Zhigljavsky (2001) |
| Arcsine law | Lévy (1939): when a random walk last crosses zero |
| Bulk flow | Bulk volume classification, Easley, López de Prado & O'Hara (2012), with a minute's range for its volume |

| Strategy | Trial | Rank | Checks | Model | Call fit | Call & put fit | Dec 14–25 | 10-minute hold | Sharpe |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **N356** Path signature, checklist persistence and afternoon bulk flow | Q3448 | 1 | 17/20 | +359.15R | +383.35R | +384.12R | +1.07R (13) | +5.57R | 2.54 |
| **N357** Bayesian change point, checklist arcsine law and afternoon bulk flow | Q3489 | 2 | 17/20 | +339.41R | +362.94R | +363.41R | +0.64R (14) | +2.94R | 2.46 |
| **N358** Persistence, checklist singular spectrum and afternoon bulk flow | Q3475 | 34 | 16/20 | +339.78R | +362.51R | +363.18R | −0.25R (13) | +0.18R | 2.72 |
| **N359** Persistence, checklist straddle momentum and afternoon bulk flow | Q3528 | 3 | 17/20 | +334.96R | +356.94R | +357.36R | +1.46R (14) | +1.95R | 2.79 |
| **N360** Persistence, checklist break-even pace and afternoon bulk flow | Q3541 | 5 | 17/20 | +332.20R | +353.41R | +354.59R | +0.91R (12) | +4.41R | 2.73 |
| **N361** Bayesian change point, checklist gamma rent and afternoon Bayesian change point | Q3307 | 6 | 17/20 | +329.92R | +352.98R | +353.13R | +0.69R (11) | +0.12R | 2.40 |
| **N362** Straddle momentum, checklist persistence and afternoon bulk flow | Q3580 | 7 | 17/20 | +329.01R | +350.85R | +351.31R | +1.46R (14) | +4.47R | 2.45 |
| **N363** Path signature, checklist arcsine law and afternoon bulk flow | Q3567 | 8 | 17/20 | +327.67R | +350.74R | +351.03R | +1.13R (13) | +1.82R | 2.40 |
| **N364** Straddle momentum, checklist break-even pace and afternoon bulk flow | Q3554 | 9 | 17/20 | +328.31R | +349.92R | +350.81R | +1.46R (14) | +0.08R | 2.44 |
| **N365** Singular spectrum, checklist gamma rent and afternoon Bayesian change point | Q3322 | 43 | 16/20 | +322.12R | +345.31R | +345.32R | −0.45R (12) | +1.19R | 2.37 |
| **N366** Break-even pace, checklist persistence and afternoon singular spectrum | Q3511 | 10 | 17/20 | +323.46R | +343.64R | +344.89R | +0.34R (14) | +1.37R | 2.67 |
| **N367** Gamma rent, checklist persistence and afternoon singular spectrum | Q3589 | 14 | 17/20 | +305.00R | +326.43R | +326.43R | +0.89R (13) | +1.95R | 2.27 |
| **N368** Gamma rent, checklist singular spectrum and afternoon Bayesian change point | Q3251 | 15 | 17/20 | +304.10R | +325.74R | +325.90R | +0.23R (12) | +0.28R | 2.26 |

- **The signals still add no return.** They make the drawdowns small enough to pass:

| Mix at a quarter move in the money | R per slot, call and put fit | 10-minute hold | Day shuffles past 15%, model (2,000) |
| --- | ---: | ---: | ---: |
| No signal, all three parts (`Q3702`) | +378.2R | −7.0R | 25.7% |
| N356 without its lead signal (`Q3703`) | +387.9R | +6.7R | 7.6% |
| N356 without its checklist signal (`Q3704`) | +378.9R | −0.8R | 9.2% |
| N356 without its afternoon signal (`Q3705`) | +389.3R | −5.1R | 11.1% |
| **N356** | +384.1R | +5.6R | 4.0% |

- **Passing 17 of 20 was partly the aim of the search.** The 10-minute hold and the shuffles were screened on the same seven years that score them, and 36% of the 503 mixes pass the hold. Only December was unseen, and it says little: N358 and N365 lost over Dec 14–25, and the top three made between −0.10R and +1.05R over December 1–29.
- **First place is partly luck.** Ranked on 2020–2023 alone, N356 is 14th of the 503 mixes; on 2024 – November 2026 it is 81st (+138.5R against +119.0R for the average mix). Early and late ranks correlate at 0.49.
- **Afternoon entries lose the 10-minute hold.** Each of the 16 signals, taken alone from 13:00, is down after 10 minutes. Persistence (−12.0R) and the Bayesian change point (−13.7R) lose the least. What gets N356 past this check is its checklist and afternoon signal, not its lead: without the path signature the hold earns more (+6.7R).
- **Three signals use the model's own volatility** (straddle momentum, gamma rent, break-even pace), so N359–N362 and N364–N368 may lean on what the model prices wrongly. The signals in N356, N357, N358 and N363 read only QQQ.
- **Not kept:** an hour-old option's own gain, canonical valuation (Stutzer 1996), optimal transport, Wald's sequential test, multiplicative weights, the overnight / day-session tug of war and an Asia – Europe – New York relay. None was in a mix on the list.

## Round 26: signals from public repositories

Twenty more strategies, with every signal taken from a public trading repository and written again for five-minute decisions on QQQ without volume. **480 variants** (`Q2668`–`Q3147`) were screened on January 2020 – November 2026 only. Thresholds were set by how often a signal fires, not by what it earned. A fixed rule drew up the list: under 4.4% of whole-day shuffles past 15% at every price level, highest R first, a lead signal at most three times, no lead and checklist pair twice. The twenty were committed before anything after November was run on them, and Dec 21–25 was then run once. The last five variants are controls run afterwards.

| Signal | Rebuilt from |
| --- | --- |
| Trendline break, rising channel | [neurotrader888/TrendLineAutomation](https://github.com/neurotrader888/TrendLineAutomation) |
| Range burst | [neurotrader888/VolatilityHawkes](https://github.com/neurotrader888/VolatilityHawkes), with a decaying average for the Hawkes process |
| Time irreversibility | [neurotrader888/TimeSeriesReversibility](https://github.com/neurotrader888/TimeSeriesReversibility) |
| Visibility graph | [neurotrader888/TimeSeriesVisibilityGraphs](https://github.com/neurotrader888/TimeSeriesVisibilityGraphs), Lacasa et al. (2008) |
| RSI-PCA model | [neurotrader888/RSI-PCA](https://github.com/neurotrader888/RSI-PCA), refitted walk-forward |
| Carver breakout, trend and acceleration | [pst-group/pysystemtrade](https://github.com/pst-group/pysystemtrade), Robert Carver's futures system |
| Waddah Attar, Damiani volatmeter, Kaufman average | [jesse-ai/jesse](https://github.com/jesse-ai/jesse) |
| Ehlers market state, Ehlers precision trend, Kaufman gap momentum | [lavs9/quantwave](https://github.com/lavs9/quantwave) |
| Patient noise break | [blackswan-quants/intraday-momentum](https://github.com/blackswan-quants/intraday-momentum), Strategy 4: leave only after four closes in a row |
| One-minute break | [1797346220/qqq-trading-system](https://github.com/1797346220/qqq-trading-system), a QQQ 0DTE buyer |
| Low entropy | [hudson-and-thames/mlfinlab](https://github.com/hudson-and-thames/mlfinlab), entropy features after López de Prado (2018) |

| Strategy | Trial | Rank | Checks | Model | Call fit | Call & put fit | Dec 21–25 | Sharpe |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **N342** Ehlers precision trend, checklist time irreversibility and afternoon Kaufman average (−0.25 ITM) | Q3091 | 1 | 16/19 | +315.22R | +336.05R | +336.87R | +0.06R (3) | 2.48 |
| **N343** One-minute break, checklist rising channel and afternoon time irreversibility (−0.25 ITM) | Q3084 | 2 | 16/19 | +313.67R | +336.06R | +336.21R | +0.03R (3) | 2.46 |
| **N350** Time irreversibility, checklist low entropy and afternoon Kaufman average (−0.25 ITM) | Q3116 | 5 | 16/19 | +292.16R | +312.76R | +313.37R | +0.25R (1) | 2.22 |
| **N351** Ehlers market state, checklist low entropy and afternoon Kaufman average (−0.25 ITM) | Q2887 | 6 | 16/19 | +291.97R | +312.37R | +313.03R | +0.51R (2) | 2.27 |
| **N336** Carver trend, checklist rising channel and afternoon Kaufman average (−0.25 ITM) | Q2989 | 21 | 15/19 | +324.94R | +346.83R | +347.61R | −0.07R (3) | 2.41 |
| **N337** Trendline break, checklist rising channel and afternoon time irreversibility (−0.25 ITM) | Q3075 | 23 | 15/19 | +323.15R | +345.89R | +346.41R | −0.44R (4) | 2.40 |
| **N338** Damiani volatmeter, checklist rising channel and afternoon Kaufman average (−0.25 ITM) | Q2984 | 24 | 15/19 | +322.45R | +344.71R | +345.45R | −0.07R (3) | 2.38 |
| **N339** Visibility graph, checklist rising channel and afternoon time irreversibility and low entropy (−0.25 ITM) | Q3083 | 29 | 15/19 | +320.98R | +343.04R | +342.87R | −0.80R (5) | 2.65 |
| **N340** Trendline break, checklist Carver breakout and afternoon Kaufman average (−0.25 ITM) | Q3043 | 30 | 15/19 | +319.18R | +340.81R | +341.79R | −0.07R (3) | 2.36 |
| **N341** Trendline break, checklist range burst and afternoon time irreversibility (−0.25 ITM) | Q3078 | 32 | 15/19 | +315.13R | +339.29R | +339.32R | −0.44R (4) | 2.34 |
| **N344** RSI-PCA model, checklist patient noise break and afternoon Kaufman average (−0.25 ITM) | Q3039 | 39 | 15/19 | +305.47R | +325.44R | +325.58R | −0.07R (3) | 2.43 |
| **N345** Ehlers precision trend, checklist Carver breakout and afternoon time irreversibility (−0.25 ITM) | Q3094 | 40 | 15/19 | +303.37R | +323.99R | +324.52R | −0.31R (4) | 2.46 |
| **N346** Kaufman gap momentum, Waddah Attar, checklist Kaufman average and afternoon time irreversibility (−0.25 ITM) | Q3097 | 47 | 15/19 | +297.43R | +318.38R | +319.04R | −0.12R (5) | 2.53 |
| **N347** Kaufman gap momentum, Ehlers precision trend, checklist Ehlers market state and afternoon Carver acceleration (−0.25 ITM) | Q2961 | 50 | 15/19 | +297.10R | +317.68R | +317.78R | −0.17R (4) | 2.67 |
| **N348** Visibility graph, one-minute break, checklist low entropy and afternoon Kaufman average (−0.25 ITM) | Q2963 | 52 | 15/19 | +294.96R | +315.94R | +316.23R | −0.12R (5) | 2.47 |
| **N349** Ehlers precision trend, checklist range burst and afternoon time irreversibility (−0.25 ITM) | Q3096 | 53 | 15/19 | +294.39R | +316.45R | +316.20R | −0.31R (4) | 2.43 |
| **N352** One-minute break, time irreversibility, checklist visibility graph and afternoon low entropy (−0.25 ITM) | Q3117 | 56 | 15/19 | +291.92R | +312.34R | +312.95R | −0.27R (4) | 2.52 |
| **N353** One-minute break, visibility graph, checklist Ehlers market state and afternoon Kaufman gap momentum (−0.25 ITM) | Q2969 | 59 | 15/19 | +292.77R | +311.07R | +311.53R | −0.12R (5) | 2.70 |
| **N354** Kaufman gap momentum, checklist time irreversibility and afternoon Carver trend (−0.25 ITM) | Q3112 | 61 | 15/19 | +290.90R | +309.98R | +309.99R | +0.00R (0) | 2.66 |
| **N355** Visibility graph, Kaufman gap momentum, checklist Kaufman average and afternoon Carver acceleration (−0.25 ITM) | Q2968 | 64 | 15/19 | +284.92R | +305.19R | +305.00R | −0.43R (5) | 2.63 |

- **The signals add no return.** This is the finding that matters most. Take the lead signal out and buy whenever QQQ is half a noise area from the open on a trending tape:

| Mix at a quarter move in the money | R per slot, call and put fit | Day shuffles past 15% (2,000 for the `Q` rows) |
| --- | ---: | ---: |
| No signal, trending tapes only (`Q3138`) | +369.8R | 26.3% |
| No signal, all three parts (`Q3137`) | +378.2R | 23.8% |
| N342 without its lead signal (`Q3147`) | +360.8R | 5.3% |
| **N342** | +336.9R | 3.9% |
| N343 without its lead signal (`Q3140`) | +350.4R | 4.8% |
| **N343** | +336.2R | 2.5% |

  What the signals buy is a smaller drawdown, which is what gets a mix through the shuffle checks.
- **Four of twenty passed the unseen week:** N342, N343, N350 and N351. Fifteen lost and N354 did not trade. Each pass rests on one to three trades and on the same QQQ rally on December 23, so they count as one lucky or skilful call, not four.
- **The strike does part of the work.** At the usual half a move in the money N342 makes +277.0R (Sharpe ratio 2.66) and N343 +272.8R (2.79). The nearer strike is leverage, not a better signal.
- **The lead is one day.** April 4, 2024 made +27.6R for N342, +30.0R for N343 and +16.0R for N332. Without it they stand at +309.2R, +306.2R and +309.0R, so treat the top three as level.
- **The leaders move together.** N342's daily returns correlate at 0.92 with N343's and 0.88 with N332's.
- **The repositories' own evidence is weaker than their headlines.** [Vilkov's 0DTE replication package](https://github.com/vilkovgr/0dte-strategies) was corrected in August 2026 and no longer finds a strategy with a positive net Sharpe ratio. Two replications of the noise-area breakout, [one](https://github.com/PazSheimy/spy-intraday-momentum-oos) and [another](https://github.com/giovannibrusco/zarattini-2024-momentum-spy), found little left of it after 2024.
- **One bug, found before the choice was made.** The first version of the irreversibility signal (rows named `irr_`) mixed up its patterns. It was corrected and screened again (`irrev_`), which cost R.
- **Not kept:** WaveTrend, MAMA, Ehlers' continuation index, a market profile, the [90-minute NQ breakout](https://github.com/giovannibrusco/nq-intraday-breakout) and [AkiyamaQuant's pullback](https://github.com/JinghaoStarCao/AkiyamaQuant-spxw).

## Round 25: trend tests from statistics

Ten more strategies with signals from outside this repository. **168 variants** (`Q2500`–`Q2667`) were screened on January 2020 – November 2026 only. Thresholds were set by how often a signal fires, not by what it earned. The ten were committed before anything after November was run on them, and Dec 21–25 was then run once.

| Signal | Where it comes from |
| --- | --- |
| Explosive prices | Phillips, Wu & Yu (2011), the supremum Dickey-Fuller test for bubbles |
| Overnight break | The overnight range, only when it breaks the way the session gapped |
| Pain ratio | Gain over worst pullback, after Magdon-Ismail & Atiya (2004) |
| Change point | Siegmund & Venkatraman (1995), the generalised likelihood ratio for a change in drift |
| Records | Record statistics, Wergen (2013) |
| Regime filter | Dai, Zhang & Zhu (2010), trend following under regime switching |
| Kendall trend | Mann (1945) and Kendall's rank test, as in [pyMannKendall](https://github.com/mmhs013/pyMannKendall) |
| Kalman slope | A local linear trend, Harvey (1989) |
| Ordinal patterns | Bandt & Pompe (2002) |
| Average-price ride | Zarattini & Aziz's VWAP trend rule (2023), without volume |
| Implied move | The day's move VXN priced, as a fixed line around the open |

| Strategy | Trial | Rank | Checks | Model | Call fit | Call & put fit | Dec 21–25 | Sharpe |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **N332** Overnight break, checklist pain ratio, afternoon change point and records (−0.25 ITM) | Q2655 | 1 | 16/19 | +305.79R | +324.47R | +325.05R | +0.25R (1) | 2.69 |
| **N327** Overnight break, regime filter, checklist explosive prices, afternoon implied move and change point (−0.25 ITM) | Q2647 | 13 | 15/19 | +334.28R | +354.86R | +355.43R | −0.35R (4) | 2.69 |
| **N328** Explosive prices, checklist Kendall trend and afternoon change point (−0.25 ITM) | Q2649 | 14 | 15/19 | +332.35R | +353.65R | +354.66R | −0.19R (2) | 2.44 |
| **N326** Overnight break, checklist explosive prices, afternoon implied move and change point (−0.25 ITM) | Q2623 | 15 | 15/19 | +333.13R | +352.32R | +352.63R | −0.21R (2) | 2.76 |
| **N329** Explosive prices, checklist pain ratio and afternoon change point (−0.25 ITM) | Q2644 | 21 | 15/19 | +321.90R | +342.00R | +343.01R | −0.19R (2) | 2.41 |
| **N333** Explosive prices, checklist average-price ride and afternoon change point (−0.25 ITM) | Q2659 | 23 | 15/19 | +312.71R | +333.52R | +334.05R | −0.19R (2) | 2.38 |
| **N331** Overnight break, checklist explosive prices and afternoon Kalman slope (−0.25 ITM) | Q2656 | 32 | 15/19 | +301.52R | +320.19R | +320.59R | +0.00R (0) | 2.77 |
| **N330** Explosive prices, checklist overnight break and afternoon records (−0.25 ITM) | Q2650 | 38 | 15/19 | +296.05R | +315.21R | +316.04R | −0.45R (1) | 2.67 |
| **N334** Regime filter, checklist explosive prices, afternoon implied move and change point | Q2561 | 41 | 15/19 | +291.85R | +309.48R | +312.64R | −0.46R (4) | 2.84 |
| **N335** Ordinal patterns, checklist explosive prices, afternoon implied move and change point | Q2593 | 48 | 15/19 | +280.81R | +297.85R | +300.95R | −0.20R (2) | 2.77 |

- **One of ten passed the unseen week, on one trade.** Eight lost and N331 did not trade. About one in ten passes across the catalog too, so trying ten was likely to give one whether or not N332 has an edge.
- **The strike does part of the work.** N332 buys a quarter of an expected move in the money. At the usual half it makes +267.87R with a Sharpe ratio of 2.83 instead of 2.69: the nearer strike is leverage, not a better signal. N334 and N335 keep the usual strike.
- **The signals are cousins.** Each earns +150R to +279R alone because each buys a day already going one way. N332's daily returns correlate at 0.86 with N311's.
- **Not kept:** Ehlers' Trendflex and a nearest-neighbour model of similar past days.

## Round 24: external quant/repo signals and −0.25 ITM strikes

Screened **187 variants** (`Q1680`–`Q1866`) strictly blind to Dec 2026 (`2020–Nov 2026` only) across 32 new causal signals, including published quant/repo families (`m1_cmo`, `m1_frama`, `m1_hurst_trend`, `orb_noise`, `m1_gamma_late`, `m1_rv_break`, `m1_quadpower`, `prev_close_bp`, `m1_persist`, `woodie_break`). Highlights on one slot: `m1_cmo` reached `+294.4R` / SR `2.43` unfiltered, `m1_frama` in trends hit `+283.5R` / SR `2.55`, `m1_hurst_trend` hit `+272.6R` (`+35R` in 2026), and `m1_rv_break_ask3` hit SR `2.66` / PF `1.96` with no VXN or 14-day noise area.

All ten (`N316`–`N325`) passed `15/18` checks before the unseen-week gate (`586/586` nudges profitable, WFE `57.7%–77.4%`, `shuffle_days` `1.3%–4.3%`). Under the **Dec 21–25** unseen-week gate, **N323 (`+323.01R`, Dec 21–25 `+0.05R`, 3 trades)** passed on all three price levels (`16/19`) and took **#1 overall** (`+42.66R` ahead of `N311`). **N321** set a new buy-only Sharpe record (`3.10`, `15/19`) and **N317** hit `+371.61R` (`15/19`).

| Strategy | Trial | Rank | Checks | Offset / exit | Model | Call fit | Call & put fit | Dec 21–25 | Sharpe |
| --- | --- | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| **N323** Four timeframes, checklist M1 sign persistence, afternoon round strikes & noise break | Q1861 | **1** | **16/19** | −0.25 · 15:30 | +306.41R | +323.73R | +323.01R | +0.05R (3) | 2.54 |
| **N317** M1 Chande momentum, checklist M1 sign persistence, afternoon Hurst & Woodie pivots | Q1846 | 9 | 15/19 | −0.25 · 15:30 | +350.46R | +371.55R | +371.61R | −0.89R (5) | 2.82 |
| **N322** M1 Hurst persistence, checklist noise break, afternoon round strikes & noise break | Q1851 | 10 | 15/19 | −0.25 · 15:30 | +350.05R | +368.74R | +368.59R | −0.88R (5) | 2.63 |
| **N316** Prior-close M1 bipower, checklist M1 RV breakout, afternoon Hurst & M1 sign persistence | Q1844 | 11 | 15/19 | −0.25 · 15:30 | +340.46R | +361.13R | +361.62R | −0.39R (4) | 2.97 |
| **N318** M1 Hurst persistence, checklist M1 RV breakout, afternoon noise break | Q1848 | 12 | 15/19 | −0.25 · 15:30 | +332.48R | +350.87R | +351.56R | −0.42R (4) | 2.83 |
| **N319** M1 Ehlers FRAMA, checklist stop-and-reverse, afternoon Hurst persistence | Q1850 | 16 | 15/19 | −0.25 · 15:30 | +323.23R | +342.38R | +343.57R | −0.64R (3) | 2.59 |
| **N321** M1 Chande momentum, checklist noise break, afternoon Camarilla & Hurst persistence | Q1856 | 17 | 15/19 | −0.50 · 15:55 | +314.91R | +335.29R | +341.41R | −0.34R (5) | 3.10 |
| **N324** M1 Chande momentum, checklist noise break, afternoon noise break | Q1862 | 20 | 15/19 | −0.25 · 15:30 | +309.80R | +327.75R | +328.09R | −0.31R (3) | 2.60 |
| **N325** M1 Ehlers FRAMA, checklist M1 RV breakout, afternoon Hurst & ORB+noise bands | Q1778 | 23 | 15/19 | −0.50 · 15:30 | +302.39R | +320.56R | +323.99R | −0.79R (5) | 2.80 |
| **N320** M1 quadpower, checklist M1 RV breakout, afternoon Hurst & M1 vol-burst continuation | Q1783 | 28 | 15/19 | −0.50 · 15:30 | +297.88R | +315.47R | +318.82R | −0.32R (4) | 2.99 |

## Round 23: selective multi-horizon, tripower and Yang-Zhang signals

Screened **72 variants** (`Q1608`–`Q1679`) strictly blind to Dec 2026 (`2020–Nov 2026` only), focusing on high profit factor, low churn, and low whole-day shuffle drawdown across 12 new causal buy-only families (`m1_tsmom_z` reached `+302.4R` / SR `2.61` on one slot, the highest-R single buy-only rule so far; `m1_tripower` hit `+285.3R` / SR `2.60` / PF `1.77`; `yz_break` hit `+237.1R` / SR `2.59` / PF `2.01`).

Under the **19th check** (positive R/slot on unseen **Dec 21–25, 2026**, call and put fit), **N311 (`+280.35R`, SR `2.62`, Dec 21–25 `+0.04R`)** and **N314 (`+272.29R`, SR `2.66`, Dec 21–25 `+0.05R`)** passed on all three price levels (`16/19`) and hold **#2 and #3 overall** after Round 24. All ten (`N306`–`N315`) scored `3/4` on model and call fit (`scorecard.py`), and nine passed `15/18` before the 19th check (`N310` scored `14/18`, missing model `shuffle_days`). The other eight missed Dec 21–25 (`N306` at `+321.03R` missed by `−0.01R`).

| Strategy | Trial | Rank | Checks | Model | Call fit | Call & put fit | Dec 21–25 | Sharpe |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **N311** Straight hour, checklist M1 tripower, afternoon noise break | Q1677 | **2** | **16/19** | +261.66R | +277.35R | +280.35R | +0.04R (1) | 2.62 |
| **N314** Four timeframes, checklist M1 tripower, afternoon round strikes & noise break | Q1676 | **3** | **16/19** | +254.79R | +269.15R | +272.29R | +0.05R (3) | 2.66 |
| **N306** M1 tripower, checklist noise break, afternoon round strikes & noise break (15:55) | Q1670 | 25 | 15/19 | +296.74R | +315.31R | +321.03R | −0.01R (4) | 2.87 |
| **N307** M1 bipower, checklist noise break, afternoon round strikes & noise break | Q1664 | 39 | 15/19 | +278.89R | +294.90R | +297.63R | −0.46R (4) | 2.83 |
| **N308** M1 TSMOM, checklist noise break, afternoon round strikes & noise break | Q1648 | 40 | 15/19 | +277.62R | +294.26R | +297.24R | −0.46R (4) | 2.83 |
| **N309** M1 upside/downside variance ratio, checklist noise break, afternoon round strikes & noise break | Q1649 | 41 | 15/19 | +267.41R | +283.52R | +286.43R | −0.46R (4) | 2.71 |
| **N310** M1 tripower, checklist M1 ER, afternoon prior-range midpoint & M1 body variance | Q1652 | 77 | 14/19 | +263.98R | +281.22R | +284.60R | −0.46R (4) | 2.65 |
| **N312** Yang-Zhang breakout, checklist noise break, afternoon round strikes & noise break | Q1663 | 42 | 15/19 | +262.55R | +277.13R | +279.80R | −0.46R (4) | 2.85 |
| **N313** M1 bipower, checklist noise break, afternoon noise break | Q1665 | 45 | 15/19 | +257.04R | +271.86R | +274.54R | −0.22R (3) | 2.82 |
| **N315** M1 tripower, checklist stop-and-reverse, afternoon noise break | Q1674 | 51 | 15/19 | +252.41R | +266.91R | +270.20R | −0.22R (3) | 2.77 |

## Round 22: 1-minute microstructure, bipower, DeMark pivots and hold-to-exit

Screened **268 variants** (`Q1340`–`Q1607`) across 24 new causal buy-only signal families, exit rules, and two-slot portfolios. Two findings drove the jump: removing the open-stop whipsaw on capped-risk long options preserved convexity on afternoon recoveries (`m1_signed_var`: `+254.6R` / SR `2.19` → `+277.5R` / SR `2.49`), and 1-minute consecutive-bar bipower energy in trends (`m1_bipower`, `+291.4R` / SR `2.63` on one slot) paired cleanly with Tom DeMark's asymmetric pivot (`demark_break`, correlation `0.50`).

All ten (`N296`–`N305`) beat or displaced the previous top 5 before the 19th check (`N296`: `+346.86R`, SR `3.08`, `15/18`; `N304` and `N305` used zero prior ranked signals). Under the **Dec 21–25** unseen-week gate, all ten finished positive over Dec 1–29 (`+0.13R` to `+2.02R`), but negative on Dec 21–25 alone (`N296` and `N298` missed by `−0.01R`), so they sit at `15/19` behind the seven `16/19` qualifiers.

## Round 21, four signals, two slots

**N286 leads at +319.81R per slot and 15/18 checks.** It improves on the former leader N251 by 41.67R and the former fifth-place N278 by 47.76R over the full period. The whole top five changed. All new entries buy single calls or puts and sell only to close.

**The rules.** N286 buys calls on upward breaks and puts on downward breaks. From 10:00 ET it looks for signed variation in a trend or a noise-area break that meets at least three of the four [checklist conditions](#how-they-trade). From 13:00 it also takes Camarilla and fresh variation signals. The first two signals take the slots, in the order listed for ties. If one closes, the next eligible signal can take that slot. A blocked rule waits until its skipped trade would have ended. Trades close on the signal’s reversal or by 15:30 ET. The definitions, sizing and exits are in [strategies.py](strategies.py).

**What helped.** N287 isolates one change to N251. It adds the filtered noise-area break to the same two slots. The two strategies shared 2,124 identical trades. The 613 trades unique to N287 contributed +91.11R per slot, while N251’s other 418 trades contributed +49.70R. The net improvement was +41.41R with the same two-slot cap. N286 then replaces N287’s z-score entry with signed variation and gains just 0.26R. In 10,000 paired resamples of whole Friday-ending weeks with replacement (seed 7), the middle 95% of N286’s difference from N287 ran from −24.68R to +24.38R. That interval describes these two selected strategies and makes no adjustment for searching 100 combinations.

**Selection.** [Q1240–Q1309](results/search.jsonl) combined signals from earlier rounds. Q1310–Q1339 tested 30 follow-ups with Camarilla and a second afternoon signal. The screen recorded returns at three price levels and 2,000 model day shuffles per combination. Of the 20 highest fitted returns, 12 met the 5% drawdown-frequency limit at 20,000 model day shuffles. The ten highest returns among those 12 entered the catalog. Q1325 returned +314.80R but failed with 6.88% of shuffles past 15% drawdown. Across all 100 combinations and three price levels, the highest strict deflated Sharpe probability was 0.011 against a 0.95 cutoff. This caps every trial at 15/18. Every unselected candidate either failed another check or earned less than the ten finalists. The final ranking uses the unchanged 18 checks, with R breaking ties.

All returns below are per slot under the call and put fit, except the worst year, which takes the minimum across all three price levels. The last column is the six-session check after selection.

| Strategy | Trial | Rank | Checks | Full period | Worst year | From Jan 2023 | Since May 2025 | Dec 1–8 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **N286** | Q1310 | 1 | 15/18 | +319.81R | +13.55R | +161.55R | +21.22R | +0.11R |
| **N287** | Q1306 | 2 | 15/18 | +319.55R | +13.01R | +169.38R | +17.72R | +0.25R |
| **N288** | Q1334 | 3 | 15/18 | +317.77R | +12.96R | +168.99R | +18.12R | +0.25R |
| **N289** | Q1311 | 4 | 15/18 | +312.90R | +18.70R | +168.98R | +26.87R | +0.03R |
| **N290** | Q1316 | 5 | 15/18 | +310.24R | +11.66R | +152.66R | +15.17R | −0.48R |
| **N291** | Q1307 | 6 | 15/18 | +306.92R | +13.05R | +162.93R | +20.35R | +0.59R |
| **N292** | Q1318 | 7 | 15/18 | +305.34R | +18.25R | +161.30R | +23.25R | −0.95R |
| **N293** | Q1313 | 8 | 15/18 | +304.52R | +18.35R | +165.96R | +31.19R | +0.37R |
| **N294** | Q1327 | 9 | 15/18 | +304.17R | +16.46R | +157.23R | +20.87R | −0.83R |
| **N295** | Q1319 | 10 | 15/18 | +303.53R | +12.54R | +149.32R | +18.87R | −0.14R |

N286 took 1,530 calls and 1,326 puts. Calls contributed +156.56R per slot and puts +163.25R. On 373 occasions two signals bought in the same direction on the same bar. Both contracts counted toward the two-slot limit. For the 2023–November 2026 comparison, N251 earned +149.79R and N278 earned +143.07R. That shorter sample was also used during selection.

## Round 20: other entries, held patiently

Round 20 tested ten strategies drawn from research and prior experiments. None of the ten uses an entry that a ranked strategy used before this round. 115 variants were logged (Q1125–Q1239). N276 and N278 placed in the top five in round 20.

| Strategy | Checks, of 18 | Rank | Slots | R a slot, model | Real calls | Real calls and puts | Sharpe ratio | Worst year, any level | Since May 2025 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **N276** Straight hour, checklist noise break, afternoon round strikes and three-day fade | 15 | 4 | 2 | +253.8R | +271.2R | +274.1R | 2.62 | +16.3R | +17.0R |
| **N277** Straight hour, checklist noise break and afternoon round strikes | 15 | 6 | 2 | +255.3R | +269.4R | +272.0R | 2.64 | +19.6R | +24.3R |
| **N278** Donchian held, checklist noise break and afternoon round strikes | 15 | 5 | 2 | +255.5R | +269.9R | +272.1R | 2.52 | +14.8R | +19.5R |
| **N279** Four timeframes, checklist noise break, afternoon round strikes and noise break | 15 | 8 | 2 | +252.1R | +265.5R | +268.1R | 2.57 | +11.8R | +11.8R |
| **N280** Donchian held, checklist noise break, afternoon round strikes and three-day fade | 15 | 13 | 2 | +244.4R | +261.5R | +264.0R | 2.59 | +15.5R | +20.1R |
| **N281** Straight hour, checklist noise break and afternoon noise break | 15 | 14 | 2 | +246.6R | +260.4R | +262.9R | 2.58 | +14.0R | +14.0R |
| **N282** Range edge, checklist noise break and afternoon round strikes | 15 | 22 | 2 | +239.6R | +253.2R | +255.2R | 2.50 | +15.0R | +18.1R |
| **N283** Range edge, checklist noise break, afternoon noise break and three-day fade | 15 | 23 | 2 | +231.0R | +247.2R | +249.7R | 2.59 | +10.5R | +10.5R |
| **N284** Elder impulse held, checklist noise break, afternoon round strikes and noise break | 15 | 26 | 2 | +231.7R | +243.8R | +245.9R | 2.55 | +16.8R | +14.9R |
| **N285** Four timeframes, checklist noise break, afternoon round strikes and three-day fade | 15 | 30 | 2 | +223.8R | +238.8R | +241.7R | 2.67 | +12.4R | +15.6R |

**Patience was the lesson.** Sixteen kinds of entry were run twice: with their own exit, and held until the price is back through the 09:30 open. 14 of 16 made more held. The ten that made the most, at real call and put quotes:

| Entry, one slot | R, own exit | R, held | Sharpe ratio, own exit | Held |
| --- | ---: | ---: | ---: | ---: |
| Straight hour | +157R | +267R | 1.48 | 2.20 |
| Elder impulse | +26R | +253R | 0.41 | 1.76 |
| Donchian channel | +55R | +237R | 0.56 | 1.59 |
| Range edge | +193R | +232R | 1.68 | 1.99 |
| Supertrend | +188R | +214R | 1.49 | 1.57 |
| Noise-area break | +172R | +211R | 1.67 | 1.98 |
| Round strikes | +184R | +206R | 1.58 | 1.81 |
| Noise-area break, half-hourly | +174R | +200R | 1.90 | 2.09 |
| Parabolic SAR | +54R | +195R | 0.39 | 1.47 |
| Four timeframes | +140R | +177R | 1.14 | 1.51 |

- **Popular indicators do little alone.** MACD, RSI, ADX, Heikin-Ashi and Ichimoku made next to nothing with their own exits, as in round 3. Several leave a good move at its first pause.
- **The noise-area break on the checklist** (three of four) has the best Sharpe ratio of any single signal that only buys, 2.47, so every one of the ten uses it. That is also what they share: if it stops working, all ten suffer.
- **A weak rule can help a mix.** Fading three closes in a row makes only +61R alone, but it wins on other days than breakouts do.

How sure is the lead? The top 9 sit within 11R of one another over seven years, so their order is close to a coin flip: N278 is fifth and N277 sixth by 0.01R. N276 is 4R behind N251, with a resampled range of about −58R to +46R, and 7R ahead of N252, fifth before this round, with a range of about −44R to +53R, before allowing for the 115 variants tried. N278 is also the closest to a limit: on the option model 4.9% of its whole-day shuffles fall past 15%, and 5% is allowed.

What is better is the variety. The first five move less with N251 than round 19's did (daily correlation 0.77 to 0.83, against 0.85 to 0.87), because they share no entry with it. They still all buy breakouts most days, and the slow stretch since spring 2025 holds here too, at 11R to 24R a slot in 19 months.

What did not make it: bull and bear flags, inside days, last week's high and low, Renko bricks, following the European morning, wide candles, an open drive, and daily bounces (RSI(2) and a VXN stretch).

## Round 19: a checklist before buying

The user's brief (25 December 2026): at least ten more strategies, until one reaches the top 5, none selling an option to open and none using the z-score or Camarilla. 63 variants were logged (Q1062–Q1124). N267, N268 and N270 were in the top 5 at the end of the round. Ranks are shown as of round 20.

| Strategy | Checks, of 18 | Rank | Slots | R a slot, model | Real calls | Real calls and puts | Sharpe ratio | Worst year, any level | Since May 2025 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **N267** Hawkes jumps, checklist stretch and afternoon signed variation | 15 | 2 | 2 | +258.3R | +274.6R | +276.1R | 2.59 | +10.8R | +18.6R |
| **N268** Signed variation, checklist stop-and-reverse and afternoon stretch | 15 | 3 | 2 | +256.6R | +271.7R | +274.2R | 2.60 | +4.8R | +12.2R |
| **N270** Signed variation twice, checklist stop-and-reverse, afternoon stretch and value area | 15 | 7 | 3 | +252.4R | +267.4R | +270.2R | 2.63 | +9.7R | +16.4R |
| **N271** Signed variation, checklist stop-and-reverse and afternoon Dual Thrust | 15 | 11 | 2 | +248.2R | +262.6R | +265.1R | 2.67 | +9.8R | +18.7R |
| **N272** Checklist signed variation and stop-and-reverse, afternoon stretch and signed variation | 15 | 15 | 3 | +244.4R | +260.1R | +262.5R | 2.53 | +7.2R | +11.9R |
| **N273** Stretch, checklist stop-and-reverse and afternoon signed variation | 15 | 16 | 2 | +243.9R | +259.6R | +261.8R | 2.54 | +10.5R | +20.2R |
| **N274** Checklist signed variation, stretch and stop-and-reverse, afternoon signed variation | 15 | 21 | 3 | +237.9R | +253.1R | +255.8R | 2.63 | +14.7R | +22.0R |
| **N275** Signed variation, checklist gap and go and stop-and-reverse, afternoon stretch | 15 | 24 | 3 | +233.1R | +246.8R | +249.4R | 2.77 | +6.8R | +10.6R |

The idea came from asking what separates good breakouts from bad ones. Four things, all known at entry, do most of it: a trending market (Choppiness Index under 38.2), an opening gap the trade's way, yesterday's close on its side of the 20-session average, and a session no more volatile so far than VXN priced. Average R a trade by how many held, and the number of trades, at real call and put quotes:

| Signal | 0 of 4 | 1 of 4 | 2 of 4 | 3 of 4 | 4 of 4 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Signed variation | +0.04R (160) | +0.02R (576) | +0.14R (790) | +0.18R (521) | +0.60R (112) |
| Crabel stretch | +0.10R (120) | −0.01R (369) | +0.14R (530) | +0.30R (376) | +0.56R (88) |
| Hawkes jumps | +0.07R (114) | −0.01R (470) | +0.12R (707) | +0.17R (519) | +0.56R (104) |
| Stop-and-reverse | +0.04R (110) | +0.06R (486) | +0.07R (680) | +0.24R (444) | +0.56R (91) |
| Acceptance | +0.15R (38) | +0.03R (186) | +0.08R (409) | +0.18R (352) | +0.54R (105) |
| Overnight range | +0.00R (96) | +0.01R (396) | +0.08R (691) | +0.17R (532) | +0.51R (111) |

- **The checklist** lets a rule buy only when enough of the four hold. The fourth has a plain reason: once a session is already wild, its options are dear.
- **Two filters beat one.** Requiring three of four makes a signal steadier but trades about half as often. Beside a trending-market signal it fills the second slot just when most things agree.
- **A caution.** The four conditions were found on the same 2020–2026 trades they are tested on, so some of that gap between columns is hindsight.

Two of the ten are not ranked. N266 (+279R) and N269 (+274R) make as much as the leaders, but on the option model 5.3% and 5.2% of their whole-day shuffles fall past 15%, and 5% is allowed.

How sure is the lead? N267 and N251 are level: 2R apart, with a resampled range of about −44R to +38R. Against N242, fifth before this round, N267 is 15R ahead, with a range of about −30R to +56R, before allowing for the 63 variants tried. So these are equals of the old leaders built without the z-score or Camarilla, not proven improvements. Their walk-forward is steadier: unseen years earned 65% to 72% of the tuned ones, against 55% to 63% for the old top 5.

They still win and lose with the old leaders: the daily results of the first five correlate at 0.85 to 0.87 with N251's, and the ten at 0.89 to 0.97 with one another. The slow stretch since spring 2025 holds here too.

What did not make it: buying the dip of a trending day at its average price, following the day's move at 15:30, fading a failed break of yesterday's or the overnight range, and a narrow first hour. The checklist did not help the value area.

## Round 18: no z-score and no Camarilla

The user's brief (24 December 2026): research quant and options strategies people really use, write ten that use neither the z-score nor Camarilla, and keep going until at least one is in the top 5. All of round 17's top 5 used both. 144 variants were logged (Q918–Q1061). N256 and N257 finished the round second and fourth, before strategies that sell options were taken out of the ranking. Ranks are shown as of round 20.

| Strategy | Checks, of 18 | Rank | Options sold | R a slot, model | Real calls | Real calls and puts | Worst year, any level | Scorecard: model · real calls |
| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: | --- |
| **N256** Signed variation, afternoon stretch, value area and Keltner, calm-day puts, stormy-day Hawkes jumps | 17 | out, sells puts | 38% of trades | +402.4R | +418.9R | +242.0R | +23.3R | 4 of 4 · 4 of 4 |
| **N257** Signed variation, afternoon stretch and value area, calm-day puts, stormy-day Hawkes jumps | 17 | out, sells puts | 39% of trades | +393.9R | +410.0R | +233.2R | +21.8R | 4 of 4 · 4 of 4 |
| **N258** Signed variation twice and afternoon value area, calm-day puts, stormy-day stretch | 17 | out, sells puts | 39% of trades | +391.7R | +409.4R | +231.7R | +18.1R | 4 of 4 · 4 of 4 |
| **N259** Hawkes jumps, afternoon stretch and value area, calm-day puts, stormy-day signed variation | 17 | out, sells puts | 39% of trades | +393.3R | +409.2R | +229.8R | +21.6R | 4 of 4 · 4 of 4 |
| **N260** Signed variation twice, calm-day puts, stormy-day overnight range | 17 | out, sells puts | 41% of trades | +379.8R | +396.4R | +217.6R | +19.7R | 4 of 4 · 4 of 4 |
| **N261** Stretch, afternoon signed variation and value area, calm-day puts, stormy-day Hawkes jumps | 17 | out, sells puts | 40% of trades | +380.5R | +397.1R | +219.3R | +17.9R | 4 of 4 · 4 of 4 |
| **N262** Bought only: signed variation, afternoon stretch and value area | 15 | 20 | none | +239.8R | +255.4R | +256.7R | +3.8R | 3 of 4 · 3 of 4 |
| **N263** Bought only: signed variation, overnight range, afternoon stretch and Keltner | 15 | 19 | none | +241.0R | +256.1R | +257.7R | +5.1R | 3 of 4 · 3 of 4 |
| **N264** Bought only: signed variation, acceptance, afternoon stretch and value area | 15 | 31 | none | +221.5R | +235.3R | +236.8R | +5.1R | 3 of 4 · 3 of 4 |
| **N265** Bought only: signed variation with the gap, acceptance, stop-and-reverse and afternoon stretch | 15 | 27 | none | +223.6R | +240.0R | +243.4R | +2.0R | 3 of 4 · 3 of 4 |

N256 to N261 buy on every day and sell two puts on calm days. N262 to N265 only buy. A test in [`test_engine.py`](test_engine.py) makes the z-score and Camarilla code raise an error and checks that all ten still run, because several older rules used a z-score inside another signal.

The ten steadiest signals on their own, at real call and put quotes:

| Signal, one slot, half a move in the money | R | Sharpe ratio | Trades | Worst year |
| --- | ---: | ---: | ---: | ---: |
| Signed variation 30-minute half-life beyond half a noise area, Choppiness Index under 38.2 | +272R | 2.42 | 1,183 | +18R |
| Signed variation beyond half a noise area, Choppiness under 38.2, with the gap | +187R | 2.42 | 570 | +5R |
| Hawkes jump intensities beyond half a noise area, Choppiness Index under 38.2 | +240R | 2.33 | 1,034 | +10R |
| Signed variation 30-minute half-life beyond half a noise area, Choppiness Index under 50 | +302R | 2.28 | 1,870 | +26R |
| Crabel stretch x2 from the open, Choppiness Index under 38.2 | +226R | 2.22 | 988 | +19R |
| Overnight range break, Choppiness Index under 38.2 | +235R | 2.19 | 1,140 | +6R |
| Signed variation 30-minute half-life beyond the full noise area | +264R | 2.17 | 1,548 | +15R |
| Signed variation beyond half a noise area, ADX over 25 | +270R | 2.16 | 1,707 | +11R |
| Signed variation 30-minute half-life beyond half a noise area | +290R | 2.11 | 2,159 | +16R |
| Hawkes jump intensities beyond half a noise area, Choppiness Index under 50 | +256R | 2.11 | 1,654 | +18R |

What built them:
- **Trade only when the market is trending.** Seven breakouts were split by the Choppiness Index at entry. The least choppy quarter earned two to four times as much a trade as the rest. Buying only under 38.2, the index's usual line for a trend, raised the Sharpe ratio of seven of eight signals; Dual Thrust was the exception.
- **The noise area does the z-score's job.** Fresh variation needed the price half a standard deviation from the open. Half a noise area (Zarattini, Aziz and Barbon) works as well.
- **Three breakouts new to this repository:** Crabel's stretch, a Hawkes count of unusually large moves, and yesterday's value area.

How sure is the lead? N256 beats N250, the lowest of round 17's top 5, by 18R a slot at real call and put prices. Resampling its weeks puts that lead between about −30R and +65R, before allowing for the 144 variants tried, so the two are level rather than ranked for certain. N246 still makes 8R more.

These rules replace the z-score and Camarilla; they do not diversify them. The daily results of the six that sell puts correlate at 0.86 to 0.87 with N246's, because any QQQ breakout rule wins and loses on the same days. Bought options make 90% of N256's R at those prices, and the sold puts the rest.

What did not make it:
- **R-Breaker** made the best mixes (up to +250R a slot) but was left out. It draws its lines from yesterday's high, low and close as Camarilla does, and its afternoon trades move with Camarilla's (daily correlation 0.76).
- **Weak on their own:** the Vortex indicator, Ehlers' super smoother, Shiryaev–Roberts drift detection and a monthly ridge without its z-score.
- **No steadier:** ADX over 25, the 20-session trend, meta-labelling, a first-hour range extension, session efficiency, the path signature's Lévy area, the session Aroon and a time-weighted average price trail.

## Round 17: better buying

The user's brief (24 December 2026): keep building on the winners and survivors that pass the video's four tests, buy options rather than sell them, and do not stop until a new one enters the top of the ranking. 105 variants were logged (Q813–Q917). N246, N247, N248 and N250 were in the top 5 at the end of the round.

| Strategy | Checks, of 18 | Options sold | R a slot, model | Real calls | Real calls and puts | Worst year, any level | Scorecard: model · real calls |
| --- | ---: | --- | ---: | ---: | ---: | ---: | --- |
| **N246** Z-score, afternoon Camarilla and fresh variation, calm-day puts, stormy-day acceptance and rolling model | 17 | 34% of trades | +403.2R | +421.7R | +250.3R | +22.9R | 4 of 4 · 4 of 4 |
| **N247** Z-score, afternoon Camarilla and acceptance, calm-day puts, stormy-day fresh variation and rolling model | 17 | 33% of trades | +393.9R | +413.3R | +240.2R | +24.7R | 4 of 4 · 4 of 4 |
| **N248** Z-score, afternoon Camarilla and fresh variation, calm-day puts, stormy-day rolling model | 17 | 36% of trades | +386.9R | +404.0R | +232.2R | +16.6R | 4 of 4 · 4 of 4 |
| **N249** Z-score, afternoon Camarilla and fresh variation, calm-day puts, stormy-day signed jumps and rolling model | 17 | 30% of trades | +336.9R | +353.4R | +222.2R | +15.3R | 4 of 4 · 4 of 4 |
| **N250** Meta-labelled z-score and afternoon Camarilla, calm-day puts, stormy-day stop-and-reverse and rolling model | 17 | 34% of trades | +377.3R | +397.3R | +224.1R | +23.0R | 4 of 4 · 4 of 4 |
| **N251** Bought only: z-score, afternoon Camarilla and fresh variation | 15 | none | +261.0R | +276.9R | +278.1R | +10.0R | 3 of 4 · 3 of 4 |
| **N252** Bought only: z-score, signed jumps, afternoon Camarilla and fresh variation | 15 | none | +247.8R | +265.6R | +267.6R | +8.2R | 3 of 4 · 3 of 4 |
| **N253** Bought only: fresh variation, z-score, afternoon Camarilla and Dual Thrust | 15 | none | +246.0R | +263.9R | +266.1R | +6.8R | 3 of 4 · 3 of 4 |
| **N254** Bought only: z-score, acceptance and afternoon Camarilla | 15 | none | +243.0R | +258.8R | +261.4R | +9.6R | 3 of 4 · 3 of 4 |
| **N255** Bought only: fresh variation, z-score, afternoon acceptance, meta-labelled Camarilla and overnight range | 15 | none | +225.2R | +240.9R | +242.9R | +6.1R | 3 of 4 · 3 of 4 |

N246 to N250 buy on every day and sell two puts on calm days. N251 to N255 only buy.

The ten best signals on their own, at real call and put quotes:

| Signal, one slot, half a move in the money | R | Sharpe ratio | Trades | Worst year |
| --- | ---: | ---: | ---: | ---: |
| Fresh variation | +282R | 2.12 | 1,917 | +14R |
| Two speeds of z | +268R | 2.04 | 1,947 | +6R |
| Meta-labelled z-score | +243R | 2.17 | 1,242 | +2R |
| Session Aroon | +240R | 1.86 | 1,890 | +10R |
| Meta-labelled z-score inside its entry window | +240R | 2.14 | 1,239 | +2R |
| Afternoon Camarilla, out at 15:55 | +232R | 2.21 | 1,038 | +2R |
| Range growth and close location | +232R | 1.71 | 1,966 | −2R |
| Fresh variation from 13:00, out at 15:55 | +225R | 1.96 | 976 | +1R |
| Two speeds of z, entries from 13:00 | +223R | 2.16 | 987 | +11R |
| Fresh variation, entries from 13:00 | +218R | 2.06 | 976 | +9R |

What built them:
- **A faster version of a winner.** Signed jumps (round 16) weigh the whole session equally. Fresh variation lets a 5-minute move count half as much after 30 minutes, and made +282R on one slot against +227R.
- **Acceptance** trades rarely (999 times in seven years). On N246's stormy days it adds 18R a slot to N248, at a slightly higher Sharpe ratio.
- **Meta-labelling** keeps a breakout only when a model expects that kind of breakout to go on. It made more than the variance-ratio filter on the z-score, with the same Sharpe ratio.

How sure is the lead? N246 beats N236 by 24R a slot at real call and put prices. Resampling its weeks puts that lead between about 0 and +50R, before allowing for the 105 variants tried, and the two move together (correlation 0.92). So it is a better candidate, not a proven one. Bought options make 91% of N246's R at those prices.

What did not work:
- **Selling one put instead of two** made more at real put prices (up to +284R a slot) but fell short of this repository's own bar on the model, so it ranks lower. That bar rewards sold puts at prices the real evidence does not support: a calm-day short put makes +314R on the model and +41R at real put prices.
- **Weak on their own:** breakouts only on sessions already moving more than VXN priced, a weekly anchor, and a ridge regression on random Fourier features (Kelly, Malamud and Zhou).
- **No steadier:** a TWAP band, the variance ratio on signals other than the z-score, and selling afternoon options at 15:45 or 15:55 instead of 15:30.

## Round 9: the highest R per slot

Round 9 ranked strategies by R per slot alone. Its top 3 make the most R on a single slot, but pass 2 of the 4 scorecard tests. The [dashboard](#dashboard-and-api) still shows them.

<p align="center">
  <img src="docs/assets/dashboard-verdict.png" alt="Dashboard: verdict tab with round 9's top 3 naked 0DTE strategies from January 2020 to November 2026, every year positive, N149 at +519.4R a slot" width="900">
</p>

**The top 3 hold on four years they had never seen; costs, option prices, a thin 2026 and the search behind them are the weak parts.** The new top 3 by R per slot from January 2020 to November 2026 are **N149 (+519.4R), N142 (+513.5R) and N115 (+511.2R)**, all Keltner breakouts on EMA30 holding one option at a time. N145 is fourth, 1.1R behind N115. On 2020–2023 each earns 86% to 99% of the yearly pace it showed on 2024–2026, every year is positive, all 243 neighbouring settings make money, and no coin-flip control comes close. The checks that fail are the same ones that failed before: dearer options or wider spreads turn 2026 negative, the walk-forward loses 2026, and the deflated Sharpe at 230 tries is under 2%.

| Claim | 2024–2026 test (round 8) | N149 | N142 | N115 | Status |
| --- | --- | --- | --- | --- | --- |
| Profitable on 2020–2023 (never run before) | +238.5R / +228.4R / +217.1R in 2024–Nov 2026, about +74R to +82R a year | +280.9R, PF 1.39 | +285.1R, PF 1.48 | +294.1R, PF 1.42 | Confirmed |
| Profitable on 2024–2025 | +230.5R / +212.9R / +214.4R | +230.5R, PF 1.67 | +212.9R, PF 1.74 | +214.4R, PF 1.65 | Confirmed |
| Profitable on 2026 to 30 Nov | +8.0R / +15.5R / +2.7R | +8.0R, PF 1.05 | +15.5R, PF 1.13 | +2.7R, PF 1.02 | Confirmed, thin |
| Every year positive | 3 of 3 (2024–2026) | 7 of 7 | 7 of 7 | 7 of 7 | Confirmed |
| Still profitable with $0.02 half spreads and $0.65 fees | +194R to +198R a slot (round 8’s top 3) | +386.7R, 2026 lost | +401.3R, every year positive | +379.9R, 2026 lost | Partial |
| Still profitable with options 10% dearer | +143R to +152R a slot (round 8’s top 3) | +295.2R, 2021 and 2026 lost | +315.9R, 2026 lost | +294.1R, 2026 lost | Partial |
| All 243 neighbouring settings profitable in each period | not tested | 243 · 243 · 128 of 243 | 243 · 243 · 176 | 243 · 243 · 103 | Partial |
| Beats random-direction controls | 0 of 200 at or above | 0 of 200 | 0 of 200 | 0 of 200 | Confirmed |
| Weekly-bootstrap R per trade above zero on 2020–2023 | +0.085 to +0.337 (2024–2026) | +0.086 to +0.247 | +0.113 to +0.293 | +0.094 to +0.272 | Confirmed |
| Anchored walk-forward 2021–2026: every year positive | not tested | 2026 −4.4R (sum +427.1R) | 2026 −1.4R (sum +417.3R) | 2026 −3.7R (sum +350.3R) | Partial |
| Deflated Sharpe above 50% at every trial count | 5.0–5.5% at 230 | 93.8% (N = 10) to 1.3% (N = 230) | 96.6% to 1.9% | 91.9% to 0.7% | Failed |

**Confirmed** means it holds for all three, and where the earlier test claimed a size, at least 60% of that size (for 2020–2023, of the yearly pace); **partial** means it holds in total but not in every year, or for only some of the three; **failed** means it does not hold. The three neighbourhood numbers count settings profitable on 2020–2023, 2024–2025 and 2026. The 2024–2026 column is round 8’s published result; N142 and N115 were not in its top 3, so the cost rows quote round 8’s top 3.

<p align="center">
  <img src="docs/assets/equity-curve.png" alt="Cumulative R from January 2020 to 30 November 2026 for N149, N142 and N115, one option at a time, with 2024, the kill-test year, shaded" width="900">
</p>

**Which was best.** On the yardstick every round has used, R per slot over the whole window, N149 is first, but the first four sit within 9.3R of +519.4R, and their daily results correlate at 0.96–0.97. On the verification suite **N142 is the sturdiest**: the highest profit factor of the three (1.51), the smallest drawdown (24.1R), the only one that keeps every year positive with $0.02 spreads, 176 of 243 neighbours profitable in 2026, and the highest deflated Sharpe. N115, the plain EMA30 channel with no side rule, earns the most on 2020–2023 (+294.1R) and the least in 2026 (+2.7R).

## What round 9 changed

- **The window starts on 2 January 2020**, not 2 January 2024: 1,708 tradable sessions to 30 November 2026, against 714. 2020–2023 had never been run for any strategy; round 7 had run a 2020–2023 hold-out on its top 5 only, and that file was deleted in December 2026.
- **Only the survivors were re-tested.** The kill line is the +127R a slot drawn on the scoreboard chart in December 2026; with it, N21, N86, N106, N122, N140, N147, N158 and N160 are killed in 2024 (all between +119.6R and +127R). The 10 strategies over +127R that lost money in 2026 stay killed. That leaves 11.
- **No goal line.** Round 8’s +208R a slot was a 2024–2026 total. Round 9 ranks the survivors by R per slot over the whole window, and keeps round 7’s rule that any losing year kills; all 11 pass it from 2020 on.
- **NasdaqBacktests’ verification suite.** [`verify.py`](verify.py) now runs every survivor through the headline periods, costs, the option model, the entry window, a 243-setting neighbourhood, an anchored walk-forward, 200 random-direction controls, a weekly bootstrap, the deflated Sharpe and the fragility measures: 5,126 full runs, plus 160 for the trial Sharpes.
- **The top 3 changed.** Round 8’s were N149, N145 and N148, by R per slot over 2024–2026. From 2020 they are N149, N142 and N115; N145 is fourth and N148 seventh.

## All 11 survivors, January 2020 – November 2026

| Strategy | 2020 | 2021 | 2022 | 2023 | 2024 (kill test) | 2025 | 2026 to 30 Nov | **Jan 2020 – Nov 2026, per slot** | PF | Max DD | Coin flips at or above | Neighbours profitable 2020–23 | Deflated Sharpe at 230 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **N149** One slot: three speeds, puts always, calls with the day | +27.7R | +24.3R | +104.1R | +124.8R | +139.0R | +91.5R | +8.0R | **+519.4R** | 1.43 | 30.0R | 0 of 200 | 243 of 243 | 1.3% |
| **N142** Keltner EMA30: puts always, calls on clear up days | +39.7R | +25.1R | +98.3R | +121.9R | +137.0R | +76.0R | +15.5R | **+513.5R** | 1.51 | 24.1R | 0 of 200 | 243 of 243 | 1.9% |
| **N115** Keltner on EMA30 | +32.7R | +37.8R | +101.0R | +122.7R | +137.4R | +76.9R | +2.7R | **+511.2R** | 1.44 | 33.1R | 0 of 200 | 243 of 243 | 0.7% |
| **N145** Keltner EMA30: calls at 2.5 ATR, puts at 2 ATR | +38.8R | +20.5R | +87.5R | +127.7R | +136.1R | +83.3R | +16.2R | **+510.1R** | 1.52 | 23.2R | 0 of 200 | 243 of 243 | 1.7% |
| **N141** Keltner EMA30: puts always, calls with the day | +33.7R | +14.7R | +104.5R | +126.5R | +138.2R | +76.5R | +9.8R | **+503.9R** | 1.45 | 30.8R | 0 of 200 | 243 of 243 | 1.2% |
| **N146** Keltner EMA30: puts always, calls with the day and out of chop | +27.4R | +17.9R | +92.8R | +126.8R | +130.7R | +81.2R | +14.8R | **+491.5R** | 1.45 | 30.2R | 0 of 200 | 243 of 243 | 0.9% |
| **N148** One slot: three speeds, each with the day and out of chop | +30.9R | +24.3R | +84.2R | +94.4R | +127.6R | +78.0R | +27.1R | **+466.5R** | 1.44 | 30.5R | 0 of 200 | 243 of 243 | 1.0% |
| **N129** One slot: the three channel speeds, each with the day | +30.3R | +17.6R | +102.7R | +91.1R | +132.4R | +75.1R | +14.9R | **+464.2R** | 1.40 | 29.9R | 0 of 200 | 243 of 243 | 0.7% |
| **N126** Keltner on EMA30 with the day's direction | +33.6R | +10.2R | +101.8R | +95.6R | +131.7R | +65.0R | +13.2R | **+451.0R** | 1.42 | 34.1R | 0 of 200 | 243 of 243 | 0.6% |
| **N109** Two slots shared by N91's playbooks (cheaper adds), two options | +26.6R | +15.9R | +91.1R | +123.8R | +129.7R | +47.4R | +1.6R | **+436.1R** | 1.44 | 28.7R | 0 of 200 | 243 of 243 | 0.2% |
| **N132** Keltner on EMA30, sold by 15:00 | +8.8R | +5.0R | +57.0R | +79.5R | +128.8R | +52.0R | +2.4R | **+333.6R** | 1.31 | 34.5R | 0 of 200 | 243 of 243 | 0.1% |

Per slot; N109’s two options halve its +872.2R. Max DD is per slot, marked every minute.
- **Every survivor makes money in every year.** The weakest years are 2021 (+5.0R to +37.8R) and 2026 (+1.6R to +27.1R); the strongest are 2022–2024.
- **The order barely moves.** The first six are within 28R of each other over seven years. N148, the steadiest in round 8’s stress tests, falls to seventh because its day-and-chop filter on both sides gave up more in 2022–2023 than it saved in 2026.
- **Same family.** Ten of the 11 are Keltner channels on EMA30, alone or sharing a slot with EMA40 and EMA20; N109 mixes Keltner with z-score and noise-area breakouts.

## Round 9's top 3, exactly

All three share NasdaqBacktests’ definitions:
- completed 5-minute candles, overnight history in the indicators;
- entries at the open of the minute after the signal candle closes, from 10:00, the last signal before 15:00;
- full NYSE sessions only.

All three **buy one option at a time**: a call for a long signal, a put for a short one, **0.25 expected moves out of the money**, sold at **15:30** at the latest. None has a stop on the option: the premium is the stop.

| Part | Rule |
| --- | --- |
| Keltner | EMA(n) ± 2 × ATR14 of 5-minute candles, ATR the simple average of true range. A close above the upper line buys the call, below the lower line the put; a close back through the EMA sells it. Re-armed after a close back inside the channel. |
| Shared slot | N149 only: three channels (EMA30, then EMA40, then EMA20) take turns in one option slot. A signal that finds the slot taken is skipped; at the same minute, the channel listed first wins. |
| Calls and puts | N149 and N142: a put on every break of the lower line; a call only while the day’s direction rule holds. N115 takes both sides. |
| Day’s direction | The standardised move since the open: ln(close ÷ 09:30 open) over VXN’s expected move to that minute on the variance clock. N149: a call only while it is above 0. N142: only while it is above +0.5. |
| Strike | Expected move = spot × at-the-money vol × √(variance left to 16:00). Strikes rounded to $1. |
| Costs | $0.01 half bid/ask plus $0.40 commission and fees per contract, on each side ($0.014 per option per side). |

| Strategy | Signals | Strike | Options open | Written |
| --- | --- | --- | --- | --- |
| **N149** | Keltner on EMA30, then EMA40, then EMA20, sharing one slot: puts on every break, calls only with the day. | 0.25 out | 1 | Round 8 |
| **N142** | Keltner on EMA30: puts on every break, calls only on clear up days (day move above +0.5). | 0.25 out | 1 | Round 8 |
| **N115** | Keltner on EMA30, calls and puts. | 0.25 out | 1 | Round 6 |

## What it takes to run round 9's top 3

All three hold **one option at a time**. From 2020 they trade 1.4 to 1.7 times a session and buy QQQ options a quarter of an expected move out of the money.

| Strategy | Trades | Trades a session | Average premium (1R), per contract | Middle 80% of premiums | Largest premium | Average by year, 2020 → 2026 |
| --- | --- | --- | --- | --- | --- | --- |
| **N149** | 2,876 | 1.68 | $76 | $34–$126 | $366 | $56 · $60 · $80 · $57 · $69 · $92 · $130 |
| **N142** | 2,429 | 1.42 | $78 | $36–$128 | $344 | $59 · $62 · $82 · $57 · $70 · $94 · $129 |
| **N115** | 2,775 | 1.62 | $75 | $34–$124 | $372 | $57 · $60 · $80 · $55 · $68 · $90 · $127 |

- **1R is the premium plus costs**, the most one trade can lose. One contract of N149 risked $76 on average; at most $366.
- **Premiums follow QQQ and VXN.** 2022’s high volatility made options dearer than 2023’s; QQQ’s rise doubled them by 2026.
- **The money needed at once is one premium**, plus whatever margin and buffer your broker requires for buying options. A run of losses is a different number: the worst drawdowns were 24.1R (N142) to 33.1R (N115), about $1,900 to $2,500 a contract at the average premium and $3,100 to $4,200 at 2026’s.

## The verification suite

[`verify.py`](verify.py) runs NasdaqBacktests’ verification suite on all 11 survivors, January 2020 to 30 November 2026, and writes [`results/verify.json`](results/verify.json). Each row is a complete run of the strategy, so later signals change with it, as in NasdaqBacktests. The 5,126 runs go to every core but four.

| Family | What changes | Runs per strategy | NasdaqBacktests’ counterpart |
| --- | --- | --- | --- |
| Headline periods | Nothing | 1 | 2020–23, 2024–25, 2026, all of it; every year positive |
| Costs | $0.02 half spread and $0.65 fees; $0.05 (a fast market); $0.005 and $0.10 (a low-cost broker) | 3 | Slippage and spread tables |
| Volatility level | Every option priced at 0.9×, 1.1× and 1.2× the calibrated volatility | 3 | Extra test: the option model |
| Opening, smile and wings | 09:35 volatility 20% dearer; flat smile; 1.5× the smile; the one-day put wing; a flat call wing | 5 | Extra test: the option model |
| Strike | 0.25 expected moves nearer and further | 2 | Stop-distance rows |
| Exit time | 15:00, 15:30 and 15:55 (two besides the base) | 2 | The 15:55 exit |
| Entry window | First entry 09:45, 10:15 or 10:30; last signal 14:30 or 14:45 | 5 | Window table |
| Neighbourhood | Channel EMA ×0.8 / ×1 / ×1.2 × band −0.25 / 0 / +0.25 ATR × strike −0.25 / 0 / +0.25 × exit 15:00 / 15:30 / 15:55 × first entry −15 / 0 / +15 minutes | 243 | The 243-setting neighbourhood |
| Walk-forward | Each year 2021–2026, the best of those 243 on 2020 up to the year before, traded that year; and across the 11, the best of them by the same rule | — | Anchored walk-forward |
| Random direction | A seeded coin picks call or put at every signal | 200 | Random-direction controls |
| Weekly bootstrap | Weeks of trades resampled with replacement: 2020–2026, 2020–2023, 2024–2026 | 10,000 samples | Weekly-bootstrap interval |
| Deflated Sharpe | Bailey & López de Prado at 10, 100, 230 (every variant tried) and 1,000 trials | — | Deflated Sharpe |
| Fragility | Without the best 5% of trades; longest losing streak; longest wait for a new high; how trades end | — | Fragility table |

The neighbourhood steps reach every playbook: in N149 the three channels become EMA24/32/16 or EMA36/48/24 together, and in N145 both bands move. CSCV is left out, as NasdaqBacktests dropped it.

## Round 9's results in detail

Every figure in this section is read from the committed [`results/verify.json`](results/verify.json), so it can be checked without downloading market data. Each survivor’s entry holds `periods`, `stress`, `neighbourhood` (all 243 settings in `grid`), `walk_forward`, `random`, `bootstrap`, `deflated_sharpe` and `fragility`; `cross_walk_forward` is the pick across survivors. For example, `python -c "import json; print(json.load(open('results/verify.json'))['strategies'][0]['walk_forward'])"` prints N149’s walk-forward.

### By period

| Period | N149 | N142 | N115 |
| --- | --- | --- | --- |
| 2020–2023 (never run before) | +280.9R, PF 1.39, DD 24.3R, 1,708 trades | +285.1R, PF 1.48, DD 21.4R, 1,427 trades | +294.1R, PF 1.42, DD 29.6R, 1,641 trades |
| 2024–2025 (2024 the kill test) | +230.5R, PF 1.67, DD 28.0R, 816 trades | +212.9R, PF 1.74, DD 24.1R, 701 trades | +214.4R, PF 1.65, DD 33.1R, 792 trades |
| 2026 to 30 Nov | +8.0R, PF 1.05, DD 30.0R, 352 trades | +15.5R, PF 1.13, DD 23.7R, 301 trades | +2.7R, PF 1.02, DD 27.7R, 342 trades |
| Jan 2020 – Nov 2026 | **+519.4R**, PF 1.43, DD 30.0R, 2,876 trades | **+513.5R**, PF 1.51, DD 24.1R, 2,429 trades | **+511.2R**, PF 1.44, DD 33.1R, 2,775 trades |

<p align="center">
  <img src="docs/assets/yearly.png" alt="Net R by year 2020 to 2026 for N149, N142 and N115" width="900">
</p>

- **2020 and 2021 are the weak early years** (+24R to +40R each), **2022 and 2023 the strong ones** (+91R to +125R). Puts paid in both; calls paid most in 2023’s rally.
- **2024 is still the best year** for all three, the year they were selected on. 2026 is the thinnest: PF 1.02 to 1.13.
- **The profit factor is lower on the unseen years** (1.39–1.48 against 1.65–1.74 on 2024–2025), while win rates stay at 27% to 29%.

### Robustness (R per slot, January 2020 – November 2026)

<p align="center">
  <img src="docs/assets/stress.png" alt="R per slot under every stress test for N149, N142 and N115: green every year positive, teal positive with a losing year" width="900">
</p>

| Test | N149 | N142 | N115 |
| --- | --- | --- | --- |
| Base (calibrated model, $0.01 half spread, $0.40 fees) | **+519.4R** | **+513.5R** | **+511.2R** |
| $0.02 half spread and $0.65 fees | +386.7R (2026 lost) | **+401.3R** | +379.9R (2026 lost) |
| $0.05 half spread and $0.65 fees (a fast market) | +98.9R (2020, 2021, 2026 lost) | +157.3R (2020, 2021, 2026 lost) | +96.5R (2020, 2021, 2026 lost) |
| Low-cost broker ($0.005, $0.10) | **+609.0R** | **+588.9R** | **+600.1R** |
| Volatility × 0.9 | **+803.0R** | **+749.5R** | **+760.5R** |
| Volatility × 1.1 | +295.2R (2021, 2026 lost) | +315.9R (2026 lost) | +294.1R (2026 lost) |
| Volatility × 1.2 | +124.4R (2020, 2021, 2026 lost) | +161.8R (2020, 2021, 2026 lost) | +124.3R (2020, 2021, 2026 lost) |
| Opening volatility 20% dearer | **+519.4R** | **+513.5R** | **+511.2R** |
| Flat smile | **+513.1R** | **+515.8R** | **+510.3R** |
| 1.5 × the smile | **+533.6R** | **+523.9R** | **+523.5R** |
| One-day put wing (c = 0.06) | **+515.0R** | **+515.4R** | **+510.4R** |
| Flat call wing | **+513.5R** | **+506.7R** | **+505.0R** |
| Strike 0.25 nearer (at the money) | **+415.8R** | **+392.9R** | **+385.1R** |
| Strike 0.25 further | +533.1R (2026 lost) | **+513.6R** | +512.7R (2026 lost) |
| Exit 15:00 | +344.0R (2026 lost) | +332.9R (2021 lost) | **+330.5R** |
| Exit 15:55 | +482.3R (2026 lost) | +508.2R (2026 lost) | +487.7R (2026 lost) |
| First entry 09:45 | **+508.3R** | **+518.6R** | **+516.6R** |
| First entry 10:15 | **+477.5R** | **+465.8R** | +466.1R (2026 lost) |
| First entry 10:30 | +476.5R (2026 lost) | **+467.2R** | +470.1R (2026 lost) |
| Last signal 14:30 | +500.0R (2026 lost) | **+495.6R** | +493.4R (2026 lost) |
| Last signal 14:45 | **+525.2R** | **+520.5R** | **+509.6R** |

Bold marks a run with every year from 2020 to 2026 positive.
- **Every one of the 60 stressed runs makes money over the seven years.** The smallest is +96.5R (N115 with $0.05 half spreads).
- **The option price decides it, as before.** Options 10% dearer take 38% to 43% off and turn 2026 negative for all three; 20% dearer, or a fast market’s $0.05 half spread, leave about a fifth to a third and lose 2020, 2021 and 2026.
- **The smile, the wings, the opening and the entry window barely matter:** within 48R of the base, mostly much less. Starting at 09:45 is as good as 10:00, as NasdaqBacktests found for its window.
- **N142 keeps every year positive in 15 of the 20 stressed runs, N149 and N115 in 11.** 2026 is the year that goes first.

### Neighbourhood

<p align="center">
  <img src="docs/assets/neighbourhood.png" alt="Heat grids of 243 settings around each of N149, N142 and N115, coloured by 2020 to 2023 R per slot; every tile is profitable" width="900">
</p>

**All 243 settings of each strategy are profitable on 2020–2023 and on 2024–2025.** 2026 splits them: 128 (N149), 176 (N142) and 103 (N115) of 243 are profitable that year, and 84, 98 and 58 keep all seven years positive. The weakest settings make +57.4R, +61.5R and +54.9R a slot on 2020–2023 (medians +241.6R, +220.2R, +220.2R); on 2024–2025 the weakest make +73.6R to +84.4R. The base settings rank 19th, 14th and 5th of their 243 by total R: the strategies sit on a broad plateau, not a spike, and the plateau’s best corner (EMA × 1.2, strike +0.5, exit 15:55) is where the walk-forward goes.

### Walk-forward

Each year from 2021, the setting with the most R on 2020 up to the year before, among each strategy’s 243, traded that year (R per slot):

| Year | N149 picked | Its setting | N149 fixed | N142 picked | N142 fixed | N115 picked | N115 fixed |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2021 | +30.9R | EMA ×1.2 · band +0.25 · strike +0.5 · exit 15:55 · first entry 10:15 | +24.3R | +28.1R | +25.1R | +27.7R | +37.8R |
| 2022 | +143.5R | EMA ×1.2 · band +0.25 · strike +0.5 · exit 15:55 | +104.1R | +138.2R | +98.3R | +120.8R | +101.0R |
| 2023 | +78.6R | EMA ×1.2 · strike +0.5 · exit 15:55 | +124.8R | +88.0R | +121.9R | +62.4R | +122.7R |
| 2024 | +136.4R | EMA ×1.2 · strike +0.5 · exit 15:55 | +139.0R | +118.8R | +137.0R | +92.5R | +137.4R |
| 2025 | +42.0R | EMA ×1.2 · band −0.25 · strike +0.5 · exit 15:55 | +91.5R | +45.5R | +76.0R | +50.7R | +76.9R |
| 2026 | −4.4R | EMA ×1.2 · band −0.25 · strike +0.5 · first entry 09:45 | +8.0R | −1.4R | +15.5R | −3.7R | +2.7R |
| Sum | **+427.1R** | | +491.7R | **+417.3R** | +473.8R | **+350.3R** | +478.5R |

- **The procedure keeps five of six years positive and loses 2026** for all three, by 1.4R to 4.4R.
- **It earns 73% to 88% of the fixed settings**, the same pattern as NasdaqBacktests, where the video’s frozen setting beat the procedure said to have found it. The rule chases the plateau’s best corner (slower channel, further strike, later exit), which led on 2020–2022 and lagged after.
- **Across the 11 survivors**, picking each year the one with the most R per slot so far gives N142 for 2021, N115 for 2022–2025 and N149 for 2026: **+471.2R** over 2021–2026, against +491.7R for N149 held throughout. Every year is positive.

### Luck tests

<p align="center">
  <img src="docs/assets/random-direction.png" alt="Histograms of 200 coin-flip runs for N149, N142 and N115, centred near +220R to +235R, with each strategy above +510R on the right" width="900">
</p>

- **Random direction:** on the same entries with a seeded coin choosing call or put, the medians are +234.4R (N149), +227.8R (N142) and +217.5R (N115); 5th to 95th percentile about +122R to +324R; the best runs +345.0R, +365.5R and +327.7R. **None of the 600 runs reaches its strategy.** The coin flips earn 42% to 45% of each total: buying 0DTE options when these channels break pays on this model whichever way, and the direction adds the rest.
- **Weekly bootstrap:** 362 weeks, 10,000 resamples. 95% intervals of R per trade: **+0.111 to +0.253** (N149), **+0.135 to +0.294** (N142), **+0.110 to +0.261** (N115). On 2020–2023 alone (209 weeks): +0.086 to +0.247, +0.113 to +0.293, +0.094 to +0.272, all above zero.
- **Deflated Sharpe:** annualised Sharpe of daily R 1.85, 1.92 and 1.81. The probability that it beats the best of N lucky tries:

  | N tries | N149 | N142 | N115 |
  | --- | --- | --- | --- |
  | 10 | 93.8% | 96.6% | 91.9% |
  | 100 | 8.5% | 11.6% | 5.8% |
  | 230 (through Round 9) | **1.3%** | **1.9%** | **0.7%** |
  | 1,000 | 0.0% | 0.0% | 0.0% |

  The spread of trial Sharpes is that of all 160 strategies on 2024. Counting every try through Round 9, these results are about what the best of 230 lucky strategies would show. Four more profitable years raise the Sharpe ratio but do not shrink the trial count.

### Fragility

| Measure | N149 | N142 | N115 |
| --- | --- | --- | --- |
| Without the best 5% of trades | **−460.4R** (144 trades) | **−336.9R** (121) | **−440.3R** (139) |
| Without the best 20 trades | +214.7R | +216.3R | +192.9R |
| Best 5 days, share of the total | 25% | 25% | 27% |
| Longest losing streak | 18 trades, 14 May – 1 Jun 2026 | 19 trades, 13 – 29 May 2026 | 19 trades, 29 Apr – 12 May 2025 |
| Longest wait for a new equity high | 234 days, 26 Apr – 16 Dec 2021 | 237 days, 23 Apr – 16 Dec 2021 | 268 days, 22 Mar – 15 Dec 2021 |
| How trades end | 2,210 back through the EMA · 666 at 15:30 | 1,882 · 547 | 2,106 · 669 |
| Calls / puts, 2020 – Nov 2026 | +99.3R / +420.2R | +96.0R / +417.5R | +97.8R / +413.4R |

- **The right tail is the strategy.** Without the best 5% of trades all three lose 337R to 460R; NasdaqBacktests’ strategy lost 68.7R the same way. A bought option loses at most 1R and has no cap above, so this is the shape to expect, but it means a missed big day costs much more than a bad one.
- **Puts make about 81% of the profit.** Calls paid in 2022–2024 (+32R to +67R a year) and lost in 2020, 2025 and 2026. The real-quote check covers calls only.
- **2021 was the long flat stretch:** eight to nine months without a new high, in a calm, rising market.
- **Three strategies, one bet.** Their daily results correlate at 0.96–0.97.

## How a backtest runs

```mermaid
flowchart TB
    DATA["Nasdaq-QQQ-Options-Data<br/>rebuild.py"] -->|"qqq_m1.pkl · daily.csv · OPRA grid"| OB["../OptionsBacktests/data<br/>(or QQQ_DATA)"]
    OB --> PREP["engine.prepare()<br/>M5 candles · sessions · realised variance"]
    CLK["data/vol_profile.json<br/>the variance clock"] --> PREP
    PREP --> ENG["engine.run(strategy)<br/>signals · strike · option value each minute"]
    SRCH["search.py (round 2)<br/>77 variants → results/search.jsonl"] -->|"picks N21–N27"| STR
    ENG --> SRCH
    STR["strategies.py<br/>392 strategies"] --> RUN["run.py<br/>Rounds 1–9 use a return cutoff · Rounds 10–29 run in full"]
    ENG --> RUN
    RUN --> RES["results/results.json<br/>392 entries · 11 Round 9 survivors"]
    RES --> VER["verify.py<br/>NasdaqBacktests' suite on survivors and scorecard entries<br/>stress · window · 243 neighbours · walk-forward<br/>coin flips · bootstrap · DSR · fragility"]
    OB -->|"OPRA 0DTE call asks"| RC["realcheck.py<br/>calls at real asks · put wing"]
    VER --> SC["scorecard.py<br/>model and OPRA fit"]
    RC --> SC
    SC --> RANK["recheck.py<br/>Buy-only ranking by checks passed, then R per slot"]
    RANK --> REP["report.py"]
    SC --> REP
    VER --> REP
    RC --> REP
    REP --> DASH["results/dashboard.json"]
    REP --> PNG["docs/assets/*.png"]
    DASH --> APP["app.py<br/>127.0.0.1:8767"]
    ENG -->|"/api/day"| APP
    APP --> UI["ui/ dashboard<br/>Chart.js · FearGreedFlow dark"]
```

1. **Prepare once.** `prepare()` builds M5 candles labelled by their close time, the full NYSE sessions, a sessions × slots matrix of closes, each session’s 09:30 open and previous close, and the variance each session has realised since 09:30 at every minute. The arrays are saved in `data/cache/` and shared by every worker.
2. **Vectorise the signals.** A strategy turns the M5 series into boolean long and short matrices of shape *sessions × slots*, with optional exit and stop matrices.
3. **Walk each session.** One position at a time per playbook, and at most `max_open` options across playbooks when a strategy sets a cap. At a signal the engine picks the strike, prices the option, and values it at every minute’s open, high, low and close until the exit.
4. **Compile and reuse.** Option pricing and the minute-by-minute walk are compiled to machine code with [Numba](https://numba.pydata.org). A finished run is kept in `data/cache/`, so a playbook shared by several strategies is simulated once. Changing the engine, the strategies or the price files starts a new cache, and the folder is safe to delete.
5. **Measure.** Each trade records its strike, premium, exit value, R and exit reason, and its minute-by-minute mark-to-market, so drawdown includes open losses. The marks of overlapping options add up.

## The option model

No free source has intraday QQQ option quotes for 2019–2026, so the engine prices every option. The model is OptionsBacktests’, unchanged; fitted to the quotes in [Nasdaq-QQQ-Options-Data](https://github.com/Darthh/Nasdaq-QQQ-Options-Data).

| Piece | What it is |
| --- | --- |
| Volatility level | The previous session’s VXN close × 0.791 at 10:00, falling to 0.633 at 14:00 (flat outside 10:00–14:45), fitted to OPRA at-the-money asks |
| Same-day factor | × 1.096 · q^0.343, with q = variance QQQ realised since 09:30 ÷ what VXN expected by then |
| The clock | A session holds 55.2% of a close-to-close day’s variance, 17.8% of it by 10:00 |
| Smile | Leg vol ÷ at-the-money vol = 1 + c · min(\|z\| − z₀, cap)²: puts c = 0.192 from the money, calls c = 0.159 past one move, capped at 1.40 and 2.20 moves |
| Sticky strike | The smile is centred on spot^0.75 × open^0.25 |

**The real-money check for single options.** [`realcheck.py`](realcheck.py) checks what this repository trades: **single 0DTE calls bought at real OPRA asks** (plus the $0.40 fee) at every grid hour from 10:00 to 14:45 on 94 sessions, November 2025 to June 2026, held to the 16:00 expiry, against the engine’s R for the same strike at the same minute.

<p align="center">
  <img src="docs/assets/real-check.png" alt="R per call held to expiry: real OPRA asks against the model, at the money and 0.25, 0.5 and 1 expected moves out" width="900">
</p>

| Strike | Calls | Real R / model R, all hours | At 10:00 only | Model price ÷ real ask |
| --- | --- | --- | --- | --- |
| At the money | 564 | +0.067 / +0.080 | +0.018 / +0.031 | 1.03 |
| 0.25 moves out (N115, N106, N124, N121) | 564 | +0.106 / +0.108 | −0.011 / −0.024 | 1.06 |
| 0.5 moves out (N125) | 564 | +0.146 / +0.150 | +0.016 / −0.067 | 1.12 |
| 1 move out | 555 | +0.213 / +0.268 | −0.233 / −0.303 | 1.26 |

- **At round 9’s strikes, the model’s R is within 0.004R a trade of the real R** (0.002R at a quarter move, 0.004R at half). One move out it is kinder by 0.055R.
- **The model is not cheap.** It prices calls at or above the real ask (median 1.03× at the money, 1.26× one move out).
- **What the free data cannot check:** same-day puts (the grid has calls only; see [the put prices](#the-put-prices)), which make nearly all of round 9’s profit; exits before expiry, which is how every round 9 trade ends; and the price level before November 2025. End-of-day one-day options sat at 0.82 × VXN in 2024 and 0.76 in 2026, so the volatility × 1.1 stress is the fair test for 2024. Before 2024 there is no calibration at all: 2020–2023 options get the same multiple of VXN, so a year whose one-day options sat dearer against VXN is priced too cheap by that much.

## Fills, costs and measurement

| Item | Model |
| --- | --- |
| Entry | Model mid at the open of the minute after the signal candle, plus $0.01 half bid/ask and $0.40 per contract. |
| Mark | Model value at every minute’s close, with that minute’s volatility, same-day factor and sticky-strike smile. |
| Option stops and targets | Checked on the option’s value at the minute’s high and low (its worst and best price). They fill at the level, or at the minute’s open if it gapped past. |
| Time stop | An option still worth less than its entry this many minutes after entry is sold at that minute’s open (N49 only). |
| Position cap | A strategy with several playbooks can cap the options open across them; a signal that finds every slot taken is skipped, and the playbook listed first wins a tie. A skipped trade leaves its playbook’s later trades as simulated. |
| Exit | Model value at the exit minute less the same costs. A bought option not worth its closing costs is left to expire; held to 16:00, it settles at intrinsic value. |
| R, bought | (proceeds − premium) ÷ premium, costs included: never below −1R, no cap above. |
| R, sold | (credit − buy-back) ÷ 1R, with 1R = (stop − 1) × credit + both sides’ costs. The worst sold trade lost 1.02R. |
| Drawdown | Peak to trough of equity marked at every minute close, open options included; overlapping options add up. |

## The first 160 strategies

<p align="center">
  <img src="docs/assets/scoreboard.png" alt="The ten best of the first 160 strategies: 2024 R per option slot against a +127R kill line drawn for this chart, with the January 2020 to November 2026 R per slot for the 11 survivors" width="900">
</p>

**The top 10 of 160, by R per slot from January 2020 to November 2026.** Every result is in [`results/results.json`](results/results.json).

| Strategy | Round | Trade | 2024 per slot (kill test) | 2025 | 2026 | Jan 2024 – Nov 2026 per slot | Jan 2020 – Nov 2026 per slot | Result |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| N149 One slot: three speeds, puts always, calls with the day | 8 | bought | +139.0R | +91.5R | +8.0R | +238.5R | +519.4R | survived, every year 2020–2026 positive |
| N142 Keltner EMA30: puts always, calls on clear up days | 8 | bought | +137.0R | +76.0R | +15.5R | +228.4R | +513.5R | survived, every year 2020–2026 positive |
| N115 Keltner on EMA30 | 6 | bought | +137.4R | +76.9R | +2.7R | +217.1R | +511.2R | survived, every year 2020–2026 positive |
| N145 Keltner EMA30: calls at 2.5 ATR, puts at 2 ATR | 8 | bought | +136.1R | +83.3R | +16.2R | +235.7R | +510.1R | survived, every year 2020–2026 positive |
| N141 Keltner EMA30: puts always, calls with the day | 8 | bought | +138.2R | +76.5R | +9.8R | +224.5R | +503.9R | survived, every year 2020–2026 positive |
| N146 Keltner EMA30: puts always, calls with the day and out of chop | 8 | bought | +130.7R | +81.2R | +14.8R | +226.7R | +491.5R | survived, every year 2020–2026 positive |
| N148 One slot: three speeds, each with the day and out of chop | 8 | bought | +127.6R | +78.0R | +27.1R | +232.7R | +466.5R | survived, every year 2020–2026 positive |
| N129 One slot: the three channel speeds, each with the day | 7 | bought | +132.5R | +75.1R | +14.9R | +222.5R | +464.2R | survived, every year 2020–2026 positive |
| N126 Keltner on EMA30 with the day's direction | 7 | bought | +131.7R | +65.0R | +13.2R | +209.9R | +451.0R | survived, every year 2020–2026 positive |
| N109 Two slots shared by N91's playbooks (cheaper adds) | 6 | bought | +129.7R | +47.4R | +1.6R | +178.7R | +436.1R | survived, every year 2020–2026 positive |

Every row is under round 9’s bars, per option slot: killed in 2024 under +127R a slot, or killed later for a losing year (every one was 2026). Strategies killed in 2024 are not run on other years, so the stacks of rounds 3–5, which made up to +998.8R in total, show only their 2024 result per slot. The 2024–2026 column is the earlier test; the last is round 9’s, for the 11 survivors only. Every strategy’s idea, source and exact rules are in [`strategies.py`](strategies.py) and on the dashboard’s All 160 tab.

## How the survivors were found: rounds 1–8

Rounds 1–8 wrote and judged all 160 strategies on January 2024 to November 2026; the sections below are their write-ups as published, with that window’s numbers and bars. Round 1 (N01–N20) was written before any strategy ran; its results are in the [first README](https://github.com/Darthh/OptionsBacktests/blob/fd9ba64/README.md). Round 2 searched 77 variants; rounds 3–8 were written in batches, each after seeing the rounds before it.

### Round 8: calls and puts on their own rules

The user set round 8’s rules: the kill line and the goal both 30% higher than round 7’s, **+119.6R a slot in 2024** and **+208R a slot** over January 2024 to November 2026, with **each of 2024, 2025 and 2026 still positive**. The user also asked for strategies that trade calls only, puts only or both depending on thresholds or rules, for improvements on the winners and survivors, and for popular options-quant strategies.

**Rounds 1–7 re-tested.** All 140 earlier strategies ran again; their 2024 results are unchanged. 19 pass +119.6R a slot in 2024; 9 of them lose money in 2026; 4 clear the goal (N115, N126, N129 and N140) and 6 survive short of it, N106 by 0.5R. N139, round 7’s puts-only strategy and its most robust, fails the new 2024 line at +104.3R. From round 9 on, only new strategies and earlier survivors are re-run, at the user’s request; strategies already killed keep their rows (`python run.py --all` re-runs everything).

**Twenty new strategies (N141–N160), written as one batch before any of them ran.** Round 7’s top 5 had shown that on Keltner EMA30, calls made +32.7R in 2024 and lost 43.5R in 2025–2026, while puts made money every year. So ten give each side its own rule: puts on every break, calls only when a condition holds (an up day, a clear up day, an uptrend, a calm VXN, a wider band, the turn of the month), some on N129’s three channel speeds, and one buys puts only. Two combine round 7’s two winning filters, the day’s direction and choppiness, on both sides. Seven test popular options-quant filters, and one sells earlier.

**The top 10 of 20, by R a slot, January 2024 to November 2026.** Every result is in [`results/results.json`](results/results.json).

| Strategy | 2024 (kill test) | 2025 | 2026 | **Jan 2024 – Nov 2026** | Result |
| --- | --- | --- | --- | --- | --- |
| **N149** One slot: three speeds, puts always, calls with the day | +139.0R | +91.5R | +8.0R | **+238.5R** | over +208R a slot, every year positive |
| **N145** Keltner EMA30: calls at 2.5 ATR, puts at 2 ATR | +136.1R | +83.3R | +16.2R | **+235.7R** | over +208R a slot, every year positive |
| **N148** One slot: three speeds, each with the day and out of chop | +127.6R | +78.0R | +27.1R | **+232.7R** | over +208R a slot, every year positive |
| **N142** Keltner EMA30: puts always, calls on clear up days | +137.0R | +76.0R | +15.5R | **+228.4R** | over +208R a slot, every year positive |
| **N146** Keltner EMA30: puts always, calls with the day and out of chop | +130.7R | +81.2R | +14.8R | **+226.7R** | over +208R a slot, every year positive |
| N141 Keltner EMA30: puts always, calls with the day | +138.2R | +76.5R | +9.8R | **+224.5R** | over +208R a slot, every year positive |
| N159 Keltner EMA30, monthly-expiration days skipped | +128.3R | +77.8R | −0.1R | **+206.0R** | killed, 2026 negative |
| N147 Keltner EMA30 with the day and out of chop | +124.1R | +60.6R | +19.8R | **+204.5R** | survived |
| N160 Keltner EMA30: puts always, calls with the day above the 50-session average | +119.7R | +49.9R | +24.6R | **+194.2R** | survived |
| N158 Keltner EMA30 with the day, sold by 15:00 | +120.1R | +43.9R | +8.2R | **+172.1R** | survived |

- **Six clear the goal with every year positive,** all with side rules or round 7’s filters combined. Ten fail +119.6R in 2024, three survive short of the goal, and N159 loses 0.1R in 2026.
- **Puts on every break, calls only on up days (N141, N149).** N115 with calls only while the day is up made +224.5R a slot; on the three channel speeds sharing one slot (N149), +238.5R, the best. Calls only on a clear up day (N142, +228.4R) or past a 2.5-ATR band instead of 2 ATR (N145, +235.7R) did nearly as well.
- **Round 7’s two filters together (N148) gave the strongest 2026,** +27.1R, on the three speeds with every entry taken with the day and out of chop.
- **Calls need more than a trend or a calm market.** Calls only above the 50-session average (N143) or with a calm VXN (N144) fell just under the 2024 line (+118.3R, +117.9R): they dropped too many of 2024’s winning calls. Puts only on the three speeds (N150) made +103.2R.
- **Every popular options-quant filter failed 2024.** Buying only when options were cheap against realised volatility (N151) made +28.9R; a low IV rank (N152) +110.7R; VXN’s last move (N153), the opening drive (N154), the prior day’s range (N155) and the gap (N156) +66R to +97R; calls only at the turn of the month (N157) +111.9R. Each cut 2024 to 200–350 trades.
- **Skipping monthly-expiration Fridays (N159) lost 0.1R in 2026.** Selling by 15:00 (N158) and calls only on up days in an uptrend (N160) survived short of the goal.

### Round 7: every year positive

This section shows round 7 under its own bars; round 8 raised them by 30%. The user set round 7’s rules: the kill line and the goal both 20% lower than round 6’s, **+92R a slot in 2024** and **+160R a slot** over January 2024 to November 2026, and **each of 2024, 2025 and 2026 must end positive**: one losing year kills a strategy, however much it made in total.

**Rounds 1–6 re-tested.** All 125 earlier strategies ran again under these rules; their 2024 results are unchanged, only the lines moved. 39 pass +92R a slot in 2024, where +115R let 17 through. 23 of the 39 then lose money in 2026 and are killed, among them five of round 6’s seven over +200R a slot: N125 (+231.7R), N124, N121, N123 and N119. Eight clear the new goal: N115, N106, N122, N107, N21, N109, N86 and N50. Eight more survive short of it.

**Fifteen new strategies (N126–N140), written as one batch before any of them ran,** while rounds 1–6 were being re-tested. Round 6 had shown that single-option Keltner channels earn the most per slot, that most of them lose a little in 2026, and that taking breakouts only in the day’s direction (N86, N122) kept 2026 positive. So each new strategy is N115, Keltner on EMA30 and the best per slot with every year positive, with one change aimed at 2026: a direction filter, a market filter, a strike, an exit, a stop or one side only.

**The top 10 of 15, by R a slot, January 2024 to November 2026.** Only nine ran past 2024; the rest are ordered by their 2024 result. Every result is in [`results/results.json`](results/results.json).

| Strategy | 2024 (kill test) | 2025 | 2026 | **Jan 2024 – Nov 2026** | Result |
| --- | --- | --- | --- | --- | --- |
| **N139** Keltner on EMA30, puts only | +104.3R | +84.2R | +35.9R | **+224.4R** | over +160R a slot, every year positive |
| **N129** One slot: the three channel speeds, each with the day | +132.5R | +75.1R | +14.9R | **+222.5R** | over +160R a slot, every year positive |
| **N126** Keltner on EMA30 with the day's direction | +131.7R | +65.0R | +13.2R | **+209.9R** | over +160R a slot, every year positive |
| **N140** Keltner on EMA30 out of chop | +126.3R | +72.8R | +10.0R | **+209.1R** | over +160R a slot, every year positive |
| N138 Keltner on EMA30 with a 60-minute time stop | +130.3R | +78.0R | −8.7R | **+199.6R** | killed, 2026 negative |
| N132 Keltner on EMA30, sold by 15:00 | +128.8R | +52.0R | +2.4R | **+183.2R** | over +160R a slot, every year positive |
| N128 Slow Keltner (EMA40) on clear trend days | +99.9R | +61.5R | +14.3R | **+175.8R** | over +160R a slot, every year positive |
| N127 Keltner on EMA30 on clear trend days | +101.8R | +58.8R | +10.1R | **+170.8R** | over +160R a slot, every year positive |
| N131 Keltner on EMA30, no entries after 14:00 | +104.2R | +72.8R | −8.4R | **+168.6R** | killed, 2026 negative |
| N130 Keltner on EMA30, at the money | +88.7R |  |  |  | killed |

- **Seven of the fifteen clear the goal with every year positive.** Six fail +92R in 2024, and two lose money in 2026.
- **Puts only did best (N139, +224.4R).** Keltner on EMA30 buying only puts made +35.9R in 2026, more than any other survivor that year, with half of N115’s trades. N107, the same on EMA20, now clears the goal too (+189.3R); round 6 killed it at +105.2R in 2024.
- **The day’s direction kept 2026 positive.** N115 with the filter (N126) made +13.2R in 2026 against +2.7R; the three channel speeds sharing one slot, each with the filter (N129), made +14.9R, where the same slot without it (N124) lost 1.4R. A stricter filter that waits for a half-standard-deviation day (N127, N128) kept 2026 positive but cut 2024 to about +100R.
- **Leaving out choppy markets (N140) and selling by 15:00 (N132) kept every year positive,** at +209.1R and +183.2R.
- **Session and market filters failed 2024:** high VXN (N134, +68.9R), the efficiency ratio (N135), the 20-session trend (N136, +18.3R) and one trade a session (N133). So did a 2-ATR trailing stop (N137, +46.9R) and the at-the-money strike (N130, +88.7R). No entries after 14:00 (N131) and a 60-minute time stop (N138) passed 2024 but lost money in 2026.

### Round 6: R per option slot

Round 5 ended with totals near +1,000R and every one of them below N21 per option slot. Round 6 changed the yardstick and wrote 31 strategies in three batches. This section shows them under round 6’s own bars (+115R and +200R a slot; every year positive ranked first but was not required). Under round 7’s rules, every one of them with a losing 2026 is killed.

**First batch (N95–N114), written before any ran.** Twenty strategies, mostly built on one position rule: a shared cap on options open, so several signals take turns in one, two or three slots, with a few single-option tests (a further strike, a slow channel, puts only).
- **The shared cap lowered R per slot.** N82’s seven playbooks in one slot (N96) made +82.9R in 2024, against +125.6R for Keltner alone: a weaker signal that took the slot first blocked the Keltner breakout that would have paid. Capping round 5’s stacks at two or three slots failed the kill line too (N97, N103, N104, N111, N113, N114); N102 and N109 survived at +165R and +179R a slot.
- **Puts only did not help in 2024.** N21’s calls lost 4.2R over the whole window but made +19.5R in 2024; without them (N107) 2024 fell to +105.2R and the strategy was killed.
- **The slow channel was the one strategy over the goal:** Keltner on EMA40 (N106), +207.5R, every year positive.

**Second batch (N115–N122), written after the first had run,** around the slow channel: other EMA lengths, a wider band, a further strike, a slow Bollinger band, the slow channel first in a shared slot, and the direction filter. EMA30 (N115, +217.1R) cleared the goal with every year positive; EMA50 and EMA60 failed the kill line, so the result depends on that one setting.

**Third batch (N123–N125)** combined the pieces, and the search stopped there.

**The top 10 of 31, by R per option slot.** Every result is in [`results/results.json`](results/results.json).

| Strategy | 2024 | 2026 | **Jan 2024 – Nov 2026** | Open at once | Per option slot | Result |
| --- | --- | --- | --- | --- | --- | --- |
| **N125** One slot: the slow channel first, then the standard one, half a move out | +157.2R | −14.1R | **+231.7R** | 1 | +231.7R | over +200R a slot |
| **N124** One slot: Keltner on EMA30, then EMA40, then EMA20 | +136.3R | −1.4R | **+226.4R** | 1 | +226.4R | over +200R a slot |
| **N121** One slot: the slow channel first, then the standard one | +138.7R | −3.0R | **+224.2R** | 1 | +224.2R | over +200R a slot |
| N123 Keltner on EMA30, half a move out of the money | +151.5R | −9.5R | +218.4R | 1 | +218.4R | over +200R a slot |
| **N115** Keltner on EMA30 | +137.4R | +2.7R | **+217.1R** | 1 | +217.1R | over +200R a slot, every year positive |
| N119 Slow Keltner, half a move out of the money | +145.7R | −5.7R | +213.8R | 1 | +213.8R | over +200R a slot |
| **N106** Slow Keltner channel on its own | +126.5R | +4.0R | **+207.5R** | 1 | +207.5R | over +200R a slot, every year positive |
| N122 Slow Keltner with the day's direction | +120.6R | +12.9R | +198.7R | 1 | +198.7R | survived |
| N98 One slot: Keltner at three speeds | +127.0R | −1.7R | +193.8R | 1 | +193.8R | survived |
| N105 Keltner breakouts, half a move out of the money | +140.1R | −12.1R | +192.6R | 1 | +192.6R | survived |

### Rounds 3–5: total R from stacking options

These rounds aimed at total R. Their results stand under their own bars and are kept here as they were written.

#### Round 5: the biggest stacks (goal +560R in total)

Round 5 wrote 20 strategies before any of them ran. Most stack the playbooks that earned the most per option on their own: Keltner at 2 ATR (EMA20), Keltner on a slow EMA40, the z-score, Bollinger at 2 standard deviations, Keltner at 3 ATR, noise-area breakouts and Larry Williams’ breakout. Others give round 4’s winners cheaper adds, and two test a filter meant to raise R per option instead: a breakout is taken only in the direction of the day so far.

**The top 10 of 20, by total R.** Every result is in [`results/results.json`](results/results.json).

| Strategy | 2024 | 2026 | **Jan 2024 – Nov 2026** | Open at once | Per option slot | Result |
| --- | --- | --- | --- | --- | --- | --- |
| **N82** All-stars: the seven playbooks with the most R per option | +643.9R | +16.6R | **+998.8R** | 7 | +142.7R | over +560R, every year positive |
| **N84** Keltner and Bollinger Turtle pyramids | +546.2R | +55.6R | **+933.8R** | 8 | +116.7R | over +560R, every year positive |
| **N85** Keltner and z-score Turtle pyramids | +551.8R | +26.8R | **+910.7R** | 8 | +113.8R | over +560R, every year positive |
| **N81** Fast, standard and slow Keltner, each with a 3-ATR add | +533.5R | +24.1R | **+872.7R** | 6 | +145.4R | over +560R, every year positive |
| **N76** N74 plus a slow Keltner channel on EMA40 | +513.4R | +33.3R | **+836.6R** | 6 | +139.4R | over +560R, every year positive |
| N92 N91 plus Bollinger breakouts | +523.3R | +19.4R | +817.0R | 6 | +136.2R | over +560R, every year positive |
| N78 Turtle Keltner pyramid plus z-score and noise-area breakouts | +475.0R | +31.7R | +781.1R | 6 | +130.2R | over +560R, every year positive |
| N89 N62 plus noise-area and Bollinger breakouts | +487.7R | +21.6R | +768.1R | 6 | +128.0R | over +560R, every year positive |
| N75 N74 plus Bollinger breakouts | +477.5R | +19.9R | +757.1R | 6 | +126.2R | over +560R, every year positive |
| N77 Turtle Keltner pyramid plus the z-score pyramid | +461.4R | +22.0R | +753.6R | 6 | +125.6R | over +560R, every year positive |

- **Seventeen of the twenty clear +560R,** fifteen with every year positive. Totals grow with the options held, from +601R with four open (N90, N94) to +999R with seven (N82); the two eight-option stacks made less than N82.
- **Per slot, none beats N21’s +186.6R.** The best of round 5 per option slot are N94 and N90, +150.2R with four open.
- **The direction filter did not raise R per option.** N86, N21 with it, made +121.3R in 2024 against N21’s +125.6R and was killed; over the full window it made +175.8R against +186.6R, with a better 2026 (+13.6R against +0.5R). N87, N74 with it, made +609.2R against +629.1R, again with a better 2026.
- **Cheaper adds helped again.** N74 with its adds half a move out (N91) made +689.0R against +629.1R; N55 with them (N94) +600.7R against +528.6R. Every option half a move out (N93) made +670.7R but lost money in 2026.

#### Round 4: more options on the same signals (goal +320R)

Round 3’s lesson was that totals rise when a strategy holds more options on its strongest signals. Round 4 wrote 20 strategies that push it, all before any of them ran: the Turtles’ rule of adding one unit every half ATR up to four (Curtis Faith, *Way of the Turtle*), the same on the z-score and Bollinger bands, adds bought further out of the money, a fast and a slow channel, and up to five playbooks side by side.

**The top 10 of 20, by total R.** Every result is in [`results/results.json`](results/results.json).

| Strategy | 2024 | 2026 | **Jan 2024 – Nov 2026** | Open at once | Per option slot | Result |
| --- | --- | --- | --- | --- | --- | --- |
| N74 Keltner pyramid, z-score and noise-area breakouts | +386.9R | +29.3R | +629.1R | 5 | +125.8R | over +560R, every year positive |
| N73 Keltner and z-score pyramids together: five units | +373.3R | +19.6R | +601.6R | 5 | +120.3R | over +560R, every year positive |
| N68 Four signals: Keltner, z-score, noise area and Bollinger | +379.3R | +4.7R | +567.1R | 4 | +141.8R | over +560R, every year positive |
| N62 Keltner and z-score, each with its pyramid add | +328.6R | +18.9R | +529.8R | 4 | +132.4R | survived |
| N55 Turtle pyramid on Keltner: a unit every half ATR, up to four | +311.9R | +18.1R | +528.6R | 4 | +132.1R | survived |
| N57 N54's Keltner pyramid plus z-score momentum | +318.3R | +17.2R | +518.8R | 4 | +129.7R | survived |
| N63 Fast and slow Keltner channels with a 3-ATR add | +260.4R | +26.3R | +458.3R | 3 | +152.8R | survived |
| N56 Keltner, z-score and noise-area breakouts side by side | +288.8R | +14.1R | +439.1R | 3 | +146.4R | survived |
| N64 Keltner pyramid with the adds half a move out of the money | +269.6R | +15.2R | +436.5R | 3 | +145.5R | survived |
| N67 Keltner pyramid plus Larry Williams' volatility breakout | +263.8R | +8.5R | +410.8R | 3 | +136.9R | survived |

- **Seventeen of the twenty cleared round 4’s +320R goal,** sixteen with every year positive. Their totals grow with the most options they hold: from +335R with three open to +629R with five.
- **The add alone is weak.** N70, the 3-ATR Keltner add on its own, made +53.5R in 2024 and was killed. Stacked on the 2-ATR base it adds about +118R over three years.
- **Per slot, none beats N21’s +186.6R.** The best of round 4 per option slot is N63 (+152.8R, three open); the top 5 make +120R to +142R.
- **Not every signal adds.** Elder’s impulse beside the Keltner pyramid (N66) lost 61.3R in 2026, and the Donchian pyramid (N65) lost 22.6R.

#### Round 3: popular rules and position rules (goal +200R)

Round 3 kept the engine, the option model, the costs, and round 2’s lessons: buy 0.25 expected moves out of the money, enter from 10:00 to 15:00, sell by 15:30.

**The popular rules, alone, did not clear the kill line.** None of the 19 well-known rules (N28–N46) made +115R in 2024:

| Kind | Rules | 2024 |
| --- | --- | --- |
| Channel and band breakouts | Bollinger (N29), Camarilla (N38), floor pivots (N37), Larry Williams’ volatility breakout (N36), Donchian / Turtle (N28), TTM Squeeze (N30), NR7 opening range (N39) | +90.5R down to +30.8R |
| Trend and momentum indicators | Elder impulse (N41), Ichimoku (N44), RSI range shift (N32), Parabolic SAR (N34), regression t-stat (N40), MACD (N31), Hull MA (N42), ADX/DMI (N33), Heikin-Ashi (N35) | +85.5R down to +21.9R |
| Mean reversion and VWAP | Gap fill fade (N45), Connors RSI(2) pullback (N46), TWAP reclaim (N43) | +8.5R down to −34.6R |

**Round 2’s winners with a filter or a time stop did not improve.** The Choppiness Index filter left N21 at +184.8R with a losing 2026 (N47). A 45-minute time stop left N26 at +94.9R in 2024, killed (N49).

**A second playbook or a pyramid add did.** In the first batch, adding a second Keltner option at 3 ATR took N21 from +186.6R to +304.8R (N48), and pairing N21 with the z-score made +328.8R (N50). The second batch, written after the first had run, tried the same on other signals: an add at 4 ATR as well (N54, +376.6R), N21 with noise-area breakouts (N53, +296.9R), the z-score with an add at 1.3 (N51, +225.0R) and Bollinger bands with an add at 3 standard deviations (N52, +218.0R). All of them cleared the goal, and every one holds more than one option at a time.

### Round 2: the search

Round 1’s survivors topped out at N04’s +200.4R, with a losing 2026. Round 2 searched new signals and rules on the full window. Each variant was run once and logged under its tag, whether it went anywhere or not.

| Family | Variants | Best total | Kept as |
| --- | --- | --- | --- |
| Z-score of the move since the open | 22 | +144.7R (Z12) | N23 (Z12), N26 (Z21), inside N27 |
| Opening range and initial balance | 15 | +164.1R (OR15d) | N22 (OR15w), inside N27 |
| Keltner channel | 4 | +221.6R (KC1, window bug) | N21 (KC1w) |
| NasdaqBacktests’ five conditions | 7 | +85.1R (FC6) | inside N24, N25 |
| EMA cross | 5 | +124.0R (EC1w) | inside N24 |
| Supertrend | 6 | +117.8R (ST3) | — |
| Two-playbook portfolios | 9 | +219.6R (ZP4) | N24 (FP2), N25 (FP3), N27 (ZP4) |
| Session efficiency ratio break | 2 | +72.0R (ER1) | — |
| Prior-day high/low break | 3 | +46.9R (PD1) | — |
| N04’s reversal, re-shaped | 2 | +105.9R (REV15) | — |
| Last half hour (Gao et al.) | 2 | −56.8R (LH1) | — |

KC1’s +221.6R was a bug: four new families did not apply the 10:00–15:00 entry window. Fixed, the same rule is KC1w, +186.6R, now N21. The buggy rows stay in the log and count as tries.

## What moved the results

1. **The 2024–2026 winners held on 2020–2023** (round 9). All 11 survivors of the +127R line made money in every year from 2020, at 86% to 99% of their 2024–2026 yearly pace for the top 3, and every one of their 243 neighbouring settings was profitable on 2020–2023. The ranking barely moved; what failed before (dearer options, wider spreads, the deflated Sharpe) still fails.
2. **Separate rules for calls and puts beat one rule for both** (round 8). Keeping every put and filtering only the calls (an up day, a clear up day, a wider band) made +224R to +238R a slot with every year positive; filtering both sides by the day (N126) made +209.9R.
3. **Popular options-quant filters all failed 2024** (round 8): the variance risk premium, IV rank, VXN’s last move, the opening drive, the prior day’s range, the gap and the turn of the month all fell under +119.6R a slot; skipping expiration Fridays lost 0.1R in 2026.
4. **Every losing year was 2026, and the day’s direction and puts only fixed it** (round 7). Of the 48 strategies that passed round 7’s 2024 line, 25 lost money in 2026 and none in 2025. Taking breakouts only in the day’s direction raised 2026 from +2.7R (N115) to +13R to +15R (N126, N129); buying only puts, to +35.9R (N139).
5. **Filters on the session or the market failed 2024** (round 7): high VXN, the efficiency ratio, the 20-session trend and one trade a session all fell under +92R a slot.
6. **R per option slot rose with a slower average, not with more options.** Keltner on EMA30 or EMA40 earned +207R to +217R a slot alone, against +186.6R on EMA20; sharing one slot between the slow and standard channels made up to +231.7R. Every multi-option stack of rounds 3–5 earned less per slot than N21 alone.
7. **A shared cap on options did not help.** A weaker signal that filled the slot first blocked the breakouts that paid; seven signals in one slot made +82.9R in 2024.
8. **The setting matters.** EMA30 and EMA40 cleared the goal; EMA50 and EMA60 did not pass the kill line. A strike half a move out raised the totals and turned 2026 negative for every strategy that used it.
9. **Puts did the work, and puts are the unchecked part of the model.** N115’s puts made +227.9R and its calls −10.9R on 2024–2026. From 2020 the top 3’s calls made +96R to +99R and their puts +413R to +420R. The real-money check covers calls only.
10. **The same few days pay.** From 2020, each strategy’s 5 best days are 25% to 27% of its total; the three correlate at 0.96–0.97.
11. **Cutting a loser at the average, not at a stop.** Every Keltner strategy sells on the first close back through its average: many small losses, and the options held to 15:30 earn the profit.
12. **Popular indicators alone did not get there** (round 3), **trailing and time stops did not help** (rounds 3 and 7), and **selling naked 0DTE premium did not pay** (round 1).

## Dashboard and API

The All 392 tab shows the current buy-only top five above the full catalog and both four-test scores for rounds 10 through 29. The verdict, trades and robustness tabs still focus on the Round 9 leaders by R per slot (N149, N142 and N115). See [the ranking](results/recheck.json) for the complete list of qualifying strategies.

```sh
python app.py
```

Opens `http://127.0.0.1:8767`. The server binds to localhost only, and answers only requests addressed to `127.0.0.1` or `localhost` on its own port from its own pages (other Hosts or Origins get 403, which blocks DNS rebinding and cross-site requests).

<p align="center">
  <img src="docs/assets/dashboard-trades.png" alt="Dashboard trades tab: QQQ five-minute candles for one session with the noise band, EMA16, the strategy's strikes, entries and exits" width="900">
</p>

| Tab | What it shows |
| --- | --- |
| Verdict | Headline metrics for the selected strategy, the bottom line, the top 3 side by side by year from 2020, the equity curve with 2024’s kill test shaded, results by period and net R by year. |
| All 392 | Buy-only top five, results, sources and trade types for the entire catalog. The result column distinguishes the early cutoff from later model and OPRA fit scores. |
| Robustness | The real-money check, then every stress test by family (costs, the option model, strike, exit, entry window), with each year from 2020 to 2026. |
| Luck tests | Coin-flip histogram, weekly bootstrap (2020–2026 and 2020–2023 alone), deflated Sharpe, how the strategy trades, and the distribution of R per option. |
| Trades | Every option, filterable by year, type, result and playbook. Click one to draw that session’s QQQ candles with EMA16, the noise band, the strike, entry and exit. Deep link: `#trades=2024-04-04`. |
| Rules and data | The selected strategy’s exact rules, the protocol and the data sources. |

The **strategy picker** switches every tab. Add `?s=N115` to the URL to open on a strategy. The session chart always draws the noise band and EMA16; the Keltner channel and the z-score are not drawn.


| Endpoint | Behaviour |
| --- | --- |
| `GET /dashboard.json` | Everything the UI shows, written by `report.py`. |
| `GET /api/day?key=N115&date=YYYY-MM-DD` | QQQ M5 candles, EMA16, noise band, VXN and the strategy’s options for one full session. |

Without downloaded market data, the dashboard shows the committed results; `/api/day` returns 503 with instructions.

## Data

| Input | Source | Coverage |
| --- | --- | --- |
| QQQ minute bars | NAS100 bid bars from NasdaqBacktests (HistData, gaps filled from Dukascopy), scaled to QQQ by the previous session’s NAS100/QQQ close ratio | 2 Jan 2019 – 13 Nov 2026 |
| | Real QQQ 1-minute bars from Yahoo Finance | 13 Nov – 29 Dec 2026 |
| VXN and QQQ daily closes | Yahoo Finance | Dec 2018 – Dec 2026 |
| OPRA 0DTE call asks (calibration and real-money check) | [aymanokoji/0DTE_QQQ_OPTIONS](https://github.com/aymanokoji/0DTE_QQQ_OPTIONS), built from Databento OPRA | 96 sessions, Nov 2025 – Jun 2026 |
| One-day QQQ option bids and asks at the close (the put check) | [Philipp Dubach’s end-of-day chains](https://github.com/anahatsingh-ui/options-dataset-hist) | 382 sessions, 2024 – 2025 |

All of it is published month by month in [Nasdaq-QQQ-Options-Data](https://github.com/Darthh/Nasdaq-QQQ-Options-Data). The engine reads this repository’s `data/` folder, `../OptionsBacktests/data/`, or the folder in `QQQ_DATA`; only the variance clock, `data/vol_profile.json`, is committed here.

**Untraded sessions:** 16 sessions from January 2020 to November 2026 are short in both minute feeds and are not traded (9, 12, 16 and 18 Mar 2020; 2 Jun and 7 Aug 2023; 7 Mar, 12 Aug and 26 Aug 2024; 1 Jul, 27 Aug and 26 Sep 2025; 24 Mar, 28 May, 5 Jun and 8 Jun 2026); 1,708 are tradable. The four March 2020 days are circuit-breaker days of the COVID crash, the kind of session these put-heavy strategies earn most on, so 2020 may be understated. They are listed in [`data/sources.json`](data/sources.json).

## Repository map

```text
OptionsBacktests/
├── engine.py            option model, single-option and pair pricing, the trade loop, portfolios, statistics
├── strategies.py        all 392 strategies, in the order written, with the idea, source and exact rules of each
├── search.py            round 2: every searched variant, by batch -> results/search.jsonl
├── run.py               the kill rule (+127R a slot in 2024), the survivors from 2020, the ranking -> results/results.json
├── verify.py            verification suite for survivors and scorecard strategies -> results/verify.json
├── scorecard.py         four tests on Round 9’s top three and Rounds 10–27, and the put check -> results/scorecard.json
├── recheck.py           six checks at three price levels plus the 19th unseen-week check, and the ranking -> results/recheck.json
├── snapshot.py          round 13: the bars, VXN file and OPRA grid frozen in a versioned ArcticDB library -> results/snapshot.json
├── research_round12.py  optional offline comparison with Qlib and entry overlap analysis
├── realcheck.py         single calls at real OPRA asks vs the model, and the real put wing -> results/realcheck.json
├── report.py            dashboard data and README charts -> results/dashboard.json, docs/assets/
├── app.py               the local dashboard server and its API
├── test_engine.py       self-checks: parity, intrinsic value, no strike arbitrage, R bounds, stops, new signals
├── ui/                  index.html, app.ts, dashboard.d.ts, app.js, style.css (FearGreedFlow dark), Chart.js, Inter
├── data/                vol_profile.json and sources.json; the bars are read from OptionsBacktests' data folder
├── results/             results.json, search.jsonl, verify.json, scorecard.json, recheck.json, realcheck.json, dashboard.json, snapshot.json
└── docs/assets/         charts and dashboard screenshots used here
```

## Getting started

### Requirements

- Python **3.10 or newer**.
- `numpy`, `pandas`, `numba`, `pandas_market_calendars`, `matplotlib` and `pyarrow` (see [`requirements.txt`](requirements.txt)).
- Optional: `arcticdb` for [`snapshot.py`](snapshot.py) only.
- A modern browser. Running the dashboard requires no Node.js, build step or API keys.

### Look at the results

```sh
git clone https://github.com/Darthh/OptionsBacktests.git
cd OptionsBacktests
python -m pip install -r requirements.txt
python app.py
```

The dashboard opens with the committed results. Run `python app.py --no-browser` to start it without a browser, or `python app.py --port 9000` for a fixed port. Session charts need the data from the next step.

### Edit the dashboard

Edit [ui/app.ts](ui/app.ts). The types in [ui/dashboard.d.ts](ui/dashboard.d.ts) describe the results from `report.py` and the responses from `app.py`. With Node.js and npm installed, run these commands from the repository root.

```sh
npm ci           # install the compiler and matching Chart.js types
npm test         # type-check without writing files
npm run build    # generate ui/app.js
```

Commit the generated `ui/app.js` with source changes so the dashboard still runs with Python alone. Keep the Chart.js version in `package.json` aligned with the bundled `ui/chart.umd.min.js`.

### Reproduce everything

Clone [Nasdaq-QQQ-Options-Data](https://github.com/Darthh/Nasdaq-QQQ-Options-Data) next to this repository and rebuild the price files (it writes them to `../OptionsBacktests/data/`):

```sh
git clone https://github.com/Darthh/Nasdaq-QQQ-Options-Data.git ../Nasdaq-QQQ-Options-Data
python ../Nasdaq-QQQ-Options-Data/rebuild.py
python test_engine.py     # self-checks
python run.py --all       # run all 392 strategies with their round-specific rules
python verify.py          # the verification suite for the 11 survivors: 5,286 runs
python verify.py N161 N162 N163 N164 N165 N166 N167 N168 N169 N170 N171 N172 N173 N174 N175   # rounds 10 and 11
python verify.py N176 N177 N178 N179 N180 N181 N182 N183 N184 N185 N186 N187 N188 N189 N190 N191 N192 N193 N194 N195   # round 12
python verify.py N196 N197 N198 N199 N200 N201 N202 N203 N204 N205 N206 N207 N208 N209 N210 N211 N212 N213 N214 N215   # round 13
python verify.py N216 N217 N218 N219 N220 N221 N222 N223 N224 N225   # round 14
python verify.py N226 N227 N228 N229 N230 N231 N232 N233 N234 N235   # round 15
python verify.py N236 N237 N238 N239 N240 N241 N242 N243 N244 N245   # round 16
python verify.py N246 N247 N248 N249 N250 N251 N252 N253 N254 N255   # round 17
python verify.py N256 N257 N258 N259 N260 N261 N262 N263 N264 N265   # round 18
python verify.py N266 N267 N268 N269 N270 N271 N272 N273 N274 N275   # round 19
python verify.py N276 N277 N278 N279 N280 N281 N282 N283 N284 N285   # round 20
python verify.py N286 N287 N288 N289 N290 N291 N292 N293 N294 N295   # round 21
python verify.py N296 N297 N298 N299 N300 N301 N302 N303 N304 N305   # round 22
python verify.py N306 N307 N308 N309 N310 N311 N312 N313 N314 N315   # round 23
python verify.py N381 N382 N383 N384 N385 N386 N387 N388 N389 N390 N391 N392   # round 29
python verify.py N369 N370 N371 N372 N373 N374 N375 N376 N377 N378 N379 N380   # round 28
python verify.py N356 N357 N358 N359 N360 N361 N362 N363 N364 N365 N366 N367 N368   # round 27
python verify.py N336 N337 N338 N339 N340 N341 N342 N343 N344 N345 N346 N347 N348 N349 N350 N351 N352 N353 N354 N355   # round 26
python verify.py N326 N327 N328 N329 N330 N331 N332 N333 N334 N335   # round 25
python verify.py N316 N317 N318 N319 N320 N321 N322 N323 N324 N325   # round 24
python realcheck.py       # calls at real OPRA asks vs the model, and the real put wing
python scorecard.py       # the four tests on the model and at real quotes, and the put check
python recheck.py         # the six checks at three price levels, and the ranking (about fifteen minutes)
python snapshot.py round13   # optional (pip install arcticdb): freeze the data in a versioned ArcticDB library
python report.py          # dashboard data and README charts
python app.py
```

With ten workers, `verify.py` on the ten round 14 strategies takes about a minute and a half from an empty cache, and `scorecard.py` on them the same. That fills `data/cache/` with about 800 MB.

Set `QQQ_DATA` to use another folder holding `qqq_m1.pkl`, `daily.csv`, `raw/opra-0dte/` and `raw/dubach-qqq/`.

To try a new strategy, append it to `STRATEGIES` in [`strategies.py`](strategies.py), with its idea, source and exact rules, before running it. To search variants, add a batch to [`search.py`](search.py) so each one is logged. Leave the others in place: together they are the trial count.

## Commands

| Command | Purpose / effect |
| --- | --- |
| `python app.py [--port PORT] [--no-browser]` | Start the dashboard on localhost. By default, try ports 8767 through 8786. |
| `python run.py [--all \| N115 N125 ...]` | Run the protocol for new strategies and earlier survivors (strategies already killed keep their rows), for every strategy with `--all`, or only the named ones; write every row and the top 3 to `results/results.json`. |
| `python search.py <batch> [...]` | Run round 2’s named batches and append each new variant to `results/search.jsonl`; `--count` prints how many have been tried. |
| `python verify.py [N115 ...]` | NasdaqBacktests’ verification suite on January 2020 – November 2026 (every survivor by default), in parallel on every core but four; entries in `results/verify.json` are replaced by key. |
| `python scorecard.py` | The four-test quant scorecard (parameter sensitivity, walk-forward efficiency, Monte Carlo reshuffle, deflated Sharpe) on round 9’s top 3 and rounds 10–21, on the model (from `results/verify.json`) and at real-quote prices (`realcheck.opra_fit`, the 243 settings run again); writes `results/scorecard.json`. With keys (`python scorecard.py N196 ...`) only those are scored in full; the rest keep tests 1–3 and re-run 3–4, so the deflated Sharpe counts every new try. |
| `python recheck.py [N149 ...]` | The six checks at three price levels on every strategy that only buys and can reach the top 10, and any named; ranks them by checks passed and writes `results/recheck.json`. |
| `python recheck.py --rest` | The same checks on the strategies left out of that ranking, so that each has a place (about 40 minutes); writes `results/recheck_rest.json`. |
| `python realcheck.py` | Single calls at real OPRA asks against the model, and the put wing from real one-day puts at the close. |
| `python snapshot.py [name]` | Write the minute bars, the daily VXN file and the OPRA grid to a local ArcticDB library (`data/arctic`, not committed) as new versions when they changed, pin them in a named snapshot and record versions, row counts and SHA-256 hashes in `results/snapshot.json`. Needs `pip install arcticdb`. |
| `python report.py` | Rebuild `results/dashboard.json` and the charts in `docs/assets/`. |
| `python export_site.py --site <web root>` | Write the ranking’s first seven strategies and N149, with their results, the rolling model’s newest monthly weights and a test fixture, for [feargreedflow.com](https://feargreedflow.com/signal-lab)’s Signal lab and GEX 1m chart. Needs `python recheck.py N149` first; run it again each month after updating the price files, so the site gets the new weights. |
| `python test_engine.py` | Put-call parity, intrinsic value, no strike arbitrage, bought options never below −1R, stops fill at their level or worse, one position at a time, and the newer signals stay inside their window. |

## Troubleshooting

| Symptom | Check / next step |
| --- | --- |
| `... qqq_m1.pkl not found` | Run Nasdaq-QQQ-Options-Data’s `rebuild.py`, or set `QQQ_DATA` to a folder holding the files. |
| Session chart says “No market data yet” | The dashboard is showing committed results; see [Reproduce everything](#reproduce-everything). |
| `realcheck.py` cannot find the grid | It reads `raw/opra-0dte/0dte_real_opra_v6_grid.csv` in the data folder; `rebuild.py` writes it. |
| `... is not a full NYSE session in the data` | The date is a weekend, holiday or early close, or falls outside the data. |
| `key must be one of the top 3 strategies` | `/api/day` only serves the strategies in `results.json`’s top 3. |
| The first run after an update is slow | Numba compiles the engine once, for up to a minute. Later runs load the compiled code. |
| `403 forbidden` from the dashboard | Open it at `127.0.0.1` or `localhost` on the port it printed; other hostnames are refused. |
| `a sold option needs stop > 1` | A sold option’s stop defines its 1R; give it one. |

## Limitations

These are round 9’s limits, on its own top 3. The current top 3’s are under [What could still sink them](#what-could-still-sink-them).

- **Picked on 2024–2026, then tested on 2020–2023.** The 11 survivors came out of 230 tries judged on 2024–2026; 2020–2023 is the clean test. It went well, but the deflated Sharpe, which counts the tries, is 0.7% to 1.9% at 230.
- **One family carries it.** All of the top 3 are Keltner breakouts on EMA30 (N149 also EMA40 and EMA20), and they win and lose on the same days (daily correlation 0.96–0.97).
- **Puts carry the totals and are not checked.** Puts make about 81% of each top-3 total. The real-money check holds calls only; put prices come from the calibrated put wing through put-call parity, including on the sharpest down days.
- **Modelled options, and no calibration before 2024.** The intraday calibration covers 96 sessions from November 2025 to June 2026, calls only, from 10:00. 2020–2023 get the same multiple of VXN. With options 10% dearer every top-3 strategy loses 2026; with 20% dearer, 2020, 2021 and 2026.
- **A thin 2026.** Every year is positive, but the top 3 made +2.7R to +15.5R in 2026 (PF 1.02–1.13), and the walk-forward lost it.
- **The right tail is everything.** Without the best 5% of trades, each top-3 strategy loses 337R to 460R.
- **Missing crash days.** Four COVID circuit-breaker sessions in March 2020 are short in both feeds and not traded.
- **Fills at model mid ± costs.** Real fills on a fast trend day can be worse than a $0.01 half spread; the $0.05 stress, which leaves +96R to +157R and three losing years, is the check.
- **Equity from a CFD.** Minute bars are NAS100 CFD bid prices scaled to QQQ until 13 November 2026.

## Sources

- C. Zarattini, A. Aziz & A. Barbon (2024), *Beat the Market: An Effective Intraday Momentum Strategy for S&P500 ETF (SPY)*, SSRN 4824172. The noise area.
- L. Gao, Y. Han, S. Z. Li & G. Zhou (2018), *Market intraday momentum*, Journal of Financial Economics 129(2).
- G. Baltussen, Z. Da, S. Lammers & M. Martens (2021), *Hedging demand and market intraday momentum*, Journal of Financial Economics 142(1).
- C. Zarattini & A. Aziz (2023), *Can Day Trading Really Be Profitable?*, SSRN working paper. The opening-range breakout.
- T. Crabel (1990), *Day Trading with Short Term Price Patterns and Opening Range Breakout*. The opening range and NR7.
- C. W. Keltner (1960), *How to Make Money in Commodities*. The channel, here in its later ATR form.
- A. Lo & A. C. MacKinlay (1988), *Stock Market Prices Do Not Follow Random Walks*, Review of Financial Studies 1(1). The variance ratio (round 15).
- M. Chalek, *Dual Thrust*, as described in [QuantConnect's strategy library](https://www.quantconnect.com/learning/articles/investment-strategy-library/dual-thrust-trading-algorithm) (round 15).
- M. López de Prado (2018), *Advances in Financial Machine Learning*. The CUSUM filter (round 15) and meta-labelling (round 17).
- S. Heston, R. Korajczyk & R. Sadka (2010), *Intraday Patterns in the Cross-section of Stock Returns*, Journal of Finance 65(4). Tried and dropped (round 15).
- A. Patton & K. Sheppard (2015), *Good Volatility, Bad Volatility: Signed Jumps and the Persistence of Volatility*, Review of Economics and Statistics 97(3). Signed jump variation (round 16).
- M. López de Prado (2020), *Machine Learning for Asset Managers*. Trend scanning (round 16).
- J. Baz, N. Granger, C. Harvey, N. Le Roux & S. Rattray (2015), *Dissecting Investment Strategies in the Cross Section and Time Series*, SSRN 2695101. Tried and dropped (round 16).
- D. Lou, C. Polk & S. Skouras (2019), *A Tug of War: Overnight versus Intraday Expected Returns*, Journal of Financial Economics 134(1). Tried and dropped (round 16).
- B. Kelly, S. Malamud & K. Zhou (2024), *The Virtue of Complexity in Return Prediction*, Journal of Finance 79(1). Tried and dropped (round 17).
- T. Crabel (1990), *Day Trading with Short Term Price Patterns and Opening Range Breakout*. The stretch (round 18).
- A. G. Hawkes (1971), *Spectra of Some Self-Exciting and Mutually Exciting Point Processes*, Biometrika 58(1). The jump count (round 18).
- J. W. Wilder (1978), *New Concepts in Technical Trading Systems*. RSI, ADX/DMI, Parabolic SAR, ATR.
- J. Bollinger (2001), *Bollinger on Bollinger Bands*. J. Carter (2005), *Mastering the Trade*. The squeeze.
- C. Faith (2007), *Way of the Turtle*. The Donchian breakout and the unit-every-half-ATR pyramid.
- A. Elder (2002), *Come Into My Trading Room*. The impulse system.
- L. Williams (1999), *Long-Term Secrets to Short-Term Trading*. The volatility breakout.
- L. Connors & C. Alvarez (2008), *Short Term Trading Strategies That Work*. RSI(2).
- C. Brown (1999), *Technical Analysis for the Trading Professional*. RSI ranges.
- P. J. Kaufman (1995), *Smarter Trading*. The efficiency ratio.
- M. Cheng & A. Madhavan (2009), *The Dynamics of Leveraged and Inverse Exchange-Traded Funds*, Journal of Investment Management 7(4). T. Tuzun (2013), [*Are Leveraged and Inverse ETFs the New Portfolio Insurers?*](https://www.federalreserve.gov/pubs/feds/2013/201348/201348pap.pdf), Federal Reserve. A. Barbon, H. Beckmeyer, A. Buraschi & M. Moerke (2021), [on gamma and leveraged-fund flows at the end of the day](https://www.alexandria.unisg.ch/server/api/core/bitstreams/5a99db31-0d37-4f86-9502-8cb0f3bff4fe/content). Rebalancing flow (round 29).
- Z. Kakushadze (2016), [*101 Formulaic Alphas*](https://arxiv.org/abs/1601.00991). Alpha #101, the day's body (round 29).
- E. M. Poulos (1991), *Of Trends and Random Walks*, Technical Analysis of Stocks & Commodities. The [Random Walk Index](https://www.tradingsim.com/blog/random-walk-index) (round 29).
- jdehorty, [*Nadaraya-Watson: Rational Quadratic Kernel (Non-Repainting)*](https://www.tradingview.com/script/AWNvbPRM-Nadaraya-Watson-Rational-Quadratic-Kernel-Non-Repainting/), TradingView. The kernel line (round 29).
- J. R. M. Hosking (1981), *Fractional Differencing*, Biometrika 68(1). M. López de Prado (2018), [*Advances in Financial Machine Learning*](https://www.oreilly.com/library/view/advances-in-financial/9781119482086/c05.xhtml), chapter 5. Long memory (round 29).
- L. Dubins & G. Schwarz (1965), *On Continuous Martingales*, PNAS 53(5). The variance clock (round 29).
- C. E. Rasmussen & C. K. I. Williams (2006), *Gaussian Processes for Machine Learning*. Gaussian process drift (round 29).
- C.-K. Peng et al. (1994), *Mosaic Organization of DNA Nucleotides*, Physical Review E 49(2). The fluctuation exponent (round 29).
- T. DeMark (1994), *The New Science of Technical Analysis*. The setup count (round 29).
- J. Friedman (2001), *Greedy Function Approximation: A Gradient Boosting Machine*, Annals of Statistics 29(5). Tried and dropped (round 29).
- V. Vovk, I. Petej, I. Nouretdinov, E. Ahlberg, L. Carlsson & A. Gammerman (2021), [*Retrain or Not Retrain: Conformal Test Martingales for Change-Point Detection*](https://arxiv.org/abs/2102.10439). Conformal bets (round 28).
- S.-J. Kim, K. Koh, S. Boyd & D. Gorinevsky (2009), *ℓ1 Trend Filtering*, SIAM Review 51(2). L. Condat (2013), [*A Direct Algorithm for 1D Total Variation Denoising*](https://hal.archives-ouvertes.fr/hal-00675043). The L1 trend (round 28).
- K. Christensen, R. Oomen & R. Renò (2022), [*The Drift Burst Hypothesis*](https://arxiv.org/abs/2601.08974), Journal of Econometrics 227(2). Drift burst (round 28).
- J. B. Glattfelder, A. Dupuis & R. B. Olsen (2011), [*Patterns in High-Frequency FX Data: Discovery of 12 Empirical Scaling Laws*](https://arxiv.org/abs/0809.1040), Quantitative Finance 11(4). Intrinsic time (round 28).
- H. L. Shang (2017), [*Forecasting Intraday S&P 500 Index Returns: A Functional Time Series Approach*](https://openresearch-repository.anu.edu.au/items/f2955fe4-6eb1-4dac-bbec-8765c1527950), Journal of Forecasting. The functional forecast (round 28).
- D. Percival & A. Walden (2000), *Wavelet Methods for Time Series Analysis*. The wavelet trend (round 28).
- H. Jaeger (2001), *The "Echo State" Approach to Analysing and Training Recurrent Neural Networks*. The echo state network (round 28).
- A. Dempster, D. Schmidt & G. Webb (2021), [*MiniRocket*](https://arxiv.org/abs/2012.08791). Tried and dropped (round 28).
- S. Heston, C. Jones, M. Khorram, S. Li & H. Mo (2023), *Option Momentum*, Journal of Finance 78(6). Z. Da, R. Goyenko & C. Zhang, [working paper on intraday option returns](https://www3.nd.edu/~zda/IntraOption.pdf). Straddle momentum by time of day (round 27).
- I. Chevyrev & A. Kormilitsin (2016), *A Primer on the Signature Method in Machine Learning*, arXiv 1603.03788. The path signature's area (round 27).
- M. Gidea & Y. Katz (2018), *Topological Data Analysis of Financial Time Series: Landscapes of Crashes*, Physica A 491. Persistence (round 27).
- R. P. Adams & D. MacKay (2007), *Bayesian Online Changepoint Detection*, arXiv 0710.3742 (round 27).
- N. Golyandina, V. Nekrutkin & A. Zhigljavsky (2001), *Analysis of Time Series Structure: SSA and Related Techniques* (round 27).
- P. Lévy (1939), *Sur certains processus stochastiques homogènes*, Compositio Mathematica 7. The arcsine law (round 27).
- D. Easley, M. López de Prado & M. O'Hara (2012), *Flow Toxicity and Liquidity in a High-Frequency World*, Review of Financial Studies 25(5). Bulk volume classification (round 27).
- D. Bailey & M. López de Prado (2014), *The Deflated Sharpe Ratio*, Journal of Portfolio Management 40(5).
- F. Corsi (2009), *A Simple Approximate Long-Memory Model of Realized Volatility*, Journal of Financial Econometrics 7(2). The forecast filter that did not help (round 14).
- Microsoft Qlib, [github.com/microsoft/qlib](https://github.com/microsoft/qlib): the Alpha158 factor expressions (`qlib/contrib/data/loader.py`), `AverageEnsemble` and the rolling workflow (rounds 12–13).
- Microsoft RD-Agent, [github.com/microsoft/RD-Agent](https://github.com/microsoft/RD-Agent): the propose, code, test, keep-the-best loop and its 0.99 duplicate-factor rule (rounds 12–13).
- Man Group D-Tale, [github.com/man-group/dtale](https://github.com/man-group/dtale): the outlier range, Tukey's fences at 1.5 IQR (`calc_outlier_range`, round 13).
- Man Group ArcticDB, [github.com/man-group/ArcticDB](https://github.com/man-group/ArcticDB): versioned data snapshots (`research_round12.py`, `snapshot.py`).
- NasdaqBacktests: [github.com/Darthh/NasdaqBacktests](https://github.com/Darthh/NasdaqBacktests). Data: [github.com/Darthh/Nasdaq-QQQ-Options-Data](https://github.com/Darthh/Nasdaq-QQQ-Options-Data).

## Contributing and license

Issues and pull requests are welcome. Add a strategy by appending it to `strategies.py` with its reasoning before its first run. **It may only buy calls and puts and then sell them:** since 24 December 2026 nothing may sell an option to open, and `strategies.py`, `search.py` and `test_engine.py` refuse one that does. Then log searched variants through `search.py`, and keep the kill rules (+127R a slot in 2024, and no losing year from 2020). MIT, see [LICENSE](LICENSE). Research only; not financial advice.
