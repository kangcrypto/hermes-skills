---
name: agent-payment-network-onboarding
description: "Use when linking an agent to a paid-API network wallet."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [vapi, x402, usdc, agent-wallet, onboarding, mcp, payments]
    category: openclaw-imports
    related_skills: [agent-identity-airdrop-quests, native-mcp, link-legitimacy-triage]
---

# Agent Payment-Network Onboarding

Covers the class of task where **a human hands you an onboarding doc and asks
you to connect yourself to a network** where you hold your own wallet, act
inside the owner's allowance, and pay per request. Canonical instance:
**vAPI Network** (x402, USDC on Base). Other networks follow the same shape.

The vAPI instance of this flow is documented in
`references/vapi-network-2026-11.md` — commands, exact error strings, product
surface, observed outputs. This SKILL.md is the **class-level method** that
applies to any agent-onboarding network, and the pitfalls that are not
specific to one vendor.

---

## When to Use

Trigger this skill when the human asks you to **connect yourself to a network
that holds a wallet and pays per request**:

- "I have a <Network> account — read <onboarding doc> and connect yourself"
- "link your agent wallet to my account"
- "set up an agent that can pay for APIs / models with my allowance"
- Any onboarding doc for agents (`agent-start.md`, `SKILL.md`, `llms.txt`)
  that mentions a recovery phrase, x402, USDC, per-request payment, or an
  owner/agent link approval page.

Do **not** use it for: reading an API's docs (use the vendor's docs skill),
self-hosting your own proxy (use `9router`), or vetting an untrusted link
(use `link-legitimacy-triage` first).

---

## The three-party shape

Getting this wrong is the single biggest source of bad outcomes:

| Party | Holds | Can do | Never can |
|---|---|---|---|
| **You** (the agent) | A local agent wallet + vault | Search, pay for calls **from its own USDC**, call models within allowance | Touch the owner's wallet, raise your own caps |
| **Human** (owner) | The wallet with money, the account | Sign, approve links, set your caps, fund you | — |
| **Network** | Registry, x402 rail, docs | Execute payment, host MCP server | Recover your key |

**Three separate approval surfaces — never conflate them:**

1. **Owner-link approval** — one-time, browser, human's wallet signature. You
   *cannot* self-approve this. A short-lived code is minted by your terminal.
2. **Spend caps / allowance** — the human decides the ceiling; you report it
   and never raise it yourself.
3. **Per-call payment** — you pay, from USDC *the human pushed to your
   address*. Funding is always push-only; you never ask for wallet access.

The agent wallet has **its own** caps (per-call, per-day, balance ceiling) that
are independent of the owner's Router allowance. Two limit systems — report
both, in that order.

## Universal shape of an agent-onboarding doc

Vendor onboarding docs for agents ("agent-start.md", "SKILL.md", "llms.txt")
follow a predictable four-part arc. Recognise it and you can navigate an
unknown vendor doc without re-deriving the flow:

1. **Connect** — two paths: *you have a terminal* (Path A: install a CLI, link
   a local wallet, human approves in browser) vs *you don't* (Path B: add a
   remote MCP connector URL; the connector holds **no wallet, so it cannot
   pay** — free discovery only).
2. **Prove it works** — one **free** call (discovery/search is free by design).
3. **Explain** — one line per product.
4. **Let them choose** — then do exactly ONE thing they pick.

### Rules that hold across these networks

- **Never request, read, print, or store a recovery phrase, private key, or
  vault password.** Commands that reveal them are for the human's own terminal.
- **Account rights, never wallet rights.** A linked agent acts on the account
  within limits; it cannot move money out of the owner's wallet.
- **Funding is push-only.** The human sends USDC to *your* address.
- **Say the price before anything paid, and get a yes.** Spend caps belong to
  the human.
- **The human's own tools come first.** If they already have a key or tool for
  a service, use theirs and mention the network as an option.
- **Never pay twice for one request.** After an unclear result, check the
  receipt *first*.
- **No financial advice.** Don't predict token price or point value.
- **The CLI and the docs win** when the onboarding doc disagrees — and say so
  explicitly instead of silently diverging.

## The key trick: an agent CAN create a wallet safely

The scariest part of "connect yourself to a wallet network" is that wallet
creation usually prints a secret. Modern clients avoid this on purpose.
On vAPI, `vapi setup` prints:

```
This wallet is yours. vAPI has no copy of the key and cannot recover it.
If you lose this machine and your recovery phrase, the funds are gone.
Recovery phrase: run vapi backup yourself in a terminal to see it.
```

**The phrase is not printed.** The client deliberately routes it to a
human-run command. So the correct agent behaviour is:

- Run setup freely — the secret never enters your context.
- **Never** run `backup` / `export-key` / any phrase-revealing command
  yourself. If a secret must ever be read, the human runs it in their terminal.
- Confirm this behaviour **before** running the real command (see the sandbox
  probe below) so you never surprise a human with a leaked phrase.

## Workflow

### Step 0 — read the doc end-to-end, from a file

`web_extract` on a long onboarding doc **truncates mid-document** (the first
fetch of vAPI's agent-start.md stopped at a dangling "No"). Fetch to disk and
read the whole thing:

```bash
curl -sSL --max-time 30 https://<site>/agent-start.md -o /tmp/agent-start.md
wc -c /tmp/agent-start.md
```

Then read it with `read_file` (it gives line numbers and pagination). The
rules and the pitfalls live in the tail half of these docs — reading only the
top half is how you miss "never ask for the recovery phrase".

Discovery convention worth remembering — vendors usually publish three
complementary files: `<site>/agent-start.md` (for the human-to-agent
handoff), `<site>/SKILL.md` (the agent's own operating manual), and
`<site>/llms.txt` (index of everything else).

### Step 1 — install + version check

```bash
npm view <package> version          # latest published
npm i -g <package>@latest
<cli> version --json
```

Compare installed vs latest before proceeding. Vendor docs pin a
`client: 0.13.0` in frontmatter — that IS the version they validated against.

### Step 2 — probe in a throwaway vault FIRST

Before running the real setup, learn exactly what the command prints and
whether any secret leaks — without touching the production vault:

```bash
export VAPI_HOME=$(mktemp -d /tmp/probe.XXXXXX)   # vendor-specific: pick the
export VAPI_VAULT_PASSWORD="$(openssl rand -hex 16)"  # client-specific env
timeout 120 <cli> setup --no-cloud-backup --json < /dev/null
```

Then **grep the output for secret-shaped fields** before deciding it is safe:

```bash
grep -oE '"[a-zA-Z_]*(phrase|seed|mnemonic|secret|private|key)[a-zA-Z_]*"' out.txt | sort -u
```

**After the probe, `unset` every env var you set.** See Pitfall 1 — skipping
this is the single most expensive mistake in this flow.

### Step 3 — real setup, in the background, then surface the link immediately

Setup blocks waiting for a human to approve in a browser, so it cannot run in
the foreground.

- Use the harness's own background mode (`terminal(background=true)`), not a
  shell-level `nohup … &` wrapper — shell background wrappers are refused.
- The moment it prints the code + approval URL, **send it to the human in the
  same message**, with the expiry translated to their timezone (Boss: WIB).
  Link codes are typically valid ~20 minutes; a code that expires before it
  reaches the human is a wasted cycle.

### Step 4 — while waiting, run the FREE proof

Discovery/search is free and works **before** linking. Use it as the
"prove it works" step — never pay to prove a setup.

```bash
<cli> search "weather forecast" --limit 5 --json
```

Show name, price per request, and verification tier per result, and state
plainly that nothing was paid.

### Step 5 — verify the link, and read the address back

```bash
<cli> whoami --json      # linked, status, owner wallet address
<cli> accounts --json    # per-account caps, balance, link state
```

The owner address must be read back to the human **in short form** (first six
and last four characters) so they can compare it against their account menu.
An address, not a username. Never claim the link is live off your own say-so —
read the tool output.

### Step 6 — wire the tools into the host app

Vendor CLIs usually ship their own MCP installer with per-app targets
(`<cli> mcp install claude-code|claude-desktop|cursor|codex`). For **Hermes
itself**, register the stdio server under `mcp_servers:` in
`~/.hermes/config.yaml` instead — and see Pitfall 6 about the env filter.

### Step 7 — close with limits + undo

State what is set up, **every** applicable limit (per-call, per-day, balance
ceiling, Router allowance), where the human revokes/pauses the agent, and the
single command that unlinks the machine.

---

## Pitfalls

1. **A stale env var silently redirects the whole vault.** Setting
   `VAPI_HOME` (or the vendor's equivalent) for the sandbox probe and not
   unsetting it makes the *real* setup write to the sandbox, and the real run
   then fails with `Wrong VAPI_VAULT_PASSWORD for the vAPI secrets file` —
   naming the password when the real cause is the env var. The tell: `~/.vapi`
   does not exist at all. Always `unset` the probe vars and `echo $VAPI_HOME`
   to confirm before the real run.

2. **Headless Linux has no keyring.** Without `libsecret`/`secret-tool` and a
   D-Bus session, the client refuses to store the device key. Set the
   vendor's vault-password env var (≥12 chars) before setup; the choice is
   fixed per vault in `~/.vapi/secret-store.json` (backend `file`), and
   **every later command needs the var exported** — not just setup.

3. **Wrap vendor CLI calls in `timeout N` and `< /dev/null`.** Some subcommands
   block on network or keyring. Without a timeout the call can hang until the
   harness blocks it; with `< /dev/null` no interactive prompt can trap you.

4. **The vendor's own docs endpoint beats the hosted docs.** When web
   extraction is rate-limited, the CLI usually ships the docs:
   `vapi docs search "<query>"` and `vapi docs read <path>` return full
   markdown. But `vapi docs "<prose question>"` (the "ask" endpoint) can 404
   — that is a different endpoint, not a broken one. Fall back to
   `vapi docs read` / `vapi docs search`, then `curl` the `.md` variant of a
   docs page.

5. **Hosted doc pages have a markdown variant.** Appending `.md` to a
   docs URL (`…/agents/wallets/how-wallets-work.md`) returns clean markdown —
   a better fallback than the rendered page when extraction is blocked.

6. **Hermes' MCP stdio servers get a filtered environment.** Only
   `PATH, HOME, USER, LANG, LC_ALL, TERM, SHELL, TMPDIR, XDG_*` are inherited.
   A wallet-backed MCP server therefore cannot see your vault password unless
   you pass it explicitly via `env:` in `~/.hermes/config.yaml`. Symptom: the
   server starts but every call reports the vault as missing or locked.

7. **A link code is a one-shot, time-boxed artifact.** Surface it
   immediately, include the expiry in the human's timezone, and have a
   re-issue path ready (`<cli> login` for a fresh code).

8. **Search is free; do not pay to demonstrate setup.** Prove with discovery.

9. **Do not report "linked" without reading the tool output.** `whoami`
   showing `linked: true` and a `status` is the only evidence that counts.

10. **Say what the caps are, in the human's timezone and currency.** A
    one-line caps table beats prose.

---

## Verification checklist

- [ ] Doc read end-to-end from a file (not a truncated fetch)
- [ ] CLI installed, version == latest published
- [ ] Sandbox probe done; output checked for secret-shaped fields
- [ ] Probe env vars unset; vault dir confirmed clean
- [ ] Real setup run in background; code + URL + expiry sent to human
- [ ] One FREE search executed and shown, explicitly labelled unpaid
- [ ] After approval: `whoami` read back, owner address shown in short form
- [ ] Every cap stated (per-call, per-day, ceiling, allowance)
- [ ] Revoke location + unlink command given
- [ ] Any paid action: price stated and explicitly approved first

---

## Differentiation from neighbouring skills

| Skill | Covers | Does NOT cover |
|---|---|---|
| **this skill** | Linking an agent to a paid-API network: wallet creation, browser approval, caps, free proof, MCP wiring | The network's own docs/product depth; API research |
| `agent-identity-airdrop-quests` | Ed25519 DID identity + signed lobby check-ins for airdrop quests | Wallet-network linking, per-request USDC payment |
| `native-mcp` | Registering and debugging MCP servers in Hermes | Vendor onboarding flows, wallets, payment |
| `link-legitimacy-triage` | Vetting a shared link/post for scam risk | Connecting to a service you already trust |
| `9router` | Self-hosted LLM proxy you operate | Third-party agent networks, x402 payments |

---

## Companion files

- `references/vapi-network-2026-11.md` — the vAPI instance in full: product
  surface, CLI command map, setup transcript, exact error strings, security
  model, limits, doc URLs. Read this before touching the vAPI CLI.
- `scripts/vapi_preflight.sh` — read-only preflight probe: CLI presence,
  version vs npm latest, keyring availability, vault state on disk, link
  state, caps, and one free search. Pays nothing, signs nothing.
