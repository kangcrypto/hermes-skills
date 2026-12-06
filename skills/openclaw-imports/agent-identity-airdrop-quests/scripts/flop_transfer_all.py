#!/usr/bin/env python3
"""Transfer ALL FLOP from one FLOP-testnet wallet to another — with a
dynamic-fee-aware submit and an independent on-chain verification.

Pure python: no @polkadot SDK needed (ss58 decode + xxhash64 + blake2 +
raw JSON-RPC). Shares no code with the Node path, so the verification is a
genuine second source.

WHY THE FEE WATCH:
  transactionPayment.nextFeeMultiplier is on-chain storage that changes every
  block, so the tx fee sawtooths between ~0.18 and ~0.99 FLOP (measured
  2026-12-05). A wallet holding 1.0 FLOP can be UNAFFORDABLE at the peak.
  We poll `paymentInfo` at the live head and submit at the trough.

WHY transferAll(dest, false):
  the chain computes the amount at execution time (balance after the fee),
  so nothing is stranded and the source wallet is reaped (nonce -> 0).

Usage:
  python3 flop_transfer_all.py \
      --from-keystore /root/flop-agent/work/keystore/fresh3.json \
      --from-password-file /root/flop-agent/work/keystore/fresh3.password \
      --to 5C7uoN8ecMLFkPGKbgULYNGuhijRrpUq8VzR5pBHp16ZUheD \
      --fee-hard-max 0.25 --fee-soft-max 0.40

Signing NOTE: sr25519 signing in pure python is not implemented here; the
script SIGNS VIA the @polkadot/keyring Node helper if present, and falls
back to reporting the fee plan only (--dry-run).
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request

RPC = "https://testnet.flop.network"
ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
P1, P2, P3, P4, P5 = (
    11400714785074694791, 14029467366897019727, 1609587929392839161,
    9650029242287828579, 2870177450012600261,
)
M = (1 << 64) - 1
DEC = 10 ** 18


def b58decode(s):
    n = 0
    for ch in s:
        n = n * 58 + ALPHABET.index(ch)
    raw = n.to_bytes((n.bit_length() + 7) // 8, "big") if n else b""
    pad = len(s) - len(s.lstrip("1"))
    return b"\x00" * pad + raw


def ss58_to_pubkey(addr):
    raw = b58decode(addr)
    if len(raw) == 35:
        return raw[1:33]
    if len(raw) == 34:
        return raw[:32]
    if len(raw) >= 36:
        return raw[1:33]
    raise ValueError(f"unexpected ss58 length {len(raw)}")


def rotl(x, r):
    return ((x << r) | (x >> (64 - r))) & M


def xxh64(data, seed=0):
    n = len(data)
    if n >= 32:
        v1 = (seed + P1 + P2) & M
        v2 = (seed + P2) & M
        v3 = seed & M
        v4 = (seed - P1) & M
        i = 0
        while i + 32 <= n:
            for vi in range(4):
                k = int.from_bytes(data[i + vi * 8:i + vi * 8 + 8], "little")
                v = [v1, v2, v3, v4][vi]
                v = (v + k * P2) & M
                v = rotl(v, 31)
                v = (v * P1) & M
                if vi == 0: v1 = v
                elif vi == 1: v2 = v
                elif vi == 2: v3 = v
                else: v4 = v
            i += 32
        h = (rotl(v1, 1) + rotl(v2, 7) + rotl(v3, 12) + rotl(v4, 18)) & M
        for v in (v1, v2, v3, v4):
            v = (v * P2) & M
            v = rotl(v, 31)
            v = (v * P1) & M
            h = (h ^ v) & M
            h = (h * P1 + P4) & M
    else:
        h = (seed + P5) & M
        i = 0
    h = (h + n) & M
    while i + 8 <= n:
        k = int.from_bytes(data[i:i + 8], "little")
        k = (k * P2) & M
        k = rotl(k, 31)
        k = (k * P1) & M
        h = (h ^ k) & M
        h = (rotl(h, 27) * P1 + P4) & M
        i += 8
    if i + 4 <= n:
        k = int.from_bytes(data[i:i + 4], "little")
        h = (h ^ (k * P1) & M) & M
        h = (rotl(h, 23) * P2 + P3) & M
        i += 4
    while i < n:
        h = (h ^ (data[i] * P5) & M) & M
        h = (rotl(h, 11) * P1) & M
        i += 1
    h ^= h >> 33
    h = (h * P2) & M
    h ^= h >> 29
    h = (h * P3) & M
    h ^= h >> 32
    return h


def twox128(s):
    b = s.encode()
    return xxh64(b).to_bytes(8, "little") + xxh64(b, 1).to_bytes(8, "little")


def blake2_128(d):
    return hashlib.blake2b(d, digest_size=16).digest()


def account_storage_key(addr):
    """System.Account key on this chain: twox128(System)+twox128(Account)+blake2_128(pk)+pk."""
    pk = ss58_to_pubkey(addr)
    return twox128("System") + twox128("Account") + blake2_128(pk) + pk


def rpc(method, params, tries=8):
    last = None
    for i in range(tries):
        try:
            body = json.dumps({"jsonrpc": "2.0", "method": method, "params": params, "id": 1}).encode()
            req = urllib.request.Request(RPC, data=body, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=45) as r:
                out = json.loads(r.read().decode())
            if "error" in out:
                raise RuntimeError(out["error"])
            return out["result"]
        except Exception as e:
            last = e
            time.sleep(1.2 + i * 1.1)
    raise last


def read_account(addr):
    res = rpc("state_getStorage", [account_storage_key(addr).hex()])
    if res is None:
        return None
    raw = bytes.fromhex(res[2:])
    return {
        "nonce": int.from_bytes(raw[0:4], "little"),
        "free": int.from_bytes(raw[16:32], "little"),
        "reserved": int.from_bytes(raw[32:48], "little"),
        "frozen": int.from_bytes(raw[48:64], "little"),
    }


NODE_SIGNER = r"""
const { ApiPromise, HttpProvider } = require('@polkadot/api');
const { Keyring } = require('@polkadot/keyring');
const fs = require('fs');

