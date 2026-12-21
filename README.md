<p align="center">
  <img src="docs/assets/showcase-equity.png" alt="Cumulative R per option slot from January 2020 to November 2026 for the showcase, N210, N171 and N173, on the option model (solid) and at real-quote prices (dashed); all rise steadily every year" width="900">
</p>

<h1 align="center">NakedOptionsBacktests</h1>

<p align="center"><strong>Which same-day QQQ option strategies pass all four research tests?</strong><br>N210, N171 and N173 lead the 405-trial scorecard. All three pass parameter sensitivity, walk-forward efficiency, Monte Carlo reshuffling and deflated Sharpe under both simulated pricing models.</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-22c3ab" alt="MIT license"></a>
  <img src="https://img.shields.io/badge/Python-%3E%3D3.10-333333" alt="Python 3.10 or newer">
  <img src="https://img.shields.io/badge/options-modelled%2C_checked_on_real_OPRA_quotes-22c3ab" alt="Option prices modelled, checked on real OPRA quotes">
  <img src="https://img.shields.io/badge/quant_scorecard-4_of_4_with_OPRA_fit-22c3ab" alt="Quant scorecard with OPRA fit, 4 of 4">
  <img src="https://img.shields.io/badge/status-research_only-dca94c" alt="Research only">
</p>

