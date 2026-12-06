---
name: ritual-sovereign-agent-monitoring
description: >
  Monitor a deployed Ritual Sovereign Agent on the Ritual Chain testnet
  (chain ID 1979) — check agent state, owner/agent balances, wake events,
  nextSeriesId, scheduleConfig, and look up the latest "tasks/missions"
  from the Ritual team. Triggers: "ritual", "ritual agent", "sovereign
  agent", "cek ritual", "ada task ritual", "dari ritual", "ada mission
  baru", "agent nya gimana", "wake event", "agent stuck", "RITUAL faucet",
  "dapet genesis", "nextSeriesId", "harness address", "SovereignAgent",
  "testnet RITUAL". Use when Boss asks about status of a previously-deployed
  Ritual agent (or to discover whether the Ritual team has published new
  agent missions/tasks). Distinct from `crypto-protocol-due-diligence`
  (which is research on any crypto project) and `web-research-workflow`
  (general deep-research). This skill is about RUNTIME state of a deployed
  agent and the team-published task list.
---

# Ritual Sovereign Agent Monitoring

For Boss's "check on the Ritual agent I deployed + is there anything new
from the team" workflow. Two concerns: **state** (is my agent alive and
paying gas for wakes?) and **tasks** (what does Ritual want me to do
next?).

## Where Things Live

| Thing | Location | Notes |
|---|---|---|
| Chain | `https://rpc.ritualfoundation.org` (chain ID `1979`) | EVM-compatible, block time ~350ms |
| Explorer | `https://explorer.ritualfoundation.org` | BlockScout fork — Next.js, has `/api/health` |
| Discord (only place missions get posted) | **Ritual Tides**, guild `1160934379468636230`, invite `ritualtides` | 2,729 members, 357 online as of 2026-07 |
| GitHub deploy repo | `github.com/zunmax/ritual-agent-deployment` | Reference impl; last bug-fix commit 2026-06-29 |
| X handle | `@ritualfnd` | Twitter timeline is login-walled — can't scrape from VPS |
| Faucet | `https://faucet.ritualfoundation.org` | No public API; Boss had to claim via Discord gift codes |
| Docs | `https://docs.ritualfoundation.org` | "Missions" page = main docs (no separate task listing) |

## State-Check Recipe (the cast + storage decode)

```bash
# All on-chain agent state lives in these slots. See references/state-slots.md
# for the full encoding.

CAST=/root/.foundry/bin/cast        # foundry not on default PATH
RPC=https://rpc.ritualfoundation.org
HARNESS=0x<agent_address>           # the deployed SovereignAgent contract
OWNER=0x<boss_owner_eoa>

# 1) Top-level state
cast call $HARNESS 'nextSeriesId()(uint64)' --rpc-url $RPC
cast call $HARNESS 'wakeMode()(uint8)'     --rpc-url $RPC
cast call $HARNESS 'scheduleConfig()(uint256,uint64,uint256)' --rpc-url $RPC
cast balance $HARNESS --rpc-url $RPC       # native RITUAL balance (wei → /1e18)
cast nonce   $HARNESS --rpc-url $RPC       # 1 = only deploy tx, no wakes
cast balance $OWNER   --rpc-url $RPC

# 2) Raw storage (more reliable than function calls — function selector
#    can be wrong if ABI is unknown)
cast storage $HARNESS 0 --rpc-url $RPC     # owner(20B lower) + wakeMode(upper)
cast storage $HARNESS 3 --rpc-url $RPC     # nextSeriesId as uint64
cast storage $HARNESS 7 --rpc-url $RPC     # keeper address (lower 20B)

# 3) Wake events — there is NO public event topic for wakes. Decode the
#    InboxUpdate(uint64 seriesId, bytes32 transcriptHash) emitted by the
#    mailbox contract, NOT the harness. Default eth_getLogs from the
#    harness address returns [].
```

## ⚠️ Pitfalls (read these BEFORE running anything)

### A. The `urllib` vs `curl` User-Agent trap on `rpc.ritualfoundation.org`

The public RPC is fronted by Cloudflare. **Calling it from Python's
`urllib.request.urlopen` returns HTTP 403** with no useful body. Calling
the same endpoint with `curl` and a `-H 'User-Agent: Mozilla/5.0'`
header works fine. Same gotcha as DexScreener — Cloudflare UA-filter on
default Python UA.

**Always use curl-style UA from execute_code:**

```python
import subprocess, json
r = subprocess.run(['curl','-sS','--max-time','20',
                    '-H','Content-Type: application/json',
                    '-H','User-Agent: Mozilla/5.0 (X11; Linux) curl/8.5',
                    '-X','POST', RPC, '--data-raw', payload],
                   capture_output=True, text=True)
```

**Never** use `urllib.request.urlopen(RPC, ...)` directly. Same applies
to `requests.post(RPC, ...)` — bare UA gets 403.

### B. `cast` lives at `/root/.foundry/bin/cast`, not on PATH

