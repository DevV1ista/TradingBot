# Backtest behind the `momentum` strategy (31 Dec 2026)

**Short version:** the new rules win more often (53 % instead of about 36 %) with roughly half the target, and
earn about +0.12 % per week in the backtest. The edge is small and may not last.

## Data and assumptions
- NASDAQ-100 CFD 1-minute bars, Jan 2016 - Nov 2026 (github.com/Darthh/Nasdaq-QQQ-Options-Data).
- XAUUSD 1-minute bid and ask, 2016 - Aug 2026 (github.com/ns2026-coder/gold-data), then to 23 Dec 2026
  (github.com/yusuf1402/deta-gold). Checked against the bot's live levels.
- Every trade pays spread, commission and slippage. Entry is one minute after the signal. When stop and target
  are touched in the same minute, the stop counts. Older years use today's cost/volatility ratio.
- R = profit divided by the risk of the trade. At 0.5 % risk on 100k, 1 R = $500.

## What was wrong with the old rules
| | trades | winners | result per trade |
|---|---|---|---|
| Gold London breakout, 4R, 2016-22 / 23-24 / 25-26 | 1997 | 42 / 43 / 43 % | -0.003 / +0.081 / +0.106 R |
| NASDAQ first candle, 3R, same periods | 2771 | 35 / 34 / 39 % | -0.019 / +0.025 / +0.100 R |

92 % of the gold winners and 63 % of the NASDAQ winners were time exits. The gold target was reached in 3 % of trades.

## What was tested
Round 1, about 325,000 variants: range breakouts and fades, time-of-day momentum and reversal, mean reversion, pullbacks,
previous-day levels, RSI, gaps, trend filters, plus a walk-forward prediction model (no better than simple rules).
Selection used 2016-2022, validation 2023-2024, final test 2025-2026.
- **Gold:** results of 2016-22 said nothing about 2023-24 (rank correlation -0.05). No small-target variant survived. Gold is off.
- **NASDAQ:** strong moves tend to continue the same day (rank correlation +0.42).

## The rule
At most one trade per day, first match wins, checked every 15 minutes 09:30-14:45 New York:
1. 15-minute RSI(14) above 80 (buy) or below 20 (sell)
2. 10:00: move of the last hour larger than 0.2 x daily ATR
3. 11:00: move since the open larger than 0.2 x ATR and in the direction of the 20-day trend

**Stop 0.35 x ATR, target 0.40 x ATR, time exit 15:59** (old rules: 0.25 / 0.75).

| Period | trades | winners | R per trade (entry 1 min late) | 3 min late |
|---|---|---|---|---|
| 2016-18 | 474 | 52 % | +0.065 | +0.061 |
| 2019-20 | 288 | 55 % | +0.087 | +0.077 |
| 2021-22 | 318 | 55 % | +0.069 | +0.062 |
| 2023-24 | 329 | 53 % | +0.081 | +0.000 |
| 2025 | 156 | 47 % | +0.036 | -0.012 |
| 2026 | 147 | 52 % | +0.062 | +0.039 |
| **All** | **1712** | **53 %** | **+0.070 (t 3.0)** | +0.044 |

Positive in all 11 years. 37 % of trades hit the target, 38 % the stop, 25 % are closed at 15:59. Median holding
time 115 minutes. Largest drawdown 16 R (8 % of the account at 0.5 % risk), longest losing streak 10.
With the real, higher costs of the older years: +0.059 R.

**In money:** about 3 trades per week x 0.070 R x 0.5 % risk = **about +0.1 % per week** (5 % per year) in the
backtest. A target of 0.5-2 % per week is not supported by anything found here.

## How stop and target were chosen (round 2, `round2/agentA`)
- Path study: after the entry the edge is a slow drift over about four hours (+0.05 ATR to the close, t 3.6).
  +0.16 ATR and -0.16 ATR are each touched on about 70 % of days within half an hour, so a 0.20 / 0.16 bracket is
  close to a coin flip decided by noise, and its edge was gone at a 3-minute entry delay.
