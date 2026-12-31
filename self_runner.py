"""GitHub Actions supervisor: time-limited runs that hand over to the next run.
Data outages and Telegram hiccups only warn; they never stop the chain (2026-11-20).

No cron, daemon, external scheduler or machine outside GitHub required.
The trading rules live in watcher.Bot.
"""
import argparse
import json
import os
import subprocess
import time
import traceback
from datetime import datetime

import requests

import watcher
from watcher import Bot, CH, Clock, LiveData, NY, SEGMENTS, catch_up, telegram

MAX_CONSECUTIVE_ERRORS = 10
CHECKPOINT_SECONDS = 300
IDLE_CHECKPOINT_SECONDS = 1800  # nothing important changed: fewer commits
POLL_SECONDS = 30
FAST_POLL_SECONDS = 5


def segment_at(now, gold=None):
    """Return the active NY trading segment (1-3), or None outside trading hours."""
    gold = watcher.GOLD_ON if gold is None else gold
    now = now.astimezone(NY)
    if now.weekday() >= 5:
        return None
    hm = (now.hour, now.minute)
    if not gold and hm < (9, 0):  # NASDAQ only: nothing to do at night
        return None
    for number, (start, end) in SEGMENTS.items():
        if start <= hm < end:
            return number
    return None


def poll_seconds(now, bot):
    """check every 5 s around an entry decision (a late entry costs the edge), otherwise every 30 s"""
    if bot is None or not watcher.MOMENTUM or bot.s["nas"].get("status"):
        return POLL_SECONDS
    minute = now.hour * 60 + now.minute + now.second / 60
    near = (minute + 2.6) % 15 < 5.6  # from 2.6 min before to 3 min after a quarter hour
    return FAST_POLL_SECONDS if 9 * 60 + 27 <= minute <= 14 * 60 + 48 and near else POLL_SECONDS


def fingerprint(bot):
    """what must reach GitHub soon: sent and waiting messages and trade status (not the scan position)"""
    s = bot.s
    return json.dumps([s["sent"], s.get("outbox"), s.get("checks"), s.get("missed"), s["gold"].get("status"), s["nas"].get("status")])


def telegram_status(message):
    """System status must fail loudly rather than silently ignoring Telegram errors."""
    token, chat_id = os.getenv("TELEGRAM_BOT_TOKEN"), os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        raise RuntimeError("Missing Telegram secrets")
    for attempt in range(3):
        try:
            r = requests.post(
                f"https://api.telegram.org/bot{token}/sendMessage",
                data={"chat_id": chat_id, "text": message},
                timeout=15,
            )
            if r.ok:
                print("Telegram status delivered", flush=True)
                return
            print(f"Telegram returned HTTP {r.status_code}: {watcher.tg_reason(r)}", flush=True)
        except requests.RequestException as exc:
            print(f"Telegram transport error: {type(exc).__name__}", flush=True)
        if attempt < 2:
            time.sleep(2)
    raise RuntimeError("Could not deliver Telegram status")


def notify(message):
    """status messages must never stop the trading chain (Telegram can be briefly unreachable)"""
    watcher.log_line(watcher.STATE_DIR, message)
    try:
        telegram_status(message)
    except Exception as exc:
        print(f"Status message not delivered: {exc}", flush=True)


def checkpoint():
    """Persist trading state before handing off; never continue if persistence fails."""
    subprocess.run(["git", "add", "--", "state"], check=True)
    staged = subprocess.run(["git", "diff", "--cached", "--quiet"], check=False)
    if staged.returncode == 0:
        return
    if staged.returncode != 1:
        raise RuntimeError("git diff failed")
    subprocess.run(["git", "commit", "-m", f"state {datetime.now(tz=NY):%Y-%m-%d_%H%M%S}"], check=True)
    for attempt in range(6):  # ~1 minute of retries before giving up
        pull = subprocess.run(["git", "pull", "--rebase", "--quiet"], check=False)
        if pull.returncode == 0:
            push = subprocess.run(["git", "push", "--quiet"], check=False)
            if push.returncode == 0:
                print("Checkpoint pushed", flush=True)
                return
        if attempt < 5:
            time.sleep(10)
    raise RuntimeError("Could not persist state to GitHub; chain stopped to avoid duplicate signals")


