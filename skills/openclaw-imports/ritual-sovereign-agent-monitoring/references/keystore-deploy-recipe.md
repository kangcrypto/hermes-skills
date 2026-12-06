# Ritual SovereignAgent Deploy Recipe (verified 2026-06-26)

The end-to-end flow Boss used to deploy
`0x76adef55BDCD76A6d690734dFFB129Be6530F690`. Reproducible for new agents
(`adam-agent-2`, etc.) by changing the `SALT` in `.env`.

## Prerequisites

- Foundry installed at `~/.foundry/bin/` (NOT on PATH by default in Hermes
  subprocess shells — hardcode the absolute path)
- Python venv with `eth_account`, `eciespy`, `web3`, `eth_abi` (used
  `/tmp/ethvenv/` for this deploy)
- Owner wallet has at least 5 RITUAL (claimed via Discord gift code,
  no public faucet API)
- Repo: `github.com/zunmax/ritual-agent-deployment` (35KB shell script
  + Windows `.ps1` mirror)

## Step 1 — Clone the deploy repo

```bash
cd /tmp
git clone https://github.com/zunmax/ritual-agent-deployment.git
cd ritual-agent-deployment
```

Inspect `run.sh` before running. It installs foundry, generates a
keystore, signs the deploy tx, and broadcasts. Clean — no obfuscation,
no suspicious patterns.

## Step 2 — Generate the owner wallet (or import existing)

```bash
# New wallet
python3 -c "
from eth_account import Account
acct = Account.create()
print('address:', acct.address)
print('private_key:', acct.key.hex())
"

# OR import an existing key
cast wallet import ritual-deployer --private-key 0x<YOUR_KEY> \
    --keystore-dir ~/.foundry/keystores/ \
    --unsafe-password 'testnetburner'  # only testnet
```

The keystore ends up at `~/.foundry/keystores/ritual-deployer` with the
password you supplied. **Never use the `--private-key` flag in production
without `--keystore-dir`** — it leaves the key in your shell history.

## Step 3 — Set up `.env` from `.env.example`

```bash
cp .env.example .env
# Edit .env: set SALT=adam-agent-2 (changing salt = new agent address)
```

The salt deterministically derives the agent address via CREATE2 (or
the equivalent in the Ritual contract). Same salt → same address on
the same chain. **Do not reuse a salt that has already been deployed
unless you want the same address** (and you'll get the same agent
back, which may have leftover state).

## Step 4 — Patch `run.sh` for stdin password supply

The upstream script has `< /dev/tty` after the keystore-password prompt,
which works for interactive shells but FAILS in Hermes's subprocess
environment (no `/dev/tty` allocated). The patch:

```bash
# Backup first
cp run.sh run.sh.bak

# Remove the < /dev/tty redirect so password can be piped via stdin
sed -i 's/ < \/dev\/tty//g' run.sh
```

Then run with password piped:

```bash
echo 'testnetburner' | bash run.sh
```

## Step 5 — Fund the owner wallet

- 5 RITUAL came from Boss's Discord gift code claim
- Verify balance: `cast balance <OWNER_ADDRESS> --rpc-url https://rpc.ritualfoundation.org`
- Send ~0.01 RITUAL to cover deploy gas (the deploy tx itself costs a
  fraction of a cent in testnet RITUAL but the wallet needs some
  initial balance for gas)

## Step 6 — Deploy

```bash
echo 'testnetburner' | bash run.sh
```

Output ends with something like:

```
Deploy tx: 0xcbcb46bfcfc345d521f80b79042bc02d1...073c
Block:     38101238
Harness:   0x76adef55BDCD76A6d690734dFFB129Be6530F690
```

## Step 7 — Verify state

```bash
CAST=/root/.foundry/bin/cast
HARNESS=0x<address>
RPC=https://rpc.ritualfoundation.org

$CAST call $HARNESS 'nextSeriesId()(uint64)' --rpc-url $RPC
# expected: 3 (initialization values)

$CAST call $HARNESS 'wakeMode()(uint8)' --rpc-url $RPC
# expected: 1 (armed)

$CAST storage $HARNESS 0 --rpc-url $RPC
# should show owner in lower 20 bytes, wakeMode=1 at byte 0
```

## Step 8 — Topup the agent harness

The agent pays gas for wakes out of its OWN balance, not the owner's.

```bash
# Topup 0.25 RITUAL — enough for ~17 wakes at the default schedule
cast send $HARNESS --value 250000000000000000 --rpc-url $RPC \
    --private-key 0x<OWNER_KEY>
```

(For testnet only — `--private-key` is fine here because the key is the
disposable deployer key.)

Verify:

```bash
cast balance $HARNESS --rpc-url $RPC
# should show ~0.255 RITUAL (0.25 sent + dust)
```

## When to re-deploy vs topup

| Symptom | Action |
|---|---|
| Agent balance drained but `nextSeriesId` frozen | Topup. Keeper is alive, just out of gas. |
| `nextSeriesId` has advanced past the initial value at least once | Healthy. Topup and continue. |
| Agent balance drained AND `nextSeriesId` still frozen after 1+ hour AND `cast nonce $HARNESS == 1` | Re-deploy with new SALT (`adam-agent-2`). The keeper is not picking up this specific agent. |
| Owner wallet < 0.5 RITUAL | Stop. Need new faucet claim before any further deploy/topup. |

## Files Boss left around (2026-06-26 deploy)

```
/tmp/ritual-agent-deployment/run.sh          # patched, no < /dev/tty
/tmp/ritual-agent-deployment/run.sh.bak      # original backup
/tmp/ritual-agent-deployment/.env            # SALT=adam-agent-1
~/.foundry/keystores/ritual-deployer         # encrypted, password testnetburner
/tmp/ethvenv/                                # Python venv with eth deps
/tmp/gen_wallet.py                           # wallet gen helper
/tmp/topup-agent.sh                          # topup wrapper
/tmp/run-ritual-deploy.sh                     # stdin-piped wrapper
/tmp/ritual-deploy-wrapper.sh                 # the actual wrapper that worked
```

If a future session needs to re-run the flow, these helpers are still
on disk and reusable. Don't regenerate unless they break.