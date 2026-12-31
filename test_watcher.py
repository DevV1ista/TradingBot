"""No network: strategy rules, message delivery, account booking, calendar, catch-up."""
import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np
import pandas as pd

import self_runner
import watcher as W

DAY = date(2026, 12, 15)


class FakeData(W.LiveData):
    """a NASDAQ day on the 18:00 grid: flat until `start`, then `slope` points per minute until `stop`"""

    def __init__(self, clock, day=DAY, start=(8, 30), stop=(12, 0), slope=2.0, after=0.0):
        super().__init__(clock)
        t0 = W.ny_time(day - timedelta(days=1), 18, 0)
        ix = pd.DatetimeIndex([t0 + timedelta(minutes=k) for k in range(1380)])
        k = np.arange(1380)
        a, b = W.gm(*start), W.gm(*stop)
        c = 27000 + slope * np.clip(k - a, 0, b - a) + after * np.clip(k - b, 0, None)
        o = np.r_[c[0], c[:-1]]
        self.a = pd.DataFrame({"open": o, "high": np.maximum(o, c), "low": np.minimum(o, c), "close": c}, index=ix)
        self.day = day
        dd = pd.bdate_range(end=day - timedelta(days=1), periods=60)
        self.dd = pd.DataFrame({"open": 27000.0, "high": 27250.0, "low": 26750.0, "close": 27000.0}, index=dd)

    vix = 20.0

    def vxn(self):
        return self.vix

    def qqq(self):
        return self.done(self.a[self.a.index >= W.ny_time(self.day, 4, 0)] / 40)

    def ndx(self):
        return self.done(self.a[self.a.index >= W.ny_time(self.day, 9, 30)])

    def nq(self):
        return self.a[self.a.index <= self.clock.now() - timedelta(minutes=11)] + 50

    def qqq_daily(self):
        return self.dd / 40

    def ndx_daily(self):
        return self.dd


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.msgs = []

    def tearDown(self):
        self.tmp.cleanup()

    def send(self, text):
        self.msgs.append(text)
        return True

    def bot(self, hh, mm, ss=10, send=None, **kw):
        clock = W.Clock(W.ny_time(DAY, hh, mm, ss))
        return W.Bot(FakeData(clock, **kw), clock, send or self.send, DAY, self.dir)

    def play(self, bot, until):
        while bot.clock.t < W.ny_time(DAY, *until):
            bot.tick()
            bot.clock.t += timedelta(minutes=1)


class Strategy(Base):
    def test_signal_target_and_summary(self):
        bot = self.bot(9, 27)
        self.play(bot, (16, 2))
        text = "\n".join(self.msgs)
        self.assertIn("GET READY", self.msgs[0])
        self.assertIn("NASDAQ BUY", text)
        self.assertIn("✅ NASDAQ TP", text)
        self.assertIn("DAILY SUMMARY", self.msgs[-1])
        n = bot.s["nas"]
        self.assertAlmostEqual(n["r"], 125)  # 0.25 x ATR 500
        self.assertAlmostEqual(n["t"], 150)  # 0.30 x ATR 500
        self.assertAlmostEqual(n["pnl"], (150 - W.COST["nas"]) * n["upp"])
        self.assertEqual(sum("<b>NOW:</b>" in m for m in self.msgs), 1)  # one trade per day
        rows = (self.dir / "trades.csv").read_text().splitlines()
        self.assertEqual(len(rows), 2)
        self.assertIn(",nas,Momentum,long,", rows[1])
        log = (self.dir / "logs" / "2026-12.log").read_text()
        self.assertIn("NOW: NASDAQ BUY", log)
        self.assertNotIn("<b>", log)
        self.assertEqual(len(log.splitlines()), len(self.msgs))

    def test_stop_loss(self):
        bot = self.bot(9, 27, start=(8, 30), stop=(9, 31), slope=2.0, after=-3.0)
        self.play(bot, (16, 2))
        self.assertTrue(any("❌ NASDAQ SL" in m for m in self.msgs))
        self.assertLess(bot.s["nas"]["pnl"], 0)

    def test_quiet_day_has_no_trade(self):
        bot = self.bot(9, 27, slope=0.0)
        self.play(bot, (16, 2))
        self.assertTrue(any("no trade today (no strong move)" in m for m in self.msgs))
        self.assertFalse(any("NOW:" in m for m in self.msgs))

    def test_no_trade_when_the_volatility_index_is_high(self):
        bot = self.bot(9, 27)
        bot.data.vix = 34.0
        self.play(bot, (16, 2))
        self.assertTrue(any("too nervous" in m for m in self.msgs))
        self.assertFalse(any("NOW:" in m for m in self.msgs))

    def test_missing_volatility_index_does_not_block_trading(self):
        bot = self.bot(9, 27)
        bot.data.vix = None
        self.play(bot, (10, 0))
        self.assertTrue(any("NOW:" in m for m in self.msgs))

    def test_late_start_never_sends_an_old_entry(self):
        bot = self.bot(14, 49)
        self.play(bot, (16, 2))
        self.assertFalse(any("NOW:" in m for m in self.msgs))
        self.assertTrue(any("checks missed" in m for m in self.msgs))

    def test_rule_reads_no_future_prices(self):
        rng = np.random.default_rng(3)
        for dec in W.DECISIONS:
            c = 27000 + np.cumsum(rng.normal(0, 9, 1440))
            a = W.momentum_side(c, c[930], 300, 1, dec)
            c2 = c.copy()
            c2[dec:] = 1
            self.assertEqual(a, W.momentum_side(c2, c[930], 300, 1, dec))

    def test_missing_prices_raise_so_the_outage_warning_works(self):
        bot = self.bot(9, 45)
        bot.data.qqq = lambda: pd.DataFrame(columns=["open", "high", "low", "close"], index=pd.DatetimeIndex([], tz=W.NY))
        with self.assertRaises(RuntimeError):
            bot.tick()


