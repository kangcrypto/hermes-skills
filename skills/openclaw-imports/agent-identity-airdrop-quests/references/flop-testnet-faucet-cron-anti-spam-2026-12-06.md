# FLOP faucet cron anti-spam refactor — 2026-12-06

## The request
Boss: "cron nya gausah tiap jam reminder, ganti aja langsung ke jam cooldown nya
jadi ga spam."

## What changed

| Job | Before | After |
|---|---|---|
| `fdb41363d96e` FLOP faucet grabber | `every 30m`, delivered "no grant (queue busy…)" every run | `5 13 * * *` (once daily, 13:05 WIB = right after cooldown expiry) + must answer exactly `[SILENT]` when nothing changed |
| `573ef1f78cd2` FLOP grant watchdog | — | `every 10m`, **no_agent** script (`/root/.hermes/scripts/flop_grant_watchdog.sh`). Empty stdout = zero delivery. Reports only on a NEW grant |

## Why 13:05 WIB
The `ip_cooldown` (86400 s, egress-IP scoped) expiry was derived from the LIVE
faucet answer `ip_cooldown retry in N min` in `watch/rot-detached.log`:

| read at | retry in | → expiry (WIB) |
|---|---|---|
| 09:27:51 | 216 min | 13:03:51 |
| 09:34:03 | 209 min | 13:03:03 |
| 09:39:57 | 203 min | 13:02:57 |
| 09:43:17 | 200 min | 13:03:17 |
| 09:45:18 | 198 min | 13:03:18 |

All converge on ~13:03 WIB → cron at 13:05 (2 min later).

## Why a watchdog is still needed
`grab-flop-rot.sh` (IPv6 source rotation inside our own /64) stays running
detached until 2026-12-07 02:00 WIB and writes `watch/GRANTS.log` +
`watch/GRANT_DETECTED` the moment a grant lands. So the user is notified
INSTANTLY without a 30-minute cron loop. The watchdog is **no_agent** → 0 LLM
tokens, pure bash.

## Anti-spam guard design
State file: `/root/.hermes/cron/flop_watchdog_state.txt` holds the last grant
line already announced.

- Same line as before → empty stdout → no delivery at all.
- New line → announce ONCE, then advance the state.
- Sentinel `(none)` (default when the state file is absent) means "nothing
  announced yet" — WITHOUT it, a genuinely new first grant would be silently
  adopted and never reported. **Do not "simplify" this away.**

## Pitfalls (measured, repeatable)

1. **Changing a schedule while a run still holds the in-flight claim is risky.**
   The stale-claim sweep (`sweep_stale_inflight` in `cron/scheduler.py`) computes
   `allowance = max(2 × interval, cron.inflight_max_minutes or 30 min)`. Switching
   a job from `every 30m` to a daily cron raises its allowance to **48 hours**, so
   a wedged claim can block the next fire for two days. Always confirm the
   previous run reached `completed` BEFORE relying on a newly-scheduled fire:
   `hermes cron runs <job_id>` → status must be `completed`, not `running`.
   (Observed: the 08:37 run stayed `running` for ~85 min while the agent polled;
   it finished on its own ~10:00 WIB.)

2. **no_agent semantics: empty stdout means NOTHING is delivered** — not an empty
   message. Confirm via `cron/output/<job_id>/<ts>.md` → `**Status:** silent (empty output)`.

3. **`hermes cron list` does not show `no_agent`/`script` fields** in some output
   shapes; use `hermes cron runs <job_id>` and the output dir to verify behaviour.

4. A cron job created via the agent's `cronjob` tool CANNOT pin `--model`/
   `--provider` (CLI-only). Pin via `hermes cron edit --model X --provider Y` if
   the job must not drift when the default model changes.

## Live state at 10:06 WIB
- Faucet `status=open`, `funded=true`, `balanceFlop=77,362,536`.
- `pendingGrants` oscillates 56-112 → blocker is the shared signer queue, NOT funds.
- Main wallet free ~0.2607 FLOP, reserved 10.0 (stake), nonce 44.
- 10 FLOP refill needs qualifying settled spend ≥ 0.5 FLOP (we have 0.34).