- 15,120 exit combinations (stop, target, time stop, break-even, trailing, volatility units). Time stops,
  break-even and trailing were not robust. With a stop of 0.16 ATR or less, every combination with at least 55 %
  winners earned about zero or less.
- Walk-forward (each year chosen from earlier years only, 2019-2026): +0.047 to +0.070 R per trade, t 2.1-2.5.
  The gain over the first exit is real in direction but not statistically significant (t below 1).
- 0.35 / 0.40 sits on a plateau: 0.30/0.40 +0.069, 0.40/0.40 +0.061, 0.35/0.30 +0.053, 0.35/0.50 +0.074.
- More winners cost profit: 0.40 / 0.20 wins 68 % but earns +0.038 R, lost money in 2025 and fails with late
  entries. No target at all earns the most (+0.123 R) with 44 % winners.

## What else was tested in round 2
- **More and better entries (`round2/agentB`, about 1,200 variants):** a long-only rule at the day's high looked
  much better through 2024 (+0.10 R, 62 % winners) and then made +0.005 R in 2025-26. Not adopted.
- **Other markets with the unchanged rule (`round2/agentC`):** S&P 500 -0.021 R, DAX -0.008 R, Euro Stoxx 50
  -0.206 R, gold -0.032 R per trade after costs. Before costs the indices show a small edge, costs eat it
  everywhere except the NASDAQ. No market was added.

## Round 3: volume, VWAP, volatility index, news days (`round3/`)
Data: VXN daily closes 2016-2026 (Darthh repo), NQ futures 1-minute volume Aug 2024 - Nov 2026
(github.com/kfccolonel1/BARS). Free minute volume before 2024 was not available. Each feature was split into
thirds with cut points from the training years.

| Feature | Result | Used |
|---|---|---|
| VXN level the day before | above 30: -0.04 R (216 trades, 2016-22) and -0.23 R (26 trades, 2023-26) | **yes: no trade above 30** |
| VXN change, VXN vs its 20-day average, VXN minus realized volatility | order of the thirds changes between periods | no |
| Volume vs the last 20 days (whole day, last 15 minutes), volume trend | no consistent order in the two halves of 354 trades | no |
| Price above / below VWAP | 95 % of the signals are already on the VWAP side, no information | no |
| Size of the 08:30 news minute | best third in 2016-22 is the worst in 2023-24 | no |
| Fed decision days | 41 trades in 11 years, sign changes | no |

With the VXN filter (limits 28 to 35 all give a similar result):

| Period | trades | winners | R per trade |
|---|---|---|---|
| 2016-18 | 460 | 53 % | +0.089 |
| 2019-20 | 203 | 55 % | +0.089 |
| 2021-22 | 200 | 58 % | +0.137 |
| 2023-24 | 329 | 53 % | +0.081 |
| 2025 | 145 | 48 % | +0.053 |
| 2026 | 132 | 54 % | +0.098 |
| **All** | **1469** | **54 %** | **+0.091 (t 3.7)** |

134 R in total instead of 119 R with 14 % fewer trades, all 11 years positive, largest drawdown unchanged at 16 R.
About 2.6 trades per week x 0.091 R x 0.5 % = **about +0.12 % per week**. The difference between high-VXN days and
the rest in the unseen years has t = -1.7: a hint, not a proof. Volume is only tested on 2.3 years.

## Round 4: new intraday families, swing strategies, account simulation (`round4/`)
- **New intraday families (`agentE`, about 2,500 variants):** overnight and Asian session, European open, 08:30
  news, late-day momentum, cross-day patterns, calendar, quiet-day strategies, cross-market signals. 52 % of the
  variants were positive in 2023-24, a coin flip. Two trend-continuation add-ons looked good until 2022 and earned
  nothing in 2025-26. Nothing adopted.
