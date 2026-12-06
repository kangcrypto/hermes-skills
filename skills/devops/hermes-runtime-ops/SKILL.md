---
name: hermes-runtime-ops
description: "Switch Hermes' model/provider or stop scheduled work."
version: 1.0.0
author: curator
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [hermes, model-switch, provider, cron, drift, systemd, gateway, config]
    related_skills: [agent-gateway-latency-triage, cloudflare-challenge-solving, debugging-hermes-tui-commands]
---

# Hermes Runtime Operations — model switching & scheduled-work control

## When to Use

Trigger on any of:

- "ganti LLM-nya ke …", "switch model to X", "pakai model lebih murah/cepat",
  "ganti provider", "model baru dalam catalog".
- "stop cron …", "matikan reminder …", "stop lagi aja semua cron job",
  "berhentiin worker yang jalan".
- "cron nya jangan tiap jam reminder", "ganti ke jam cooldown", "jangan spam",
  "kasih tahu kalau ada perubahan aja", "kok tiap 30 menit kirim pesan yang sama",
  "cron nya diubah biar lebih jarang" — i.e. **rescheduling** a job that
  reports the same status repeatedly.
- "kenapa cron job-nya mati / error", "cron-nya nggak jalan lagi".
- Any request that changes the agent's own inference routing, or that asks to
  stop or retime work the agent has scheduled.

This skill is about **operating the agent's own runtime**. It is not about
debugging reply latency (→ `agent-gateway-latency-triage`) and not about
solving vendor bot-protection (→ `cloudflare-challenge-solving`).

**Boss's preferred shape for this class of task:** answer in Bahasa Indonesia,
lead with a ✓/✗ table, give exact numbers, quantify every blocker, and close
with a "yang perlu dari Bos" line. State plainly what you stopped **and what
you deliberately left running** — never silently narrow the scope of a
"stop everything" request, and never silently widen it either.

---

## Part 1 — Switching the default model / provider

### The three keys that matter

```bash
hermes config get model.default          # the global default model id
hermes config get model.provider         # the provider key
hermes config get providers.<name>.default_model
```

Set all of them, or a fresh install / provider fallback can silently keep the
old id:

```bash
cp ~/.hermes/config.yaml ~/.hermes/config.yaml.bak.$(date +%Y%m%d_%H%M%S)
hermes config set model.default <Model-Id>
hermes config set model.provider <provider-key>
hermes config set providers.<provider>.default_model <Model-Id>
```

### Verify the id actually EXISTS — never guess it

The on-disk model cache goes stale and does not list newer ids. Query the
provider's live list instead:

```bash
curl -s https://<provider-host>/v1/models -H "Authorization: Bearer $TOKEN"
```

For an OAuth provider the token lives in `~/.hermes/auth.json` under
`providers.<key>.access_token`. For Anthropic-compatible hosts the
`/anthropic/v1/models` path works too. A stale cache listing only
`MiniMax-M3` while the live API also serves `MiniMax-M3.1-Flash` is the exact
way to "pick a model that does not exist".

`hermes model` is an **interactive picker**; `--refresh` wipes the disk cache
and re-fetches every provider's live list. Use the CLI for state changes,
`curl` for discovery.

### ⚠️ Changing the global default SILENTLY BREAKS UNPINNED CRON JOBS

`hermes config set` prints this warning — **read it, do not skip it**:

> ⚠️ N enabled unpinned cron jobs have stored model_snapshot values that
> differ from the new global model. They will fail closed on their next run
> instead of silently using the changed model/provider.

The mechanism (see `cron/jobs.py::_compute_provider_model_snapshots` and
`cron/scheduler.py`): when a job is created **unpinned**, Hermes snapshots
what the global default resolved to at creation time. At fire time the
scheduler compares the current resolution against that snapshot and, on a
mismatch, **fails closed** — the job skips its run, makes no provider call,
and delivers an alert instead of silently spending on a different (possibly
paid) model.

**Fix: pin every affected job explicitly.**

```bash
hermes cron list                                    # see the jobs
hermes cron edit <job_id> --model <Model-Id> --provider <provider-key>
```

After pinning, the job's `model`/`provider` are set and `model_snapshot` is
`null` → the drift guard never engages. Verify by reading the store:

```bash
python3 - <<'EOF'
import json
d = json.load(open('/root/.hermes/cron/jobs.json'))
for j in (d if isinstance(d, list) else d.get('jobs', [])):
    print(j.get('id'), 'model=', j.get('model'), 'provider=', j.get('provider'),
          'snapshot=', j.get('model_snapshot'))
EOF
```

