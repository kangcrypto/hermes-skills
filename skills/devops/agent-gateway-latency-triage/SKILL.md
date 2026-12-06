---
name: agent-gateway-latency-triage
description: Use when agent replies on Telegram/Discord are slow or late.
version: 1.0.0
author: curator
license: MIT
metadata:
  hermes:
    tags: [latency, telegram, gateway, systemd, debugging, observability]
    related_skills: [hermes-agent]
---

# Gateway Latency Triage (Telegram/Discord slow replies)

## When to Use

Trigger on any of: the user reports slow/late/pending replies on a messaging platform
("kenapa jawabnya delay", "gue chat lama dijawab", "replies slow", "chat masuk tapi gak
dibales", "notif telat"), a health/disconnect/restart question about a bot gateway, or an
apparent "the assistant is slow" complaint where you suspect platform I/O rather than model
speed. Also use when reasoning about duplicate bot consumers or polling conflicts.

**Boss's preferred shape for this class of task:** answer in Bahasa Indonesia, lead with
the ROOT CAUSE + the log line that proves it, then the exact fix command, then ONE
question ("mau gue jalanin sekarang?"). Do NOT pad with a multi-step interview, and do NOT
apply service changes without asking — `systemctl stop/disable` is user-owned state even when
reversible.

## Triage order (cheapest → most decisive)

**Step 1 — Rule out the machine (do this, but do not stop here).**
```bash
uptime; free -h; df -h /
```
If load/RAM/disk are fine, say so in ONE line and move on. Resource exhaustion is rarely the
cause of *intermittent* lag; a repeating conflict loop is.

**Step 2 — Get per-turn latency ground truth from the gateway log.** This is the single most
useful signal; do it before any other log reading.
```bash
grep "response ready:" /root/.hermes/logs/gateway.log | tail -15
```
`response ready: ... time=60.6s api_calls=5` — `time=` is the turn latency, `api_calls=` tells
you whether the agent was doing work or the platform was stalling.

**Step 3 — Look for the polling conflict loop (the usual culprit).**
```bash
grep -c "polling conflict" /root/.hermes/logs/gateway.log
tail -40 /root/.hermes/logs/gateway.log | grep -E "conflict|restarted"
```
Signature of a duplicate poller:
```
Telegram polling conflict (1/5) — previous session still held open on Telegram's servers.
Waiting 20s for it to expire.
...Telegram polling restarted after conflict retry 1/5...
```
**Latency ≈ (number of conflicts) × ~20s.** Correlate to state out loud: two turns, same
work, one with 1 conflict and one with 4 → latency scaled with conflicts, not with tokens.

**Step 4 — Find the second consumer of the same bot token.** One Telegram bot token = exactly
ONE `getUpdates` consumer. Two daemons → permanent 409 fight.
```bash
systemctl --user list-units --all --no-pager | grep -iE 'gateway|openclaw'
systemctl --user status hermes-gateway openclaw-gateway --no-pager | grep -E 'Active|Main PID'
```
Then confirm both configs carry the same token by comparing the numeric bot-id prefix only —
**never print a full bot token or gateway auth token**:
```bash
grep -rln '<bot-id-prefix>' /root/.hermes/config.yaml /root/.openclaw/ 2>/dev/null
```
Print only `8519702980:...` style prefixes, never the secret body.

**Step 5 — Secondary contributors, quantified and clearly separated.** These add seconds, not
minutes. Read `/root/.hermes/logs/errors.log` and bucket, then report them as "minor":
- `MCP server 'X' failed initial connection after 3 attempts, parking` → 3 retries per turn;
  also cascades `check_fn ... returned False; dependent tools will be unavailable this turn`.
- `Auxiliary: marking <provider> unhealthy for Ns (payment / credit error)` + `401` → title
  generation falls through multiple dead lanes each turn.
- `routing key '...' is ended in state.db but still live in sessions.json` → stale-session
  recovery once per session start, not per turn.

## Pitfalls

- **Do not present secondary issues as the root cause.** A 401 on an auxiliary model is a 1–2s
  tax; a polling conflict loop is 20s per iteration. Rank by seconds on the clock.
- **`"telegram": {"enabled": false}` in config does NOT stop a running daemon.** The process
  keeps polling and keeps fighting. Only the systemd unit state (`stop` + `disable`) ends it.
- **Do not assume the first unit you find is the intruder.** Confirm by token prefix match, then
  check which one the active session routes through (Hermes routes to the user's Hermes gateway).
- **A stopped-but-not-disabled unit looks fine and returns on next login/boot.** Always pair
  `stop` with `disable` when the intent is permanent.
- **Do not quietly restart or stop services to "fix" it.** Present the command, ask, then run.
- **Do not dump raw log firehoses.** Quote 3–4 lines, interpret them, give the fix.

## Verify before claiming victory

After the fix lands, re-check the conflict counter is no longer climbing and that `response
ready:` times dropped. State the before/after numbers. If you could not execute the fix (asked
but not yet confirmed), say the cause is identified and the fix is pending — do not imply it is
already applied.

## Support files

- `references/duplicate-poller-2026-10-22.md` — full log transcript, timeline, and unit/token
  evidence from the openclaw-vs-hermes conflict case.
- `scripts/gateway_latency_probe.sh` — one-shot probe: last N turn latencies, conflict counts,
  and both gateway units' status in a single read.