class Delivery(Base):
    def test_telegram_outage_keeps_and_later_delivers_messages(self):
        up = [False]
        bot = self.bot(12, 0, send=lambda t: up[0] and self.send(t))
        bot.once("x", "hello")
        bot.once("y", "NASDAQ BUY", entry=True)
        self.assertEqual(self.msgs, [])
        again = W.Bot(bot.data, bot.clock, bot.send_fn, DAY, self.dir)  # restart of the bot
        up[0] = True
        bot.clock.t += timedelta(minutes=5)
        again.flush()
        self.assertEqual(len(self.msgs), 2)
        self.assertNotIn("DO NOT ENTER", self.msgs[0])
        self.assertIn("DO NOT ENTER", self.msgs[1])
        again.flush()
        self.assertEqual(len(self.msgs), 2)

    @patch("watcher.time.sleep")
    @patch("watcher.requests.post")
    def test_telegram_reports_failure_and_falls_back_to_plain_text(self, post, sleep):
        env = {"TELEGRAM_BOT_TOKEN": "fake", "TELEGRAM_CHAT_ID": "1"}
        with patch.dict("os.environ", env):
            post.return_value = MagicMock(ok=False, status_code=500)
            self.assertIs(W.telegram("x"), False)
            post.side_effect = [MagicMock(ok=False, status_code=400), MagicMock(ok=True)]
            self.assertIs(W.telegram("x"), True)
            self.assertNotIn("parse_mode", post.call_args.kwargs["data"])


    @patch("watcher.requests.post")
    def test_follows_a_group_that_became_a_supergroup(self, post):
        moved = MagicMock(ok=False, status_code=400)
        moved.json.return_value = {"ok": False, "description": "group chat was upgraded to a supergroup chat",
                                   "parameters": {"migrate_to_chat_id": -1001234}}
        post.side_effect = [moved, MagicMock(ok=True), MagicMock(ok=True)]
        W._MOVED.clear()
        with patch.dict("os.environ", {"TELEGRAM_BOT_TOKEN": "fake", "TELEGRAM_CHAT_ID": "-55"}):
            self.assertIs(W.telegram("a"), True)
            self.assertIs(W.telegram("b"), True)
        self.assertEqual([c.kwargs["data"]["chat_id"] for c in post.call_args_list], ["-55", "-1001234", "-1001234"])
        W._MOVED.clear()