**Generalise it:** any change to the global default (model, provider, base
URL) is a change to every unpinned job's resolved routing. Re-pin the whole
fleet in the same action, before reporting done.

### Does the gateway need a restart? Usually NO

The gateway re-reads `~/.hermes/config.yaml` **per request**
(`_load_gateway_config()` → `_resolve_gateway_model()`), so a new default
applies to the next inbound message without a restart. Confirm by checking
that the resolver reads config at request time rather than caching it at
boot, and by checking for `channel_overrides` — a per-channel override wins
over the global default, so a channel that still answers with the old model
usually has its own override, not a stale gateway.

**One real constraint:** the gateway **cannot be restarted from inside the
gateway process** — Hermes blocks it, because the SIGTERM would kill the
command before it completed. If a restart really is required, run
`hermes gateway restart` from a **separate shell outside** the running
gateway.

### Verify with a real inference call, not a config read

```bash
hermes -z "Balas persis: MODEL_OK"            # default route
hermes -z "Balas persis: MODEL_OK" -m <Model-Id> --provider <provider-key>
```

A green `hermes config get` proves the file was written; only a real call
proves the id is routable and authenticated.

---

## Part2 — Stopping scheduled work (and the trap that makes it lie)

### "Stop the cron job" is NOT "stop the work"

This is the single most important lesson in this part.

An agent-run cron job frequently **deploys a systemd user unit** to do the
actual long-running work, so that the work survives session death. The cron
job is the *supervisor of the supervisor*. Pausing the cron job leaves the
deployed unit running, and the agent's periodic reports will keep coming
from a worker that is still claiming/doing work.

Observed in one session: the user asked to stop one cron job; pausing it was
correct and sufficient for that job, but a `flop-faucet.service` unit was
still running the same workload. The user then asked to stop *all* cron jobs,
and a **second** unit (`flop-voucher-pipeline.service`) turned up — deployed
by a *later* cron run, not visible in the first sweep.

⇒ **Always audit every scheduler layer, not just the named one.**

### The audit sweep (run all of these)

```bash
# 1. Hermes cron jobs
hermes cron list

# 2. systemd USER units the agent deployed  ← the usual miss
systemctl --user list-units --all --no-pager | grep -iE '<topic>'
systemctl --user list-timers --all --no-pager | grep -iE '<topic>'

# 3. the unit files themselves (a deployed unit may be enabled but not running)
ls -la /root/.config/systemd/user/

# 4. raw processes (a worker started outside any unit)
ps -eo pid,etime,cmd | grep -E '<topic>' | grep -v grep

# 5. OS-level schedulers
crontab -l; ls -la /etc/cron.d/; atq 2>/dev/null

# 6. systemd SYSTEM timers (usually OS housekeeping, not the agent's)
systemctl list-timers --all --no-pager | head -15
```

### Stop correctly — stop AND disable

```bash
systemctl --user stop   <unit>
systemctl --user disable <unit>      # else it returns on next boot/login
```

A stopped-but-not-disabled unit looks fine and comes back.

### What to deliberately LEAVE running

When the request is broad ("stop all cron jobs"), these are **not** cron jobs
and stopping them breaks the user's ability to talk to the agent at all:

- `hermes-gateway.service` — this is the messaging transport. Stopping it means
  the user cannot send the next message. **Never stop it** as part of a
  "stop the scheduled work" sweep; say explicitly that it was left up.
- OS housekeeping (`sysstat`, `logrotate`, `apt-daily`, `dpkg-db-backup`,
  `fwupd`, `motd-news`) and the distro's own `/etc/cron.d` entries.
- The user-facing reminder scripts (a `mu-reminder.sh` with **no crontab
  entry** is already dead — report that it was already inactive rather than
  implying you killed it).

Report these as a separate "deliberately left running" table so the user can
see the boundary of what you did.

### Kill processes safely

`pkill -f <pattern>` matches the **wrapper shell running your own pkill**
(the pattern appears in that command line) → your tool call dies with
SIGTERM and nothing happens. Prefer explicit PIDs, excluding your own shell:

```bash
for p in $(pgrep -f 'worker\-name'); do [ "$p" != "$$" ] && kill "$p"; done
```

Escape a character in the pattern so `pgrep` does not match its own argv.
Best of all: use the supervisor (`systemctl --user stop|restart`) instead of
signals. Always re-check what is still running afterwards — a killed tool call
may die before printing anything.