This repository trades [NasdaqBacktests](https://github.com/Darthh/NasdaqBacktests)’ rules, and many other rules, as **naked same-day (0DTE) QQQ options**: calls and puts on their own, with no second leg to cap the gain or the loss. The catalog contains **215 strategies across 13 rounds**.

- **Rounds 1–9** used a return cutoff. [N149, N142 and N115](#round-9-the-highest-r-per-slot) led by R per slot.
- **Rounds 10–13** use the [four-test scorecard](#the-quant-scorecard). [Round 12](#round-12) adds six directional rules, six short strangles and eight combinations. [Round 13](#round-13-qlib-rd-agent-d-tale-and-arcticdb-on-the-winners) adds Qlib Alpha158 factors, a rolling model and D-Tale's outlier rule, alone and mixed with the winners.
- **[The top 5](#the-top-5) are the strategies that pass all four tests on the model and at real quotes, ranked by R a slot:** N171, N210, N211, N173 and N214.
- **[The showcase](#the-showcase-most-tests-passed) is the three that pass the most of those tests.** They mix a breakout that buys options with calm-day short strangles that sell them.

**1R** is the most one trade is set to lose: for a bought option, the premium plus costs; for a sold pair, what buying it back at its stop costs, net of the credit, plus costs. Results are in **R per option slot**: net R divided by the most options open at once.

**Research results.** Both pricing modes simulate fills. One adjusts model prices using 96 sessions of OPRA call quotes. We have no corresponding intraday put quotes. The scorecard counts 405 trials on the same dataset. See [the option model](#the-option-model).

## Contents

- [The top 5](#the-top-5)
- [The showcase: most tests passed](#the-showcase-most-tests-passed)
- [The showcase, exactly](#the-showcase-exactly)
- [What it takes to run the showcase](#what-it-takes-to-run-the-showcase)
- [Showcase results in detail](#showcase-results-in-detail)
- [The quant scorecard](#the-quant-scorecard)
- [Round 12 and all 20 new strategies](#round-12)
- [Round 13: Qlib, RD-Agent, D-Tale and ArcticDB on the winners](#round-13-qlib-rd-agent-d-tale-and-arcticdb-on-the-winners)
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

## The top 5

**To make the top 5, a strategy must pass all four tests of the [quant scorecard](#the-quant-scorecard) twice: on the option model and with options priced as real quotes showed.** Only those are ranked, by R per option slot from January 2020 to November 2026 (the user's rule, 20 December 2026). [`scorecard.py`](scorecard.py) writes the list as `top5` in [`results/scorecard.json`](results/scorecard.json).

| # | Strategy | Round | Slots | R a slot, model | R a slot, real quotes | Sharpe, real quotes | Deflated Sharpe, real quotes |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | **N171** Camarilla breakouts and calm-day strangles at 10:00 and 10:30 | 11 | 3 | +396.2R | +319.6R | 4.27 | 0.996 |
| 2 | **N210** Camarilla breakouts the Alpha158 vote agrees with, and two strangles | 13 | 3 | +393.9R | +316.7R | 4.30 | 0.997 |
| 3 | **N211** Z-score momentum the vote agrees with, in the money, and two strangles | 13 | 3 | +348.0R | +264.0R | 4.24 | 0.991 |
| 4 | **N173** Z-score momentum in the money and two strangles | 11 | 3 | +347.8R | +263.9R | 4.24 | 0.991 |
| 5 | **N214** Alpha158 RSV breakouts in the money and two strangles | 13 | 3 | +326.9R | +241.8R | 3.95 | 0.950 |

- **Six strategies qualify.** The sixth is N172 (+283.5R a slot on the model, +222.9R at real quotes).
- **The ten highest R per slot do not qualify.** N149, N212, N142, N115, N145, N141, N146, N148, N129 and N126 make +451R to +519R a slot, but each passes 2 of 4 ([the top 10 by R](#the-top-10-by-r-2-of-4-on-the-model-and-at-real-quotes)).
- **The five are two ideas.** All sell the same calm-day strangles at 10:00 and 10:30 beside a breakout. N210 is N171 with a vote of five Alpha158 factors (daily correlation 0.99), and N211 is N173 with it (1.0); N211 and N173 are 0.1R a slot apart at real quotes.

## The showcase: most tests passed

**N210, N171 and N173 pass all four tests on both the original model and the model fitted to OPRA call quotes.**

They are ranked by tests passed, not by R. [`scorecard.py`](scorecard.py) orders every strategy it scores by tests passed at real quotes, then tests passed on the model, then the Sharpe ratio at real quotes, and writes the order as `showcase` in [`results/scorecard.json`](results/scorecard.json).
- **N210 (round 13) is N171 with a filter, not a new idea.** It takes N171's Camarilla breakouts only while a vote of five Qlib Alpha158 factors leans the same way. With it N210 makes 1,354 breakout trades to N171's 1,399, and the two correlate 0.99 day by day at real quotes. It leads on the Sharpe ratio at real quotes, 4.30 against 4.27, a difference no test here can tell from noise.
- **Three more pass all four at real quotes.** In order: N211 (round 13: N173 with the same vote, correlation 1.0), N172 and N214 (round 13: Alpha158 range-position breakouts in the money plus the two strangles, deflated Sharpe exactly at the 0.95 line).
- **N174 now passes 3 of 4.** At 405 tries its deflated Sharpe at real quotes is 0.731.
- **The ten highest R per slot (N149, N212, N142, N115, N145, N141, N146, N148, N129, N126) all pass 2 of 4.**

Each showcase strategy runs two ideas side by side, every piece on its own option slot:
- **A breakout that buys a call or a put when the market runs.** N210 and N171 use Camarilla pivot breakouts (N210 only with the vote); N173 uses z-score momentum.
- **Calm-day short strangles.** On sessions when VXN sits below its recent median, they sell a far-out call and put at 10:00, and again at 10:30.

Breakouts earn on days that run and strangles on days that don't. In N171 their daily results correlate at −0.21, and on 42% of the days the strangles lose, the breakout makes money.

| | **N210** | **N171** | **N173** |
| --- | --- | --- | --- |
| Pieces | Camarilla breakouts the Alpha158 vote agrees with + strangles at 10:00 and 10:30 | Camarilla breakouts + strangles at 10:00 and 10:30 | Z-score momentum, 0.5 in the money + strangles at 10:00 and 10:30 |
| Option slots | 3 | 3 | 3 |
| **Scorecard at real quotes** | **4 of 4** | **4 of 4** | **4 of 4** |
| Scorecard on the model | 4 of 4 | 4 of 4 | 4 of 4 |
| 1. Sensitivity (strike × first entry), real quotes | 8 of 8, lowest +234.0R a slot | 8 of 8, lowest +235.8R | 8 of 8, lowest +169.6R |
| 2. Walk-forward efficiency, real quotes | 84% | 82% | 107% |
| 3. Reshuffle, real quotes: worst 1 in 20 drawdown (limit 15R) | 8.2R | 8.4R | 7.4R |
| 4. Deflated Sharpe at 405 tries, OPRA fit | 0.997 (Sharpe 4.30) | 0.996 (Sharpe 4.27) | 0.991 (Sharpe 4.24) |
| R a slot, Jan 2020 – Nov 2026: model · real quotes | +393.9R · +316.7R | +396.2R · +319.6R | +347.8R · +263.9R |
| Every year 2020–2026 positive (model and real quotes) | Yes | Yes | Yes |
| Max drawdown a slot (model, marked each minute) | 7.0R | 7.0R | 4.6R |
| Profit factor · win rate (model) | 1.87 · 50% | 1.85 · 50% | 1.77 · 52% |

<p align="center">
  <img src="docs/assets/showcase-yearly.png" alt="R per option slot by year 2020 to 2026 for N210, N171 and N173, on the model and at real-quote prices; every bar is positive" width="900">
</p>

**What could still sink them:**
- **The puts are unchecked.** The strangles sell 0DTE puts 1.5 expected moves out. The real-quote check covers calls only, and puts take its at-the-money ratio.
  - With a flat smile, N173 loses money (−36.7R a slot); N210 and N171 keep +15.3R and +16.5R.
  - With the put wing of one-day options at the close, they keep +127R to +178R.
- **Seven months of quotes stand in for seven years.** The real-quote fit comes from November 2025 to June 2026.
- **Stops may slip.** The model filled every strangle stop exactly at its level; real fills on far-out 0DTE options can be worse in a fast market.
- **A fast market costs most of the edge.** With $0.05 half spreads they keep +31R to +51R a slot.
- **It is one bet on calm-day premium.** The three share the same strangles, and the strangles make most of the R: +795R of N210's +1,182R in total.
- **No year is out of sample.** Strategy selection used the same 2020–2026 data. Adjusting for 405 trials cannot replace validation on fresh data.

## The showcase, exactly

All pieces share NasdaqBacktests’ definitions:
- completed 5-minute candles, with overnight history in the indicators;
- entries at the open of the minute after the signal candle closes;
- full NYSE sessions only.

Each piece holds its own option slot and nothing caps them together, so up to three options (or pairs) are open at once.

| Piece | Rule |
| --- | --- |
| Camarilla breakout (N38, round 3) | From the previous session's high H, low L and close C: H4 = C + 1.1 (H − L) / 2, L4 = C − 1.1 (H − L) / 2. A close above H4 buys the call, below L4 the put, from 10:00 with the last signal before 15:00. Sell on a close back inside H3 / L3 (C ± a quarter of 1.1 (H − L)), or at 15:30. Re-armed after a close back inside H4 / L4. Options 0.25 expected moves out of the money (N210, N171). |
| Alpha158 vote (N210, round 13) | The mean of five Qlib Alpha158 factors over the last 20 M5 candles: RSV (2 × where the close sits in the 20-candle range − 1), IMXD (whether the high came after the low), CNTD (up candles minus down candles, as shares), SUMD (net move ÷ the sum of the moves' sizes) and sign(slope) × R² of the closes. Each runs about −1 to +1. A Camarilla call needs the vote above 0 at its signal candle, a put below 0. |
| Z-score momentum (N23, round 2) | Every 15 minutes from 10:00 to 15:00, z = ln(close ÷ 09:30 open) ÷ (VXN × √variance time since 09:30). Above +0.6 buy the call, below −0.6 the put, 0.5 expected moves in the money (N173). Sell when z is back through 0 at a 15-minute mark, or at 15:30. The next signal can open at once. |
| Calm-day strangle | Only on sessions whose prior VXN close is below its median of the previous 60 sessions. At 10:00, and separately at 10:30, sell a call and a put 1.5 expected moves out of the money. Buy the pair back when it costs 1.5× the credit; otherwise both expire at 16:00. |
| Expected move | Spot × at-the-money volatility × √(variance left to 16:00). Strikes rounded to $1. |
| Costs | $0.01 half spread plus $0.40 commission and fees per contract, on each side. |

## What it takes to run the showcase

| Piece | Trades | A session | Average 1R a contract | Average, 2020 → 2026 | Largest 1R | Average premium or credit |
| --- | --- | --- | --- | --- | --- | --- |
| Camarilla with the vote, 0.25 out (N210) | 1,354 | 0.79 | $88 | $63 → $153 | $425 | $86 premium |
| Camarilla, 0.25 out (N171) | 1,399 | 0.82 | $89 | $64 → $155 | $425 | $87 premium |
| Z-score, 0.5 in the money (N173) | 1,819 | 1.06 | $222 | $162 → $378 | $1,040 | $221 premium |
| Two strangles, stop 1.5× (all three) | 1,788 (894 each) | 1.05 | $23 | $19 → $35 | $54 | $35 credit a pair ($21–$53 for the middle 80%) |

- **Equal R a slot means unequal contracts.** A strangle's 1R is about a quarter of a Camarilla option's ($23 against $88–$89). Risking the same on every slot means selling about four strangle pairs for each breakout option in N210 and N171, and about ten for N173's in-the-money z-score options.
- **Naked selling needs margin, not just the premium.** Under standard Reg T rules, a naked short option needs about 20% of the underlying less the out-of-the-money amount, plus its premium; a strangle needs that for one side plus the other side's premium. At 2026's average QQQ ($684) that is roughly $13,000 a pair. Portfolio margin is lower, and many brokers allow naked 0DTE selling only at their highest options level. Several pairs a slot is a large account.
- **The strangles keep the credit 61% of the time.** The rest are bought back at the stop: 691 of the 1,788 pairs.
- **The worst drawdowns were 4.6R to 7.0R a slot** (model, marked each minute). On a slot sized to risk $100 a trade, that is $460 to $700.

## Showcase results in detail

Every figure here is read from [`results/verify.json`](results/verify.json) (the verification suite, on the model) and [`results/scorecard.json`](results/scorecard.json) (the scorecard, on the model and at real quotes).

### Showcase by period (model, R a slot)

| Period | N210 | N171 | N173 |
| --- | --- | --- | --- |
| 2020–2023 | +213.3R, PF 1.76, DD 7.0R, 1,902 trades | +217.5R, PF 1.76, DD 7.0R, 1,927 trades | +173.4R, PF 1.60, DD 4.6R, 2,194 trades |
| 2024–2025 | +120.4R, PF 1.98, DD 4.0R, 845 trades | +117.5R, PF 1.93, DD 4.0R, 860 trades | +109.1R, PF 1.93, DD 3.2R, 975 trades |
| 2026 to 30 Nov | +60.3R, PF 2.17, DD 5.4R, 395 trades | +61.1R, PF 2.17, DD 4.9R, 400 trades | +65.3R, PF 2.43, DD 3.2R, 438 trades |
| Jan 2020 – Nov 2026 | **+393.9R**, PF 1.87, DD 7.0R, 3,142 trades | **+396.2R**, PF 1.85, DD 7.0R, 3,187 trades | **+347.8R**, PF 1.77, DD 4.6R, 3,607 trades |

- **The quietest years were 2020 and 2023.** 2026 has been as strong as any year.
- **The edge did not fade.** The profit factor is highest in 2026, the opposite of round 9's three, whose 2026 was their thinnest year.
- **The vote's trade-off.** N210 gives up 4.2R a slot on 2020–2023 and gains 2.9R on 2024–2025, against N171.

### Showcase robustness (model, R a slot)

<p align="center">
  <img src="docs/assets/showcase-stress.png" alt="R per slot under every stress test for N210, N171 and N173: green every year positive, teal positive with a losing year, red a loss; only the flat smile for N173 is red" width="900">
</p>

- **68 of the 69 stressed runs make money.** The one loser is N173 with a flat smile.
- **These strategies want dearer options.** Volatility ×1.1 and ×1.2 raise their R and ×0.9 lowers it, the reverse of round 9's buyers.
- **Costs bite but do not sink them.** With $0.02 half spreads and $0.65 fees they keep +217R to +256R; with $0.05, +31R to +51R.
- **The smile and the put wing are where they are fragile.** Strike, exit time and entry window all leave them comfortably positive.
- **The neighbourhood holds.** All 243 neighbouring settings of each are profitable in every year from 2020 to 2026 on the model.

### Showcase walk-forward (scorecard test 2, at real quotes, R a slot)

Each year from 2023, the best of the 243 settings on the three years before it is traded on the unseen year. The table shows R a year on the tuning years, then on the unseen year:

| Unseen year | N210 | N171 | N173 |
| --- | --- | --- | --- |
| 2023 | +55.0R → +25.8R | +54.2R → +27.7R | +41.7R → +14.5R |
| 2024 | +48.6R → +44.1R | +50.4R → +41.9R | +39.9R → +31.2R |
| 2025 | +50.6R → +29.5R | +51.8R → +27.8R | +36.1R → +45.4R |
| 2026 to 30 Nov | +47.3R → +66.3R | +47.3R → +67.2R | +37.5R → +71.1R |
| **Efficiency** | **84%** | **82%** | **107%** |

- **Every unseen year is positive for all three.**
- **On the model, the verification suite's anchored walk-forward agrees.** Re-picking every year from 2021 earns +436.8R a slot for N210 and +435.4R for N171, against +350.3R and +353.9R for their fixed settings.

### Showcase luck and fragility

- **Random direction.** A seeded coin picks each breakout's direction; the strangles are unchanged.
  - None of the 600 coin-flip runs reaches its strategy.
  - Their medians are 83% (N210), 82% (N171) and 93% (N173) of the real totals, so the strangles carry most of the R and the breakout's direction adds the rest.
- **Weekly bootstrap.** Over 362 weeks, the 95% intervals of R per trade are +0.322 to +0.432 (N210), +0.319 to +0.428 (N171) and +0.248 to +0.330 (N173), and all stay above zero on 2020–2023 alone.
- **Deflated Sharpe.** At 405 trials the model scores are all 1.000. The OPRA fit scores are 0.997, 0.996 and 0.991.
- **Not dependent on a few big days.** Without the best 5% of trades they still make +159.4R, +152.3R and +187.2R a slot. Round 9's three lose 337R to 460R that way.
- **Short losing runs.** The longest losing streaks were 15, 15 and 12 trades (July 2020). The longest waits for a new equity high were 78 days for N210 and N171 (28 January – 16 April 2026) and 65 days for N173 (25 February – 30 April 2020).

## The quant scorecard

[`scorecard.py`](scorecard.py) tests the ten highest R per slot and all strategies from Rounds 10–13 from January 2020 through November 2026. [The results](results/scorecard.json) cover the original model and a second version calibrated to OPRA call quotes. Both simulate prices over the full period.

| Test | Pass when |
| --- | --- |
| 1. Parameter sensitivity | The 8 settings next to the chosen one on its two main parameters: 7 or 8 of them make money. Keltner strategies: channel EMA ×0.8 / ×1 / ×1.2 × band −0.25 / 0 / +0.25 ATR. Strangles: strike −0.25 / 0 / +0.25 expected moves × buy-back stop −0.25 / 0 / +0.25 × the credit. Rounds 12–13 and mixes holding pivot, z-score or Alpha158 breakouts: strike × first entry −15 / 0 / +15 minutes, on every member. |
| 2. Walk-forward efficiency | Tune on 3 years (the best of the 243 neighbouring settings), trade the next, unseen year, for 2023–2026. R a year unseen ÷ R a year tuned is 50% or more. |
| 3. Monte Carlo reshuffle | The same trades in 20,000 random orders, at 1% of the account per option slot (so 1/3% an option when three can be open): at most 1 in 20 orders falls past a 15% drawdown (15R a slot). |
| 4. Deflated Sharpe ratio | At least 0.95, using the dispersion of all 215 strategies’ 2024 Sharpe ratios. The 405 trials include 20 original strategies, 197 logged variants and 188 strategies added after Round 2. The seven Round 2 picks are already in the logged variants. |

<p align="center">
  <img src="docs/assets/scorecard.png" alt="Every strategy the scorecard ran, the ten highest R per slot and rounds 10 to 13: Sharpe ratio at real-quote prices, coloured by tests passed; N171, N172, N173, N210, N211 and N214 pass all four" width="900">
</p>

**Real quotes.** The model's option prices were checked against real 0DTE QQQ calls (the OPRA grid: 96 sessions, November 2025 to June 2026, 10:00 to 14:45). The model priced far-out calls too high early in the day: 1.5 expected moves out at 10:00, its bid was a median 1.7× the real *ask*.

`realcheck.opra_fit()` builds a table from those quotes: the median of the real mid ÷ the model's value, for each hour and each strike from at the money to 1.5 moves out. In real-quote mode (`engine.PRICE_FIT`), every option's time value is scaled by that table. That matches the real mid within ±5% in every hour and strike bucket, so a buyer pays about the real ask and a seller gets about the real bid.

Three limits:
- **Puts are unchecked.** The grid has calls only, so puts take the at-the-money ratio.
- **One sample, every year.** The fit comes from seven months and is applied to every year from 2020.
- **Hours outside the grid are clamped.** Before 10:00 and after 14:45, the nearest hour's ratios are used.

### The top 10 by R: 2 of 4, on the model and at real quotes

The ten strategies with the most R per slot, January 2020 to November 2026: round 9's survivors and N212 (round 13, N149 with the Alpha158 vote).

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
- **The deflated Sharpe fails.** Sharpe ratios of 1.85 to 2.00 are what the luckiest of 405 tries with no edge would show.

### Round 10: ten strategies built for the scorecard, on the model

The user's brief (16 December 2026): ten new strategies whose only goal is the four tests, with no kill line and no goal. 49 variants were scanned (Q401–Q449) and every one was logged to [`results/search.jsonl`](results/search.jsonl):

- **Keltner tweaks topped out near a 2.0 Sharpe.** That held through strikes, stops, filters and channel speeds.
- **Selling premium went further.** N18's calm-day short strangle moved against the breakouts (correlation −0.23). Moved further out with a tighter stop, it passed on the model at the time (365 tries); at 405 tries two of the ten still do, N165 and N167.
- **Nine of the ten are that strangle.** N168 runs N142 beside it.

| Strategy | R a slot (model) | Model: 1 · 2 · 3 · 4 | Model passed | Real quotes: R a slot | Real: 1. Sensitivity | 2. WFE | 3. Reshuffle past 15R (95th pct) | 4. DSR (Sharpe) | **Real quotes passed** |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| N161 Calm-day strangle 1.5 moves out, stop 1.5x | +322.6R | 8/8 · 114% · 0.2% · 0.926 | 3 of 4 | +203.0R | 7 of 8 | 138% | 4.7% (14.9R) | 0.015 (2.52) | 3 of 4 |
| N162 Calm-day strangle 1.5 moves out, stop 2x | +197.6R | 8/8 · 119% · 0.0% · 0.655 | 3 of 4 | +140.7R | 8 of 8 | 136% | 0.5% (11.5R) | 0.017 (2.49) | 3 of 4 |
| N163 Calm-day strangle 1.5 moves out, stop 1.75x | +249.6R | 8/8 · 122% · 0.1% · 0.858 | 3 of 4 | +181.8R | 8 of 8 | 116% | 0.6% (12.0R) | 0.074 (2.77) | 3 of 4 |
| N164 Calm-day strangle 1.25 moves out, stop 1.5x | +281.6R | 8/8 · 114% · 1.7% · 0.390 | 3 of 4 | +205.2R | 8 of 8 | 138% | 8.2% (16.1R) | 0.007 (2.42) | 2 of 4 |
| N165 Calm-VXN strangle 1.5 moves out, stop 1.5x, no band filter | +407.8R | 8/8 · 120% · 0.5% · 0.995 | **4 of 4** | +260.5R | 8 of 8 | 136% | 8.0% (15.9R) | 0.092 (2.84) | 2 of 4 |
| N166 Calm-day strangle 1.5 moves out, calm over 120 sessions | +309.6R | 8/8 · 99% · 0.2% · 0.873 | 3 of 4 | +197.8R | 7 of 8 | 111% | 5.0% (15.0R) | 0.011 (2.49) | 3 of 4 |
| N167 Calm-day strangles at 10:00 and 11:00 (two slots) | +293.5R | 8/8 · 145% · 0.0% · 0.995 | **4 of 4** | +175.6R | 8 of 8 | 162% | 0.0% (9.0R) | 0.039 (2.68) | 3 of 4 |
| N168 N142 and a calm-day strangle (two slots) | +418.0R | 8/8 · 97% · 4.5% · 0.268 | 3 of 4 | +380.7R | 8 of 8 | 75% | 14.8% (17.5R) | 0.021 (2.76) | 2 of 4 |
| N169 Calm-day strangle 1.75 moves out, stop 2x | +173.2R | 8/8 · 119% · 0.1% · 0.386 | 3 of 4 | +112.6R | 8 of 8 | 136% | 1.2% (12.5R) | 0.001 (2.09) | 3 of 4 |
| N170 Calm-day strangle 1.25 moves out, stop 1.75x | +218.3R | 8/8 · 122% · 0.4% · 0.311 | 3 of 4 | +140.5R | 8 of 8 | 116% | 6.0% (15.5R) | 0.000 (2.04) | 2 of 4 |

With calibrated prices, all ten fall below the deflated Sharpe threshold. Under a flat volatility smile every standalone strangle loses money. Wider spreads also eliminate most of the gains.

### Round 11: passing at real quotes

The user then asked to keep searching until a strategy passes at real quotes. Every variant was judged at those prices and logged:

- **15 strangle settings and mixes (Q450–Q464).** At real prices the best lone strangle is N165 (no band filter), with a Sharpe ratio of 2.84. That is not enough on its own.
- **20 lower-variance pieces and mixes (Q465–Q484).**
- **36 fixed mixes, scored offline (C…).** Each is no breakout or one of four, plus one or two strangles. Members that hold their own slots run independently, so a mix's trades are exactly its members' trades side by side.

Breakouts earn on days that run and strangles on days that don't. Two strangle times (10:00 and 10:30) plus one breakout family lifted the Sharpe ratio past 4 at real prices, and the extra slots cut each option's share of the risk. Five mixes were declared (N171–N175):

| Strategy | R a slot (model) | Model: 1 · 2 · 3 · 4 | Model passed | Real quotes: R a slot | Real: 1. Sensitivity | 2. WFE | 3. Reshuffle past 15R (95th pct) | 4. DSR (Sharpe) | **Real quotes passed** |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **N171** Camarilla breakouts and calm-day strangles at 10:00 and 10:30 (three slots) | +396.2R | 8/8 · 97% · 0.0% · 1.000 | **4 of 4** | +319.6R | 8 of 8 | 82% | 0.0% (8.4R) | 0.996 (4.27) | **4 of 4** |
| **N172** Camarilla breakouts in the money and two strangles (three slots) | +283.5R | 8/8 · 103% · 0.0% · 1.000 | **4 of 4** | +222.9R | 8 of 8 | 90% | 0.0% (6.7R) | 0.979 (4.14) | **4 of 4** |
| **N173** Z-score momentum in the money and two strangles (three slots) | +347.8R | 8/8 · 107% · 0.0% · 1.000 | **4 of 4** | +263.9R | 8 of 8 | 107% | 0.0% (7.4R) | 0.991 (4.24) | **4 of 4** |
| **N174** Camarilla breakouts and a 10:30 strangle (two slots) | +390.4R | 8/8 · 81% · 0.4% · 0.990 | **4 of 4** | +349.1R | 8 of 8 | 63% | 1.7% (13.3R) | 0.731 (3.54) | 3 of 4 |
| N175 Calm-day strangles at 10:00 and 10:30 (two slots) | +397.5R | 8/8 · 121% · 0.0% · 1.000 | **4 of 4** | +259.9R | 8 of 8 | 134% | 0.0% (8.8R) | 0.436 (3.28) | 3 of 4 |

**N171, N172 and N173 pass all four tests in both pricing models.** N171 is Camarilla breakouts (round 3's N38) plus calm-VXN strangles at 10:00 and 10:30, three slots:
- **+319.6R a slot at real quotes** (+396.2R on the model).
- **Every year from 2020 to 2026 between +42R and +61R a slot** on the model.
- **A Sharpe ratio of 4.27 at real quotes**, and a worst 1 in 20 shuffled drawdown of 8.4R a slot.

What would sink them, from the verification suite (model prices, R a slot):
- **A flat smile is the weak spot.** N171 keeps +16.5R, N174 +106.0R, and N172 and N173 lose 29R and 37R. Real calls get *cheaper* further out, so this stress is harsher on calls than the market was. For puts nobody here has checked.
- **They survive wider spreads.** With $0.05 spreads and $0.65 fees (a fast market) they keep +30R to +84R; with $0.02, +183R to +269R.
- **The put wing matters.** With the put wing of one-day options at the close (c = 0.06), they keep +102R to +229R.
- **The edge is not one lucky direction.** None of 200 random-direction controls reached any of them.
- **N174 misses one test.** Its fitted walk-forward efficiency is 63% and, at 405 tries, its deflated Sharpe is 0.731.

**Execution risk.** The OPRA fit covers calls only, over seven months. Intraday bid and ask quotes for the puts, as well as achievable stop fills, remain unchecked.

The reshuffle drawdown is measured on closed trades in exit order. 2026 counts as 11/12 of a year in the walk-forward.

## Round 12

**Seven of 20 pass three tests under the OPRA fit. None pass four.** At 385 tries N194 alone passed all four on the original model. It combines a pullback trade with short strangles based on balanced pressure and clustered closes. With round 13's 20 tries counted (405), its deflated Sharpe is 0.929 on the model and 0.018 under the OPRA fit, so it passes three on both. It also lost 31.67R per slot in the separate stress test with a $0.05 half spread and a $0.65 fee.

We kept all 20 entries. The table shows cumulative R per slot from January 2020 through November 2026. The last column uses the original model with the higher costs above. The two scores count tests passed out of four.

| ID | Rule or members | Slots | Model R | Score | OPRA fit R | Score | Higher costs R |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| N176 | Ordered range extension | 1 | +48.26 | 1/4 | +57.82 | 1/4 | +18.11 |
| N177 | Directional vote and distance | 1 | +36.25 | 2/4 | +45.02 | 2/4 | +7.02 |
| N178 | Wick rejection | 1 | -7.46 | 0/4 | -2.18 | 0/4 | -23.68 |
| N179 | Body-confirmed close break | 1 | +32.22 | 1/4 | +38.76 | 1/4 | +11.15 |
| N180 | Orderly pullback | 1 | +30.59 | 1/4 | +35.71 | 1/4 | +15.34 |
| N181 | Gap failure with sustained pressure | 1 | +17.17 | 1/4 | +19.84 | 1/4 | +9.89 |
| N182 | Centered range strangle | 1 | +148.46 | 3/4 | +89.72 | 2/4 | -36.52 |
| N183 | Two-way flow strangle | 1 | +181.17 | 3/4 | +92.08 | 2/4 | -69.42 |
| N184 | Falling range strangle | 1 | +207.51 | 3/4 | +150.51 | 3/4 | -35.61 |
| N185 | Alternating returns strangle | 1 | +141.28 | 3/4 | +73.56 | 2/4 | -62.72 |
| N186 | Balanced pressure strangle | 1 | +265.50 | 3/4 | +176.20 | 3/4 | -28.69 |
| N187 | Clustered closes strangle | 1 | +233.73 | 3/4 | +125.16 | 2/4 | -81.67 |
| N188 | N176 + N182 | 1 | +196.72 | 2/4 | +147.55 | 2/4 | -18.41 |
| N189 | N177 + N183 | 1 | +217.42 | 2/4 | +137.10 | 2/4 | -62.40 |
| N190 | N178 + N179 | 2 | +12.38 | 1/4 | +18.29 | 1/4 | -6.26 |
| N191 | N184 + N185 | 2 | +174.39 | 3/4 | +112.03 | 3/4 | -49.17 |
| N192 | N176 + N184 + N187 | 3 | +163.17 | 3/4 | +111.16 | 3/4 | -33.06 |
| N193 | N177 + N186 + N185 | 3 | +147.68 | 3/4 | +98.26 | 3/4 | -28.13 |
| N194 | N180 + N186 + N187 | 3 | +176.61 | 3/4 | +112.35 | 3/4 | -31.67 |
| N195 | N181 + N184 + N183 | 3 | +135.28 | 3/4 | +87.48 | 3/4 | -31.71 |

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

**Three of the 20 pass all four tests at real quotes: N210, N211 and N214.** Ten pass all four on the model. Two of the three are near copies of earlier winners:
- **N210 is N171 and N211 is N173**, each with a vote of five Alpha158 factors as a filter on the breakout. The vote rarely disagrees with a breakout, so they correlate 0.99 and 1.0 day by day with their parents. RD-Agent's own rule drops a new factor that correlates 0.99 with a kept one; by it, both are duplicates.
- **N214 is the one new pass.** It swaps N171's Camarilla breakouts for Alpha158 range-position (RSV) breakouts half a move in the money, beside the same two strangles. Its deflated Sharpe at real quotes is 0.950, exactly on the line.

The [rules](strategies.py#L2089), each with its idea and source, follow round 12's in `strategies.py`. What each repository gave:
- **Qlib.** The [Alpha158](https://github.com/microsoft/qlib/blob/main/qlib/contrib/data/loader.py) factor expressions (RSV, IMXD, CNTD, SUMD, KLEN, KSFT, RSQR, RESI) at its windows, on 5-minute candles with overnight history. Its `AverageEnsemble` (an equal-weight vote) and its rolling workflow: a ridge regression of the rest-of-session return on 16 features, refitted each month on the 252 sessions before it.
- **D-Tale.** Its outlier rule ([`calc_outlier_range`](https://github.com/man-group/dtale/blob/master/dtale/views.py): Tukey's fences, Q1 − 1.5 IQR and Q3 + 1.5 IQR), used as a breakout on the move since the open (N204) and to skip strangles on sessions whose gap or previous range is an outlier (N205).
- **RD-Agent.** Its factor loop: propose, code, test, keep what beats the best so far. Batch A (N196–N205) was written before any of it ran; batch B (N206–N215) after, from batch A's results at real quotes, mixing its best pieces with N171, N173 and N149.
- **ArcticDB.** No trading rule. [`snapshot.py`](snapshot.py) stores the 2,700,345 minute bars, 2,000 daily VXN rows and 75,282 OPRA quotes this round ran on in a versioned local library and pins them in the snapshot `round13`. [`results/snapshot.json`](results/snapshot.json) records each version and SHA-256 hash, so a later test can read back exactly these rows.

| Strategy | R a slot (model) | Model: 1 · 2 · 3 · 4 | Model passed | Real quotes: R a slot | Real: 1. Sensitivity | 2. WFE | 3. Reshuffle past 15R (95th pct) | 4. DSR (Sharpe) | **Real quotes passed** |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| N196 Alpha158 IMXD: the high after the low | +225.2R | 8/8 · 21% · 100.0% · 0.000 | 1 of 4 | +280.2R | 8 of 8 | 29% | 100.0% (78.8R) | 0.000 (1.00) | 1 of 4 |
| N197 Alpha158 RSV: a close at the top of 60 candles | +337.3R | 8/8 · 36% · 100.0% · 0.000 | 1 of 4 | +385.9R | 8 of 8 | 48% | 100.0% (47.8R) | 0.000 (1.66) | 1 of 4 |
| N198 Alpha158 CNTD: more up candles than down | +226.8R | 8/8 · 20% · 100.0% · 0.000 | 1 of 4 | +261.9R | 8 of 8 | 28% | 100.0% (43.7R) | 0.000 (1.25) | 1 of 4 |
| N199 Alpha158 SUMD: net move over the path | +148.1R | 8/8 · 57% · 100.0% · 0.000 | 2 of 4 | +170.6R | 8 of 8 | 57% | 100.0% (48.8R) | 0.000 (1.00) | 2 of 4 |
| N200 Alpha158 KLEN and KSFT: a wide candle closing at its end | +230.0R | 8/8 · 41% · 100.0% · 0.000 | 1 of 4 | +256.5R | 8 of 8 | 45% | 100.0% (73.5R) | 0.000 (1.02) | 1 of 4 |
| N201 Alpha158 RSQR and RESI: a pullback to a straight line | -1.8R | 4/8 · 37% · 100.0% · 0.000 | 0 of 4 | +18.2R | 5 of 8 | 42% | 100.0% (56.4R) | 0.000 (0.18) | 0 of 4 |
| N202 Qlib ensemble: five Alpha158 factors vote | +242.3R | 8/8 · 42% · 100.0% · 0.000 | 1 of 4 | +288.4R | 8 of 8 | 50% | 100.0% (72.8R) | 0.000 (1.06) | 2 of 4 |
| N203 Qlib rolling model: Alpha158 features, refitted each month | +270.9R | 8/8 · 50% · 100.0% · 0.000 | 2 of 4 | +316.7R | 8 of 8 | 63% | 100.0% (44.1R) | 0.000 (1.58) | 2 of 4 |
| N204 D-Tale outliers: a move since the open past Tukey's fence | +15.7R | 8/8 · 174% · 66.4% · 0.000 | 2 of 4 | +16.1R | 8 of 8 | 169% | 69.5% (27.1R) | 0.000 (0.26) | 2 of 4 |
| N205 Calm-VXN strangles at 10:00 and 10:30, outlier sessions skipped (two slots) | +383.2R | 8/8 · 122% · 0.0% · 1.000 | **4 of 4** | +248.9R | 8 of 8 | 135% | 0.0% (8.8R) | 0.339 (3.18) | 3 of 4 |
| N206 N171 plus the Qlib rolling model (four slots) | +364.9R | 8/8 · 87% · 0.0% · 1.000 | **4 of 4** | +318.9R | 8 of 8 | 62% | 0.0% (8.3R) | 0.911 (3.76) | 3 of 4 |
| N207 N173 plus the Qlib rolling model (four slots) | +328.6R | 8/8 · 96% · 0.0% · 1.000 | **4 of 4** | +277.1R | 8 of 8 | 70% | 0.0% (7.7R) | 0.864 (3.70) | 3 of 4 |
| N208 Alpha158 RSV breakouts and two calm-day strangles (three slots) | +377.5R | 8/8 · 94% · 0.0% · 1.000 | **4 of 4** | +301.9R | 8 of 8 | 93% | 0.2% (10.7R) | 0.802 (3.62) | 3 of 4 |
| N209 Qlib rolling model and two calm-day strangles (three slots) | +355.3R | 8/8 · 102% · 0.0% · 1.000 | **4 of 4** | +278.9R | 8 of 8 | 88% | 0.1% (9.8R) | 0.737 (3.56) | 3 of 4 |
| **N210** Camarilla breakouts the Alpha158 vote agrees with, and two strangles (three slots) | +393.9R | 8/8 · 96% · 0.0% · 1.000 | **4 of 4** | +316.7R | 8 of 8 | 84% | 0.0% (8.2R) | 0.997 (4.30) | **4 of 4** |
| **N211** Z-score momentum the vote agrees with, in the money, and two strangles (three slots) | +348.0R | 8/8 · 107% · 0.0% · 1.000 | **4 of 4** | +264.0R | 8 of 8 | 106% | 0.0% (7.4R) | 0.991 (4.24) | **4 of 4** |
| N212 One slot: three speeds with the Alpha158 vote | +516.6R | 8/8 · 70% · 100.0% · 0.000 | 2 of 4 | +565.3R | 8 of 8 | 72% | 100.0% (48.4R) | 0.000 (1.94) | 2 of 4 |
| N213 The SOTA pool: Camarilla, z-score, rolling model and two strangles (five slots) | +341.6R | 8/8 · 85% · 0.0% · 0.996 | **4 of 4** | +309.4R | 8 of 8 | 67% | 0.0% (6.8R) | 0.843 (3.65) | 3 of 4 |
| **N214** Alpha158 RSV breakouts in the money and two strangles (three slots) | +326.9R | 8/8 · 108% · 0.0% · 1.000 | **4 of 4** | +241.8R | 8 of 8 | 108% | 0.0% (8.0R) | 0.950 (3.95) | **4 of 4** |
| N215 Rolling model and RSV breakouts with two strangles (four slots) | +350.8R | 8/8 · 88% · 0.0% · 0.970 | **4 of 4** | +305.6R | 8 of 8 | 62% | 0.1% (9.8R) | 0.413 (3.27) | 3 of 4 |

What batch A showed (real quotes, R a slot, January 2020 – November 2026):
- **Alpha158 factors trade like round 9's breakouts.** Alone they make +171R to +386R a slot with Sharpe ratios of 1.0 to 1.7, and every one loses 2026. They pass parameter sensitivity but fail the reshuffle and the deflated Sharpe.
- **The rolling model (N203) is the least like the old winners.** +316.7R a slot, Sharpe 1.58, correlation 0.44 with N149, but it loses 2021 and 2026.
- **Two ideas did not work.** The pullback to a straight line (N201) is about flat, and the Tukey breakout (N204) trades rarely and makes +16R.
- **D-Tale's outlier filter changed little.** N205's strangles track N175's at 0.98 and their Sharpe ratio is slightly lower (3.18 against 3.28).

What batch B showed: every mix is positive in every year at real quotes, with Sharpe ratios of 3.3 to 4.3. By RD-Agent's keep-the-best rule only N210 beats its parent, by 0.03 of Sharpe. Adding the rolling model to N171 or N173 (N206, N207) lowered the Sharpe ratio to 3.7–3.8 and the deflated Sharpe below 0.95. The vote did nothing for N149 (N212: 2 of 4, as before).

The same tests and limits as rounds 10–12 apply here: puts are priced by the model, the real-quote fit is seven months of calls, and every year from 2020 was seen while choosing batch B.

## Round 9: the highest R per slot

Before the showcase, this README led with round 9's top 3, ranked by R per slot. They make the most R of any strategy here but pass 2 of the 4 scorecard tests. The [dashboard](#dashboard-and-api) still shows them.

<p align="center">
  <img src="docs/assets/dashboard-verdict.png" alt="NakedOptionsBacktests dashboard: verdict tab with round 9's top 3 naked 0DTE strategies from January 2020 to November 2026, every year positive, N149 at +519.4R a slot" width="900">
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
    STR["strategies.py<br/>215 strategies"] --> RUN["run.py<br/>Rounds 1–9 use a return cutoff · Rounds 10–13 run in full"]
    ENG --> RUN
    RUN --> RES["results/results.json<br/>215 entries · 11 Round 9 survivors"]
    RES --> VER["verify.py<br/>NasdaqBacktests' suite on survivors and scorecard entries<br/>stress · window · 243 neighbours · walk-forward<br/>coin flips · bootstrap · DSR · fragility"]
    OB -->|"OPRA 0DTE call asks"| RC["realcheck.py<br/>calls at real asks vs the model"]
    VER --> SC["scorecard.py<br/>model and OPRA fit"]
    RC --> SC
    SC --> REP["report.py"]
    VER --> REP
    RC --> REP
    REP --> DASH["results/dashboard.json"]
    REP --> PNG["docs/assets/*.png"]
    DASH --> APP["app.py<br/>127.0.0.1:8767"]
    ENG -->|"/api/day"| APP
    APP --> UI["ui/ dashboard<br/>Chart.js · FearGreedFlow dark"]
```

1. **Prepare once.** `prepare()` builds M5 candles labelled by their close time, the full NYSE sessions, a sessions × slots matrix of closes, each session’s 09:30 open and previous close, and the variance each session has realised since 09:30 at every minute.
2. **Vectorise the signals.** A strategy turns the M5 series into boolean long and short matrices of shape *sessions × slots*, with optional exit and stop matrices.
3. **Walk each session.** One position at a time per playbook, and at most `max_open` options across playbooks when a strategy sets a cap. At a signal the engine picks the strike, prices the option, and values it at every minute’s open, high, low and close until the exit.
4. **Measure.** Each trade records its strike, premium, exit value, R and exit reason, and its minute-by-minute mark-to-market, so drawdown includes open losses. The marks of overlapping options add up.

## The option model

No free source has intraday QQQ option quotes for 2019–2026, so the engine prices every option. The model is OptionsBacktests’, unchanged; its calibration is documented there ([the option model](https://github.com/Darthh/OptionsBacktests#the-option-model)).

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

- **At the top 3’s strikes, the model’s R is within 0.004R a trade of the real R** (0.002R at a quarter move, 0.004R at half). One move out it is kinder by 0.055R.
- **The model is not cheap.** It prices calls at or above the real ask (median 1.03× at the money, 1.26× one move out).
- **What the free data cannot check:** puts (the grid has calls only), which make nearly all of the top 3’s profit; exits before expiry, which is how every top-3 trade ends; and the price level before November 2025. End-of-day one-day options sat at 0.82 × VXN in 2024 and 0.76 in 2026, so the volatility × 1.1 stress is the fair test for 2024. Before 2024 there is no calibration at all: 2020–2023 options get the same multiple of VXN, so a year whose one-day options sat dearer against VXN is priced too cheap by that much.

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
  <img src="docs/assets/scoreboard.png" alt="All 160 naked 0DTE strategies: 2024 R per option slot against a +127R kill line drawn for this chart, with the January 2020 to November 2026 R per slot for the 11 survivors" width="900">
</p>

| Strategy | Round | Trade | 2024 per slot (kill test) | 2025 | 2026 | Jan 2024 – Nov 2026 per slot | Jan 2020 – Nov 2026 per slot | Result |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| N01 First half hour, at the money | 1 | bought | +52.2R |  |  |  |  | killed |
| N02 First half hour, half a move out, closed at 15:30 | 1 | bought | +87.8R |  |  |  |  | killed |
| N03 Stop-and-reverse (OptionsBacktests S29), a quarter move out | 1 | bought | +86.4R |  |  |  |  | killed |
| N04 Two playbooks (OptionsBacktests S30), a quarter move out (up to two open) | 1 | bought | +84.4R |  |  |  |  | killed |
| N05 Noise-area breakouts with a band exit | 1 | bought | +42.2R |  |  |  |  | killed |
| N06 NasdaqBacktests' five-condition entry with its ATR stop and trail | 1 | bought | +44.3R |  |  |  |  | killed |
| N07 Opening-range breakout at 09:35 | 1 | bought | +28.7R |  |  |  |  | killed |
| N08 Into-the-close momentum, held to expiry | 1 | bought | −6.4R |  |  |  |  | killed |
| N09 Gap and go | 1 | bought | +12.1R |  |  |  |  | killed |
| N10 Held trend, bought for the afternoon | 1 | bought | +0.3R |  |  |  |  | killed |
| N11 Volatility-expansion breakout | 1 | bought | +6.2R |  |  |  |  | killed |
| N12 Lottery ticket: first half hour, one move out, held to expiry | 1 | bought | +58.0R |  |  |  |  | killed |
| N13 First half hour with a double-or-half bracket | 1 | bought | +23.5R |  |  |  |  | killed |
| N14 Long straddle on fast mornings | 1 | bought | −1.6R |  |  |  |  | killed |
| N15 Sell the other side of the first half hour | 1 | sold | −2.0R |  |  |  |  | killed |
| N16 Sell against the stop-and-reverse direction | 1 | sold | −10.3R |  |  |  |  | killed |
| N17 Short strangle every day at 10:00 (benchmark) | 1 | sold | −18.0R |  |  |  |  | killed |
| N18 Calm-day short strangle | 1 | sold | +3.4R |  |  |  |  | killed |
| N19 Afternoon short straddle on range days | 1 | sold | −25.5R |  |  |  |  | killed |
| N20 Last-hour short strangle | 1 | sold | −8.1R |  |  |  |  | killed |
| N21 Keltner channel breakouts, out at the EMA | 2 | bought | +125.6R |  |  |  |  | killed |
| N22 15-minute opening-range breakouts, stop at the midpoint | 2 | bought | +72.0R |  |  |  |  | killed |
| N23 Standardised-move momentum, every 15 minutes | 2 | bought | +100.3R |  |  |  |  | killed |
| N24 NasdaqBacktests' five conditions plus an EMA cross (up to two open) | 2 | bought | +71.4R |  |  |  |  | killed |
| N25 NasdaqBacktests' five conditions plus noise-area breakouts (up to two open) | 2 | bought | +60.3R |  |  |  |  | killed |
| N26 Standardised-move momentum, threshold 0.65 | 2 | bought | +94.5R |  |  |  |  | killed |
| N27 Z-score momentum plus a trend-filtered 15-minute opening range (up to two open) | 2 | bought | +59.6R |  |  |  |  | killed |
| N28 Donchian channel breakout (Turtle rules, on 5-minute candles) | 3 | bought | +79.1R |  |  |  |  | killed |
| N29 Bollinger band breakout, out at the middle band | 3 | bought | +90.5R |  |  |  |  | killed |
| N30 TTM Squeeze release | 3 | bought | +34.7R |  |  |  |  | killed |
| N31 MACD signal-line cross above or below zero | 3 | bought | +43.3R |  |  |  |  | killed |
| N32 RSI range shift: 60 in, 50 out | 3 | bought | +57.0R |  |  |  |  | killed |
| N33 ADX/DMI trend start | 3 | bought | +29.2R |  |  |  |  | killed |
| N34 Parabolic SAR stop-and-reverse | 3 | bought | +55.1R |  |  |  |  | killed |
| N35 Heikin-Ashi trend candles | 3 | bought | +21.9R |  |  |  |  | killed |
| N36 Larry Williams volatility breakout | 3 | bought | +84.7R |  |  |  |  | killed |
| N37 Floor pivot breakout (R1 / S1) | 3 | bought | +85.6R |  |  |  |  | killed |
| N38 Camarilla H4 / L4 breakout | 3 | bought | +87.1R |  |  |  |  | killed |
| N39 NR7 opening-range breakout | 3 | bought | +30.8R |  |  |  |  | killed |
| N40 Regression-slope t-statistic | 3 | bought | +43.4R |  |  |  |  | killed |
| N41 Elder impulse system | 3 | bought | +85.5R |  |  |  |  | killed |
| N42 Hull moving average turn | 3 | bought | +33.6R |  |  |  |  | killed |
| N43 TWAP reclaim with the session trend | 3 | bought | −34.6R |  |  |  |  | killed |
| N44 Ichimoku cloud breakout | 3 | bought | +60.4R |  |  |  |  | killed |
| N45 Gap fill fade | 3 | bought | +8.5R |  |  |  |  | killed |
| N46 Connors RSI(2) pullback in the trend | 3 | bought | −11.8R |  |  |  |  | killed |
| N47 Keltner breakouts on trending stretches only | 3 | bought | +120.8R | +65.3R | −1.3R | +184.8R |  | killed, 2026 negative |
| N48 Keltner breakouts with a pyramid add at 3 ATR (up to two open) | 3 | bought | +89.5R |  |  |  |  | killed |
| N49 Z-score momentum with a 45-minute time stop | 3 | bought | +94.9R |  |  |  |  | killed |
| N50 Keltner plus z-score momentum (up to two open) | 3 | bought | +110.1R |  |  |  |  | killed |
| N51 Z-score momentum with a pyramid add at 1.3 (up to two open) | 3 | bought | +74.7R |  |  |  |  | killed |
| N52 Bollinger breakouts with a pyramid add at 3 standard deviations (up to two open) | 3 | bought | +64.7R |  |  |  |  | killed |
| N53 Keltner breakouts plus noise-area breakouts (up to two open) | 3 | bought | +97.1R |  |  |  |  | killed |
| N54 Keltner breakouts with two pyramid adds, at 3 and 4 ATR (up to three open) | 3 | bought | +74.6R |  |  |  |  | killed |
| N55 Turtle pyramid on Keltner: a unit every half ATR, up to four | 4 | bought | +78.0R |  |  |  |  | killed |
| N56 Keltner, z-score and noise-area breakouts side by side (up to three open) | 4 | bought | +96.3R |  |  |  |  | killed |
| N57 N54's Keltner pyramid plus z-score momentum (up to four open) | 4 | bought | +79.6R |  |  |  |  | killed |
| N58 Z-score Turtle pyramid: 0.65, 1.0, 1.3 and 1.6 | 4 | bought | +60.0R |  |  |  |  | killed |
| N59 Bollinger Turtle pyramid: 2, 2.5, 3 and 3.5 standard deviations | 4 | bought | +58.6R |  |  |  |  | killed |
| N60 Keltner pyramid plus noise-area breakouts (up to three open) | 4 | bought | +82.6R |  |  |  |  | killed |
| N61 Keltner pyramid plus Camarilla breakouts (up to three open) | 4 | bought | +88.7R |  |  |  |  | killed |
| N62 Keltner and z-score, each with its pyramid add (up to four open) | 4 | bought | +82.1R |  |  |  |  | killed |
| N63 Fast and slow Keltner channels with a 3-ATR add (up to three open) | 4 | bought | +86.8R |  |  |  |  | killed |
| N64 Keltner pyramid with the adds half a move out of the money (up to three open) | 4 | bought | +89.9R |  |  |  |  | killed |
| N65 Donchian pyramid: 20-, 40- and 80-candle breakouts (up to three open) | 4 | bought | +87.4R |  |  |  |  | killed |
| N66 Keltner pyramid plus Elder impulse (up to three open) | 4 | bought | +88.2R |  |  |  |  | killed |
| N67 Keltner pyramid plus Larry Williams' volatility breakout (up to three open) | 4 | bought | +87.9R |  |  |  |  | killed |
| N68 Four signals: Keltner, z-score, noise area and Bollinger (up to four open) | 4 | bought | +94.8R |  |  |  |  | killed |
| N69 Keltner pyramid plus the opening range with the trend (up to three open) | 4 | bought | +69.4R |  |  |  |  | killed |
| N70 Keltner at 3 ATR on its own | 4 | bought | +53.5R |  |  |  |  | killed |
| N71 Extreme Keltner pyramid: 3, 4 and 5 ATR (up to three open) | 4 | bought | +44.9R |  |  |  |  | killed |
| N72 Z-score pyramid plus noise-area breakouts (up to three open) | 4 | bought | +72.7R |  |  |  |  | killed |
| N73 Keltner and z-score pyramids together: five units (up to five open) | 4 | bought | +74.7R |  |  |  |  | killed |
| N74 Keltner pyramid, z-score and noise-area breakouts (up to five open) | 4 | bought | +77.4R |  |  |  |  | killed |
| N75 N74 plus Bollinger breakouts (up to six open) | 5 | bought | +79.6R |  |  |  |  | killed |
| N76 N74 plus a slow Keltner channel on EMA40 (up to six open) | 5 | bought | +85.6R |  |  |  |  | killed |
| N77 Turtle Keltner pyramid plus the z-score pyramid (up to six open) | 5 | bought | +76.9R |  |  |  |  | killed |
| N78 Turtle Keltner pyramid plus z-score and noise-area breakouts (up to six open) | 5 | bought | +79.2R |  |  |  |  | killed |
| N79 N73 plus noise-area breakouts (up to six open) | 5 | bought | +73.7R |  |  |  |  | killed |
| N80 N68 plus the z-score add (up to five open) | 5 | bought | +86.8R |  |  |  |  | killed |
| N81 Fast, standard and slow Keltner, each with a 3-ATR add (up to six open) | 5 | bought | +88.9R |  |  |  |  | killed |
| N82 All-stars: the seven playbooks with the most R per option (up to seven open) | 5 | bought | +92.0R |  |  |  |  | killed |
| N83 Keltner pyramid plus Bollinger pyramid (up to four open) | 5 | bought | +77.1R |  |  |  |  | killed |
| N84 Keltner and Bollinger Turtle pyramids (up to eight open) | 5 | bought | +68.3R |  |  |  |  | killed |
| N85 Keltner and z-score Turtle pyramids (up to eight open) | 5 | bought | +69.0R |  |  |  |  | killed |
| N86 Keltner breakouts with the day's direction | 5 | bought | +121.3R |  |  |  |  | killed |
| N87 N74 with every breakout taken in the day's direction (up to five open) | 5 | bought | +75.9R |  |  |  |  | killed |
| N88 Keltner pyramid plus Camarilla and Williams breakouts (up to four open) | 5 | bought | +87.7R |  |  |  |  | killed |
| N89 N62 plus noise-area and Bollinger breakouts (up to six open) | 5 | bought | +81.3R |  |  |  |  | killed |
| N90 Slow Keltner pyramid (EMA40) plus z-score (up to four open) | 5 | bought | +99.2R |  |  |  |  | killed |
| N91 N74 with its adds half a move out of the money (up to five open) | 5 | bought | +86.5R |  |  |  |  | killed |
| N92 N91 plus Bollinger breakouts (up to six open) | 5 | bought | +87.2R |  |  |  |  | killed |
| N93 N74 with every option half a move out of the money (up to five open) | 5 | bought | +90.8R |  |  |  |  | killed |
| N94 Turtle Keltner pyramid with its adds half a move out (up to four open) | 5 | bought | +94.1R |  |  |  |  | killed |
| N95 One slot: Keltner first, then z-score, then noise-area breakouts | 6 | bought | +115.5R |  |  |  |  | killed |
| N96 One slot shared by N82's seven playbooks | 6 | bought | +82.9R |  |  |  |  | killed |
| N97 Two slots shared by N82's seven playbooks | 6 | bought | +106.8R |  |  |  |  | killed |
| N98 One slot: Keltner at three speeds | 6 | bought | +127.0R | +68.6R | −1.7R | +193.8R |  | killed, 2026 negative |
| N99 One slot: Keltner, then z-score | 6 | bought | +115.7R |  |  |  |  | killed |
| N100 One slot: Keltner, then Bollinger | 6 | bought | +92.6R |  |  |  |  | killed |
| N101 One slot: Keltner, then yesterday's levels (Williams, Camarilla) | 6 | bought | +106.7R |  |  |  |  | killed |
| N102 Two slots shared by N76's six playbooks | 6 | bought | +116.1R |  |  |  |  | killed |
| N103 Two slots shared by N84's eight playbooks | 6 | bought | +91.1R |  |  |  |  | killed |
| N104 Two slots shared by N85's eight playbooks | 6 | bought | +107.8R |  |  |  |  | killed |
| N105 Keltner breakouts, half a move out of the money | 6 | bought | +140.1R | +64.5R | −12.1R | +192.6R |  | killed, 2026 negative |
| N106 Slow Keltner channel (EMA40) on its own | 6 | bought | +126.5R |  |  |  |  | killed |
| N107 Keltner breakouts, puts only | 6 | bought | +105.2R |  |  |  |  | killed |
| N108 Z-score momentum, puts only | 6 | bought | +67.3R |  |  |  |  | killed |
| N109 Two slots shared by N91's playbooks (cheaper adds) | 6 | bought | +129.7R | +47.4R | +1.6R | +178.7R | +436.1R | survived, every year 2020–2026 positive |
| N110 Two slots: the four best playbooks per option | 6 | bought | +110.3R |  |  |  |  | killed |
| N111 Three slots shared by N82's seven playbooks | 6 | bought | +110.5R |  |  |  |  | killed |
| N112 One slot shared by eight signals | 6 | bought | +71.8R |  |  |  |  | killed |
| N113 Two slots shared by eight signals | 6 | bought | +96.1R |  |  |  |  | killed |
| N114 Three slots shared by eight signals | 6 | bought | +104.6R |  |  |  |  | killed |
| N115 Keltner on EMA30 | 6 | bought | +137.4R | +76.9R | +2.7R | +217.1R | +511.2R | survived, every year 2020–2026 positive |
| N116 Keltner on EMA50 | 6 | bought | +109.7R |  |  |  |  | killed |
| N117 Keltner on EMA60 | 6 | bought | +103.7R |  |  |  |  | killed |
| N118 Slow Keltner at 2.5 ATR | 6 | bought | +112.7R |  |  |  |  | killed |
| N119 Slow Keltner, half a move out of the money | 6 | bought | +145.7R | +73.8R | −5.7R | +213.8R |  | killed, 2026 negative |
| N120 Slow Bollinger bands (SMA40, 2 standard deviations) | 6 | bought | +95.2R |  |  |  |  | killed |
| N121 One slot: the slow channel first, then the standard one | 6 | bought | +138.7R | +88.5R | −3.0R | +224.2R |  | killed, 2026 negative |
| N122 Slow Keltner with the day's direction | 6 | bought | +120.6R |  |  |  |  | killed |
| N123 Keltner on EMA30, half a move out of the money | 6 | bought | +151.5R | +76.4R | −9.5R | +218.4R |  | killed, 2026 negative |
| N124 One slot: Keltner on EMA30, then EMA40, then EMA20 | 6 | bought | +136.3R | +91.4R | −1.4R | +226.4R |  | killed, 2026 negative |
| N125 One slot: the slow channel first, then the standard one, half a move out | 6 | bought | +157.2R | +88.6R | −14.1R | +231.7R |  | killed, 2026 negative |
| N126 Keltner on EMA30 with the day's direction | 7 | bought | +131.7R | +65.0R | +13.2R | +209.9R | +451.0R | survived, every year 2020–2026 positive |
| N127 Keltner on EMA30 on clear trend days | 7 | bought | +101.8R |  |  |  |  | killed |
| N128 Slow Keltner (EMA40) on clear trend days | 7 | bought | +99.9R |  |  |  |  | killed |
| N129 One slot: the three channel speeds, each with the day | 7 | bought | +132.5R | +75.1R | +14.9R | +222.5R | +464.2R | survived, every year 2020–2026 positive |
| N130 Keltner on EMA30, at the money | 7 | bought | +88.7R |  |  |  |  | killed |
| N131 Keltner on EMA30, no entries after 14:00 | 7 | bought | +104.2R |  |  |  |  | killed |
| N132 Keltner on EMA30, sold by 15:00 | 7 | bought | +128.8R | +52.0R | +2.4R | +183.2R | +333.6R | survived, every year 2020–2026 positive |
| N133 Keltner on EMA30, one trade a session | 7 | bought | +82.3R |  |  |  |  | killed |
| N134 Keltner on EMA30 when VXN is high | 7 | bought | +68.9R |  |  |  |  | killed |
| N135 Keltner on EMA30 on efficient sessions | 7 | bought | +86.4R |  |  |  |  | killed |
| N136 Keltner on EMA30 with the 20-session trend | 7 | bought | +18.3R |  |  |  |  | killed |
| N137 Keltner on EMA30 with a 2-ATR trailing stop | 7 | bought | +46.9R |  |  |  |  | killed |
| N138 Keltner on EMA30 with a 60-minute time stop | 7 | bought | +130.3R | +78.0R | −8.7R | +199.6R |  | killed, 2026 negative |
| N139 Keltner on EMA30, puts only | 7 | bought | +104.3R |  |  |  |  | killed |
| N140 Keltner on EMA30 out of chop | 7 | bought | +126.3R |  |  |  |  | killed |
| N141 Keltner EMA30: puts always, calls with the day | 8 | bought | +138.2R | +76.5R | +9.8R | +224.5R | +503.9R | survived, every year 2020–2026 positive |
| N142 Keltner EMA30: puts always, calls on clear up days | 8 | bought | +137.0R | +76.0R | +15.5R | +228.4R | +513.5R | survived, every year 2020–2026 positive |
| N143 Keltner EMA30: puts always, calls above the 50-session average | 8 | bought | +118.3R |  |  |  |  | killed |
| N144 Keltner EMA30: puts always, calls when VXN is calm | 8 | bought | +117.9R |  |  |  |  | killed |
| N145 Keltner EMA30: calls at 2.5 ATR, puts at 2 ATR | 8 | bought | +136.1R | +83.3R | +16.2R | +235.7R | +510.1R | survived, every year 2020–2026 positive |
| N146 Keltner EMA30: puts always, calls with the day and out of chop | 8 | bought | +130.7R | +81.2R | +14.8R | +226.7R | +491.5R | survived, every year 2020–2026 positive |
| N147 Keltner EMA30 with the day and out of chop | 8 | bought | +124.1R |  |  |  |  | killed |
| N148 One slot: three speeds, each with the day and out of chop | 8 | bought | +127.6R | +78.0R | +27.1R | +232.7R | +466.5R | survived, every year 2020–2026 positive |
| N149 One slot: three speeds, puts always, calls with the day | 8 | bought | +139.0R | +91.5R | +8.0R | +238.5R | +519.4R | survived, every year 2020–2026 positive |
| N150 One slot: three speeds, puts only | 8 | bought | +103.2R |  |  |  |  | killed |
| N151 Keltner EMA30 when options are cheap | 8 | bought | +28.9R |  |  |  |  | killed |
| N152 Keltner EMA30 at a low IV rank | 8 | bought | +110.7R |  |  |  |  | killed |
| N153 Keltner EMA30 with VXN's last move | 8 | bought | +88.5R |  |  |  |  | killed |
| N154 Keltner EMA30 with the opening drive | 8 | bought | +96.8R |  |  |  |  | killed |
| N155 Keltner EMA30 outside yesterday's range | 8 | bought | +66.1R |  |  |  |  | killed |
| N156 Keltner EMA30 with the overnight gap | 8 | bought | +68.4R |  |  |  |  | killed |
| N157 Keltner EMA30: puts always, calls at the turn of the month | 8 | bought | +111.9R |  |  |  |  | killed |
| N158 Keltner EMA30 with the day, sold by 15:00 | 8 | bought | +120.1R |  |  |  |  | killed |
| N159 Keltner EMA30, monthly-expiration days skipped | 8 | bought | +128.3R | +77.8R | −0.1R | +206.0R |  | killed, 2026 negative |
| N160 Keltner EMA30: puts always, calls with the day above the 50-session average | 8 | bought | +119.7R |  |  |  |  | killed |

Every row is under round 9’s bars, per option slot: killed in 2024 under +127R a slot, or killed later for a losing year (every one was 2026). Strategies killed in 2024 are not run on other years, so the stacks of rounds 3–5, which made up to +998.8R in total, show only their 2024 result per slot. The 2024–2026 column is the earlier test; the last is round 9’s, for the 11 survivors only. Every strategy’s idea, source and exact rules are in [`strategies.py`](strategies.py) and on the dashboard’s All 160 tab.

## How the survivors were found: rounds 1–8

Rounds 1–8 wrote and judged all 160 strategies on January 2024 to November 2026; the sections below are their write-ups as published, with that window’s numbers and bars. Round 1 (N01–N20) was written before any strategy ran; its results are in the [first README](https://github.com/Darthh/NakedOptionsBacktests/blob/fd9ba64/README.md). Round 2 searched 77 variants; rounds 3–8 were written in batches, each after seeing the rounds before it.

### Round 8: calls and puts on their own rules

The user set round 8’s rules: the kill line and the goal both 30% higher than round 7’s, **+119.6R a slot in 2024** and **+208R a slot** over January 2024 to November 2026, with **each of 2024, 2025 and 2026 still positive**. The user also asked for strategies that trade calls only, puts only or both depending on thresholds or rules, for improvements on the winners and survivors, and for popular options-quant strategies.

**Rounds 1–7 re-tested.** All 140 earlier strategies ran again; their 2024 results are unchanged. 19 pass +119.6R a slot in 2024; 9 of them lose money in 2026; 4 clear the goal (N115, N126, N129 and N140) and 6 survive short of it, N106 by 0.5R. N139, round 7’s puts-only strategy and its most robust, fails the new 2024 line at +104.3R. From round 9 on, only new strategies and earlier survivors are re-run, at the user’s request; strategies already killed keep their rows (`python run.py --all` re-runs everything).

**Twenty new strategies (N141–N160), written as one batch before any of them ran.** Round 7’s top 5 had shown that on Keltner EMA30, calls made +32.7R in 2024 and lost 43.5R in 2025–2026, while puts made money every year. So ten give each side its own rule: puts on every break, calls only when a condition holds (an up day, a clear up day, an uptrend, a calm VXN, a wider band, the turn of the month), some on N129’s three channel speeds, and one buys puts only. Two combine round 7’s two winning filters, the day’s direction and choppiness, on both sides. Seven test popular options-quant filters, and one sells earlier.

| Strategy | 2024 (kill test) | 2025 | 2026 | **Jan 2024 – Nov 2026** | Result |
| --- | --- | --- | --- | --- | --- |
| N141 Keltner EMA30: puts always, calls with the day | +138.2R | +76.5R | +9.8R | **+224.5R** | over +208R a slot, every year positive |
| **N142** Keltner EMA30: puts always, calls on clear up days | +137.0R | +76.0R | +15.5R | **+228.4R** | over +208R a slot, every year positive |
| N143 Keltner EMA30: puts always, calls above the 50-session average | +118.3R |  |  |  | killed |
| N144 Keltner EMA30: puts always, calls when VXN is calm | +117.9R |  |  |  | killed |
| **N145** Keltner EMA30: calls at 2.5 ATR, puts at 2 ATR | +136.1R | +83.3R | +16.2R | **+235.7R** | over +208R a slot, every year positive |
| **N146** Keltner EMA30: puts always, calls with the day and out of chop | +130.7R | +81.2R | +14.8R | **+226.7R** | over +208R a slot, every year positive |
| N147 Keltner EMA30 with the day and out of chop | +124.1R | +60.6R | +19.8R | **+204.5R** | survived |
| **N148** One slot: three speeds, each with the day and out of chop | +127.6R | +78.0R | +27.1R | **+232.7R** | over +208R a slot, every year positive |
| **N149** One slot: three speeds, puts always, calls with the day | +139.0R | +91.5R | +8.0R | **+238.5R** | over +208R a slot, every year positive |
| N150 One slot: three speeds, puts only | +103.2R |  |  |  | killed |
| N151 Keltner EMA30 when options are cheap | +28.9R |  |  |  | killed |
| N152 Keltner EMA30 at a low IV rank | +110.7R |  |  |  | killed |
| N153 Keltner EMA30 with VXN's last move | +88.5R |  |  |  | killed |
| N154 Keltner EMA30 with the opening drive | +96.8R |  |  |  | killed |
| N155 Keltner EMA30 outside yesterday's range | +66.1R |  |  |  | killed |
| N156 Keltner EMA30 with the overnight gap | +68.4R |  |  |  | killed |
| N157 Keltner EMA30: puts always, calls at the turn of the month | +111.9R |  |  |  | killed |
| N158 Keltner EMA30 with the day, sold by 15:00 | +120.1R | +43.9R | +8.2R | **+172.1R** | survived |
| N159 Keltner EMA30, monthly-expiration days skipped | +128.3R | +77.8R | −0.1R | **+206.0R** | killed, 2026 negative |
| N160 Keltner EMA30: puts always, calls with the day above the 50-session average | +119.7R | +49.9R | +24.6R | **+194.2R** | survived |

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

| Strategy | 2024 (kill test) | 2025 | 2026 | **Jan 2024 – Nov 2026** | Result |
| --- | --- | --- | --- | --- | --- |
| **N126** Keltner on EMA30 with the day's direction | +131.7R | +65.0R | +13.2R | **+209.9R** | over +160R a slot, every year positive |
| N127 Keltner on EMA30 on clear trend days | +101.8R | +58.8R | +10.1R | **+170.8R** | over +160R a slot, every year positive |
| N128 Slow Keltner (EMA40) on clear trend days | +99.9R | +61.5R | +14.3R | **+175.8R** | over +160R a slot, every year positive |
| **N129** One slot: the three channel speeds, each with the day | +132.5R | +75.1R | +14.9R | **+222.5R** | over +160R a slot, every year positive |
| N130 Keltner on EMA30, at the money | +88.7R |  |  |  | killed |
| N131 Keltner on EMA30, no entries after 14:00 | +104.2R | +72.8R | −8.4R | **+168.6R** | killed, 2026 negative |
| N132 Keltner on EMA30, sold by 15:00 | +128.8R | +52.0R | +2.4R | **+183.2R** | over +160R a slot, every year positive |
| N133 Keltner on EMA30, one trade a session | +82.3R |  |  |  | killed |
| N134 Keltner on EMA30 when VXN is high | +68.9R |  |  |  | killed |
| N135 Keltner on EMA30 on efficient sessions | +86.4R |  |  |  | killed |
| N136 Keltner on EMA30 with the 20-session trend | +18.3R |  |  |  | killed |
| N137 Keltner on EMA30 with a 2-ATR trailing stop | +46.9R |  |  |  | killed |
| N138 Keltner on EMA30 with a 60-minute time stop | +130.3R | +78.0R | −8.7R | **+199.6R** | killed, 2026 negative |
| **N139** Keltner on EMA30, puts only | +104.3R | +84.2R | +35.9R | **+224.4R** | over +160R a slot, every year positive |
| **N140** Keltner on EMA30 out of chop | +126.3R | +72.8R | +10.0R | **+209.1R** | over +160R a slot, every year positive |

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

| Strategy | 2024 | 2026 | **Jan 2024 – Nov 2026** | Open at once | Per option slot | Result |
| --- | --- | --- | --- | --- | --- | --- |
| N95 One slot: Keltner first, then z-score, then noise-area breakouts | +115.5R | −12.9R | +130.8R | 1 | +130.8R | survived |
| N96 One slot shared by N82's seven playbooks | +82.9R |  |  |  |  | killed |
| N97 Two slots shared by N82's seven playbooks | +213.7R |  |  |  |  | killed |
| N98 One slot: Keltner at three speeds | +127.0R | −1.7R | +193.8R | 1 | +193.8R | survived |
| N99 One slot: Keltner, then z-score | +115.7R | −14.6R | +130.8R | 1 | +130.8R | survived |
| N100 One slot: Keltner, then Bollinger | +92.6R |  |  |  |  | killed |
| N101 One slot: Keltner, then yesterday's levels | +106.7R |  |  |  |  | killed |
| N102 Two slots shared by N76's six playbooks | +232.3R | −4.1R | +329.3R | 2 | +164.7R | survived |
| N103 Two slots shared by N84's eight playbooks | +182.2R |  |  |  |  | killed |
| N104 Two slots shared by N85's eight playbooks | +215.7R |  |  |  |  | killed |
| N105 Keltner breakouts, half a move out of the money | +140.1R | −12.1R | +192.6R | 1 | +192.6R | survived |
| **N106** Slow Keltner channel on its own | +126.5R | +4.0R | **+207.5R** | 1 | +207.5R | over +200R a slot, every year positive |
| N107 Keltner breakouts, puts only | +105.2R |  |  |  |  | killed |
| N108 Z-score momentum, puts only | +67.3R |  |  |  |  | killed |
| N109 Two slots shared by N91's playbooks | +259.4R | +3.2R | +357.4R | 2 | +178.7R | survived |
| N110 Two slots: the four best playbooks per option | +220.5R |  |  |  |  | killed |
| N111 Three slots shared by N82's seven playbooks | +331.4R |  |  |  |  | killed |
| N112 One slot shared by eight signals | +71.8R |  |  |  |  | killed |
| N113 Two slots shared by eight signals | +192.2R |  |  |  |  | killed |
| N114 Three slots shared by eight signals | +313.8R |  |  |  |  | killed |
| **N115** Keltner on EMA30 | +137.4R | +2.7R | **+217.1R** | 1 | +217.1R | over +200R a slot, every year positive |
| N116 Keltner on EMA50 | +109.7R |  |  |  |  | killed |
| N117 Keltner on EMA60 | +103.7R |  |  |  |  | killed |
| N118 Slow Keltner at 2.5 ATR | +112.7R |  |  |  |  | killed |
| N119 Slow Keltner, half a move out of the money | +145.7R | −5.7R | +213.8R | 1 | +213.8R | over +200R a slot |
| N120 Slow Bollinger bands | +95.2R |  |  |  |  | killed |
| **N121** One slot: the slow channel first, then the standard one | +138.7R | −3.0R | **+224.2R** | 1 | +224.2R | over +200R a slot |
| N122 Slow Keltner with the day's direction | +120.6R | +12.9R | +198.7R | 1 | +198.7R | survived |
| N123 Keltner on EMA30, half a move out of the money | +151.5R | −9.5R | +218.4R | 1 | +218.4R | over +200R a slot |
| **N124** One slot: Keltner on EMA30, then EMA40, then EMA20 | +136.3R | −1.4R | **+226.4R** | 1 | +226.4R | over +200R a slot |
| **N125** One slot: the slow channel first, then the standard one, half a move out | +157.2R | −14.1R | **+231.7R** | 1 | +231.7R | over +200R a slot |

### Rounds 3–5: total R from stacking options

These rounds aimed at total R. Their results stand under their own bars and are kept here as they were written.

#### Round 5: the biggest stacks (goal +560R in total)

Round 5 wrote 20 strategies before any of them ran. Most stack the playbooks that earned the most per option on their own: Keltner at 2 ATR (EMA20), Keltner on a slow EMA40, the z-score, Bollinger at 2 standard deviations, Keltner at 3 ATR, noise-area breakouts and Larry Williams’ breakout. Others give round 4’s winners cheaper adds, and two test a filter meant to raise R per option instead: a breakout is taken only in the direction of the day so far.

| Strategy | 2024 | 2026 | **Jan 2024 – Nov 2026** | Open at once | Per option slot | Result |
| --- | --- | --- | --- | --- | --- | --- |
| N75 N74 plus Bollinger breakouts | +477.5R | +19.9R | +757.1R | 6 | +126.2R | over +560R, every year positive |
| **N76** N74 plus a slow Keltner channel on EMA40 | +513.4R | +33.3R | **+836.6R** | 6 | +139.4R | over +560R, every year positive |
| N77 Turtle Keltner pyramid plus the z-score pyramid | +461.4R | +22.0R | +753.6R | 6 | +125.6R | over +560R, every year positive |
| N78 Turtle Keltner pyramid plus z-score and noise-area breakouts | +475.0R | +31.7R | +781.1R | 6 | +130.2R | over +560R, every year positive |
| N79 N73 plus noise-area breakouts | +441.9R | +31.6R | +712.0R | 6 | +118.7R | over +560R, every year positive |
| N80 N68 plus the z-score add | +434.2R | +7.0R | +649.9R | 5 | +130.0R | over +560R, every year positive |
| **N81** Fast, standard and slow Keltner, each with a 3-ATR add | +533.5R | +24.1R | **+872.7R** | 6 | +145.4R | over +560R, every year positive |
| **N82** All-stars: the seven playbooks with the most R per option | +643.9R | +16.6R | **+998.8R** | 7 | +142.7R | over +560R, every year positive |
| N83 Keltner pyramid plus Bollinger pyramid | +308.4R | +23.5R | +522.7R | 4 | +130.7R | survived |
| **N84** Keltner and Bollinger Turtle pyramids | +546.2R | +55.6R | **+933.8R** | 8 | +116.7R | over +560R, every year positive |
| **N85** Keltner and z-score Turtle pyramids | +551.8R | +26.8R | **+910.7R** | 8 | +113.8R | over +560R, every year positive |
| N86 Keltner breakouts with the day's direction | +121.3R |  |  |  |  | killed |
| N87 N74 with every breakout taken in the day's direction | +379.7R | +46.4R | +609.2R | 5 | +121.8R | over +560R, every year positive |
| N88 Keltner pyramid plus Camarilla and Williams breakouts | +350.8R | +4.0R | +514.2R | 4 | +128.6R | survived |
| N89 N62 plus noise-area and Bollinger breakouts | +487.7R | +21.6R | +768.1R | 6 | +128.0R | over +560R, every year positive |
| N90 Slow Keltner pyramid plus z-score | +396.8R | −6.7R | +601.0R | 4 | +150.2R | over +560R |
| N91 N74 with its adds half a move out of the money | +432.7R | +28.7R | +689.0R | 5 | +137.8R | over +560R, every year positive |
| N92 N91 plus Bollinger breakouts | +523.3R | +19.4R | +817.0R | 6 | +136.2R | over +560R, every year positive |
| N93 N74 with every option half a move out of the money | +453.8R | −3.4R | +670.7R | 5 | +134.1R | over +560R |
| N94 Turtle Keltner pyramid with its adds half a move out | +376.4R | +12.3R | +600.7R | 4 | +150.2R | over +560R, every year positive |

- **Seventeen of the twenty clear +560R,** fifteen with every year positive. Totals grow with the options held, from +601R with four open (N90, N94) to +999R with seven (N82); the two eight-option stacks made less than N82.
- **Per slot, none beats N21’s +186.6R.** The best of round 5 per option slot are N94 and N90, +150.2R with four open.
- **The direction filter did not raise R per option.** N86, N21 with it, made +121.3R in 2024 against N21’s +125.6R and was killed; over the full window it made +175.8R against +186.6R, with a better 2026 (+13.6R against +0.5R). N87, N74 with it, made +609.2R against +629.1R, again with a better 2026.
- **Cheaper adds helped again.** N74 with its adds half a move out (N91) made +689.0R against +629.1R; N55 with them (N94) +600.7R against +528.6R. Every option half a move out (N93) made +670.7R but lost money in 2026.

#### Round 4: more options on the same signals (goal +320R)

Round 3’s lesson was that totals rise when a strategy holds more options on its strongest signals. Round 4 wrote 20 strategies that push it, all before any of them ran: the Turtles’ rule of adding one unit every half ATR up to four (Curtis Faith, *Way of the Turtle*), the same on the z-score and Bollinger bands, adds bought further out of the money, a fast and a slow channel, and up to five playbooks side by side.

| Strategy | 2024 | 2026 | **Jan 2024 – Nov 2026** | Open at once | Per option slot | Result |
| --- | --- | --- | --- | --- | --- | --- |
| N55 Turtle pyramid on Keltner: a unit every half ATR, up to four | +311.9R | +18.1R | +528.6R | 4 | +132.1R | survived |
| N56 Keltner, z-score and noise-area breakouts side by side | +288.8R | +14.1R | +439.1R | 3 | +146.4R | survived |
| N57 N54's Keltner pyramid plus z-score momentum | +318.3R | +17.2R | +518.8R | 4 | +129.7R | survived |
| N58 Z-score Turtle pyramid: 0.65, 1.0, 1.3 and 1.6 | +239.9R |  |  |  |  | killed |
| N59 Bollinger Turtle pyramid: 2, 2.5, 3 and 3.5 standard deviations | +234.4R |  |  |  |  | killed |
| N60 Keltner pyramid plus noise-area breakouts | +247.7R |  |  |  |  | killed |
| N61 Keltner pyramid plus Camarilla breakouts | +266.1R | +10.6R | +408.1R | 3 | +136.0R | survived |
| N62 Keltner and z-score, each with its pyramid add | +328.6R | +18.9R | +529.8R | 4 | +132.4R | survived |
| N63 Fast and slow Keltner channels with a 3-ATR add | +260.4R | +26.3R | +458.3R | 3 | +152.8R | survived |
| N64 Keltner pyramid with the adds half a move out of the money | +269.6R | +15.2R | +436.5R | 3 | +145.5R | survived |
| N65 Donchian pyramid: 20-, 40- and 80-candle breakouts | +262.3R | −22.6R | +381.4R | 3 | +127.1R | survived |
| N66 Keltner pyramid plus Elder impulse | +264.6R | −61.3R | +280.1R | 3 | +93.4R | survived |
| N67 Keltner pyramid plus Larry Williams' volatility breakout | +263.8R | +8.5R | +410.8R | 3 | +136.9R | survived |
| N68 Four signals: Keltner, z-score, noise area and Bollinger | +379.3R | +4.7R | +567.1R | 4 | +141.8R | over +560R, every year positive |
| N69 Keltner pyramid plus the opening range with the trend | +208.2R |  |  |  |  | killed |
| N70 Keltner at 3 ATR on its own | +53.5R |  |  |  |  | killed |
| N71 Extreme Keltner pyramid: 3, 4 and 5 ATR | +134.7R |  |  |  |  | killed |
| N72 Z-score pyramid plus noise-area breakouts | +218.1R |  |  |  |  | killed |
| N73 Keltner and z-score pyramids together: five units | +373.3R | +19.6R | +601.6R | 5 | +120.3R | over +560R, every year positive |
| N74 Keltner pyramid, z-score and noise-area breakouts | +386.9R | +29.3R | +629.1R | 5 | +125.8R | over +560R, every year positive |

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

The All 215 tab lists every strategy and shows both scores for Rounds 10–13. The verdict, trades and robustness tabs still focus on the Round 9 leaders by R per slot (N149, N142 and N115). See [the scorecard](results/scorecard.json) for the full rankings.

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
| All 215 | Results, sources and trade types for the entire catalog. The result column distinguishes the early cutoff from later model and OPRA fit scores. |
| Robustness | The real-money check, then every stress test by family (costs, the option model, strike, exit, entry window), with each year from 2020 to 2026. |
| Luck tests | Coin-flip histogram, weekly bootstrap (2020–2026 and 2020–2023 alone), deflated Sharpe, how the strategy trades, and the distribution of R per option. |
| Trades | Every option, filterable by year, type, result and playbook. Click one to draw that session’s QQQ candles with EMA16, the noise band, the strike, entry and exit. Deep link: `#trades=2024-04-04`. |
| Rules and data | The selected strategy’s exact rules, the protocol and the data sources. |

The **strategy picker** switches every tab. Add `?s=N115` to the URL to open on a strategy. The session chart always draws the noise band and EMA16; the Keltner channel and the z-score are not drawn.

<p align="center">
  <img src="docs/assets/dashboard-all.png" alt="Dashboard All 215 tab: the scoreboard summary for rounds 1 to 13, then every strategy in the order written with its 2024 result against the kill line and its total if it survived" width="900">
</p>

| Endpoint | Behaviour |
| --- | --- |
| `GET /dashboard.json` | Everything the UI shows, written by `report.py`. |
| `GET /api/day?key=N115&date=YYYY-MM-DD` | QQQ M5 candles, EMA16, noise band, VXN and the strategy’s options for one full session. |

Without downloaded market data, the dashboard shows the committed results; `/api/day` returns 503 with instructions.

## Data

| Input | Source | Coverage |
| --- | --- | --- |
| QQQ minute bars | NAS100 bid bars from NasdaqBacktests (HistData, gaps filled from Dukascopy), scaled to QQQ by the previous session’s NAS100/QQQ close ratio | 2 Jan 2019 – 13 Nov 2026 |
| | Real QQQ 1-minute bars from Yahoo Finance | 13 Nov – 8 Dec 2026 |
| VXN and QQQ daily closes | Yahoo Finance | Dec 2018 – Dec 2026 |
| OPRA 0DTE call asks (calibration and real-money check) | [aymanokoji/0DTE_QQQ_OPTIONS](https://github.com/aymanokoji/0DTE_QQQ_OPTIONS), built from Databento OPRA | 96 sessions, Nov 2025 – Jun 2026 |

All of it is built by OptionsBacktests’ `fetch_data.py` and published month by month in [Nasdaq-QQQ-Options-Data](https://github.com/Darthh/Nasdaq-QQQ-Options-Data). The engine reads `../OptionsBacktests/data/` (or the folder in `QQQ_DATA`); only the variance clock, `data/vol_profile.json`, is committed here.

**Untraded sessions:** 16 sessions from January 2020 to November 2026 are short in both minute feeds and are not traded (9, 12, 16 and 18 Mar 2020; 2 Jun and 7 Aug 2023; 7 Mar, 12 Aug and 26 Aug 2024; 1 Jul, 27 Aug and 26 Sep 2025; 24 Mar, 28 May, 5 Jun and 8 Jun 2026); 1,708 are tradable. The four March 2020 days are circuit-breaker days of the COVID crash, the kind of session these put-heavy strategies earn most on, so 2020 may be understated. They are listed in [`data/sources.json`](data/sources.json).

## Repository map

```text
NakedOptionsBacktests/
├── engine.py            option model, single-option and pair pricing, the trade loop, portfolios, statistics
├── strategies.py        all 215 strategies, in the order written, with the idea, source and exact rules of each
├── search.py            round 2: every searched variant, by batch -> results/search.jsonl
├── run.py               the kill rule (+127R a slot in 2024), the survivors from 2020, the ranking -> results/results.json
├── verify.py            verification suite for survivors and scorecard strategies -> results/verify.json
├── scorecard.py         four tests on Round 9’s top three and Rounds 10–13 -> results/scorecard.json
├── snapshot.py          round 13: the bars, VXN file and OPRA grid frozen in a versioned ArcticDB library -> results/snapshot.json
├── research_round12.py  optional offline comparison with Qlib and entry overlap analysis
├── realcheck.py         single calls at real OPRA asks vs the model -> results/realcheck.json
├── report.py            dashboard data and README charts -> results/dashboard.json, docs/assets/
├── app.py               the local dashboard server and its API
├── test_engine.py       self-checks: parity, intrinsic value, no strike arbitrage, R bounds, stops, new signals
├── ui/                  index.html, app.js, style.css (FearGreedFlow dark), Chart.js, Inter
├── data/                vol_profile.json and sources.json; the bars are read from OptionsBacktests' data folder
├── results/             results.json, search.jsonl, verify.json, scorecard.json, realcheck.json, dashboard.json, snapshot.json
└── docs/assets/         charts and dashboard screenshots used here
```

## Getting started

### Requirements

- Python **3.10 or newer**.
- `numpy`, `pandas`, `scipy`, `pandas_market_calendars` and `matplotlib` (see [`requirements.txt`](requirements.txt)).
- Optional: `arcticdb` for [`snapshot.py`](snapshot.py) only.
- A modern browser. No Node.js, build step or API keys.

### Look at the results

```sh
git clone https://github.com/Darthh/NakedOptionsBacktests.git
cd NakedOptionsBacktests
python -m pip install -r requirements.txt
python app.py
```

The dashboard opens with the committed results. Run `python app.py --no-browser` to start it without a browser, or `python app.py --port 9000` for a fixed port. Session charts need the data from the next step.

### Reproduce everything

Clone [Nasdaq-QQQ-Options-Data](https://github.com/Darthh/Nasdaq-QQQ-Options-Data) next to this repository and rebuild the files OptionsBacktests reads (it writes them to `../OptionsBacktests/data/`; it needs `pyarrow`):

```sh
git clone https://github.com/Darthh/Nasdaq-QQQ-Options-Data.git ../Nasdaq-QQQ-Options-Data
python ../Nasdaq-QQQ-Options-Data/rebuild.py
python test_engine.py     # self-checks
python run.py --all       # run all 215 strategies with their round-specific rules
python verify.py          # the verification suite for the 11 survivors: 5,286 runs (about an hour on 20 cores)
python verify.py N161 N162 N163 N164 N165 N166 N167 N168 N169 N170 N171 N172 N173 N174 N175   # rounds 10 and 11
python verify.py N176 N177 N178 N179 N180 N181 N182 N183 N184 N185 N186 N187 N188 N189 N190 N191 N192 N193 N194 N195   # round 12
python verify.py N196 N197 N198 N199 N200 N201 N202 N203 N204 N205 N206 N207 N208 N209 N210 N211 N212 N213 N214 N215   # round 13
python scorecard.py       # the four-test quant scorecard, model and real quotes (about two hours)
python snapshot.py round13   # optional (pip install arcticdb): freeze the data in a versioned ArcticDB library
python realcheck.py       # single calls at real OPRA asks vs the model
python report.py          # dashboard data and README charts (round 9's top 3 and the showcase)
python app.py
```

Set `QQQ_DATA` to use another folder holding `qqq_m1.pkl`, `daily.csv` and `raw/opra-0dte/`.

To try a new strategy, append it to `STRATEGIES` in [`strategies.py`](strategies.py), with its idea, source and exact rules, before running it. To search variants, add a batch to [`search.py`](search.py) so each one is logged. Leave the others in place: together they are the trial count.

## Commands

| Command | Purpose / effect |
| --- | --- |
| `python app.py [--port PORT] [--no-browser]` | Start the dashboard on localhost. By default, try ports 8767 through 8786. |
| `python run.py [--all \| N115 N125 ...]` | Run the protocol for new strategies and earlier survivors (strategies already killed keep their rows), for every strategy with `--all`, or only the named ones; write every row and the top 3 to `results/results.json`. |
| `python search.py <batch> [...]` | Run round 2’s named batches and append each new variant to `results/search.jsonl`; `--count` prints how many have been tried. |
| `python verify.py [N115 ...]` | NasdaqBacktests’ verification suite on January 2020 – November 2026 (every survivor by default), in parallel on every core but four; entries in `results/verify.json` are replaced by key. |
| `python scorecard.py` | The four-test quant scorecard (parameter sensitivity, walk-forward efficiency, Monte Carlo reshuffle, deflated Sharpe) on the top 3 and rounds 10–13, on the model (from `results/verify.json`) and at real-quote prices (`realcheck.opra_fit`, the 243 settings run again); writes `results/scorecard.json`. With keys (`python scorecard.py N196 ...`) only those are scored in full; the rest keep tests 1–3 and re-run 3–4, so the deflated Sharpe counts every new try. |
| `python realcheck.py` | Single calls at real OPRA asks against the model. |
| `python snapshot.py [name]` | Write the minute bars, the daily VXN file and the OPRA grid to a local ArcticDB library (`data/arctic`, not committed) as new versions when they changed, pin them in a named snapshot and record versions, row counts and SHA-256 hashes in `results/snapshot.json`. Needs `pip install arcticdb`. |
| `python report.py` | Rebuild `results/dashboard.json` and the charts in `docs/assets/`. |
| `python export_site.py --site <web root>` | Write the 17 signals' rules and results (the best of each kind plus the new top strategies of rounds 7 and 8), and a test fixture, for [feargreedflow.com](https://feargreedflow.com/signal-lab)'s Signal lab and GEX 1m chart. |
| `python test_engine.py` | Put-call parity, intrinsic value, no strike arbitrage, bought options never below −1R, stops fill at their level or worse, one position at a time, and the newer signals stay inside their window. |

## Troubleshooting

| Symptom | Check / next step |
| --- | --- |
| `... qqq_m1.pkl not found` | Run Nasdaq-QQQ-Options-Data’s `rebuild.py`, or set `QQQ_DATA` to a folder holding the files. |
| Session chart says “No market data yet” | The dashboard is showing committed results; see [Reproduce everything](#reproduce-everything). |
| `realcheck.py` cannot find the grid | It reads `raw/opra-0dte/0dte_real_opra_v6_grid.csv` in the data folder; `rebuild.py` writes it. |
| `... is not a full NYSE session in the data` | The date is a weekend, holiday or early close, or falls outside the data. |
| `key must be one of the top 3 strategies` | `/api/day` only serves the strategies in `results.json`’s top 3. |
| `403 forbidden` from the dashboard | Open it at `127.0.0.1` or `localhost` on the port it printed; other hostnames are refused. |
| `a sold option needs stop > 1` | A sold option’s stop defines its 1R; give it one. |

## Limitations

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
- J. W. Wilder (1978), *New Concepts in Technical Trading Systems*. RSI, ADX/DMI, Parabolic SAR, ATR.
- J. Bollinger (2001), *Bollinger on Bollinger Bands*. J. Carter (2005), *Mastering the Trade*. The squeeze.
- C. Faith (2007), *Way of the Turtle*. The Donchian breakout and the unit-every-half-ATR pyramid.
- A. Elder (2002), *Come Into My Trading Room*. The impulse system.
- L. Williams (1999), *Long-Term Secrets to Short-Term Trading*. The volatility breakout.
- L. Connors & C. Alvarez (2008), *Short Term Trading Strategies That Work*. RSI(2).
- C. Brown (1999), *Technical Analysis for the Trading Professional*. RSI ranges.
- P. J. Kaufman (1995), *Smarter Trading*. The efficiency ratio.
- D. Bailey & M. López de Prado (2014), *The Deflated Sharpe Ratio*, Journal of Portfolio Management 40(5).
- Microsoft Qlib, [github.com/microsoft/qlib](https://github.com/microsoft/qlib): the Alpha158 factor expressions (`qlib/contrib/data/loader.py`), `AverageEnsemble` and the rolling workflow (rounds 12–13).
- Microsoft RD-Agent, [github.com/microsoft/RD-Agent](https://github.com/microsoft/RD-Agent): the propose, code, test, keep-the-best loop and its 0.99 duplicate-factor rule (rounds 12–13).
- Man Group D-Tale, [github.com/man-group/dtale](https://github.com/man-group/dtale): the outlier range, Tukey's fences at 1.5 IQR (`calc_outlier_range`, round 13).
- Man Group ArcticDB, [github.com/man-group/ArcticDB](https://github.com/man-group/ArcticDB): versioned data snapshots (`research_round12.py`, `snapshot.py`).
- NasdaqBacktests: [github.com/Darthh/NasdaqBacktests](https://github.com/Darthh/NasdaqBacktests). OptionsBacktests: [github.com/Darthh/OptionsBacktests](https://github.com/Darthh/OptionsBacktests).

## Contributing and license

Issues and pull requests are welcome. Add a strategy by appending it to `strategies.py` with its reasoning before its first run, log searched variants through `search.py`, and keep the kill rules (+127R a slot in 2024, and no losing year from 2020). MIT, see [LICENSE](LICENSE). Research only; not financial advice.
