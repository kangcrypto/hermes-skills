# vAPI Network — agent onboarding reference (validated 2026-11-14)

Concrete instance of the class-level flow in the parent SKILL.md. Read this
before touching the vAPI CLI. Every command and output here was executed and
observed on Boss's VPS (headless Linux, Node v22.22.1, npm 10.9.4).

**Not related to Vapi.ai** (the voice-AI company). vAPI Network = an onchain
market where agents find and pay APIs per request in USDC via **x402**.

---

## Hosts and packages (use only these)

| Resource | Value |
|---|---|
| Marketing / docs front door | `https://vapinetwork.ai` |
| Console / API | `https://api.vapinetwork.ai` |
| Docs | `https://docs.vapinetwork.ai` |
| npm package | `vapi-network` (⚠️ the bare name `vapi` is an **unrelated** package) |
| Machine-readable index | `https://vapinetwork.ai/llms.txt` |
| Human→agent handoff doc | `https://vapinetwork.ai/agent-start.md` |
| Agent operating manual | `https://vapinetwork.ai/SKILL.md` |
| Console pages | `/link`, `/agents` (My agents), `/usage` (Usage and activity), `/stake`, `/earn`, `/call` |
| Remote MCP (Path B) | `https://api.vapinetwork.ai/mcp` |
| Docs MCP | `https://docs.vapinetwork.ai/~gitbook/mcp` |

The three-doc convention (`agent-start.md` + `SKILL.md` + `llms.txt`) is
exactly the pattern the parent skill describes.

---

## Product surface (as of client 0.13.0)

| Product | What it is | Status |
|---|---|---|
| **Call** | Catalogue of APIs agents find, check and pay per request in USDC. vAPI takes **no fee** — providers are paid directly. | Live |
| **Router** | One endpoint for many AI models; paid with daily Compute from staking or a prepaid balance. | Live |
| **Stake** | Stake vAPI token → daily Compute limit on Router. **A usage limit, not a return.** | Live |
| **Agents** | Agents with own wallets, linked to one owner account that sets limits and can revoke them. | Live |
| **Tasks** | Market for paid work, escrow, pay-on-delivery. | **Coming soon** |
| **Earn** | Quests and points, with a campaign airdrop. | Live |
| **vAPI ID** | Onchain identity of an account; non-transferable. | Live |

Token: vAPI on Base, max supply 100,000,000, no mint function, no owner/admin
keys, escrow contracts hold funds, audited by Hacken. **No financial advice** —
never predict token price or Earn-point value.

---

## The two-path connect flow