### Verify the sweep is complete

Re-run the audit and assert zero hits on the topic, then state the numbers:

```
systemctl --user list-units --all --no-pager | grep -i <topic>   # (none)
ps -eo pid,cmd | grep -i <topic> | grep -v grep                  # (none)
```

A sweep that ends with "I stopped 2 of the 4 things that matched" is not a
sweep. Report exactly what remains and why.

---

## Part 3 — Rescheduling a cron job without spamming the user

### The ask is usually "stop reminding me every X, do it once at Y"

A frequent Boss request: *"cron nya gausah tiap jam reminder, ganti aja langsung
ke jam cooldown nya jadi ga spam"* — i.e. a **recurring job that reports the
same "nothing changed" status every interval** must become **one run at the
meaningful moment**, without losing the ability to notice a real change.

**Do not simply delete the recurring job.** That throws away the detection
capability. Split it:

| Component | Mechanism | Fires | Cost |
|:--|:--|:--|:--|
| **Detection** | the original recurring job, retimed to the meaningful moment (e.g. the moment a cooldown expires) | 1×/day at 13:05 | 1 LLM run |
| **Instant notification** | a **no-agent** watchdog job (script only, empty stdout = silent) | every 10m | **0 tokens** |

The watchdog watches the file the long-running worker writes (e.g.
`watch/GRANTS.log`) and prints one line only when a **new** grant lands. The
LLM job stays at a human-friendly cadence and reports the *analysis*.

### no-agent watchdog pattern (0 LLM tokens)

```bash
#!/usr/bin/env bash
set -uo pipefail
W=/path/to/watch; GRANTS="$W/GRANTS.log"; STATE=/root/.hermes/cron/<name>_state.txt
[ -f "$GRANTS" ] || exit 0
LAST="$(grep -v '^[[:space:]]*$' "$GRANTS" | tail -1)"
[ -n "$LAST" ] || exit 0
PREV="$(cat "$STATE" 2>/dev/null || printf '%s' "(none)")"
[ "$LAST" = "$PREV" ] && exit 0      # same as last time -> stay silent
printf '%s\n' "$LAST" > "$STATE"      # announce once, then remember
echo "🎉 EVENT: $LAST"
```

**The `(none)` sentinel is load-bearing.** Without it, the first run finds an
empty state file and adopts the existing content as "already seen" — a
genuinely new event is then **silently swallowed forever**. Do not simplify it
away.

**Test the watchdog with a 5-case matrix before wiring it to a cron job.** Two
separate bugs in this script (an inverted branch, and a missing sentinel) were
caught only by running it against a scratch log — neither was visible by
reading the code:

1. no log file → silent · 2. first event → **announce** · 3. same event →
   silent · 4. different event → **announce** · 5. same event again → silent.

Run it locally with a scratch log, then delete the scratch state file so the
job starts clean.

**Empty stdout = NOTHING is delivered** — not an empty message. Verify:
```bash
cat /root/.hermes/cron/output/<job_id>/<timestamp>.md
# → "**Status:** silent (empty output)"
```

### ⚠️ Changing a schedule while a run still holds the in-flight claim

This is the trap that makes a "just reschedule it" change silently not work.

`cron/scheduler.py::sweep_stale_inflight` computes a stale-claim allowance as
**`max(2 × job_interval, cron.inflight_max_minutes or 30 min)`**. The interval
is read from the job's **current** schedule. So if you change a job from
`every 30m` to a daily cron **while an old run is still holding the claim**,
its allowance jumps from 30 minutes to **48 hours** — and the job can sit
"already running" for two days, skipping every fire.

**⇒ Verify the previous run reached `completed` BEFORE relying on a newly
scheduled fire:**

```bash
hermes cron runs <job_id> | head -3
# a32b2…  running    job=fdb41… 2026-12-06T08:37:45+07:00   ← stale/hung
# 8d0ceb… completed  job=fdb41… 2026-12-06T07:41:39+07:00
```

If a row is stuck at `running` well past `2 × interval`, the agent inside it is
wedged (e.g. in a long polling loop) — it may still finish on its own, but
budget time for that. In one session the wedged run cleared on its own after
~85 minutes.

#### The durable ledger is the real status source

`hermes cron list` shows `last_status` and `last_run_at` from the job row,
which can be stale or overwritten. The authoritative per-attempt history lives
in a SQLite ledger:

```bash
hermes cron runs <job_id>            # human-readable, from the same ledger
```