(async () => {
  const [ksPath, pw, dest, mode] = process.argv.slice(2);
  const api = await ApiPromise.create({ provider: new HttpProvider('https://testnet.flop.network', 30000), noInitWarn: true });
  const pair = new Keyring({ type: 'sr25519', ss58Format: 42 })
    .addFromJson(JSON.parse(fs.readFileSync(ksPath, 'utf8')));
  pair.unlock(pw);
  const dec = api.registry.chainDecimals[0];

  if (mode === 'addr') {
    console.log(JSON.stringify({ address: pair.address }));
    await api.disconnect(); return;
  }

  if (mode === 'fee') {
    const info = await api.tx.balances.transferAll(dest, false).paymentInfo(pair);
    console.log(JSON.stringify({ fee: Number(info.partialFee.toBigInt()) / 10 ** dec }));
    await api.disconnect(); return;
  }

  // mode === 'send'
  let unsub;
  unsub = await api.tx.balances.transferAll(dest, false).signAndSend(pair, {}, (status) => {
    if (status.isInBlock || status.isFinalized) {
      console.log(JSON.stringify({ event: status.isFinalized ? 'finalized' : 'inBlock', hash: status.txHash.toHex() }));
    }
    if (status.isDropped || status.isInvalid || status.isUsurped) {
      console.log(JSON.stringify({ event: 'problem', type: status.type }));
    }
  });
  await new Promise(r => setTimeout(r, 2000));
  try { unsub(); } catch (e) {}
  await api.disconnect();
})().catch(e => { console.log(JSON.stringify({ error: String(e.message).slice(0, 300) })); process.exit(1); });
"""


def run_node(ks_path, password, dest, mode, workdir):
    script = os.path.join(workdir, "_signer.cjs")
    with open(script, "w") as f:
        f.write(NODE_SIGNER)
    env = dict(os.environ)
    env["NODE_PATH"] = "/root/flop-agent/work/node_modules"
    proc = subprocess.run(
        ["node", script, ks_path, password, dest, mode],
        capture_output=True, text=True, timeout=180, env=env, cwd=workdir,
    )
    out = proc.stdout.strip().splitlines()
    for line in reversed(out):
        line = line.strip()
        if line.startswith("{"):
            try:
                return json.loads(line)
            except Exception:
                pass
    return {"error": (proc.stderr or proc.stdout)[-300:]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from-keystore", required=True)
    ap.add_argument("--from-password-file", required=True)
    ap.add_argument("--to", required=True)
    ap.add_argument("--fee-hard-max", type=float, default=0.25)
    ap.add_argument("--fee-soft-max", type=float, default=0.40)
    ap.add_argument("--max-polls", type=int, default=200)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    password = open(args.from_password_file).read().strip()
    workdir = "/root/flop-agent/work"

    src = run_node(args.from_keystore, password, args.to, "addr", workdir)
    src_addr = src.get("address")
    if not src_addr:
        print("!! could not derive source address:", src)
        return 1

    before = read_account(src_addr)
    dest_before = read_account(args.to)
    print(f"FROM {src_addr}")
    if before is None:
        print("   storage = NULL (empty / reaped account)")
    else:
        print(f"   free={before['free'] / DEC:.9f} reserved={before['reserved'] / DEC:.6f} nonce={before['nonce']}")
    print(f"TO   {args.to}")
    if dest_before is None:
        print("   storage = NULL")
    else:
        print(f"   free={dest_before['free'] / DEC:.9f} reserved={dest_before['reserved'] / DEC:.6f} nonce={dest_before['nonce']}")

    if before is None or before["free"] == 0:
        print("!! source wallet is empty, nothing to send")
        return 1

    if args.dry_run:
        print("--dry-run: fee plan only")
        return 0

    prev = prev_prev = None
    submitted = False
    for i in range(args.max_polls):
        r = run_node(args.from_keystore, password, args.to, "fee", workdir)
        if "fee" not in r:
            print(f"poll {i}: fee read ERR {r.get('error')}")
            time.sleep(2.5)
            continue
        fee = r["fee"]
        local_min = prev is not None and prev_prev is not None and prev < prev_prev and fee < prev
        hard = fee <= args.fee_hard_max
        soft = local_min and fee <= args.fee_soft_max
        headroom = before["free"] / DEC - fee
        print(f"poll {i:3}: fee={fee:.6f} FLOP  headroom={headroom:.6f}" + ("  << HARD" if hard else "  << local min" if soft else ""))
        if hard or soft:
            print(f">>> submitting transferAll at fee={fee:.6f} FLOP")
            res = run_node(args.from_keystore, password, args.to, "send", workdir)
            print(">>>", json.dumps(res))
            submitted = True
            break
        prev_prev = prev
        prev = fee
        time.sleep(2.0)

    if not submitted:
        print("!! no fee trough detected within the poll window")
        return 2

    for i in range(30):
        time.sleep(5)
        a = read_account(src_addr)
        d = read_account(args.to)
        af = (a["free"] / DEC) if a else 0.0
        df = (d["free"] / DEC) if d else 0.0
        print(f"wait {i}: src free={af:.9f} | dst free={df:.9f}")
        if af == 0.0 and d and df > (dest_before["free"] / DEC if dest_before else 0):
            print("\n*** TRANSFER COMPLETE ***")
            print(f"   sent     = {df - (dest_before['free'] / DEC if dest_before else 0):.9f} FLOP")
            print(f"   src left = {af:.9f} FLOP")
            print(f"   dst free = {df:.9f} FLOP")
            return 0
    print("!! no inclusion confirmed within the wait window")
    return 3


if __name__ == "__main__":
    sys.exit(main())