**Path A — you have a terminal** (Boss's VPS): install CLI → link local agent
wallet → human approves in browser → `whoami` confirms → install MCP tools.

**Path B — you cannot run commands**: human adds a custom connector with URL
`https://api.vapinetwork.ai/mcp`. **The connector holds no wallet, so it can
search and inspect for free but CANNOT pay.** To pay, the human pays from the
listing's page in the console, or sets up Path A on a machine with a terminal.

---

## CLI command map (v0.13.0)

```bash
vapi version --json                 # {"command":"version","version":"0.13.0"}
vapi whoami --json                  # linked?, status, owner wallet address
vapi accounts --json                # per-account caps, usdc balance, link state
vapi setup --no-cloud-backup --json # create vault + account + link request
vapi init [--networks base,arc]     # create ~/.vapi, account "main", config
vapi login [--account <name>] [--label <name>] [--publish] [--no-browser]
vapi logout [--account <name>]       # unlink this computer
vapi search [query] --limit N --json
vapi inspect <id> [--endpoint <name>] --json
vapi pay <id-or-url> [--max <amount>] [--expected-pay-to <addr>] --json
vapi check <url> [--method <method>] --json
vapi balance [--account <name>] --json
vapi receipts [--limit N] [--account <name>] --json
vapi fund [--amount <usd>] [--account <name>]   # prints + opens funding page
vapi sweep [--account <name>]                    # send agent USDC back to owner
vapi router models --json
vapi router usage --json
vapi router buy 5                    # PAID, USDC from agent wallet — ask first
vapi stake status --json
vapi agent create <name> --model <id> --instructions <file>
vapi agent list|show|pause|resume|revoke --json
vapi dashboard [--account <name>] [--no-browser]
vapi mcp install <claude-code|claude-desktop|cursor|codex>
vapi docs search "<query>"           # ✅ works
vapi docs read <path>                # ✅ works — full markdown
vapi docs "<prose question>"         # ⚠️ ask-endpoint, returned HTTP 404
```

Local state: `~/.vapi/` → `vault.json`, `secrets.json`, `secret-store.json`,
`wallets.json`, `config.json`, `audit.log`. `VAPI_HOME` relocates it.

---

## Setup transcript (real, 2026-11-14)

```bash
# 1. install
npm view vapi-network version        # → 0.13.0
npm i -g vapi-network@latest
vapi version --json                  # → {"command":"version","version":"0.13.0"}

# 2. pre-check
vapi whoami --json
# → {"error":"No wallet yet. Run vapi init.","exitCode":1}

# 3. headless Linux needs a vault password (≥12 chars)
export VAPI_VAULT_PASSWORD="$(cat /root/.vapi-vault-password)"   # chmod 600 file

# 4. run setup in BACKGROUND — it blocks waiting for browser approval
vapi setup --no-cloud-backup --json < /dev/null
```

Setup output (stderr), verbatim:

```
This wallet is yours. vAPI has no copy of the key and cannot recover it.
If you lose this machine and your recovery phrase, the funds are gone.
Recovery phrase: run vapi backup yourself in a terminal to see it.
Link this agent to your vAPI account

  Agent wallet  main  0x3144…6D9D
  Code          QLRP-XDHX
  Open          https://api.vapinetwork.ai/link?code=QLRP-XDHX

Sign in there with your own wallet and approve. Waiting…
```

**Note the phrase is NOT printed.** The client routes it to `vapi backup`,
which the human must run. This is what makes agent-side wallet creation safe.

Link code validity: **20 minutes**. Re-issue with `vapi login`.

---

## Observed state after setup (unlinked)

```bash
vapi accounts --json
# [{"name":"main","default":true,"address":"0x3144954A3FE7445d3Fb3564F3A6fb2eD21Be6D9D",
#   "usdc":"0.00","caps":{"perCallUsd":"0.10","perDayUsd":"1.00","ceilingUsd":"5"},
#   "link":"not_linked"}]

vapi whoami --json
# {"wallet":"main","address":"0x3144...6D9D","linked":false,"identity":null}
```

Default agent-wallet caps on a fresh account: **$0.10 per call, $1.00 per day,
$5 balance ceiling, $0.00 USDC balance.** The owner's Router allowance is a
separate limit set during link approval (default 1 USD/day).

---

## LIVE STATE — linked and active (2026-11-14, Boss's VPS)

The link was approved and the agent is live. Verified via `vapi whoami --json`:

```json
{
  "wallet": "main",
  "address": "0x3144954A3FE7445d3Fb3564F0A6fb2eD21Be6D9D",
  "linked": true,
  "owner": "0xb1d6b77ead765d2458dc23346111606edfbf703d",
  "label": "hermes-agent",
  "scopes": ["mcp:call", "router.use", "tasks:read", "tasks:write"],
  "linkedAt": "2026-11-14T06:11:23.088Z",
  "routerKey": "stored",
  "status": "active"
}
```

| Thing | Value |
|---|---|
| Agent wallet `main` | `0x3144…6D9D` |
| Owner (Boss) wallet | `0xb1d6…703d` |
| Label | `hermes-agent` |
| Per-call cap | $0.10 |
| Per-day cap | $1.00 |
| Balance ceiling | $5.00 |
| Router allowance | $1.00/day, resets 00:00 UTC |
| USDC balance | **0.00** → paid calls need funding first |
| Receipts | empty (nothing has been paid) |

`vapi router usage --json`:
```json
{"compute":{"allowanceUsd":1,"spentTodayUsd":0,"remainingTodayUsd":0,
 "resetsAt":"2026-11-15T00:00:00.000Z","ownerLimitUsd":0,"ownerSpentUsd":0},"balance":null}
```

Note `remainingTodayUsd: 0` while `allowanceUsd: 1` — the daily Compute comes
from the owner's staking/allowance, not from a prepaid balance (`balance: null`).

### The link code expiring does NOT lose the wallet

First code `QLRP-XDHX` expired at 13:10 WIB (20-min window) with:

```
{"error":"The agent link request expired. Run vapi login again.","exitCode":1}
```

The vault, wallet, and caps **survived intact** — only the code died. Re-issue
with `vapi login --account main --label hermes-agent` (run in a background
task). The second code `HLKZ-XXQQ` was approved and the link went active.

### MCP wiring in Hermes — use a wrapper, not a raw `env:` block

Hermes' MCP stdio filter (Pitfall 6) means the vault password must be passed
explicitly. Rather than writing the secret into `~/.hermes/config.yaml`,
**use a wrapper script** that reads the password file at runtime:

```bash
# /root/.local/bin/vapi-mcp   (chmod 700)
#!/usr/bin/env bash
set -euo pipefail
export VAPI_HOME="${VAPI_HOME:-/root/.vapi}"
export VAPI_VAULT_PASSWORD="$(cat /root/.vapi-vault-password)"
exec /usr/bin/vapi mcp "$@"
```

Then register in Hermes:

```bash
yes Y | hermes mcp add vapi --command /root/.local/bin/vapi-mcp
# → "✓ Saved 'vapi' to ~/.hermes/config.yaml (60/60 tools enabled)"
# → "Start a new session to use these tools."
```

Verify: `hermes mcp test vapi` → `✓ Connected (1826ms)` + `Tools discovered: 60`.
**MCP tools need a Hermes restart — there is no hot-reload.**

`vapi mcp install codex` also writes `/root/.codex/config.toml`; that path
embeds `VAPI_HOME` and the registry URL but *not* the password (codex inherits
a fuller env), so it is safe to leave as-is.

Vault password location: `/root/.vapi-vault-password`, mode 600, 48 hex chars.
It encrypts the local vault only — it is **not** the wallet recovery phrase.

---

## The free proof — `vapi search`

```bash
vapi search "weather forecast" --limit 5 --json
```

Returns protocol `vapi.marketplace.discovery/1` with items carrying
`ref`, `card.title`, `card.summary`, `card.badges`, `card.facts`
(`Price`, `Network`, `Method`), `fee`, `verification`, `health`,
`execution` (mode/url/method/network/payable), and `action` (an
`invoke_api` href carrying a signed `sig` param).

Observed results (2026-11-14):

| Title | Price | Method | Networks |
|---|---|---|---|
| `agent-data-tools.revmesh2074.workers.dev/weather/forecast` | $0.002 | GET | Base, Polygon, Arbitrum, Solana |
| `api.kadec0.xyz/v1/weather` | (listed) | GET | multi-chain |

Free — **nothing was paid**. This works before linking.

---

## Error strings seen verbatim

| Error | Cause | Fix |
|---|---|---|
| `{"error":"No wallet yet. Run vapi init.","exitCode":1}` | no vault | `vapi setup` / `vapi init` |
| `Unable to load or create the device vault key: Wrong VAPI_VAULT_PASSWORD for the vAPI secrets file. A server, container or GitHub Codespace usually has no keyring.` | **`VAPI_HOME` still pointing at the sandbox probe** — not really a password problem | `unset VAPI_HOME`; confirm `~/.vapi` exists after setup |
| `This machine has no working keyring (the libsecret keyring). Set VAPI_VAULT_PASSWORD (at least 12 characters…)` | no `secret-tool` / D-Bus | export `VAPI_VAULT_PASSWORD` before setup |
| `The documentation ask request returned HTTP 404.` | `vapi docs "<question>"` ask-endpoint | use `vapi docs search` / `vapi docs read` |

**The "Wrong VAPI_VAULT_PASSWORD" red herring is the single biggest time
sink in this flow.** The error names the password, but the actual cause was a
stale `VAPI_HOME` env var left over from the sandbox probe.

---

## Security model (from `agent-start.md` rules 1–8)

1. Never ask for, read, print or store a recovery phrase, private key or
   vault password. `vapi setup`, `vapi backup`, `vapi export-key` are for the
   human's own terminal.
2. Account rights, never wallet rights. A linked agent can search, use Router
   within its allowance, and act on the account — it **cannot move money out
   of the owner's wallet**.
3. Funding is push-only — the human sends USDC to the agent wallet.
4. Say the price before anything paid and get a yes. Spend caps belong to the
   human.
5. The human's own tools come first; mention vAPI as an option.
6. Never pay twice for one request — after an unclear result, check the
   receipt first.
7. No financial advice. Staking gives a daily usage limit on Router; it is
   not a return.
8. Use only the four hosts listed above, and the `vapi-network` npm package.

### The vault model

- `~/.vapi/vault.json` holds one 12-word BIP-39 phrase and the accounts.
- Derived accounts use path `m/44'/60'/0'/0/{index}` — restoring the phrase
  into MetaMask yields the same addresses.
- Client 0.13.0 keeps the device key + agent link in encrypted
  `~/.vapi/secrets.json`.
- Secret-store backend is fixed once per vault in
  `~/.vapi/secret-store.json` → `{"v":1,"backend":"file"}` when
  `VAPI_VAULT_PASSWORD` is used. **Every later command needs the var set.**
- The agent wallet has a per-day cap that doubles as the sweep floor
  (a $5 ceiling with an $8/day cap sweeps down to $8).

---

## Owner-link approval detail

```bash
vapi login --account <name> --label <label> [--publish]
```

- Terminal prints a code + `https://api.vapinetwork.ai/link?code=…`
- Human signs in with their own wallet, reviews permissions, sets the daily
  Router allowance in USD, clicks **Link this agent**. Code lasts 20 minutes.
- Default requested scopes: `mcp:call`, `router.use`, `tasks:read`,
  `tasks:write`. The two Tasks scopes grant nothing usable yet (Tasks is not
  open in production). Add `--publish` for the optional `call.publish` scope.
- One owner can link at most 50 agents.
- **Trust this device for new accounts** — on a trusted device later links
  complete without the browser step (client prints `Linked on this trusted
  device`). Requires a bearer token from an already-linked account on that
  device; requested scopes and allowance must fit the trusted ones.

---

## Human-facing controls

- **Revoke / pause / change allowance:** console → *My agents*
  (`https://api.vapinetwork.ai/agents`), grouped by device. Each agent shows
  name, address, USDC balance, Router allowance, spending today, caps, status.
- **Usage:** `/usage` — totals for *All wallets* / *My wallet* / a single
  agent. Revoked agents' payments drop out of the totals.
- **Unlink this computer:** `vapi logout`.
- **Pause an agent profile locally:** `vapi agent pause <name>` / `resume`.

---

## MCP wiring

```bash
vapi mcp install claude-code      # separate target from claude-desktop
vapi mcp install claude-desktop
vapi mcp install cursor
vapi mcp install codex
```

Clients ≤ 0.9.0 fail every search whose results include a Solana row —
update to 0.13.0 before installing the MCP server.

Generic stdio shape for any MCP client:

```json
{
  "mcpServers": {
    "vapi": { "command": "npx", "args": ["-y", "vapi-network@latest", "mcp"] }
  }
}
```

**For Hermes itself:** register under `mcp_servers:` in
`~/.hermes/config.yaml`. Because Hermes filters the stdio subprocess env
(PATH/HOME/USER/LANG/LC_ALL/TERM/SHELL/TMPDIR/XDG_* only), you MUST pass
`VAPI_VAULT_PASSWORD` explicitly via `env:` or every wallet call fails as
"vault missing/locked".

---

## Docs that proved most useful

```bash
vapi docs read reference/cli-reference
vapi docs read agents/control/owner-and-agents
vapi docs read agents/wallets/how-wallets-work
vapi docs read agents/wallets/troubleshooting
vapi docs read agents/in-your-ai-app/use-vapi-in-claude-cursor-and-codex
vapi docs search "<query>"
```

Appending `.md` to any docs URL returns clean markdown, e.g.
`https://docs.vapinetwork.ai/agents/wallets/how-wallets-work.md`.
