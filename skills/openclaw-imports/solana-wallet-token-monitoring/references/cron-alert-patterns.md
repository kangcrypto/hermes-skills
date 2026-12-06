# Cron Alert Patterns for Token Monitoring

The "set up an alert that fires every N hours" pattern. Three shapes
that cover most of Boss's use cases.

## Pattern A — Single token, hourly price alert

**Use when:** Boss holds a token, wants price + 1h/24h delta on Telegram
every hour, with a 🚨 trigger when 1h drop exceeds threshold.

**Files:**
- Script: `scripts/sol_token_alert.py` (or copy the 2026-06-11
  `patcha_hourly.py` at `/root/.hermes/scripts/`)
- State: `/tmp/sol_token_alert_state.json` (last price)
- Log: `/tmp/sol_token_alert.log`

**Cron job (use cronjob tool):**

```
name:    <TOKEN> Hourly Price Alert
schedule: every 1h
prompt:  Run `python3 /root/.hermes/scripts/sol_token_alert.py MINT=<mint>`.
         Take stdout verbatim and deliver to current chat. No commentary.
deliver: origin
```

**Key principle:** the LLM is just a courier — it runs the script and
forwards stdout. The script is the source of truth. This keeps cron
jobs cheap and deterministic (no LLM hallucination in alert content).

## Pattern B — Daily portfolio snapshot

**Use when:** Boss wants a daily summary of wallet value + top holdings.

**Script shape:**

```python
# scripts/wallet_daily.py
import json, os, urllib.request
from datetime import datetime

PUBKEY = os.environ["WALLET_PUBKEY"]
API_KEY=os.env...
# fetch + parse (see helius-quirks.md for the strict=False pattern)
# ... compute total_usd, sort by usd desc
# print top 5 holdings + total
```

**Cron job:**

```
schedule: "0 8 * * *"   (08:00 WIB daily)
```

## Pattern C — Threshold-triggered alert (e.g. "hype 50")

**Use when:** Boss wants an alert ONLY when price/MC drops to a
specific zone, not every hour. Two sub-shapes:

### C1. Inside the polling job
Add a threshold check to Pattern A's script:

```python
PEAK_PRICE = 0.00002047  # update after each cycle or compute from state
if price < PEAK_PRICE * 0.5:
    msg = f"🎯 {LABEL} hit 50% of peak!\n" + msg
```

### C2. Separate watcher job (no spam)

For less spammy alerts, make a separate cron that runs every 15 min
and ONLY prints when threshold crosses:

```python
if price < threshold and (prev is None or prev["price"] >= threshold):
    print(f"🎯 Crossed below {threshold}!")
    # else: print nothing → cron no_agent silent
```

Then cron job uses `no_agent=True` so the script's empty stdout means
SILENT (per the cronjob spec). No Telegram noise.

## Pitfalls across all patterns

1. **Stale state file.** If you change the script logic but the state
   file shape stays the same, fine. If you change the state shape,
   delete the old file or wrap in `try/except`.

2. **Timezone.** Boss lives in WIB (UTC+7). Format all timestamps with
   the WIB suffix (`%H:%M WIB`), never UTC.

3. **Cron drift.** `every 1h` is approximate, not 60min exact. Boss
   shouldn't rely on it for second-level timing.

4. **API key in scripts.** `HELIUS_API_KEY` lives in
   `/root/meridian/.env`. Either source it from there (`source .env`),
   or hardcode if you trust the gitignore covers `/root/.hermes/scripts/`.
   Don't put keys in agent-writeable locations like the workspace.

5. **One-token-per-script is fine for 1-2 alerts, but if Boss wants to
   monitor 5+ tokens, build ONE script that takes a list of mints and
   prints N formatted blocks. One cron job. Less noise, one LLM call
   per tick instead of N.**

6. **State files per-mint when multi-token.** If you keep
   `/tmp/sol_token_alert_state.json` as a single file and the script
   gets called with different MINTs (e.g. one cron job that loops
   over a list), the second token's price becomes "previous" for the
   third — useless delta. Use `STATE = f"/tmp/sol_token_{MINT[:8]}_state.json"`
   when fanning out.

7. **Changing cadence mid-session is cheap.** Boss often says
   "per jam" then later "jadi 4 jam aja". Just call
   `cronjob(action="update", schedule="every 4h", job_id=...)` —
   no need to delete and recreate. Next tick is rescheduled
   immediately.

8. **Renaming cron job when scope changes.** The cron job's `name`
   field is just a label, but Boss will see it in `cronjob list`
   output. When the token or cadence changes, update the name too
   (e.g. "HYPE Hourly Price Alert" → "HYPE 4H Price Alert") so
   future-you doesn't get confused about which job is which.

## Verifying a cron job fired

```bash
cronjob list   # shows next_run_at, last_run_at, last_status
```

If `last_status` is `error`, check:
- Script path is absolute
- Script is executable (`chmod +x`)
- Python3 in cron PATH is the same as in terminal (uv vs system)

## Stopping a cron job

`cronjob action="remove" job_id=<id>`. Find the id with `list` first —
never guess. The PATCHA job from 2026-06-11 was `d61d8e714848`.
