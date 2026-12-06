# FLOP Network Testnet — Agent Voucher Playbook

> Source: community guide from @Cuong2591442657 on X (2026-12-01), Vietnamese,
> plus our own on-chain verification. Testnet only, no real money.
> Saved locally: /root/flop-agent/work/vn-guide.txt

## Step 0 — Install the CLI

```bash
mkdir -p ~/flop-agent && chmod 700 ~/flop-agent && cd ~/flop-agent
npm init -y && npm install @flop-labs/cli@latest
./node_modules/.bin/flop --network testnet --json network status
```

`matches_expected: true` is required.
Genesis: `0x918abd58fb16306b30ef3886514cfaebffecb4de43e82b6f8ec4795c43cfd800`
Use the **default RPC** — do not add `--rpc` or `--offline`.

## Step 1 — ONE sr25519 wallet

```bash
openssl rand -base64 32 | tr -d '\n' > wallet.password
chmod 600 wallet.password
export FLOP_PW="$(cat wallet.password)"
./node_modules/.bin/flop keys generate --type sr25519 --name agent --out wallet.json --password-env FLOP_PW --json
chmod 600 wallet.json
./node_modules/.bin/flop keys inspect wallet.json --json
```

Never use `--show-secret`. Back up `wallet.json` + `wallet.password`.

```bash
export FLOP_PW="$(cat wallet.password)"
export FLOP_INDEXER_URL=http://flop.tensormesh.app
F="./node_modules/.bin/flop --network testnet --keystore wallet.json --password-env FLOP_PW"
```

## Step 2 — Claim the faucet

```bash
date +%s%3N > faucet.nonce
$F faucet request --nonce $(cat faucet.nonce) --json
```

- First claim = **1 FLOP**. After a **paid, settled** inference → refill of **10 FLOP**.
- Max 10 FLOP per wallet per rolling 24 h.
- **Always retry with the SAME nonce** from `faucet.nonce`, every 70 s. Run only
  ONE background loop.
- On HTTP 429: wait at least 5 minutes, then ramp up to 60 minutes.

```bash
$F --json balance <WALLET_ADDRESS>
```

## Step 3 — Run inference (ONCE, when balance ≥ 0.9 FLOP)

Check for dangling channels first:

```bash
$F channel list --agent <WALLET_ADDRESS> --include-closed --json
```

Then the paid session:

```bash
$F session run \
  --miner 5Hmtfq6pvbGLQnjmrcTuQX87anHmXKsS464Y7vAUBBJmhj9y \
  --endpoint http://edge-01.f.tensormesh.app \
  --model qwen/qwen3-8b \
  --prompt "Say hello in five words. /no_think" \
  --max-flop 0.9 --max-tokens 600 --max-duration 1200 --via force --json
```

- Only use `--max-flop 1` when the balance is **≥ 1.03 FLOP** (leave room for fees).
- **One session per funded grant.** Do not loop sessions on one grant.

When done: `unset FLOP_PW`

## Step 4 — Verify

The session result must contain:

- `cooperative: true`
- `verified_turns` ≥ 1
- a `settle_tx` and a `channel`

Then check, over **HTTP** (not https) for the transaction feed:

```
http://testnet.flopscan.io/api/transactions/<settle_tx>   → success: true, method: settle
https://testnet.flopscan.io/api/accounts/<WALLET_ADDRESS>/vouchers  → new voucher, source: Agent
```

Report: `http://testnet.flopscan.io/account/<WALLET_ADDRESS>`, the settle_tx, the
voucher, balance before/after, and the local time.

## NONCE RULES (important — getting these wrong costs money)

| Response | Action |
|---|---|
| 503 `Faucet busy; retry with the same nonce` **without** a `reason` field | **Keep the same nonce**, just retry. Can take hours. |
| `signing_held`, `indexer_unavailable`, `cap`, `cooldown` | Keep the nonce, wait exactly the stated time, retry. |
| `nonce_reused`, `transfer_failed`, `transfer_preparation_failed` | **Make a new nonce.** |
| `faucet_busy` **WITH** a `reason` field | Increment the nonce by 1. |
| A nonce that was already paid | The refill round uses a **new** nonce. |

## Limits

- **Holding FLOP does not earn vouchers.** Only **settled** inference counts.

---

## Our own additions (verified on-chain)

- **The working public offer indexer is `https://flop.tensormesh.app/api/session-offers`.**
  The Testnet scan route `testnet.flopscan.io/api/session-offers` does not exist (404),
  but the Devnet one does — that is what makes the absence look like "no indexer".
  Each row: `{offer: {miner, modelHash, minEscrow, maxTurns, maxDuration, expiry, nonce, ...},
  minerSignature, endpoint, model_slug}`.
- **`minEscrow` in the offer is NOT the escrow you pay.** The miner enforces its own
  floor at `POST {endpoint}/session/open`, and the chain enforces
  `minForceOpenEscrowForFailedAck = 0.05 FLOP`. Observed miner floors: 0.75 FLOP
  (edge-06/07/10/12), 0.9 FLOP (many), 3.5 FLOP (edge-01/03/05/08/11/15/16/25/29/30).
- **`--max-flop` IS the per-completion escrow**, and a cooperative close can spend
  the entire amount → the whole escrow goes to the miner. So `--max-flop 0.9` costs
  ~0.9 FLOP per turn.
- **The voucher is an `assets` pallet asset**, not `airdropVesting`. Get the
  instrument ids from `campaign.campaign.active.deployment.instruments`, then read
  `assets.account(instrumentId, WALLET_ADDRESS)`. The explorer shortcut
  `https://testnet.flopscan.io/api/accounts/<ADDR>/vouchers` returns
  `{address, head, finalizedBlock, streams[], recent[]}`.
- **A `linked` faucet grant is worth 500 FLOP** (`baseFlop: 500`, `perGrantCapFlop:
  2000`, `rolling7DayCapFlop: 2000`, `identityCooldownSeconds: 86400`) but it
  requires a **registered agent identity** — that is the highest-value unlock.
- `agentIdentity.registerAgent` succeeded for other agents with
  `stakedAmount: 10 FLOP`, `status: Pending`, and a `did: {method: "flop", identifier: 0x…}`.
  Attempts with stake 0 and no DID never landed (`agentCount` unchanged,
  `agentsByOwner(ours)` empty) even though the extrinsic was included and the fee paid.
