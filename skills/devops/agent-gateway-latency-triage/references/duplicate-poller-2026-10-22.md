# Duplicate Telegram poller: openclaw-gateway vs hermes-gateway (2026-10-22)

Real incident on Boss's VPS (AMD EPYC 4-core / 7.8GB RAM / 145GB disk). Symptom: replies felt
"delay". Machine was idle. Root cause was a second daemon polling the same bot token.

## Symptom

Boss: "ko sekarang kamu jawab nya aga delay gitu kenapa ya?" Two back-to-back turns, same
session, wildly different latency.

## Evidence: latency scales with conflict count

```
17:24:53  inbound msg='yo'
17:25:03  response ready: time=9.4s  api_calls=1  response=59 chars

17:25:42  inbound msg='hapus semua cronjob nya'
17:26:43  response ready: time=60.6s api_calls=5  response=319 chars
```

## Evidence: the conflict loop

```
2026-10-22 17:24:53,201 WARNING [Telegram] Telegram polling conflict (1/5) — previous session
  still held open on Telegram's servers. Waiting 20s for it to expire. Error: Conflict:
  terminated by other getUpdates request; make sure that only one bot instance is running
2026-10-22 17:24:17,311 INFO  [Telegram] Telegram polling restarted after conflict retry 1/5
2026-10-22 17:24:27,392 INFO  [Telegram] Telegram polling confirmed healthy (generation 1504)
2026-10-22 17:24:27,466 WARNING [Telegram] Telegram polling conflict (1/5) ...
```

Conflicts repeated continuously 17:23 → 17:30 with `generation` incrementing each cycle
(1503, 1504, 1505, ... 1512). Each cycle = one lost polling generation = delayed inbound
message. 9.4s turn had 1 conflict; 60.6s turn had 4.

## Evidence: two daemons, one token

```
$ systemctl --user list-units --all --no-pager | grep -iE 'gateway|openclaw'
hermes-gateway.service      loaded active running   Hermes Agent Gateway
openclaw-gateway.service    loaded active running   OpenClaw Gateway (v2026.3.23-2)

hermes-gateway    Main PID: 131991   (up 1 day 6h)
openclaw-gateway  Main PID: 198618   (up 3 min — had just crash-restarted)
```

Token bot-id prefix `8519702980:` present in both:
- `/root/.openclaw/openclaw.json` → `channels.telegram.botToken`
- `/root/.hermes/.env`, `/root/.hermes/profiles/*/.env`

Config said `"telegram": {"enabled": false}` in openclaw.json — **but the daemon kept
polling anyway**. Config flag ≠ process stopped.

## The fix (offered, not executed — awaiting Boss's go-ahead)

```bash
systemctl --user stop openclaw-gateway
systemctl --user disable openclaw-gateway
```

Reversible with `enable --now`.

## Secondary noise observed (seconds, not minutes)

```
WARNING tools.mcp_tool: MCP server 'stealth-browser' failed initial connection after 3
  attempts, parking until a reconnect is requested (state: connecting → parked)
WARNING tools.registry: check_fn check_browser_back_requirements returned False; dependent
  tools will be unavailable this turn          (×9 browser/image/kanban checks)
WARNING agent.auxiliary_client: Auxiliary title_generation: fallback candidate openrouter has
  a stale/unrefreshable credential (Error code: 401 - Missing Authentication header)
WARNING agent.auxiliary_client: Auxiliary Nous client unavailable: no Nous authentication
  found (run: hermes auth)
WARNING gateway.session: routing key '...' is ended in state.db but still live in
  sessions.json; dropping stale entry and recovering/recreating the session
```

All real, all worth mentioning as minor — none explains 60s. Ranked honestly: conflict loop
≈ 80s of the 60.6s window, everything else ≈ 1–4s.

## Lesson

`response ready: time=N` in `gateway.log` is the ground-truth latency probe. Reach for it
before speculating about CPU/RAM/models.