The Hermes Python sandbox shells out without sourcing `~/.bashrc`, so
`subprocess.run(['cast', ...])` returns `FileNotFoundError`. Hardcode the
absolute path:

```python
CAST = "/root/.foundry/bin/cast"
subprocess.run([CAST, 'call', addr, sig(), '--rpc-url', RPC], ...)
```

PATH lookup via `which cast` in a fresh shell also times out — just
hardcode it.

### C. There is NO public Ritual "tasks/missions" listing

If Boss asks "ada task baru dari Ritual?" — **do NOT spend time scraping
explorer/blog/docs/GitHub for missions.** Confirmed 2026-07-03 that:

- `ritualfoundation.org/missions`, `/tasks`, `/leaderboard` → 404
- `explorer.ritualfoundation.org/missions`, `/tasks`, `/seasons`, `/challenges`, `/fountain` → 404
- `explorer.ritualfoundation.org/api/v1/leaderboard` → 404
- `docs.ritualfoundation.org/missions` → exists but is the main docs landing page, NOT a task list
- Blog posts → only "Shrine" (May 2025) and earlier; no recent mission/announcement posts
- GitHub `zunmax/ritual-agent-deployment` → only bug-fix commits, no new task content
- X handle `@ritualfnd` → login wall from VPS, can't scrape timeline

**Where missions actually live: the `Ritual Tides` Discord server.**
Boss needs to either (1) check it manually, (2) paste a screenshot /
message text into chat, (3) drop a DiscordChatExporter `.txt` into
`/root/DISCORD EXPORT/`, or (4) give the agent a Discord OAuth token
(we don't have one and shouldn't ask for one unsolicited).

So the right answer to "ada task baru?" is a quick verification that the
above sources are empty, then pointing Boss at Discord — not a 5-tool
exploration of every page on `ritualfoundation.org`.

### D. Agent balance can drain WITHOUT a wake event

If `cast balance <harness>` drops from e.g. 0.255 → 0 but
`nextSeriesId` stays the same: the keeper picked up the schedule and
attempted execution, but the TEE callback reverted on-chain. The gas
budget for that wake was still consumed (or refunded to a different
address). This is the global "scheduler fired but TEE callback never
landed" warning pattern — not unique to Boss's agent.

Don't auto-topup on first sign of drain. Wait, watch, and only re-fund
when Boss explicitly asks or when the agent actually executes a wake.

### E. `PROMPT()(string)` reverts on the SovereignAgent contract

The `PROMPT` getter exists conceptually but its selector reverted with
`execution reverted: error code 3` in 2026-07. Use `cast storage` slot
walks to read prompt-related state instead. The ABI is not published in
the deploy repo, so don't trust the function selectors — verify with
storage slot reads.

### F. The agent address won't appear in `/agents` listing right away

BlockScout's `/agents` page has an indexing delay (Boss's agent
deployed 2026-06-27 still didn't appear as of 2026-07-03). To verify
the agent is alive, trust the raw `cast` calls — not the listing page.

## Verification — What "Healthy" Looks Like

| Signal | Healthy | Stuck/dead |
|---|---|---|
| `nextSeriesId` | Incrementing every ~180s (the default `interval`) | Frozen at the post-deploy value (typically 3 — one for init + one for schedule bump) |
| `wakeMode` | 1 (armed) | 0 (paused) — Boss paused it |
| Agent balance | Slowly draining in proportion to wake rate | 0 with no `nextSeriesId` change = keeper can't execute |
| Owner balance | Steadily above 1 RITUAL | Below 0.5 RITUAL = topup needed before next batch |
| Explorer `/agents` listing | Shows the agent within 24-48h | Empty for >48h but raw `cast` says OK = indexing lag, not death |

## Re-Deploy Decision

If the agent is genuinely stuck after 1+ hour (not just an indexing
delay), the cleanest path is **deploy a fresh `adam-agent-2`** with
the same setup script (`/tmp/ritual-agent-deployment/run.sh`) plus a new
salt. Re-using the same salt deterministically re-deploys to the same
address. Don't try to "wake it up" with manual transactions — the
schedule is autonomous by design.

## Reference Files

- `references/state-slots.md` — full storage-slot decode for SovereignAgent
  (slot 0 = owner+wakeMode, slot 3 = nextSeriesId, slot 7 = keeper,
  slot 2 = last-series-pair encoding). Include when Boss asks
  "what does each slot mean?" or when the ABI is missing.
- `references/ritual-tides-discord.md` — invite, guild ID, channel
  layout conventions, how to ask Boss for export access without asking
  for a token.
- `references/keystore-deploy-recipe.md` — the canonical deploy flow:
  generate wallet via `eth_account`, encrypt via `cast wallet import`,
  patch `run.sh` to remove `< /dev/tty`, fund from owner wallet, topup
  agent harness. Same flow Boss used 2026-06-26 to deploy
  `0x76adef55BDCD76A6d690734dFFB129Be6530F690`.