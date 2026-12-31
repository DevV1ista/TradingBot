# Start once, keeps running

**Start:** Actions → trading signals → Run workflow → `job = start`. Your PC does not need to run.
**Stop:** cancel the running `trading signals` run (and the next one if it is already queued). Nothing restarts it.

Each run lasts four hours, stores `state/` and starts the next run. It idles outside trading hours and at weekends.

## What happens when something fails
| Problem | Reaction |
|---|---|
| Telegram unreachable | messages wait in `state/` and are sent later. Old entries are marked DO NOT ENTER |
| Price source down | one warning, retries, all-clear message; missed entries are never sent late |
| Bot down at the close | the next start finishes the old day: results, payouts, new account |
| Run fails | `trading failure alert` restarts it, at most 3 times per hour |
| Chain dies silently | `bot watchdog` restarts it (GitHub schedule, may be late) |

Other jobs: `ping` = Telegram test, `replay` + day = simulate a past day, `watchdog` = manual check.

## Limits
- GitHub schedules did not fire in a 45-minute test on 20 Nov 2026. If `bot watchdog` never appears under Actions,
  call `job=watchdog` from an external service such as cron-job.org with a fine-grained token (Actions: read and write).
- A permanently running bot may violate the GitHub Actions terms, and GitHub can restrict the account. A small
  server of your own avoids this.