class AccountTests(Base):
    def test_trade_is_booked_once(self):
        a = W.Account(self.dir / "account.json")
        a.apply(DAY, 400, "nas")
        a.apply(DAY, 400, "nas")
        self.assertEqual(W.Account(self.dir / "account.json").a["bal"], W.ACCOUNT_SIZE + 400)
        self.assertEqual(a.a["all"]["trades"], 1)

    def test_existing_account_file_still_works(self):
        a = W.Account(self.dir / "account.json")
        a.ensure(DAY)
        for k in ("booked", "strategies"):
            del a.a[k]
        a.save()
        b = W.Account(self.dir / "account.json")
        b.apply(DAY, -100, "nas")
        self.assertIn("All strategies: 1 trades", b.alltime())

    def test_missed_close_is_caught_up_once(self):
        bot = self.bot(9, 27)
        self.play(bot, (9, 34))  # trade is open, then the bot dies
        self.assertEqual(bot.s["nas"]["status"], "open")
        make = lambda clock, day: FakeData(clock, day)
        for _ in range(2):
            W.catch_up(DAY + timedelta(days=1), self.send, self.dir, make)
        s = json.loads((self.dir / f"{DAY}.json").read_text())
        self.assertEqual(s["nas"]["status"], "closed")
        self.assertEqual(sum("DAILY SUMMARY" in m for m in self.msgs), 1)
        a = json.loads((self.dir / "account.json").read_text())
        self.assertEqual((a["all"]["trades"], a["all"]["days"]), (1, 1))

    def test_catch_up_without_data_marks_the_result_unknown(self):
        bot = self.bot(9, 27)
        self.play(bot, (9, 34))
        W.catch_up(DAY + timedelta(days=1), self.send, self.dir, MagicMock(side_effect=RuntimeError("no data")))
        self.assertIn("result unknown", self.msgs[-1])

    def test_lost_account_restarts_even_if_the_close_was_missed(self):
        bot = self.bot(12, 0)
        bot.s["nas"] = {"status": "closed", "pnl": -11000}
        bot.save()
        bot.acct.apply(DAY, -11000, "nas")
        W.catch_up(DAY + timedelta(days=1), self.send, self.dir, lambda c, d: FakeData(c, d))
        a = json.loads((self.dir / "account.json").read_text())
        self.assertEqual((a["num"], a["status"], a["bal"]), (2, "active", W.ACCOUNT_SIZE))


class Calendar(unittest.TestCase):
    def test_matches_the_published_nyse_calendar(self):
        iso = lambda ds: {d.isoformat() for d in ds}
        closed, early, gold = W.calendar(2027)
        self.assertEqual(iso(closed), {"2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26", "2027-05-31",
                                       "2027-06-18", "2027-07-05", "2027-09-06", "2027-11-25", "2027-12-24"})
        self.assertEqual(iso(early), {"2027-11-26"})
        self.assertEqual(iso(gold), {"2027-01-01", "2027-03-26", "2027-12-24"})
        self.assertEqual(iso(W.calendar(2026)[1]), {"2026-11-27", "2026-12-24"})
        self.assertTrue(W.us_closed(date(2026, 11, 26)) and W.us_closed(date(2026, 12, 25)))
        self.assertNotIn("2027-12-31", iso(W.calendar(2028)[0]))
        self.assertTrue(W.us_closed(date(2028, 4, 14)) and W.us_early(date(2028, 7, 3)))


class Runner(unittest.TestCase):
    def test_fast_polling_only_around_decisions(self):
        bot = MagicMock(s={"nas": {}})
        at = lambda h, m: self_runner.poll_seconds(W.ny_time(DAY, h, m, 0), bot)
        self.assertEqual([at(9, 28), at(9, 45), at(9, 47), at(9, 50), at(15, 0)], [5, 5, 5, 30, 30])
        bot.s["nas"] = {"status": "open"}
        self.assertEqual(at(9, 45), 30)

    def test_night_is_skipped_when_gold_is_off(self):
        t = W.ny_time(DAY, 3, 0)
        self.assertIsNone(self_runner.segment_at(t, gold=False))
        self.assertEqual(self_runner.segment_at(t, gold=True), 1)
        self.assertEqual(self_runner.segment_at(W.ny_time(DAY, 9, 30), gold=False), 2)


if __name__ == "__main__":
    unittest.main()
