"""All-day trading watcher -> Telegram signals (English). NASDAQ momentum bursts; XAUUSD optional.

Started by self_runner.py (GitHub Actions). State lives in state/ and is committed by the runner:
state/<date>.json (today's trades, unsent messages) and state/account.json (simulated FTMO account).

SIGNAL_STRATEGY = momentum (default)  NASDAQ only, stop 0.25 / target 0.30 x daily range, about 52 % winners in the backtest
                  classic             the old rules: XAUUSD London breakout + NASDAQ first candle, 3-4 R targets
                  balanced | hw       older variants, kept for comparison only
BROKER=ftmo (default): CFD prices, lots, risk = RISK_PCT (0.5) % of ACCOUNT_SIZE (100000).
BROKER=lucid:          futures prices (MGC / MNQ estimates), micro contracts, RISK_USD (300).

Prices are free estimates: QQQ 1-min (real-time) scaled to the Nasdaq-100 index; gold = Coinbase PAXG +
Swissquote spot basis. The TP/SL in YOUR platform decide; the alerts are informational.
Backtest and all numbers: research/README.md

  python watcher.py --replay 2026-12-14 --to 2026-12-18    (simulate past days, prints only)
"""
import argparse
import json
import math
import os
import re
import sys
import time
import traceback
from datetime import date, datetime, timedelta
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import requests
import yfinance as yf

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
NY, CH, UTC = ZoneInfo("America/New_York"), ZoneInfo("Europe/Zurich"), ZoneInfo("UTC")


def env(name, default):
    return os.getenv(name) or default


VERSION = "v2"  # v1 = first-candle + gold breakout (20 Nov - 31 Dec 2026), archived in state/v1/
BROKER = env("BROKER", "ftmo").lower()
FTMO = BROKER == "ftmo"
ACCOUNT_SIZE = float(env("ACCOUNT_SIZE", "100000"))
RISK = ACCOUNT_SIZE * float(env("RISK_PCT", "0.5")) / 100 if FTMO else float(env("RISK_USD", "300"))
MAX_QTY = float(env("MAX_MICROS", "10")) if not FTMO else 50.0
FEE = float(env("FEE_USD", "590"))
# $ per 1.0 price move for ONE unit (FTMO: 1 lot; Lucid: 1 micro). FTMO: XAUUSD 1 lot = 100 oz,
# US100.cash 1 lot = $1 per index point (check "Specification" in MT5 and override if different).
USD_PER_UNIT = {"gold": float(env("LOT_USD_XAU", "100")) if FTMO else 10.0,
                "nas": float(env("LOT_USD_US100", "1")) if FTMO else 2.0}
STEP = 0.01 if FTMO else 1.0
QTY_WORD = "Lots" if FTMO else "Qty"
# round-trip cost (spread + slippage) in price points, booked on every simulated trade
COST = {"gold": float(env("COST_XAU", "0.8")), "nas": float(env("COST_US100", "2.5"))}
LINE = "━━━━━━━━━━━━━━━"
STATE_DIR = Path(__file__).parent / "state"
SEGMENTS = {1: ((0, 50), (5, 40)), 2: ((5, 40), (11, 0)), 3: ((11, 0), (16, 5))}  # New York time, each < 6 h