def run_service(seconds, initial=False):
    if not 1 <= seconds <= 18000:
        raise ValueError("Run window must be 1..18000 seconds")
    start = time.monotonic()
    deadline = start + seconds
    clock = Clock()
    bot = None
    key = None
    errors = 0
    next_checkpoint = start + CHECKPOINT_SECONDS
    next_idle_checkpoint = start + IDLE_CHECKPOINT_SECONDS
    saved = None  # fingerprint of the last state on GitHub

    warned = False  # data-outage warning already sent
    if initial:
        now_ch = datetime.now(tz=CH)
        market = "trading hours" if segment_at(now_ch) else "waiting for trading hours"
        notify(f"Trading bot {watcher.VERSION} started ({now_ch:%d.%m.%Y %H:%M} CH). Status: {market}. Strategy: {watcher.P['name']}. Auto-restart active.")
    try:
        while time.monotonic() < deadline:
            now = datetime.now(tz=NY)
            segment = segment_at(now)
            new_key = (now.date(), segment) if segment is not None else None

            if new_key != key:
                if bot is not None:
                    bot.save()
                bot = None
                key = new_key
                errors = 0
                if key is not None:
                    try:
                        catch_up(now.date(), telegram)
                    except Exception:
                        traceback.print_exc()
                    bot = Bot(LiveData(clock), clock, telegram, now.date())
                    if "bot_online" not in bot.s["sent"]:
                        notify(f"Trading bot {watcher.VERSION} is watching {now:%d.%m.%Y}. Strategy: {watcher.P['name']} ({'NASDAQ + XAUUSD' if watcher.GOLD_ON else 'NASDAQ only'}).")
                        bot.s["sent"].append("bot_online")
                        bot.save()
                    print(f"Monitoring NY day {now.date()} / segment {segment}", flush=True)
                else:
                    print(f"Outside NY trading segments: {now:%Y-%m-%d %H:%M}", flush=True)

            if bot is not None:
                try:
                    bot.tick()
                    if warned:
                        notify("✅ Trading bot: price data is back – monitoring continues normally.")
                    errors, warned = 0, False
                except Exception:
                    errors += 1
                    traceback.print_exc()
                    # a data outage (Yahoo / Coinbase / Swissquote) must not stop the chain: warn once,
                    # keep checking; the watcher catches up on missed minutes when data returns
                    if errors >= MAX_CONSECUTIVE_ERRORS and not warned:
                        notify("⚠️ Trading bot: price data unavailable – alerts may be missing. "
                               "The bot keeps trying. Please watch open positions yourself.")
                        warned = True

            tick_time = time.monotonic()
            changed = bot is not None and fingerprint(bot) != saved
            if tick_time >= next_idle_checkpoint or (changed and tick_time >= next_checkpoint):
                if bot is not None:
                    bot.save()
                try:
                    checkpoint()
                    saved = fingerprint(bot) if bot is not None else None
                except Exception:  # GitHub hiccup: try again at the next checkpoint / at the end of the run
                    traceback.print_exc()
                next_checkpoint = time.monotonic() + CHECKPOINT_SECONDS
                next_idle_checkpoint = time.monotonic() + IDLE_CHECKPOINT_SECONDS

            remaining = deadline - time.monotonic()
            if remaining > 0:
                time.sleep(min(poll_seconds(now, bot), remaining))
    finally:
        if bot is not None:
            bot.save()
        checkpoint()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seconds", type=int, default=14400)
    parser.add_argument("--initial", action="store_true")
    parser.add_argument("--ping", action="store_true", help="send a Telegram test message and exit")
    args = parser.parse_args()
    if args.ping:
        telegram_status(f"✅ Signal bot connected · {watcher.BROKER.upper()} · strategy {watcher.P['name']} · "
                        f"risk {watcher.money(watcher.RISK)} per trade.")
        raise SystemExit(0)
    run_service(args.seconds, args.initial)