- **Daily / swing rules (`agentD`, about 360 variants, QQQ and NDX daily since 1999):** RSI(2), down-day streaks,
  trend following, turn of month, day of week, gaps, shorts: nothing robust. Pre-FOMC drift has decayed. One family
  held in design (1999-2012), validation (2013-20) and holdout (2021-26): **buy a weak close** (close in the lowest
  20 % of the day's range, sell at the first higher close, stop 5 x daily volatility, flat over the weekend):
  66 % winners, 963 trades, about +2 % per year at a cautious size, uncorrelated with the momentum rule (0.01).
  Both together: +8.2 % per year in 2016-2026, largest drawdown 7.0 %, no losing year. Not built into the bot yet:
  it needs overnight positions (Monday to Thursday).
- **Yearly results of the momentum rule** (100k account, 0.5 % risk, `yr.py`): 2016 +4.7 %, 2017 +9.3 %, 2018 +6.4 %,
  2019 +2.7 %, 2020 +6.4 %, 2021 +8.8 %, 2022 +4.9 %, 2023 +2.5 %, 2024 +10.8 %, 2025 +3.8 %, 2026 +6.5 %.
- **FTMO two-step simulation (`ftmo.py`, block bootstrap of the daily results, 3-year limit):**

| Risk per trade | Edge as in the backtest: pass / fail | Half the edge: pass / fail | No edge: pass / fail |
|---|---|---|---|
| 0.5 % | 70 % / 3 % (median 544 trading days) | 37 % / 11 % | 11 % / 33 % |
| 0.75 % | 83 % / 11 % (319 days) | 56 % / 29 % | 26 % / 57 % |
| 1.0 % | 79 % / 20 % (207 days) | 58 % / 40 % | 32 % / 65 % |
| 2.0 % | 60 % / 40 % (67 days) | 47 % / 53 % | 33 % / 67 % |

  More risk only helps if the edge is real. The default stays at 0.5 %.

## Final stop and target: 0.25 / 0.30 (`round4/dur.py`)
With the VXN filter, on the same plateau as 0.35 / 0.40 but half as long in the market:

| SL / TP (x ATR) | 2026 median in points | winners | R per trade | total | median holding time | closed within 1 h | 3 min late |
|---|---|---|---|---|---|---|---|
| 0.35 / 0.40 | 146 / 167 | 54 % | +0.091 | 134 R | 116 min | 32 % | +0.056 |
| **0.25 / 0.30** | **105 / 125** | **52 %** | **+0.096** | **141 R** | **54 min** | **53 %** | **+0.061** |
| 0.20 / 0.20 | 84 / 84 | 55 % | +0.079 | 116 R | 24 min | 76 % | -0.013 |
| 0.20 / 0.16 | 84 / 67 | 60 % | +0.051 | 75 R | 19 min | 82 % | -0.004 |

The two smallest brackets lose their edge when the entry is 3 minutes late. Tables in the sections above were
computed with 0.35 / 0.40.

## Read this before risking money
- The exit was chosen after seeing all years, so the table above is in-sample. The honest walk-forward figure is
  +0.05 to +0.07 R per trade.
- The rule does not work on other markets after costs, and the entry edge has been shrinking since 2022.
  It may be gone or partly luck.
- An earlier version (stop 0.25, target 0.20) was fixed before looking at 2025-26 and made -0.027 R there.
- The old first-candle rule made more in 2025-26, a strongly trending period, with 39 % winners.

## Run it again
Clone the data repositories into `research/ext/` as `nas`, `gold2`, `gold`, install numpy, pandas, pyarrow, numba,
scipy, scikit-learn, then run inside `research/`: `prep.py`, `search.py gold`, `search.py nas`, `an.py`, `r2.py`,
`g2.py`, `fin.py`, `hold.py`, `pick.py`, `round2/verify_exit.py`, `round3/feat.py`. `parity.py 0..3` replays the real bot code:
all 132 trades of 2026 matched the backtest in direction and outcome.