# US market calendar (NYSE), computed for any year. Gold (CME) closes early on US holidays and is
# closed on Christmas / New Year / Good Friday.
def _nth(year, month, weekday, n):
    """n-th weekday of a month (n = -1: last)"""
    if n > 0:
        d = date(year, month, 1)
        return d + timedelta(days=(weekday - d.weekday()) % 7 + 7 * (n - 1))
    d = date(year + month // 12, month % 12 + 1, 1) - timedelta(days=1)
    return d - timedelta(days=(d.weekday() - weekday) % 7)


def _observed(d, new_year=False):
    if d.weekday() == 5:  # Saturday -> Friday (NYSE does not move New Year back into December)
        return None if new_year else d - timedelta(days=1)
    return d + timedelta(days=1) if d.weekday() == 6 else d


def _good_friday(y):
    a, b, c = y % 19, y // 100, y % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    k = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    m = (a + 11 * h + 22 * k) // 451
    n = h + k - 7 * m + 114
    return date(y, n // 31, n % 31 + 1) - timedelta(days=2)


@lru_cache(maxsize=None)
def calendar(year):
    """(US closed days, US early-close days, gold closed days) of a year"""
    ny, xmas = _observed(date(year, 1, 1), True), _observed(date(year, 12, 25))
    gf, thanks, july4 = _good_friday(year), _nth(year, 11, 3, 4), _observed(date(year, 7, 4))
    closed = {ny, _nth(year, 1, 0, 3), _nth(year, 2, 0, 3), gf, _nth(year, 5, 0, -1),
              _observed(date(year, 6, 19)), july4, _nth(year, 9, 0, 1), thanks, xmas} - {None}
    early = {thanks + timedelta(days=1), date(year, 12, 24), date(year, 7, 3)}
    early = {d for d in early if d.weekday() < 5 and d not in closed}
    return closed, early, {ny, gf, xmas} - {None}


def us_closed(day):
    return day in calendar(day.year)[0]


def us_early(day):
    return day in calendar(day.year)[1]


def gold_closed(day):
    return day in calendar(day.year)[2]


def gold_end(day):
    return (13, 0) if us_closed(day) or us_early(day) else (14, 0)


def nas_end(day):
    return (12, 55) if us_early(day) else (15, 59)


def minus10(t):
    m = t[0] * 60 + t[1] - 10
    return (m // 60, m % 60)


def write_json(path, obj):
    """atomic write: a killed run can never leave half a state file"""
    path.parent.mkdir(exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, indent=1))
    tmp.replace(path)


def log_line(folder, text, when=None):
    """state/logs/<month>.log: every message and event with Swiss time, one line each"""
    try:
        when = (when or datetime.now(tz=NY)).astimezone(CH)
        path = folder / "logs" / f"{when:%Y-%m}.log"
        path.parent.mkdir(parents=True, exist_ok=True)
        flat = re.sub(r"<[^>]+>", "", text).replace("\n", " | ")
        with path.open("a", encoding="utf-8") as f:
            f.write(f"[{when:%Y-%m-%d %H:%M:%S} CH] {flat}\n")
    except OSError as exc:
        print("log error", exc)


def usd(x):
    return f"{'+' if x >= 0 else '−'}${abs(x):,.0f}"


def money(x):
    return f"${x:,.0f}"


def fmt(x, nd=1):
    return f"{x:,.{nd}f}"


def ny_time(day, hh, mm, ss=0):
    return datetime(day.year, day.month, day.day, hh, mm, ss, tzinfo=NY)


def ch(day, hh, mm):
    return ny_time(day, hh, mm).astimezone(CH).strftime("%H:%M")


def size(risk_pts, market):
    """position size so that the stop costs ~RISK. Returns (qty, $ per 1.0 move of the position)."""
    one = risk_pts * USD_PER_UNIT[market]
    q = math.floor(RISK / one / STEP + 1e-9) * STEP
    if q < STEP and one * STEP <= 1.1 * RISK:
        q = STEP
    q = round(min(q, MAX_QTY), 2)
    return q, q * USD_PER_UNIT[market]


def qty_txt(q):
    return f"{q:.2f}" if FTMO else f"{q:.0f}"


# ===================================================================================== data
def _yf(ticker, **kw):
    for attempt in range(3):
        try:
            d = yf.download(ticker, progress=False, auto_adjust=False, **kw)
            if d is not None and not d.empty:
                d.columns = [c[0].lower() if isinstance(c, tuple) else c.lower() for c in d.columns]
                if d.index.tz is not None:
                    d.index = d.index.tz_convert(NY)
                return d[[c for c in ("open", "high", "low", "close") if c in d.columns]].dropna()
        except Exception as exc:
            print("yahoo error", ticker, exc)
        time.sleep(3 * (attempt + 1))
    return pd.DataFrame(columns=["open", "high", "low", "close"])


def _paxg_coinbase(start=None, end=None):
    params = {"granularity": 60}
    if start is not None:
        params |= {"start": start.astimezone(UTC).isoformat(), "end": end.astimezone(UTC).isoformat()}
    r = requests.get("https://api.exchange.coinbase.com/products/PAXG-USD/candles", params=params,
                     timeout=15, headers={"User-Agent": "signal-bot"})
    r.raise_for_status()
    df = pd.DataFrame(r.json(), columns=["t", "low", "high", "open", "close", "vol"])
    df.index = pd.DatetimeIndex(pd.to_datetime(df["t"], unit="s", utc=True)).tz_convert(NY)
    return df[["open", "high", "low", "close"]].astype(float).sort_index()


def _spot_gold():
    """Swissquote public quote (real-time XAU/USD spot), mid price"""
    r = requests.get("https://forex-data-feed.swissquote.com/public-quotes/bboquotes/instrument/XAU/USD", timeout=10)
    q = r.json()[0]["spreadProfilePrices"][0]
    return (float(q["bid"]) + float(q["ask"])) / 2


class LiveData:
    """real-time sources: completed bars only; Yahoo futures are 10 min delayed by the provider"""

    def __init__(self, clock):
        self.clock = clock
        self._cache = {}
        self._basis = []  # spot - PAXG samples

    def _cached(self, key, ttl, fn):
        t = time.time()
        if key in self._cache and t - self._cache[key][0] < ttl:
            return self._cache[key][1]
        v = fn()
        self._cache[key] = (t, v)
        return v

    def done(self, df):  # only completed 1-minute bars
        return df[df.index <= self.clock.now() - timedelta(minutes=1)]

    def before_today(self, df):
        return df[df.index.date < self.clock.now().date()]

    def qqq(self):
        return self.done(self._cached("qqq", 4, lambda: _yf("QQQ", interval="1m", period="1d", prepost=True)))

    def qqq_daily(self):
        return self.before_today(self._cached("qqqd", 3600, lambda: _yf("QQQ", interval="1d", period="3mo")))

    def ndx(self):
        return self.done(self._cached("ndx", 20, lambda: _yf("^NDX", interval="1m", period="1d")))

    def ndx_daily(self):
        return self.before_today(self._cached("ndxd", 3600, lambda: _yf("^NDX", interval="1d", period="3mo")))

    def vxn(self):
        """yesterday's close of the Nasdaq volatility index (None if unavailable)"""
        d = self.before_today(self._cached("vxn", 3600, lambda: _yf("^VXN", interval="1d", period="1mo")))
        return float(d["close"].iloc[-1]) if len(d) else None

    def nq(self):
        return self._cached("nq", 240, lambda: _yf("NQ=F", interval="1m", period="5d", prepost=True))

    def mgc(self):
        return self._cached("mgc", 240, lambda: _yf("MGC=F", interval="1m", period="2d", prepost=True))

    def mgc_daily(self):
        return self.before_today(self._cached("mgcd", 3600, lambda: _yf("GC=F", interval="1d", period="3mo")))

    def paxg(self):
        def get():
            parts, end = [], self.clock.now()
            for _ in range(3):  # 3 x 300 bars = 15 h back (enough for the 20:00 range)
                start = end - timedelta(minutes=300)
                parts.append(_paxg_coinbase(start, end))
                end = start
            return pd.concat(parts).sort_index().loc[lambda d: ~d.index.duplicated()]
        return self.done(self._cached("paxg", 20, get))

    def spot_basis(self, paxg):
        """spot - PAXG, median of recent samples (Swissquote real-time quote vs last PAXG close)"""
        try:
            self._basis.append(self._cached("spot", 15, _spot_gold) - float(paxg["close"].iloc[-1]))
            self._basis = self._basis[-40:]
        except Exception as exc:
            print("spot quote error", exc)
        return float(pd.Series(self._basis).median()) if self._basis else None


class ReplayData(LiveData):
    """past day: same interface, data cut at the simulated clock (+10 min delay for futures)"""

    def __init__(self, clock, day, local_gold=None, gold=True):
        super().__init__(clock)
        s, e = str(day - timedelta(days=1)), str(day + timedelta(days=1))
        d0 = str(day - timedelta(days=120))
        self._q = _yf("QQQ", interval="1m", start=s, end=e, prepost=True)
        self._ndx = _yf("^NDX", interval="1m", start=s, end=e)
        self._nq = _yf("NQ=F", interval="1m", start=s, end=e, prepost=True)
        self._mgc = _yf("MGC=F", interval="1m", start=s, end=e, prepost=True)
        self._qd = _yf("QQQ", interval="1d", start=d0, end=e)
        self._nd = _yf("^NDX", interval="1d", start=d0, end=e)
        self._md = _yf("GC=F", interval="1d", start=d0, end=e)
        self._vx = _yf("^VXN", interval="1d", start=d0, end=e)
        self._gold = None
        if local_gold is not None:  # exact spot data available on the PC (TradingLab)
            g = local_gold
            self._gold = g[(g.index >= ny_time(day - timedelta(days=1), 12, 0)) & (g.index < ny_time(day, 17, 0))]
        parts, t = [], ny_time(day, 16, 30)
        while gold and t > ny_time(day - timedelta(days=1), 17, 0):
            st = t - timedelta(minutes=300)
            parts.append(_paxg_coinbase(st, t))
            t = st
            time.sleep(0.3)
        self._p = (pd.concat(parts).sort_index().loc[lambda d: ~d.index.duplicated()] if parts
                   else pd.DataFrame(columns=["open", "high", "low", "close"]))

    def delayed(self, df):
        return df[df.index <= self.clock.now() - timedelta(minutes=11)]

    def qqq(self):
        return self.done(self._q)

    def ndx(self):
        return self.done(self._ndx)

    def qqq_daily(self):
        return self.before_today(self._qd)

    def ndx_daily(self):
        return self.before_today(self._nd)

    def vxn(self):
        d = self.before_today(self._vx)
        return float(d["close"].iloc[-1]) if len(d) else None

    def nq(self):
        return self.delayed(self._nq)

    def mgc(self):
        return self.delayed(self._mgc)

    def mgc_daily(self):
        return self.before_today(self._md)

    def paxg(self):
        return self.done(self._p)

    def spot_basis(self, paxg):
        return None  # replay without local spot data: PAXG used as is (approximation, ~$5-10 off)


# ===================================================================================== estimates
def nas_ratio(data):
    """QQQ -> traded instrument: Nasdaq-100 index (FTMO US100) or NQ futures (Lucid MNQ)"""
    other = data.ndx() if FTMO else data.nq()
    j = other[["close"]].join(data.qqq()[["close"]], how="inner", rsuffix="_q")
    if j.empty:
        return None
    return float((j["close"] / j["close_q"]).tail(30).median())


def nas_bars(data, ratio=None):
    """ratio: value frozen at the signal, so a moving ratio cannot fake a TP or SL"""
    r = ratio or nas_ratio(data)
    q = data.qqq()
    return None if r is None or q.empty else q * r


def gold_bars(data):
    """real-time gold estimate. FTMO: spot (PAXG + Swissquote basis); Lucid: MGC (PAXG + futures basis).
    Returns (estimate bars, reference bars for the night range)."""
    if getattr(data, "_gold", None) is not None:  # replay with exact local spot data
        g = data.done(data._gold)
        return g, g
    p = data.paxg()
    if p.empty:
        return None, p
    if FTMO:
        b = data.spot_basis(p)
        if b is None and type(data) is LiveData:  # never publish levels without the spot correction
            return None, p
        est = p + (b or 0.0)
        return est, est
    m = data.mgc()
    j = m[["close"]].join(p[["close"]], how="inner", rsuffix="_p")
    if j.empty:
        return None, m
    return p + float((j["close"] - j["close_p"]).tail(30).median()), m


def nas_daily_atr(data, ratio):
    if FTMO:
        return daily_atr(data.ndx_daily())
    return daily_atr(data.qqq_daily()) * ratio


def gold_daily_atr(data):
    return daily_atr(data.mgc_daily())


# ===================================================================================== strategies
PROFILES = {
    # momentum: trade in the direction of a strong NASDAQ move. Stop and target (x daily ATR) come from a
    # 15,000-cell exit study with walk-forward check: smaller brackets (0.20 / 0.16) are a coin flip after costs.
    # No trade when the volatility index VXN closed above 30 the day before (panic markets: -0.04 R in
    # 2016-22, -0.23 R in 2023-26). Volume, VWAP and news-day filters were tested and not adopted.
    # 0.25 / 0.30 earns the same as 0.35 / 0.40 (same plateau) with half the holding time (median 54 min).
    # 1469 backtest trades 2016-2026 after costs: 52 % winners, +0.096 R per trade. Gold is off: 190k
    # tested gold variants had no small-target edge that survived in unseen years (research/README.md).
    "momentum": dict(name="Momentum", gold="off", nas="momentum", n_tp=0.30, n_sl=0.25, n_vxn_max=30.0, g_entry_end=(14, 0)),
    # classic: ~40 % winners, most of them time exits at the end of the day
    "classic": dict(name="Classic", gold="range", g_tp_r=4.0, g_entry_end=(14, 0),
                    n_body=0.0, n_tp=0.75, n_sl=0.25),
    # balanced: ~60 % winners (user's Lucid choice 2026-11-19)
    "balanced": dict(name="Balanced", gold="atr", g_tp=0.25, g_sl=0.3, g_entry_end=(8, 0),
                     n_body=0.08, n_tp=0.25, n_sl=0.3),
    # high win rate: ~70 % winners, small targets, small profit
    "hw": dict(name="High win rate", gold="atr", g_tp=0.15, g_sl=0.3, g_entry_end=(8, 0),
               n_body=0.08, n_tp=0.15, n_sl=0.3),
}
STRATEGY = env("SIGNAL_STRATEGY", "momentum").lower()
if STRATEGY not in PROFILES:
    print(f"unknown SIGNAL_STRATEGY {STRATEGY!r} - using momentum")
    STRATEGY = "momentum"
P = PROFILES[STRATEGY]
GOLD_ON, MOMENTUM = P["gold"] != "off", P.get("nas") == "momentum"


def daily_atr(df, n=14):
    pc = df["close"].shift()
    tr = pd.concat([df["high"] - df["low"], (df["high"] - pc).abs(), (df["low"] - pc).abs()], axis=1).max(axis=1)
    return float(tr.rolling(n).mean().iloc[-1])


# ------------------------------------------------------------------ NASDAQ momentum rules
# minutes are counted from 18:00 New York of the evening before (the start of the futures day)
def gm(hh, mm=0):
    return (hh * 60 + mm + 360) % 1440


DECISIONS = tuple(range(gm(9, 30), gm(15, 0), 15))  # 09:30, 09:45 ... 14:45
MAX_ENTRY_DELAY = timedelta(minutes=3)  # backtest: +0.096 R at 1 min, +0.061 R at 3 min delay


def rsi15(closes, dec, n=14):
    """Wilder RSI of the 15-minute closes known at minute `dec`; the day starts at 18:00"""
    x = np.nan_to_num(np.diff(closes[14:dec:15]))
    up = dn = 0.0
    for v in x:
        up, dn = up + (max(v, 0.0) - up) / n, dn + (max(-v, 0.0) - dn) / n
    return 100 * up / (up + dn) if up + dn > 1e-9 else 50.0


def momentum_side(closes, open_0930, atr, trend, dec):
    """first match wins: (side, reason) or (0, None). `closes`: 1-minute closes on the 18:00 grid,
    forward-filled; only minutes before `dec` are read."""
    r = rsi15(closes, dec)
    if r > 80 or r < 20:
        return (1 if r > 80 else -1), f"15-min RSI {r:.0f}"
    if dec == gm(10):
        mv = (closes[dec - 1] - closes[dec - 61]) / atr
        if abs(mv) > 0.2:
            return (1 if mv > 0 else -1), "strong last hour"
    if dec == gm(11) and open_0930:
        mv = (closes[dec - 1] - open_0930) / atr
        if abs(mv) > 0.2 and np.sign(mv) == trend:
            return int(trend), "strong move since the open, with the 20-day trend"
    return 0, None


def nas_grid(data, day):
    """(1-minute closes on the 18:00 grid, 09:30 open, ratio) in index points. Night = NQ futures,
    from 04:00 real-time QQQ x ratio."""
    q = data.qqq()
    q = q[q.index.date == day]
    if q.empty:
        return None, None, None
    r = nas_ratio(data)
    if not r:  # before the first index bar: ratio of the last daily closes
        qd, nd = data.qqq_daily(), (data.ndx_daily() if FTMO else data.nq())
        if qd.empty or nd.empty:
            return None, None, None
        r = float(nd["close"].iloc[-1]) / float(qd["close"].iloc[-1])
    c = q["close"] * r
    start = ny_time(day - timedelta(days=1), 18, 0)
    nq = data.nq()
    if not nq.empty:
        j = nq[["close"]].join(q[["close"]], how="inner", rsuffix="_q")
        if not j.empty:
            night = nq["close"][(nq.index >= start) & (nq.index < c.index[0])]
            c = pd.concat([night * float((j["close_q"] / j["close"]).median()) * r, c])
    grid = np.full(1440, np.nan)
    k = ((c.index - start).total_seconds() // 60).astype(int)
    ok = (k >= 0) & (k < 1440)
    grid[k[ok]] = c.values[ok]
    first = q.between_time("09:30", "09:32")
    return pd.Series(grid).ffill().values, (float(first["open"].iloc[0]) * r if len(first) else None), r


def nas_trend(data):
    """+1 / -1: last daily close above / below its 20-day average"""
    d = (data.ndx_daily() if FTMO else data.qqq_daily())["close"]
    return int(np.sign(d.iloc[-1] - d.tail(20).mean())) if len(d) >= 20 else 0


# ===================================================================================== FTMO account tracker
class Account:
    """Simulated FTMO 2-step account that follows every signal exactly.
    Phase 1: +10 % target, Phase 2: +5 %, both with max daily loss 5 % and max loss 10 % of the start
    balance and at least 4 trading days. Funded: payout possible 14 days after the start or the last
    payout (80 % of the profit, first payout also refunds the fee). Phase changes, new accounts and
    payouts take effect at the daily summary (the bot assumes you request every possible payout)."""

    NAMES = {"P1": "Challenge Phase 1", "P2": "Challenge Phase 2 (Verification)", "F": "Funded"}

    def __init__(self, path):
        self.path = path
        self.a = json.loads(path.read_text()) if path.exists() else None

    def ensure(self, day):
        if self.a is None:
            self.a = {"num": 1, "phase": "P1", "start": ACCOUNT_SIZE, "bal": ACCOUNT_SIZE, "since": str(day),
                      "traded_days": [], "day": str(day), "day_start_bal": ACCOUNT_SIZE, "status": "active",
                      "pending": None, "last_payout": None, "payouts": 0.0, "fees": FEE, "fee_refunded": False,
                      "all": {"trades": 0, "wins": 0, "pnl": 0.0, "days": 0, "accounts_lost": 0, "passed": 0}}
        self.a.setdefault("booked", [])  # trades already booked: a restart can never book one twice
        self.a.setdefault("strategies", {})
        if self.a["day"] != str(day):
            self.a["day"], self.a["day_start_bal"] = str(day), self.a["bal"]
        return self.a

    def save(self):
        self.path.parent.mkdir(exist_ok=True)
        write_json(self.path, self.a)

    def target(self):
        return self.a["start"] * {"P1": 1.10, "P2": 1.05, "F": float("inf")}[self.a["phase"]]

    def apply(self, day, pnl, market="", strategy=None):
        """book one closed trade once; returns (old balance, new balance, event or None)"""
        a = self.ensure(day)
        old = a["bal"]
        key = f"{day}-{market}"
        if key in a["booked"]:
            return old, old, None
        a["booked"] = (a["booked"] + [key])[-40:]
        x = a["strategies"].setdefault(strategy or P["name"], {"since": str(day), "trades": 0, "wins": 0, "pnl": 0.0})
        x["trades"], x["wins"], x["pnl"] = x["trades"] + 1, x["wins"] + int(pnl > 0), x["pnl"] + pnl
        if a["status"] != "active":  # account already lost/passed today: trade counted in statistics only
            a["all"]["trades"] += 1
            a["all"]["wins"] += pnl > 0
            a["all"]["pnl"] += pnl
            self.save()
            return old, old, None
        a["bal"] = old + pnl
        if str(day) not in a["traded_days"]:
            a["traded_days"].append(str(day))
        a["all"]["trades"] += 1
        a["all"]["wins"] += pnl > 0
        a["all"]["pnl"] += pnl
        event = None
        if a["bal"] <= a["start"] * 0.90:
            event = "lost_total"
        elif a["bal"] - a["day_start_bal"] <= -0.05 * a["start"]:
            event = "lost_daily"
        if event:
            a["status"], a["pending"] = "lost", "new"
            a["all"]["accounts_lost"] += 1
        elif a["phase"] in ("P1", "P2") and a["bal"] >= self.target() and len(a["traded_days"]) >= 4:
            a["status"], a["pending"] = "passed", ("P2" if a["phase"] == "P1" else "F")
            a["all"]["passed"] += 1
            event = "passed"
        self.save()
        return old, a["bal"], event

    def payout_info(self, day):
        a = self.a
        if a["phase"] != "F":
            return None
        ref = date.fromisoformat(a["last_payout"] or a["since"])
        days_left = max(0, 14 - (day - ref).days)
        profit = a["bal"] - a["start"]
        share = 0.8 * max(0.0, profit) + (0 if a["fee_refunded"] else FEE if profit > 0 else 0)
        return days_left, profit, share

    def block(self, day, old=None, event=None):
        a = self.ensure(day)
        lines = [f"🏦 FTMO #{a['num']} · {self.NAMES[a['phase']]}"]
        lines.append(f"Account: {money(old)} → <b>{money(a['bal'])}</b>" if old is not None else f"Account: <b>{money(a['bal'])}</b>")
        if event == "lost_total":
            lines.append(f"❌ Loss limit {money(a['start']*0.9)} reached – account #{a['num']} lost")
        elif event == "lost_daily":
            lines.append(f"❌ Daily loss limit (−5 %) reached – account #{a['num']} lost")
        elif event == "passed":
            lines.append(f"🎉 Target reached – {self.NAMES[a['phase']].split(' (')[0]} PASSED")
        elif a["phase"] in ("P1", "P2") and a["status"] == "active":
            need, days = self.target() - a["bal"], len(a["traded_days"])
            if need > 0:
                lines.append(f"Target {money(self.target())}: {money(need)} to go · Loss limit {money(a['start']*0.9)}")
            else:
                lines.append(f"Target reached ✅ – {4 - days} more trading day(s) needed (min. 4)")
        elif a["phase"] == "F" and a["status"] == "active":
            days_left, profit, share = self.payout_info(day)
            if profit <= 0:
                lines.append(f"💰 Payout: nothing yet (account not above {money(a['start'])})")
            elif days_left > 0:
                lines.append(f"💰 Payout possible in {days_left} days (currently about {money(share)} for you)")
            else:
                lines.append(f"💰 Payout possible NOW: about {money(share)} for you")
        return "\n".join(lines)

    def end_of_day(self, day):
        """daily summary: payouts, phase changes and new accounts take effect; returns extra lines"""
        a = self.ensure(day)
        notes = []
        if a.get("last_eod") == str(day):
            return notes
        a["last_eod"] = str(day)
        if a["status"] == "active" and a["phase"] == "F":
            days_left, profit, share = self.payout_info(day)
            if days_left == 0 and profit > 0:
                notes.append(f"💰 Request your payout now: about <b>{money(share)}</b> for you "
                             f"(80 % of {money(profit)}{'' if a['fee_refunded'] else ' + fee refund'}).\n"
                             f"From tomorrow the bot assumes you took it (account back to {money(a['start'])}).")
                a["payouts"] += share
                a["fee_refunded"] = True
                a["bal"], a["last_payout"] = a["start"], str(day)
        if a["pending"] == "new":
            a.update(num=a["num"] + 1, phase="P1", bal=a["start"], since=str(day + timedelta(days=1)), traded_days=[],
                     status="active", pending=None, last_payout=None, fee_refunded=False, fees=a["fees"] + FEE)
            notes.append(f"🔁 From tomorrow: new account FTMO #{a['num']} · Challenge Phase 1 ({money(a['start'])}, fee about {money(FEE)})")
        elif a["pending"] in ("P2", "F"):
            a.update(phase=a["pending"], bal=a["start"], since=str(day + timedelta(days=1)), traded_days=[],
                     status="active", pending=None, last_payout=None)
            notes.append(f"➡️ From tomorrow: FTMO #{a['num']} · {self.NAMES[a['phase']]} ({money(a['start'])})")
        a["all"]["days"] += 1
        self.save()
        return notes

    def alltime(self):
        def line(label, x):
            return (f"{label}: {x['trades']} trades · {x['wins']} wins "
                    f"({100 * x['wins'] / max(1, x['trades']):.0f} %) · {usd(x['pnl'])}")
        out = [line(f"{name} since {date.fromisoformat(x['since']):%d.%m.%y}", x)
               for name, x in self.a["strategies"].items() if name == P["name"]]
        out.append(line("All strategies", self.a["all"]))
        out.append(f"Accounts: {self.a['num']} (lost {self.a['all']['accounts_lost']}) · "
                   f"Payouts {money(self.a['payouts'])} · Fees {money(self.a['fees'])}")
        return "\n".join(out)


# ===================================================================================== bot (signals)
class Bot:
    def __init__(self, data, clock, send, day, state_dir=None):
        self.data, self.clock, self.send_fn, self.day = data, clock, send, day
        self.dir = state_dir or STATE_DIR
        self.path = self.dir / f"{day}.json"
        self.s = json.loads(self.path.read_text()) if self.path.exists() else {"gold": {}, "nas": {}, "sent": []}
        self.acct = Account(self.dir / "account.json") if FTMO else None
        self.ge, self.ne = gold_end(day), nas_end(day)

    def save(self):
        self.path.parent.mkdir(exist_ok=True)
        write_json(self.path, self.s)

    def once(self, key, text, entry=False):
        if key in self.s["sent"]:
            return False
        # record first, deliver second: a message is either delivered or stays in the outbox, never lost
        self.s["sent"].append(key)
        log_line(self.dir, text, self.clock.now())
        self.s.setdefault("outbox", []).append({"text": text, "at": self.clock.now().isoformat(), "entry": entry})
        self.save()
        self.flush()
        return True

    def flush(self):
        """deliver waiting messages in order; what Telegram does not accept is retried on the next tick"""
        box = self.s.setdefault("outbox", [])
        while box:
            m = box[0]
            at = datetime.fromisoformat(m["at"])
            text = m["text"]
            if self.clock.now() - at > MAX_ENTRY_DELAY:
                text = (f"🕒 Delayed message from {self.at(at)} CH"
                        + (" – too late, DO NOT ENTER" if m.get("entry") else "") + f"\n{text}")
            if self.send_fn(text) is False:
                return False
            box.pop(0)
            self.save()
        return True

    def late(self, t):
        return " – late message" if self.clock.now() - t > timedelta(minutes=4) else ""

    def after(self, hh, mm, ss=0):
        return self.clock.now() >= ny_time(self.day, hh, mm, ss)

    def at(self, t):
        return t.astimezone(CH).strftime("%H:%M")

    def result(self, pnl, market):
        """result line + (FTMO) account block, only used when a trade closes"""
        if not FTMO:
            return f"Result Lucid 50K: <b>{usd(pnl)}</b>{' 🎉' if pnl > 0 else ''}"
        new_trade = f"{self.day}-{market}" not in self.acct.ensure(self.day).get("booked", [])
        old, new, event = self.acct.apply(self.day, pnl, market, self.s[market].get("strategy", "Classic"))  # no name: opened before the change
        if new_trade:
            self.journal(market, pnl, new)
        return f"Result: <b>{usd(pnl)}</b>{' 🎉' if pnl > 0 else ''}\n{LINE}\n{self.acct.block(self.day, old, event)}"

    def journal(self, market, pnl, balance):
        """state/trades.csv: one line per closed trade"""
        t = self.s[market]
        leg = t["legs"][t["side"]] if "legs" in t else t
        side = t["side"] if isinstance(t.get("side"), str) else ("long" if t.get("side", 0) > 0 else "short")
        path = self.dir / "trades.csv"
        try:
            new = not path.exists()
            with path.open("a", encoding="utf-8") as f:
                if new:
                    f.write("date,closed_ch,market,strategy,side,entry,sl,tp,lots,pnl_usd,balance\n")
                f.write(f"{self.day},{self.clock.now().astimezone(CH):%H:%M},{market},{t.get('strategy', '')},{side},"
                        f"{leg['entry']:.1f},{leg['sl']:.1f},{leg['tp']:.1f},{leg['n']},{pnl:.2f},{balance:.2f}\n")
        except (OSError, KeyError) as exc:
            print("journal error", exc)

    # ------------------------------------------------------------------ gold (XAUUSD)
    def gold_setup(self):
        g = self.s["gold"]
        if g or not GOLD_ON:
            return
        if not self.after(1, 0, 30):
            gold_bars(self.data)  # collect spot samples for the basis (median) before the levels are set
            return
        if self.after(1, 30):  # segment started too late: a stale order would be wrong
            self.s["gold"] = {"status": "off"}
            self.once("gold_late", "⚠️ XAUUSD: bot started too late today – no gold trade")
            return
        est, ref = gold_bars(self.data)
        d0 = ny_time(self.day, 0, 0)
        lo_t, hi_t = d0 - timedelta(hours=4), d0 + timedelta(hours=1)
        if ref is None or est is None:
            bars = pd.DataFrame()
        else:
            fut = ref[(ref.index >= lo_t) & (ref.index < hi_t)]
            last = fut.index.max() if len(fut) else lo_t
            bars = pd.concat([fut, est[(est.index > last) & (est.index < hi_t)]])
        atr = gold_daily_atr(self.data)
        if len(bars) < 120 or not math.isfinite(atr):
            self.s["gold"] = {"status": "off"}
            self.once("gold_nodata", f"⚪ XAUUSD {self.day:%d.%m.}: not enough price data – no trade today")
            return
        hi, lo = float(bars["high"].max()), float(bars["low"].min())
        if P["gold"] == "range":
            width = (hi - lo) / ((hi + lo) / 2)
            if not 0.003 <= width <= 0.016:
                self.s["gold"] = {"status": "off"}
                self.once("gold_none", f"⚪ XAUUSD {self.day:%d.%m.}: no trade today (night range out of bounds)")
                return
            rb, rs = min(hi - lo, 0.006 * hi), min(hi - lo, 0.006 * lo)
            tb, ts = P["g_tp_r"] * rb, P["g_tp_r"] * rs
        else:
            rb = rs = P["g_sl"] * atr
            tb = ts = P["g_tp"] * atr
        (nb, ub), (ns, us) = size(rb, "gold"), size(rs, "gold")
        legs = {"long": {"entry": hi, "sl": hi - rb, "tp": hi + tb, "n": nb, "upp": ub, "r": rb, "t": tb},
                "short": {"entry": lo, "sl": lo + rs, "tp": lo - ts, "n": ns, "upp": us, "r": rs, "t": ts}}
        eh, em = min(P["g_entry_end"], self.ge)
        self.s["gold"] = {"status": "pending", "legs": legs, "checked": hi_t.isoformat(), "alerted": [], "atr": atr, "strategy": P["name"]}
        if not nb and not ns:
            self.s["gold"]["status"] = "off"
            self.once("gold_none", f"⚪ XAUUSD {self.day:%d.%m.}: no trade today (stop too wide for your risk {money(RISK)})")
            return

        def leg(side, L):
            word = "🟢 XAUUSD BUY STOP" if side == "long" else "🔴 XAUUSD SELL STOP"
            if not L["n"]:
                return f"{word}: skip today (risk too high)"
            return f"{word} {fmt(L['entry'])}\nTP {fmt(L['tp'])}  ·  SL {fmt(L['sl'])}  ·  {QTY_WORD} {qty_txt(L['n'])}"
        L = legs["long"] if nb else legs["short"]
        msg = (f"🟡 XAUUSD {self.day:%d.%m.}\n<b>OCO ORDER: PLACE BOTH ORDERS</b>\n(when one fills, the other is cancelled)\n"
               f"{LINE}\n{leg('long', legs['long'])}\n{LINE}\n{leg('short', legs['short'])}\n{LINE}\n"
               f"Profit at TP about {usd(L['t']*L['upp'])}  ·  Loss at SL about {usd(-L['r']*L['upp'])}\n"
               + (f"At {ch(self.day, *self.ge)} CH: cancel unfilled orders and close any open position"
                  + (" (US holiday: early close)" if self.ge != (14, 0) else "")
                  if (eh, em) == self.ge else
                  f"Not filled by {ch(self.day, eh, em)} CH → cancel both\n"
                  f"Close any open position by {ch(self.day, *self.ge)} CH"))
        self.once("gold_setup", msg)

    def gold_watch(self):
        g = self.s["gold"]
        if g.get("status") not in ("pending", "long", "short"):
            return
        est, _ = gold_bars(self.data)
        if est is None or est.empty:
            return
        eh, em = min(P["g_entry_end"], self.ge)
        entry_end, end = ny_time(self.day, eh, em), ny_time(self.day, *self.ge)
        checked = datetime.fromisoformat(g["checked"])
        price = float(est["close"].iloc[-1])
        for t, b in est[(est.index >= checked) & (est.index < end)].iterrows():
            if g["status"] == "pending" and t < entry_end:
                Lg, Sh = g["legs"]["long"], g["legs"]["short"]
                up, dn = bool(b["high"] >= Lg["entry"] and Lg["n"]), bool(b["low"] <= Sh["entry"] and Sh["n"])
                if up and dn:
                    up = abs(b["open"] - Lg["entry"]) <= abs(b["open"] - Sh["entry"])
                    dn = not up
                if up or dn:
                    side = "long" if up else "short"
                    g["status"] = side
                    leg = g["legs"][side]
                    self.once("gold_fill", f"{'🟢 XAUUSD BUY' if up else '🔴 XAUUSD SELL'} filled {fmt(leg['entry'])} ({self.at(t)} CH){self.late(t)}\n"
                                           f"TP {fmt(leg['tp'])}  ·  SL {fmt(leg['sl'])}  ·  {QTY_WORD} {qty_txt(leg['n'])}\n"
                                           f"(no OCO? cancel the other order now)")
            if g["status"] in ("long", "short"):
                leg, sg = g["legs"][g["status"]], 1 if g["status"] == "long" else -1
                hit_sl = b["low"] <= leg["sl"] if sg > 0 else b["high"] >= leg["sl"]
                hit_tp = b["high"] >= leg["tp"] if sg > 0 else b["low"] <= leg["tp"]
                if hit_sl or hit_tp:
                    px = leg["sl"] if hit_sl else leg["tp"]
                    pnl = ((px - leg["entry"]) * sg - COST["gold"]) * leg["upp"]
                    g |= {"status": "closed", "pnl": pnl, "side": g["status"]}
                    self.save()
                    if "gold_exit" not in self.s["sent"]:
                        self.once("gold_exit", f"{'❌ XAUUSD SL' if hit_sl else '✅ XAUUSD TP'} {fmt(px)} ({self.at(t)} CH){self.late(t)}\n{self.result(pnl, 'gold')}")
                    break
            g["checked"] = (t + timedelta(minutes=1)).isoformat()
        if g["status"] == "pending" and not self.after(eh, em):  # pre-alert near a level
            for side in ("long", "short"):
                Lx = g["legs"][side]
                dist = (Lx["entry"] - price) if side == "long" else (price - Lx["entry"])
                if Lx["n"] and 0 < dist <= 0.035 * g["atr"] and side not in g["alerted"]:
                    g["alerted"].append(side)
                    self.once(f"gold_pre_{side}", f"⚠️ SOON: XAUUSD {'BUY' if side == 'long' else 'SELL'} {fmt(Lx['entry'])}\n"
                                                  f"TP {fmt(Lx['tp'])}  ·  SL {fmt(Lx['sl'])}  ·  {QTY_WORD} {qty_txt(Lx['n'])}\n(about ${dist:.1f} away)")
        if g["status"] == "pending" and self.after(eh, em):
            g["status"] = "expired"
            self.once("gold_exit", "⏹ XAUUSD: not filled today – cancel both orders NOW")
        if g["status"] in ("long", "short"):
            leg, sg = g["legs"][g["status"]], 1 if g["status"] == "long" else -1
            now_pnl = ((price - leg["entry"]) * sg - COST["gold"]) * leg["upp"]
            if self.after(*minus10(self.ge)):
                self.once("gold_rem", f"⏰ Close XAUUSD in 10 min ({ch(self.day, *self.ge)} CH)\ncurrently about {usd(now_pnl)}")
            if self.after(*self.ge):
                g |= {"status": "closed", "pnl": now_pnl, "side": g["status"]}
                self.save()
                if "gold_exit" not in self.s["sent"]:
                    self.once("gold_exit", f"⏹ CLOSE XAUUSD NOW at about {fmt(price)}\n{self.result(now_pnl, 'gold')}")
        self.save()

    # ------------------------------------------------------------------ nasdaq
    def nas_plan(self, o, c, ratio):
        """o/c of the first QQQ 5-minute candle; levels in the traded instrument's points"""
        atr = nas_daily_atr(self.data, ratio)
        if not math.isfinite(atr) or abs(c - o) * ratio <= P["n_body"] * atr:
            return None
        side = 1 if c > o else -1
        entry = c * ratio
        r, t = P["n_sl"] * atr, P["n_tp"] * atr
        n, upp = size(r, "nas")
        return {"side": side, "entry": entry, "sl": entry - side * r, "tp": entry + side * t, "r": r, "t": t, "n": n, "upp": upp}

    def nas_text(self, L):
        w = "BUY" if L["side"] > 0 else "SELL"
        return (f"NASDAQ {w} at about {fmt(L['entry'], 0)}\nTP {fmt(L['tp'], 0)}  ·  SL {fmt(L['sl'], 0)}  ·  {QTY_WORD} {qty_txt(L['n'])}\n"
                f"(TP {'+' if L['side'] > 0 else '−'}{L['t']:.0f} / SL {'−' if L['side'] > 0 else '+'}{L['r']:.0f} points from your entry)\n"
                f"Profit at TP about {usd(L['t']*L['upp'])}  ·  Loss at SL about {usd(-L['r']*L['upp'])}")

    def nas_first_candle(self):
        """classic / balanced / hw entry: direction of the first 5-minute candle"""
        n = self.s["nas"]
        q = self.data.qqq()
        today = q[q.index.date == self.day]
        x = self.data.ndx()
        idx_today = x[x.index.date == self.day]
        if self.after(9, 33, 40) and not self.after(9, 35, 30) and not n:
            part, r = today.between_time("09:30", "09:33"), nas_ratio(self.data)
            px = idx_today.between_time("09:30", "09:33")
            if len(part) >= 3 and r:
                o, c = float(part["open"].iloc[0]), float(part["close"].iloc[-1])
                agree = len(px) < 3 or (c > o) == (float(px["close"].iloc[-1]) > float(px["open"].iloc[0]))
                L = self.nas_plan(o, c, r) if abs(c / o - 1) > 0.0005 and agree else None
                if L and L["n"]:
                    self.s["nas_pred"] = L["side"]
                    self.once("nas_pre", f"🔮 SOON (likely): {'🟢' if L['side'] > 0 else '🔴'} {self.nas_text(L)}\n"
                                         f"Confirmation at {ch(self.day, 9, 35)} CH")
        if self.after(9, 35, 5) and not n.get("status"):
            if self.after(9, 45):
                self.s["nas"] = {"status": "off"}
                self.once("nas_late", "⚠️ NASDAQ: bot started too late today – no NASDAQ trade")
                return
            first, r = today.between_time("09:30", "09:34"), nas_ratio(self.data)
            if len(first) < 4 or not r:
                if self.after(9, 40):
                    self.s["nas"] = {"status": "off"}
                    self.once("nas_none", f"⚪ NASDAQ {self.day:%d.%m.}: no price data (market closed?) – no trade")
                return
            o, c = float(first["open"].iloc[0]), float(first["close"].iloc[-1])
            fx = idx_today.between_time("09:30", "09:34")
            # QQQ and the Nasdaq-100 index must agree; they only disagree on near-flat candles, where the
            # direction is a coin flip (in the backtest those trades were worth ~0 R)
            agree = len(fx) < 4 or (c > o) == (float(fx["close"].iloc[-1]) > float(fx["open"].iloc[0]))
            L = self.nas_plan(o, c, r) if o != c and agree else None
            if not L or not L["n"]:
                self.s["nas"] = {"status": "off"}
                why = ("first candle unclear" if not agree or o == c else "first candle too weak") if not L else f"stop too wide for your risk {money(RISK)}"
                self.once("nas_none", f"⚪ NASDAQ {self.day:%d.%m.}: no trade today ({why})")
                return
            self.s["nas"] = L | {"status": "open", "checked": ny_time(self.day, 9, 35).isoformat(), "strategy": P["name"]}
            flip = "\n⚠️ Attention: opposite direction to the forecast!" if self.s.get("nas_pred") not in (None, L["side"]) else ""
            self.once("nas_signal", f"{'🟢' if L['side'] > 0 else '🔴'} <b>NOW:</b> {self.nas_text(L)}{flip}\n"
                                    f"Close by {ch(self.day, *self.ne)} CH at the latest"
                                    + (" (US market closes early today!)" if self.ne != (15, 59) else ""))

    def nas_momentum(self):
        """entry check every 15 minutes, at most one trade per day (rules: momentum_side)"""
        done = self.s.setdefault("checks", [])
        now = self.clock.now()
        if "vxn" not in self.s:
            v = self.data.vxn()
            if v is not None or self.after(9, 25):  # unavailable: trade normally
                self.s["vxn"] = v
            if v is not None and v > P["n_vxn_max"]:
                self.s["nas"] = {"status": "off"}
                self.once("nas_none", f"⚪ NASDAQ {self.day:%d.%m.}: no trade today (market too nervous: "
                                      f"volatility index VXN {v:.0f}, limit {P['n_vxn_max']:.0f})")
                return
        last = gm(*self.ne) - 60  # no new trade in the last hour (only matters on early-close days)
        d0 = ny_time(self.day - timedelta(days=1), 18, 0)
        for dec in (d for d in DECISIONS if d <= last and d not in done):
            t = ny_time(self.day, (dec // 60 - 6) % 24, dec % 60)
            if now < t - timedelta(minutes=2):
                return
            if now > t + MAX_ENTRY_DELAY:  # bot or data was down at that moment
                done.append(dec)
                self.s["missed"] = self.s.get("missed", 0) + 1
                self.save()
                continue
            grid, op, ratio = nas_grid(self.data, self.day)
            confirmed = now >= t + timedelta(seconds=3)
            if grid is None:
                if confirmed:
                    raise RuntimeError("no QQQ prices")
                return
            newest = self.data.qqq().index[-1]
            if confirmed and newest < t - timedelta(minutes=1 if now < t + timedelta(seconds=60) else 3):
                return  # the last minute is not published yet: look again in a few seconds
            atr, trend = nas_daily_atr(self.data, ratio), nas_trend(self.data)
            if not math.isfinite(atr) or atr <= 0:
                raise RuntimeError("no NASDAQ daily data")
            grid = grid.copy()
            grid[dec:] = np.nan
            side, why = momentum_side(grid, op, atr, trend, dec)
            word = "🟢 NASDAQ BUY" if side > 0 else "🔴 NASDAQ SELL"
            if not confirmed:
                if side:
                    self.once(f"nas_ready_{dec}", f"🔮 GET READY: possible {word} at {self.at(t)} CH ({why})\nWait for the confirmation.")
                return
            done.append(dec)
            self.save()
            if not side:
                if f"nas_ready_{dec}" in self.s["sent"]:
                    self.once(f"nas_cancel_{dec}", f"⚪ NASDAQ {self.at(t)} CH: not confirmed – no entry")
                continue
            entry, r, tp = float(grid[dec - 1]), P["n_sl"] * atr, P["n_tp"] * atr
            n, upp = size(r, "nas")
            if not n:
                self.s["nas"] = {"status": "off"}
                self.once("nas_none", f"⚪ NASDAQ {self.day:%d.%m.}: no trade today (stop too wide for your risk {money(RISK)})")
                return
            # the tracked entry is the open of the next full minute, like in the backtest
            L = {"side": side, "entry": entry, "sl": entry - side * r, "tp": entry + side * tp, "r": r, "t": tp, "n": n, "upp": upp}
            self.s["nas"] = L | {"status": "open", "checked": (max(t, now.replace(second=0, microsecond=0)) + timedelta(minutes=1)).isoformat(),
                                 "ratio": ratio, "fixed": False, "why": why, "strategy": P["name"]}
            self.once("nas_signal", f"{'🟢' if side > 0 else '🔴'} <b>NOW:</b> {self.nas_text(L)}\n"
                                    f"Reason: {why}\n"
                                    f"Enter by {self.at(t + MAX_ENTRY_DELAY)} CH, otherwise skip this trade.\n"
                                    f"Close by {ch(self.day, *self.ne)} CH at the latest", entry=True)
            return
        if now > d0 + timedelta(minutes=last + 3) and not self.s["nas"]:
            self.s["nas"] = {"status": "off"}
            k = self.s.get("missed", 0)
            self.once("nas_none", f"⚪ NASDAQ {self.day:%d.%m.}: no trade today (no strong move)"
                                  + (f"\n⚠️ {k} of {len(done)} checks missed (bot or data was down)" if k else ""))

    def nas(self):
        if not self.s["nas"].get("status"):
            self.nas_momentum() if MOMENTUM else self.nas_first_candle()
        n = self.s["nas"]
        if n.get("status") == "open":
            bars = nas_bars(self.data, n.get("ratio"))
            if bars is None or bars.empty:
                return
            price = float(bars["close"].iloc[-1])
            for t, b in bars[(bars.index >= datetime.fromisoformat(n["checked"])) & (bars.index < ny_time(self.day, *self.ne))].iterrows():
                s = n["side"]
                if n.get("fixed") is False:  # first full minute after the signal: your realistic fill
                    move = float(b["open"]) - n["entry"]
                    n |= {"entry": n["entry"] + move, "sl": n["sl"] + move, "tp": n["tp"] + move, "fixed": True}
                hit_sl = b["low"] <= n["sl"] if s > 0 else b["high"] >= n["sl"]
                hit_tp = b["high"] >= n["tp"] if s > 0 else b["low"] <= n["tp"]
                if hit_sl or hit_tp:
                    px = n["sl"] if hit_sl else n["tp"]
                    pnl = ((px - n["entry"]) * s - COST["nas"]) * n["upp"]
                    n |= {"status": "closed", "pnl": pnl}
                    self.save()
                    if "nas_exit" not in self.s["sent"]:
                        self.once("nas_exit", f"{'❌ NASDAQ SL' if hit_sl else '✅ NASDAQ TP'} at about {fmt(px, 0)} ({self.at(t)} CH){self.late(t)}\n{self.result(pnl, 'nas')}")
                    break
                n["checked"] = (t + timedelta(minutes=1)).isoformat()
            if n["status"] == "open":
                now_pnl = ((price - n["entry"]) * n["side"] - COST["nas"]) * n["upp"]
                if self.after(*minus10(self.ne)):
                    self.once("nas_rem", f"⏰ Close NASDAQ in 10 min ({ch(self.day, *self.ne)} CH) – market closes\ncurrently about {usd(now_pnl)}")
                if self.after(*self.ne):
                    n |= {"status": "closed", "pnl": now_pnl}
                    self.save()
                    if "nas_exit" not in self.s["sent"]:
                        self.once("nas_exit", f"⏹ CLOSE NASDAQ NOW at about {fmt(price, 0)}\n{self.result(now_pnl, 'nas')}")
        self.save()

    # ------------------------------------------------------------------ summary
    def summary(self):
        if not self.after(16, 0) or "summary" in self.s["sent"]:
            return
        g, n = self.s["gold"].get("pnl"), self.s["nas"].get("pnl")
        res = [x for x in (g, n) if x is not None]
        lines = [f"📊 DAILY SUMMARY {self.day:%d.%m.} · bot {VERSION}"]
        for m, label in (("gold", "XAUUSD"), ("nas", "NASDAQ")):
            if self.s[m].get("status") == "unknown":
                lines.append(f"{label}: result unknown (no price data) – check your platform")
        if g is not None:
            lines.append(f"XAUUSD: {usd(g)}")
        if n is not None:
            lines.append(f"NASDAQ: {usd(n)}")
        lines.append(f"Today: <b>{usd(sum(res))}</b>" if res else "No trades today")
        if FTMO:
            lines += [LINE, self.acct.block(self.day)]
            lines += self.acct.end_of_day(self.day)
            lines += [LINE, self.acct.alltime()]
        else:
            tot_path = self.dir / "total.json"
            tot = json.loads(tot_path.read_text()) if tot_path.exists() else {"pnl": 0.0, "wins": 0, "trades": 0}
            tot = {"pnl": tot["pnl"] + sum(res), "wins": tot.get("wins", 0) + sum(1 for x in res if x > 0),
                   "trades": tot.get("trades", 0) + len(res)}
            tot_path.write_text(json.dumps(tot))
            lines += [LINE, f"Since start: {usd(tot['pnl'])} · Wins {tot['wins']}/{tot['trades']}"]
        self.once("summary", "\n".join(lines))

    def tick(self):
        if self.day.weekday() >= 5:
            return
        self.flush()
        if gold_closed(self.day):
            self.once("closed", f"🎄 {self.day:%d.%m.}: markets closed (holiday) – no signals today")
            return
        self.gold_setup()
        self.gold_watch()
        if us_closed(self.day):
            if self.after(9, 30):
                self.s["nas"] = self.s["nas"] or {"status": "off"}
                self.once("nas_none", f"⚪ NASDAQ {self.day:%d.%m.}: US market closed (holiday) – no trade")
        else:
            self.nas()
        self.summary()


def catch_up(today, send, state_dir=None, make_data=None):
    """finish earlier days that ended without a daily summary (bot was down at the close): results,
    payouts, phase changes and new accounts are booked before the new day starts"""
    folder = state_dir or STATE_DIR
    for f in sorted(folder.glob("20*.json")):
        day = date.fromisoformat(f.stem)
        s = json.loads(f.read_text())
        if not today - timedelta(days=6) <= day < today or gold_closed(day) or day.weekday() >= 5:
            continue
        if "summary" in s["sent"] and not s.get("outbox"):
            continue
        clock = Clock(ny_time(day, 16, 1))
        bot = Bot(None, clock, send, day, folder)
        try:
            if "summary" not in s["sent"]:
                gold = s["gold"].get("status") in ("pending", "long", "short")
                bot.data = make_data(clock, day) if make_data else ReplayData(clock, day, gold=gold)
                bot.tick()
        except Exception:
            traceback.print_exc()
        for m in ("gold", "nas"):
            if bot.s[m].get("status") in ("pending", "long", "short", "open"):
                bot.s[m]["status"] = "unknown"
        bot.summary()
        bot.flush()
        bot.save()


# ===================================================================================== runtime
class Clock:
    def __init__(self, fixed=None):
        self.t = fixed

    def now(self):
        return self.t or datetime.now(tz=NY)


def tg_reason(r):
    """Telegram's own explanation of a refused message (contains no secrets)"""
    try:
        return str(r.json().get("description", ""))[:200]
    except Exception:
        return ""


_MOVED = {}  # old chat id -> new chat id (Telegram changes the id when a group becomes a supergroup)


def tg_post(token, data, timeout=20):
    """sendMessage that follows a group's move to a supergroup"""
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    chat = str(data["chat_id"])
    r = requests.post(url, data={**data, "chat_id": _MOVED.get(chat, chat)}, timeout=timeout)
    if not r.ok and chat not in _MOVED:
        try:
            new = r.json().get("parameters", {}).get("migrate_to_chat_id")
        except Exception:
            new = None
        if isinstance(new, int):
            _MOVED[chat] = str(new)
            print("telegram: the group became a supergroup - using its new chat id (update the secret TELEGRAM_CHAT_ID)")
            r = requests.post(url, data={**data, "chat_id": str(new)}, timeout=timeout)
    return r


def telegram(text):
    """True = delivered (or no Telegram configured), False = try again later"""
    tok, chat = os.getenv("TELEGRAM_BOT_TOKEN"), os.getenv("TELEGRAM_CHAT_ID")
    print(f"[{datetime.now(tz=NY):%H:%M:%S} NY] {text}\n")
    if not tok or not chat:
        return True
    data = {"chat_id": chat, "text": text, "parse_mode": "HTML"}
    for attempt in range(3):
        try:
            r = tg_post(tok, data)
            if r.ok:
                return True
            print("telegram HTTP", r.status_code, tg_reason(r))
            if r.status_code == 400:  # formatting refused: send it as plain text
                data.pop("parse_mode", None)
        except Exception as exc:
            print("telegram error", type(exc).__name__)  # the exception text would contain the token
        if attempt < 2:
            time.sleep(2)
    return False


def load_local_gold():
    """exact XAUUSD 1-minute data from TradingLab (only on the PC, optional)"""
    p = Path(env("REPLAY_XAU_FILE", str(Path(__file__).parent.parent / "data" / "xauusd_m1_raw.csv")))
    if not p.exists():
        return None
    df = pd.read_csv(p)
    df.index = pd.DatetimeIndex(pd.to_datetime(df["time"], utc=True)).tz_convert(NY)
    df = df.rename(columns={"o": "open", "h": "high", "l": "low", "c": "close"})[["open", "high", "low", "close"]] / 1000
    return df[~df.index.duplicated()]


def run_replay(first, last):
    tmp = Path(os.getenv("TEMP", "/tmp")) / f"replay_{first}_{last}"
    if tmp.exists():
        for f in tmp.glob("*.json"):
            f.unlink()
    gold = load_local_gold() if FTMO else None
    print(f"replay {first} -> {last} | broker {BROKER} | strategy {P['name']} | risk {money(RISK)} | "
          f"gold source {'local spot file' if gold is not None else 'PAXG (approx.)'}\n")
    day = first
    while day <= last:
        if day.weekday() < 5:
            clock = Clock(ny_time(day, 0, 45))
            data = ReplayData(clock, day, gold, gold=GOLD_ON)
            out = []
            bot = Bot(data, clock, lambda m: out.append(f"[{clock.now().astimezone(CH):%a %d.%m. %H:%M} CH]\n{m}\n"), day, tmp)
            while clock.now() < ny_time(day, 16, 5):
                bot.tick()
                clock.t = clock.now() + timedelta(minutes=1)
            print("\n".join(out))
        day += timedelta(days=1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--replay", required=True)
    ap.add_argument("--to")
    a = ap.parse_args()
    d1 = date.fromisoformat(a.replay)
    run_replay(d1, date.fromisoformat(a.to) if a.to else d1)
