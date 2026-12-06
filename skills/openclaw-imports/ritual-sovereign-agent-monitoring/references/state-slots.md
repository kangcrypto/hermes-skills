# SovereignAgent — Storage Slot Decode

The SovereignAgent contract (Ritual Chain testnet) does not publish a
clean ABI. Function selectors like `PROMPT()(string)` revert with
"execution reverted: error code 3". Use **raw `cast storage` reads** to
inspect state — the layout is stable across Boss's deployed agents.

## Slot map (verified 2026-07-03 against `0x76adef55BDCD76A6d690734dFFB129Be6530F690`)

| Slot | Field | Encoding |
|---|---|---|
| `0x0` | `owner` + `wakeMode` | Last 20 bytes = `address owner` (160 bits). Upper 96 bits packed: high byte is `uint8 wakeMode` (0=paused, 1=armed, 2=...). See decode below. |
| `0x2` | last-series / schedule range | `(uint128)(someIdA) << 128 | (uint128)(someIdB)` — appears to encode the [startId, endId) range of the most recent committed batch |
| `0x3` | `nextSeriesId` | Plain `uint64` (top 192 bits zero). Stays at 3 immediately post-deploy — has not been touched by any wake event for Boss's agent since 2026-06-27 |
| `0x7` | `keeper` address | Last 20 bytes = address of the **official Ritual keeper** (`0x9dc11412391dc3edf59811fc9ee7bebfd41c8b4c` for Boss's agent). Boss's agent is NOT self-keeped — the Ritual network's keeper is responsible for waking it. |

## Slot 0 decode (worked example)

Raw: `0x000000000000000000000101ac4f2869622ae8d9ec8af8332bc5c4e0157d07c9`

```python
data = bytes.fromhex("000000000000000000000101ac4f2869622ae8d9ec8af8332bc5c4e0157d07c9")
owner = "0x" + data[12:].hex()        # "0xac4f2869622ae8d9ec8af8332bc5c4e0157d07c9"
wake_mode_top = data[0]               # 0x01 = armed
```

So slot 0 packs `(uint8 wakeMode)(uint96 padding)(address owner)` — note
the **wakeMode is the FIRST byte of the slot**, not the last. This is
the opposite of how Solidity typically packs storage (right-aligned).
The Ritual contract likely uses a custom layout or a struct that
explicitly encodes wakeMode at the top.

## How to read state in Python (no `cast` required for ABI-free reads)

```python
import subprocess
CAST = "/root/.foundry/bin/cast"
RPC = "https://rpc.ritualfoundation.org"
HARNESS = "0x76adef55BDCD76A6d690734dFFB129Be6530F690"

def storage(slot):
    r = subprocess.run([CAST, "storage", HARNESS, hex(slot), "--rpc-url", RPC],
                       capture_output=True, text=True, timeout=20)
    return r.stdout.strip()

s0 = storage(0)
data = bytes.fromhex(s0[2:])
owner = "0x" + data[12:].hex()
wake_mode = data[0]
print(f"owner: {owner}, wakeMode: {wake_mode}")

s3 = storage(3)
next_series_id = int(s3, 16)
print(f"nextSeriesId: {next_series_id}")

s7 = storage(7)
keeper = "0x" + bytes.fromhex(s7[2:])[12:].hex()
print(f"keeper: {keeper}")
```

## What's NOT in storage (and where to look instead)

| Question | Storage slot? | Alternative |
|---|---|---|
| Has the agent woken even once? | No — `nextSeriesId` only increments on a settled wake | `eth_getLogs` on the **mailbox / inbox contract** (not the harness). The harness emits no events; the InboxUpdate event is emitted by a sibling contract Boss hasn't deployed against |
| What was the LLM prompt? | Probably yes, but layout unknown | If Boss needs this, deploy a fresh agent with `cast run --debug` or read the bytecode at specific ranges. Has not been needed yet |
| How much RITUAL has been spent on wakes? | No single slot | Diff: `initial_topup - current_balance` = total drained (best-effort since deploy fees also drain) |
| When was the agent last woken? | No timestamp slot found | Read the **mailbox contract's** `latestUpdate` — Boss would need its address, which BlockScout's `/transactions` tab reveals from the deploy tx |

## When slot layout changes

The layout above is observed, not contractually guaranteed. If a fresh
agent (new salt) shows a different slot encoding, the contract source
has been updated. Re-derive by deploying a known-state agent (e.g.
`wakeMode=0`, owner=zero, then transition to `wakeMode=1`, owner=real)
and diffing the slots before/after.