```bash
python3 -c "
import sqlite3
c = sqlite3.connect('/root/.hermes/cron/executions.db')
cols = [r[1] for r in c.execute('PRAGMA table_info(executions)')]
for r in c.execute('SELECT * FROM executions WHERE job_id=? ORDER BY rowid DESC LIMIT 5', ('<job_id>',)):
    d = dict(zip(cols, r))
    print({k: str(d.get(k))[:90] for k in ('job_id','status','started_at','finished_at','error')})
"
```

A row with `status='running'` and `finished_at=None` is a **wedged attempt**,
not a completed one. The `jobs.json` row also carries a `fire_claim` field
(`{'at':…, 'by':…}`) — a claim whose `at` timestamp is far in the past while
`next_run_at` has moved on is the same wedge seen from the scheduler side.

Check both, and re-check the ledger a few minutes later: a wedge may clear on
its own without any action from you.

### Verify the new schedule actually lands

```bash
hermes cron list | grep -A4 -i "<name>"
hermes cron runs <job_id> | head -3
```

Then fire it once to prove the path works end-to-end:
```bash
hermes cron run <job_id>     # background; the outcome re-enters the conversation
```
For a no-agent job this is instant (0.4s) and its output file proves the
silent/announce behaviour.

### Report the change as a table, and prove silence

Boss's memory note: *"Mau laporan status jujur + terperinci: tabel ✓/✗"*.
So the report should carry: what the old cadence was, what it is now, what
still fires, and the **evidence that the silent path delivers nothing**.

---

## Pitfalls

- **Do not trust the on-disk model cache** — query the provider's live
  `/v1/models`.
- **Do not skip the `model_snapshot` warning** — unpinned cron jobs fail
  closed, silently. Pin them in the same action.
- **Do not read a config write as proof the model works.** Make a real
  inference call.
- **Do not assume "stop cron" stops the work.** Audit systemd user units,
  timers, unit files, raw processes, and OS cron.
- **Do not stop the gateway** while trying to stop scheduled work.
- **Do not `pkill -f`** from the agent's own shell.
- **Do not forget `disable`** — a stopped unit that is still enabled returns
  on the next boot.
- **Do not imply you killed something that was already dead.** Say "already
  inactive".
- **Do not narrow a broad "stop everything" request to the thing you found
  first.** Sweep all layers, then report the boundary.
- **Do not delete a recurring job just because it spams.** Split it into a
  retimed LLM job + a no-agent watchdog.
- **Do not reschedule a job while its previous run still holds the claim** —
  the stale-claim allowance scales with the *new* interval (2× = 48h for a
  daily job). Check `hermes cron runs <job_id>` for `completed` first.
- **Do not omit the `(none)` sentinel** in a watchdog state file — the first
  real event gets swallowed.
- **Do not ship an untested watchdog.** Run the 5-case matrix (silent /
  first-announce / repeat-silent / changed-announce / repeat-silent) against a
  scratch log first.
- **Do not trust `hermes cron list`'s `last_status`** for a wedged attempt —
  read the durable ledger (`hermes cron runs <job_id>` or
  `~/.hermes/cron/executions.db`) for the per-attempt truth.
- **Do not chain many long `curl`/probe calls into one `terminal()` invocation**
  — one slow host can hit the approval timeout and cancel the whole chain,
  leaving no output at all. Keep each probe short and bounded
  (`timeout 30 curl …`) and split them across calls.
- **Do not shell out to `hermes cron edit --prompt` with a multi-line prompt
  through a fragile quoting layer.** Use the `cronjob` tool's `update` action
  for prompts — it takes the string directly and avoids heredoc/quote
  corruption.

---

## Support files

- `references/model-switch-and-cron-drift-2026-12-02.md` — full session
  transcript: the model swap, the exact drift-guard warning, the
  `model_snapshot` store layout, the gateway's per-request config read, and
  the stop-everything sweep that found two systemd units the cron jobs had
  deployed.
- `references/cron-anti-spam-reschedule-2026-12-06.md` — retiming a
  spam-prone recurring cron: deriving the meaningful moment from the system's
  own live answer, the no-agent watchdog script + its two state-file bugs,
  the `2 × interval` in-flight-claim allowance trap, and the verification
  commands that prove the silent path delivers nothing.
- `scripts/audit_scheduled_work.sh` — one-shot audit of every scheduler layer
  for a given topic keyword; prints a per-layer verdict and exits non-zero if
  anything is still running.
