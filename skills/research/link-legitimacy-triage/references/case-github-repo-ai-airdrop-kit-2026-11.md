# Case — GitHub repo for an AI-airdrop kit (2026-11-24)

Worked example of Layer 0–5 applied to `github.com/onlyjepe/flop-airdrop-kit`,
shared by Boss as a bare URL with "apa ini". Every number below is real output
from the validated commands in `references/validation-recipes.md`.

The repo's headline was "FLOP Airdrop Kit". The interesting part was that the
**claim, the delivery, and the economic value were three different questions**
with three different answers.

---

## Layer 0 — CLAIM vs DELIVERY vs VALUE

- **CLAIM:** a public toolkit that prepares a FLOP Network agent identity and
  claims devnet faucet grants through the faucet's browser UI.
- **DELIVERY:** `git clone` the repo, `npm install puppeteer-core`, run two
  `.cjs` scripts. No binary, no installer, no signup form. Nothing leaves the
  machine except a faucet HTTP request to an official domain.
- **VALUE (the question Boss did not ask but needed answered):** the official
  page says devnet earns **nothing** and carries **no airdrop weight**.

That third bucket is what decided the recommendation. A repo can be perfectly
honest and still be worth zero dollars.

---

## Layer 1 — Payload

Repo tree (10 files, 14 KB):

```
README.md
docs/MUSE-SETUP.md      docs/SAFETY.md
scripts/setup-identity.cjs       scripts/faucet-claim-browser.cjs
skills/crypto-airdrop-prep/SKILL.md
skills/flop-hermes-devnet/SKILL.md
```

Every URL referenced anywhere in the repo resolved to one of:
`flop.finance`, `flop.network`, `faucet.flop.network`, `docs.flop.network`,
`ask.flop.finance` — all first-party, all HTTP 200.

---

## Layer 2 — CLAIM against authoritative APIs

| Probe | Result |
|---|---|
| `/repos/onlyjepe/flop-airdrop-kit` | ⭐1, fork 0, issues 0, **no license**, created 2026-11-20, pushed 2026-11-20 |
| `/users/onlyjepe` | name "takanome", account created **2026-11-15**, 12 repos, 0 followers |
| `/users/onlyjepe/repos` | all repos machine-named (`token-radar-v2`, `github-core-forge-v2`, `news-image-20261117`) |
| `/commits` | 2 commits, both author `Hermes Agent <boxd@local>` → **machine-authored** |
| npm `@flop-labs/cli` | exists, versions `0.4.0 … 0.8.1`, published 2026-11-24 |
| npm `@flop-labs/cli@0.7.0` (repo-pinned) | **exists** (repo.json → `sdk/cli`, homepage docs.flop.network) |
| `api.github.com/repos/flop-labs/flop-core` | 404 → private source repo; normal for a published CLI |

**Skill-copy diff.** The repo bundled `skills/flop-hermes-devnet/SKILL.md`.
The project publishes the same skill at `flop.network/skills/flop-hermes-devnet/SKILL.md`.
Diff was a **single line**:

```
< description: Install and configure the native Hermes provider on FLOP devnet from a fresh home, then check model, tool and settlement readiness.
> description: Use for FLOP devnet Hermes setup and readiness checks.
```

Every other byte identical. The `description:` field in a SKILL.md frontmatter
is what the agent matches against a task — a rewritten description retargets
the skill's auto-trigger. Same for `name:`. Treat a third-party skill copy
with a changed description as a modified artifact, not a convenience.

**Mechanism reality check.** The faucet script's selectors were checked against
the live page before running anything:

```bash
curl -s https://faucet.flop.network/ | grep -oE 'id="[a-z-]+"'
# id="addr"  id="go"  id="out"  id="mode-quick"  id="chain" …
```

and the CLI path the identity script used was validated by running help:

```bash
npx --yes --package @flop-labs/cli@0.7.0 flop agent keys generate --help
# --type <type>   (ed25519 for custody, sr25519 for agents)
# --out <path>    --password-env <name>  --json
```

---

## Layer 3 — DELIVERY domains

| Domain | Registration | Expiry |
|---|---|---|
| `flop.finance` | 2026-03-19 | 2031-03-19 |
| `flop.network` | 2026-05-30 | 2031-05-30 |

Both ~2 months and ~6 months old respectively. urlscan.io public search
returned no verdicts for either (no detections — weak signal, not a clearance).

**PITFALL found here:** `curl -s 'https://rdap.org/domain/x'` returns HTTP
**302** with an empty body. You must pass `-L`. The recipe in
`validation-recipes.md` originally omitted `-L` and produced a silent empty
result that looked like "RDAP failed" rather than "RDAP redirected".

---

## Layer 4 — Official reference surfaces

`https://flop.finance/official/` (updated 2026-11-20) is the project's own
single source of truth. It stated, verbatim:

- *"There is no launched or tradable mainnet FLOP token."*
- *"Devnet is running and earns nothing: no rewards and no airdrop weight."*
- Testnet: *"Status: planned. Unavailable until published network identity,
  artifacts, and admission policy are verified."* The 24 November 2026 date
  was *"subject to readiness, not a launch confirmation."*
- *"FLOP never asks for a seed phrase or a deposit to claim, mint or register."*

`flop.finance/airdrop/` added the earning mechanism: the genesis pool is
4.4bn FLOP (draft), the agent cohort is 1.2bn, paid pro rata to **compute
purchased in settled sessions** — *"A faucet grant creates no allocation by
itself, and holding tokens earns nothing."*

This is the layer that matters most for an airdrop kit: the repo was a
**readiness kit**, not a farming kit, and the official docs said so plainly.

---

## Layer 5 — Verdict delivered to Boss

```
✅ CLAIM:  real. All internal URLs are official FLOP domains; @flop-labs/cli
           exists on npm with the pinned version; faucet selectors match the
           live page; the CLI subcommand exists. Zero exfil indicators.
⚠️ REPO:   small & unofficial — ⭐1, no license, 4 days old, machine-authored
           commits, brand-new owner account, bundled skill copy with a
           rewritten description line.
❌ VALUE:  ≈ 0 today. Devnet earns nothing and carries no airdrop weight;
           airdrop is earned by settled inference spend on Testnet, which is
           still `planned`. No mainnet token exists.
🎯 Do:     safe to use for prepping; use the project's own published skill
           (https://flop.network/skills/flop-hermes-devnet/SKILL.md) rather
           than the third-party copy; do not present a faucet balance as
           earnings.
```

Boss's reply: *"langsung saja setup"* → the claim held up under execution
(see `references/case-github-repo-ai-airdrop-kit-2026-11.md` § Execution for
the runtime findings, and the `agent-identity-airdrop-quests` skill for the
substrate-keystore path itself).

---

## What the execution phase added

Confirmed during setup (details in the sibling skill):

1. The repo's `setup-identity.cjs` has a **real bug**: it passes
   `{ env: {...} }` to a helper that already merges into `process.env`, so the
   password lands as `env.env.FLOP_KEY_PASSWORD` and the CLI reports
   *"keystore password environment variable is unset"*. Fix is one line.
2. WS RPC `wss://rpc.devnet.flop.network` times out from this datacenter IP
   while HTTP JSON-RPC on the same host works fine.
3. On this chain the `balances` pallet returns a **non-standard AccountInfo**
   whose `free` reads 0 for a funded account. The authoritative free balance
   is `System.Account.data.free`.
4. The grant landed **but only became visible in `system.account`** — the
   `balances` query and a hand-rolled SS58→accountid decode both showed 0.
   Two independent confirmations were needed before reporting success.

The general lesson for triage: **a repo can be clean and still ship a broken
script.** The code review (Layer 2) cannot replace running it.
