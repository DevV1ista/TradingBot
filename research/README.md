# Backtest behind the `momentum` strategy (31 Dec 2026)

**Short version:** the new rules win more often with a much smaller target, but the edge is small and not
statistically proven. Treat it as roughly break-even until live results say otherwise.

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
About 325,000 variants: range breakouts and fades, time-of-day momentum and reversal, mean reversion, pullbacks,
previous-day levels, RSI, gaps, trend filters, plus a walk-forward prediction model (no better than simple rules).
Selection used 2016-2022, validation 2023-2024, final test 2025-2026.
- **Gold:** results of 2016-22 said nothing about 2023-24 (rank correlation -0.05). No small-target variant survived. Gold is off.
- **NASDAQ:** strong moves tend to continue the same day (rank correlation +0.42).

## The chosen rule
At most one trade per day, first match wins, checked every 15 minutes 09:30-14:45 New York:
1. 15-minute RSI(14) above 80 (buy) or below 20 (sell)
2. 10:00: move of the last hour larger than 0.2 x daily ATR
3. 11:00: move since the open larger than 0.2 x ATR and in the direction of the 20-day trend

Stop 0.20 x ATR, target 0.16 x ATR (old: 0.25 / 0.75).

| Period | trades | winners | R per trade |
|---|---|---|---|
| 2016-18 | 474 | 57 % | +0.005 |
| 2019-20 | 288 | 61 % | +0.071 |
| 2021-22 | 318 | 61 % | +0.065 |
| 2023-24 | 329 | 59 % | +0.033 |
| 2025 | 156 | 58 % | +0.025 |
| 2026 | 147 | 58 % | +0.025 |
| **All** | **1712** | **59 %** | **+0.036** |

2 % of the winners are time exits, the median holding time is 20 minutes, the largest drawdown was 23.5 R
(old NASDAQ rule: 59.8 R).

## Read this before risking money
- **The strict final test failed for the first choice.** A slightly wider version (stop 0.25, target 0.20) was fixed
  before looking at 2025-26 and then made -0.027 R per trade (54 % winners). The final stop and target were chosen
  after seeing that, so 2025-26 is no independent proof for them.
- t = 1.7: the total result could still be luck.
- With the real, higher costs of the older years the average is +0.015 R.
- Speed matters: +0.036 R at 1 minute delay, +0.019 R at 2 minutes, -0.016 R at 3 minutes.
- The old rules made more in 2025-26, a strongly trending period, with far fewer winners.

## Run it again
Clone the data repositories into `research/ext/` as `nas`, `gold2`, `gold`, install numpy, pandas, pyarrow, numba,
scipy, scikit-learn, then run inside `research/`: `prep.py`, `search.py gold`, `search.py nas`, `an.py`, `r2.py`,
`g2.py`, `fin.py`, `hold.py`, `pick.py`. `parity.py 0..3` replays the real bot code: all 147 trades of 2026
matched the backtest in direction and outcome.
