# Cron anti-spam refactor — 2026-12-06 (FLOP faucet grabber)

Session transcript for Part 3 of `hermes-runtime-ops`.

## The request (verbatim, Bahasa Indonesia)

> "cron nya gausah tiap jam reminder ganti aja langsung ke jam cooldown nya
> jadi ga spam"

Meaning: the FLOP faucet grabber cron ran **every 30 minutes** and delivered a
"no grant (queue busy, cooldown until …)" message **every single run** — 10
identical messages in one day. Boss wanted it retimed to the moment that
actually matters (the IP-cooldown expiry) with no spam.

## Diagnosis before changing anything

| Item | Before | After |
|:--|:--|:--|
| Cron `fdb41363d96e` "FLOP faucet grabber" | `every 30m`, always delivered a status line | `5 13 * * *` (once daily, 13:05 WIB) + must answer exactly `[SILENT]` when nothing changed |
| Cron `573ef1f78cd2` "FLOP grant watchdog" (new) | — | `every 10m`, **no_agent**, script `flop_grant_watchdog.sh`. Empty stdout = zero delivery. Only announces a NEW grant. |

## Why 13:05 WIB (deriving the meaningful moment)

The cooldown is an egress-IP-scoped 86400s window. Its expiry was read off the
**live** faucet answer `ip_cooldown retry in N min` in `watch/rot-detached.log`:

| read at | retry in | → expiry (WIB) |
|:--|--:|:--|
| 09:27:51 | 216 min | 13:03:51 |
| 09:34:03 | 209 min | 13:03:03 |
| 09:39:57 | 203 min | 13:02:57 |
| 09:43:17 | 200 min | 13:03:17 |
| 09:45:18 | 198 min | 13:03:18 |

All converge on **~13:03 WIB** → schedule at **13:05** (2 minutes later).

**Lesson: derive the "meaningful moment" from the system's own live answer, not
from a guess.** Averaging several independent readings gives confidence the
value isn't a transient.

## The watchdog script

```bash
#!/usr/bin/env bash
set -uo pipefail
W=/root/flop-agent/work/watch
GRANTS="$W/GRANTS.log"
ROTLOG="$W/rot-detached.log"
STATE=/root/.hermes/cron/flop_watchdog_state.txt
SENTINEL="(none)"

[ -f "$GRANTS" ] || exit 0
LAST="$(grep -v '^[[:space:]]*$' "$GRANTS" | tail -1)"
[ -n "$LAST" ] || exit 0

mkdir -p "$(dirname "$STATE")" 2>/dev/null || true
PREV="$(cat "$STATE" 2>/dev/null || printf '%s' "$SENTINEL")"
[ "$LAST" = "$PREV" ] && exit 0          # unchanged -> silent
printf '%s\n' "$LAST" > "$STATE"          # announce once, then remember

RAW=""
[ -f "$ROTLOG" ] && RAW="$(grep -F 'GRANTED' "$ROTLOG" | tail -1 | cut -c1-300)"
TS="$(TZ=Asia/Jakarta date '+%Y-%m-%d %H:%M:%S WIB')"
echo "🎉 FLOP GRANT LANDED! $LAST — dicatat $TS"
[ -n "$RAW" ] && echo "   faucet: $RAW"
exit 0
```

**Two bugs I wrote and fixed during testing — both were caught by running a
5-case local test, not by reading the code:**

1. **Wrong branch order.** The first version had an inverted condition
   (`if [ -n "$PREV" ]; then exit 0`) so it announced a *stale* grant and then
   went permanently quiet.
2. **Missing sentinel.** The fixed-but-still-wrong version treated "state file
   absent" as "nothing announced yet → adopt current content and stay quiet",
   which **silently swallows the first genuinely new grant**. The `(none)`
   sentinel fixes it: absent state ⇒ the first non-empty grant IS announced.

Test matrix that caught both (run locally with a scratch GRANTS.log):
1. no file → silent · 2. first grant → announce · 3. same grant → silent ·
4. different grant → announce · 5. same again → silent.

Always run this 5-case matrix on a watchdog before wiring it to a cron job.

## The in-flight claim trap (the important discovery)

The previous run (08:37) was **still `running` 85 minutes later** — the agent
inside it sat in a polling loop. Reading `cron/scheduler.py`:

```python
# sweep_stale_inflight()
allowance = floor_seconds                       # cron.inflight_max_minutes or 30 min
if interval_minutes:
    allowance = max(allowance, 2.0 * interval_minutes * 60.0)
```

`interval_minutes` comes from the job's **current** schedule. Changing the job
from `every 30m` to `5 13 * * *` (1440 min) while the old claim was still held
⇒ allowance becomes **2880 minutes = 48 hours**. The job could then sit
"already running" for two days, skipping every fire.

**⇒ Check `hermes cron runs <job_id>` shows `completed` before trusting a
newly-scheduled fire.** The wedged run here finished on its own at ~10:00 WIB,
so the 13:05 fire was safe.

## Verification performed

```bash
hermes cron list | grep -A4 -i flop
# → Schedule: 5 13 * * *  |  Next run: 2026-12-06T13:05:00+07:00
# → Schedule: every 10m    |  Script: flop_grant_watchdog.sh
#                            |  Mode: no-agent (script stdout delivered directly)

hermes cron run 573ef1f78cd2
# → Status: silent (empty output)   ← proves zero delivery

cat /root/.hermes/cron/output/573ef1f78cd2/<ts>.md
# → **Mode:** no_agent (script)
# → **Status:** silent (empty output)
```

## Gotchas hit along the way

- **`hermes cron list` output shape varies.** Some invocations omit `script` /
  `no_agent` fields. `hermes cron list | grep -A6 -i <name>` is more reliable
  than parsing JSON, and `hermes cron runs <job_id>` gives the durable
  execution status.
- **A tool call that runs a long `curl` against a slow host can hit the
  approval timeout** and be blocked. Keep each terminal probe short and
  bounded (`timeout 30 curl …`), and split probes across calls instead of
  one long chain.
- **`execute_code` + `terminal()` inherits the session kernel**, so a `dict`
  literal accidentally written as a set (`{...}` vs `set()`) is a live error —
  use a list of tuples for tables, as done here.

## Reporting shape that worked

Boss's stated preference: *"Mau laporan status jujur + terperinci: tabel
✓/✗, angka on-chain persis, blocker terkuantisasi, 'yang perlu dari Bos' di
akhir. Jangan klaim sukses tanpa 2 sumber independen."*

The final report used: a before/after table, the cooldown-expiry derivation
table, the watchdog's silent-output proof, current chain state, and a
"yang perlu dari Bos: nggak ada" line.
