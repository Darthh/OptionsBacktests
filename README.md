# OptionsBacktests

**Can simple rules make money trading same-day (0DTE) QQQ options?** This repository tests 225 strategies minute by minute from January 2020 to November 2026. Below are the best three, the tests they passed and why each test is there.

![Cumulative R per slot for N216, N218, N217 at three sets of option prices: the model, real call quotes, and real call and put quotes. All rise, the last one much more slowly.](docs/assets/top3-equity.png)

## The top 3

To be ranked, a strategy must pass all four [tests](#the-tests-and-why) twice: on the option model, and again at prices fitted to real call quotes. The 14 that do are ranked by R a slot on the model, and these are the first three.

| | **N216** | **N218** | **N217** |
| --- | --- | --- | --- |
| Stormy days: buys options on | Camarilla breakouts and z-score momentum | Camarilla and Keltner breakouts | Camarilla breakouts, a rolling forecast and opening-range breakouts |
| Calm days: sells puts at | 10:00, 10:30 | 10:00, 10:30 | 10:00, 10:30, 11:00 |
| Most options open at once (slots) | 2 | 2 | 3 |
| **Tests passed: option model** | **4 of 4** | **4 of 4** | **4 of 4** |
| **Tests passed: real call quotes** | **4 of 4** | **4 of 4** | **4 of 4** |
| R a slot: option model | +490R | +488R | +488R |
| R a slot: real call quotes | +516R | +513R | +514R |
| R a slot: real call *and put* quotes | +197R | +194R | +200R |
| Losing years, 2020–2026: model or real calls | none | none | none |
| Losing years, 2020–2026: real calls and puts | 2023 (-0.4R) | 2023 (-0.1R) | none |
| Sharpe ratio: model / real calls / real calls and puts | 4.3 / 4.5 / 1.7 | 4.3 / 4.4 / 1.6 | 4.3 / 4.4 / 1.7 |
| Worst drawdown a slot (model) | 7.8R | 8.5R | 8.6R |
| Trades, and share that won | 3,414, 58% | 3,653, 55% | 5,815, 52% |

**R** is the most one trade is set to lose, costs included, so +100R is one hundred times that risk. **A slot** is room for one open option. Dividing by slots stops a strategy from looking better just by holding more at once.

> **The weak spot: put prices.** These strategies sell puts, and there are no free intraday quotes for same-day puts, so "real quotes" above covers calls only. The nearest real evidence is one-day puts at the close. They sold for about 54% of the model's price at the distance sold here. At those prices the top 3 still make +194R to +200R a slot, but **none of the 74 strategies scored passes the deflated Sharpe test**. Treat the 4 of 4 as unproven until real same-day put quotes confirm it.

## How they trade

Before the open, compare yesterday's close of VXN (the Nasdaq-100 volatility index) with its median over the previous 60 sessions.

- **Below it, a calm day: sell time.** Sell a put 1.5 expected moves below the price, at each time in the table. Buy it back if it doubles, or let it expire at 16:00.
- **At or above it, a stormy day: buy movement.** Buy a call when QQQ breaks out upwards and a put when it breaks down, from 10:00 (opening-range breakouts from 09:50) to 15:00. Sell when the move fails, or at 15:30.

The two never happen on the same day, so they share the same slots. That is where the extra R comes from. The breakout rules are:

| Breakout | Buys when | Sells when |
| --- | --- | --- |
| Camarilla | QQQ closes beyond yesterday's close ± 0.55 × yesterday's range | It closes back inside ± 0.275 × the range |
| Z-score momentum | The move since the open passes 0.6 standard deviations | It is back through the opening price |
| Keltner | QQQ closes more than 2 ATR from its 30-candle average (calls only on up days) | It closes back through the average |
| Opening range | QQQ leaves the range of its first 15 minutes | It is back at the middle of that range |
| Rolling forecast | A model refitted each month predicts a large move by 15:30 | The forecast changes sign |

Exact rules and strikes for every strategy are in [`strategies.py`](strategies.py).

## The tests, and why

A good backtest proves little when hundreds were tried, so each test rules out one way of being fooled. Results are at real call quotes.

| Test | The question it answers | To pass | N216 | N218 | N217 |
| --- | --- | --- | --- | --- | --- |
| **Nearby settings** | Is it one lucky setting? Strikes and start times just next to the chosen ones should work too. | 7 of 8 neighbours make money | 8 of 8 | 8 of 8 | 8 of 8 |
| **Walk-forward** | Does it work on years it has not seen? Tune on three years, trade the next, 2023 to 2026. | Unseen years earn at least 50% of the tuned years | 90% | 96% | 96% |
| **Shuffled trades** | Was the order of wins kind? The same trades in 20,000 random orders. | At most 1 order in 20 draws down more than 15R a slot | 7.9R | 7.8R | 6.4R |
| **Deflated Sharpe** | Is it just the luckiest of many tries? The Sharpe ratio is marked down for all 519 variants tested. | At least 0.95 | 0.998 | 0.996 | 0.997 |

One more check, not part of the score: the same trades priced again with real put quotes. That is the third R row in the first table.

## Where the prices come from

- **QQQ:** one-minute prices over 1,708 full sessions, built from Nasdaq-100 prices until mid-November 2026. Signals use finished 5-minute candles, and trades fill at the next minute.
- **Options:** nobody publishes free intraday quotes back to 2020, so a model prices them from VXN, the time left and the strike. It was fitted to 9,544 real same-day call quotes from November 2025 to June 2026.
- **Costs:** 1 cent of spread and $0.40 in fees per contract, each way.
- **Put check:** real bids and asks of one-day options at the close, 2024 to 2025. The same method applied to calls lands close to the real same-day call quotes, which is why the put result is worth taking seriously.

## Other limits

- **The same years were used to pick and to test.** The deflated Sharpe allows for that; only new data can settle it.
- **The top 3 are close cousins.** They share the calm-day puts and the Camarilla breakouts, so they win and lose together.
- **Selling puts needs margin**, and a crash can jump straight past the buy-back price. The test fills buy-backs at that price, or at the minute's open if it is worse.
- **Equal risk means unequal contracts.** 1R averages $23 to $29 for a put sold and about $100 to $250 for an option bought, so matching them takes several puts for each option.
- **Seven months of call quotes stand in for seven years.**

## Run it

```sh
git clone https://github.com/Darthh/OptionsBacktests.git
git clone https://github.com/Darthh/Nasdaq-QQQ-Options-Data.git
cd OptionsBacktests
python -m pip install -r requirements.txt
python ../Nasdaq-QQQ-Options-Data/rebuild.py   # builds the price files
python test_engine.py                          # self-checks
python run.py N216 N218 N217                 # results by year
python verify.py N216 N218 N217              # stress tests and nearby settings
python scorecard.py N216 N218 N217           # the four tests and the put check
python app.py                                  # dashboard on http://127.0.0.1:8767
```

The dashboard's detail pages show the three strategies with the most raw R (N149, N142 and N115), which pass two of the four tests.

Results for every strategy are in [`results/scorecard.json`](results/scorecard.json) and [`results/results.json`](results/results.json), and every variant tried is in [`results/search.jsonl`](results/search.jsonl). The [earlier, longer README](https://github.com/Darthh/OptionsBacktests/blob/e641b0f/README.md) has the full research history.

[MIT license](LICENSE). Research only, not financial advice.
