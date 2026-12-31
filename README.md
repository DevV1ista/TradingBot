# NASDAQ momentum signals for FTMO (GitHub Actions + Telegram)

The bot sends signals; you place the orders. It also tracks a simulated FTMO account that follows every signal.

## How a day looks (Swiss time)
- 15:00 the bot reports that it is watching the market.
- 15:28 - 20:45 it checks every 15 minutes for a strong move. At most **one trade per day**, about 3 per week.
- 🔮 **GET READY** up to two minutes before a possible signal.
- 🟢 / 🔴 **NOW** with entry, TP, SL and lots. **Enter within 3 minutes or skip the trade.**
- ✅ TP / ❌ SL / ⏹ time exit with the result after costs and the FTMO account status.
- 22:00 📊 daily summary.

SL is 0.25 x and TP 0.30 x the average daily range (2026 median: 105 and 125 index points). About 52 % winners,
half of the trades end within an hour, one in six lasts longer than four hours. Gold signals are off.
No trade on days after the volatility index VXN closed above 30.
Backtest: about +0.12 % per week at 0.5 % risk. **The edge is small and may not last:** [research/README.md](research/README.md).

## Settings (Settings → Secrets and variables → Actions)
Secrets: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`. All variables are optional:

| Variable | Default | Meaning |
|---|---|---|
| `SIGNAL_STRATEGY` | `momentum` | `classic` brings back the old gold + NASDAQ rules (also: `balanced`, `hw`) |
| `BROKER` | `ftmo` | `ftmo` = CFD prices and lots · `lucid` = futures and micros |
| `ACCOUNT_SIZE` / `RISK_PCT` | `100000` / `0.5` | account size and risk per trade in % |
| `LOT_USD_US100` / `LOT_USD_XAU` | `1` / `100` | $ per point and lot. **Check the specification in MT5** |
| `COST_US100` / `COST_XAU` | `2.5` / `0.8` | spread + slippage in points, subtracted from every simulated trade |

The old variable `STRATEGY` is no longer read.

## FTMO tracking rules
Phase 1 +10 %, phase 2 +5 %, at least 4 trading days each, max daily loss 5 %, max loss 10 %. Funded: payout every
14 days, 80 % of the profit. To restart the tracking, delete `state/account.json`.

## Prices
QQQ 1-minute prices scaled to the Nasdaq-100 index. TP and SL alerts are estimates: your platform decides.

## Logs and history
- `state/logs/<month>.log`: every message the bot sent, with Swiss time.
- `state/trades.csv`: every closed trade (entry, SL, TP, lots, result, balance).
- `state/v1/`: archive of bot v1. The account was reset to $100,000 on 31 Dec 2026; this bot is **v2**.

## Operation
See [SELF_RUNNING.md](SELF_RUNNING.md). Tests: `python -m unittest test_watcher test_self_runner`.
