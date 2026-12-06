#!/usr/bin/env python3
"""Scan FLOP testnet miners + live signed offers and decide whether a spend is
affordable -- WITHOUT spending anything and WITHOUT touching any key.

Joins https://flopmesh.com/api/miners (endpoints + health) with
https://mailbox.testnet.flop.network/api/session-offers (short-lived signed
offers) on the `miner` ss58, applies the filter rules that decide whether a
session can actually reach PAID, and prints an affordability verdict against the
wallet's free balance.

Usage:
    python3 flop_scan_miners_offers.py --addr <ss58>
    python3 flop_scan_miners_offers.py --addr <ss58> --pages 6 --json
    python3 flop_scan_miners_offers.py --addr <ss58> --min-turns 8 --fee-reserve 0.4

Exit codes:
    0  at least one candidate is affordable
    1  candidates exist but none is affordable (needs more capital)
    2  no candidate passes the filters right now (retry later)
    3  network/parse error

Read-only: HTTP GETs only. Stdlib only (urllib/json). No signing, no tx.
See references/flop-testnet-spend-lane-and-sdk-pin-2026-12-04.md for the rules.
"""
import argparse
import json
import sys
import urllib.request

UA = {"user-agent": "flop-agent/1.0"}
MESH = "https://flopmesh.com/api/miners"
OFFERS = "https://mailbox.testnet.flop.network/api/session-offers"
CHANNELS = "https://testnet.flopscan.io/api/compute-channels"
SPEND = "https://testnet.flopscan.io/api/accounts/{addr}/inference-spend"
LIMITS = "https://faucet.flop.network/limits"


def get(url, timeout=30):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def flop(x):
    try:
        return int(x) / 1e18
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------------------
# Authoritative free-balance read: System.Account.data.free
#
# The `balances` pallet's `free` field is broken on this chain (always 0), so
# every read must go through System.Account. Its storage key on THIS chain is
#     twox128("System") + twox128("Account") + blake2_128(pubkey) + pubkey
# (80 bytes — the tail is blake2_128 + the raw pubkey, NOT blake2_256).
# A wrong key returns null, which looks like "account does not exist".
# ---------------------------------------------------------------------------
import hashlib

_ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
_P1, _P2, _P3, _P4, _P5 = (
    11400714785074694791, 14029467366897019727, 1609587929392839161,
    9650029242287828579, 2870177450012600261,
)
_M = (1 << 64) - 1
RPC = "https://testnet.flop.network"


def _b58decode(s):
    n = 0
    for ch in s:
        n = n * 58 + _ALPHABET.index(ch)
    raw = n.to_bytes((n.bit_length() + 7) // 8, "big") if n else b""
    return b"\x00" * (len(s) - len(s.lstrip("1"))) + raw


def _ss58_pubkey(addr):
    raw = _b58decode(addr)
    if len(raw) == 35:
        return raw[1:33]
    if len(raw) == 34:
        return raw[:32]
    if len(raw) >= 36:
        return raw[1:33]
    raise ValueError("unexpected ss58 length %d" % len(raw))


def _rotl(x, r):
    return ((x << r) | (x >> (64 - r))) & _M


def _xxh64(data, seed=0):
    n = len(data)
    if n >= 32:
        v1 = (seed + _P1 + _P2) & _M
        v2 = (seed + _P2) & _M
        v3 = seed & _M
        v4 = (seed - _P1) & _M
        i = 0
        while i + 32 <= n:
            for vi, v in enumerate((v1, v2, v3, v4)):
                k = int.from_bytes(data[i + vi * 8:i + vi * 8 + 8], "little")
                v = (v + k * _P2) & _M
                v = _rotl(v, 31)
                v = (v * _P1) & _M
                if vi == 0: v1 = v
                elif vi == 1: v2 = v
                elif vi == 2: v3 = v
                else: v4 = v
            i += 32
        h = (_rotl(v1, 1) + _rotl(v2, 7) + _rotl(v3, 12) + _rotl(v4, 18)) & _M
        for v in (v1, v2, v3, v4):
            v = (v * _P2) & _M
            v = _rotl(v, 31)
            v = (v * _P1) & _M
            h = (h ^ v) & _M
            h = (h * _P1 + _P4) & _M
    else:
        h = (seed + _P5) & _M
        i = 0
    h = (h + n) & _M
    while i + 8 <= n:
        k = int.from_bytes(data[i:i + 8], "little")
        k = (k * _P2) & _M
        k = _rotl(k, 31)
        k = (k * _P1) & _M
        h = (h ^ k) & _M
        h = (_rotl(h, 27) * _P1 + _P4) & _M
        i += 8
    if i + 4 <= n:
        k = int.from_bytes(data[i:i + 4], "little")
        h = (h ^ (k * _P1) & _M) & _M
        h = (_rotl(h, 23) * _P2 + _P3) & _M
        i += 4
    while i < n:
        h = (h ^ (data[i] * _P5) & _M) & _M
        h = (_rotl(h, 11) * _P1) & _M
        i += 1
    h ^= h >> 33
    h = (h * _P2) & _M
    h ^= h >> 29
    h = (h * _P3) & _M
    h ^= h >> 32
    return h


def _twox128(s):
    b = s.encode()
    return _xxh64(b).to_bytes(8, "little") + _xxh64(b, 1).to_bytes(8, "little")


def _rpc(method, params, tries=6):
    import time
    last = None
    for i in range(tries):
        try:
            body = json.dumps({"jsonrpc": "2.0", "method": method, "params": params, "id": 1}).encode()
            req = urllib.request.Request(
                RPC, data=body, headers={"Content-Type": "application/json"}
            )
            with urllib.request.urlopen(req, timeout=45) as r:
                out = json.load(r)
            if "error" in out:
                raise RuntimeError(out["error"])
            return out["result"]
        except Exception as e:
            last = e
            time.sleep(1.2 + i * 1.1)
    raise last


def system_account_free(addr):
    """Free balance in FLOP from System.Account, or None if the account is empty.

    Returns None when the storage read is null (account has no entry, i.e. a
    zero-balance / reaped account) so callers can distinguish it from 0.
    """
    pk = _ss58_pubkey(addr)
    key = _twox128("System") + _twox128("Account") + hashlib.blake2b(pk, digest_size=16).digest() + pk
    res = _rpc("state_getStorage", [key.hex()])
    if res is None:
        return None
    raw = bytes.fromhex(res[2:])
    free = int.from_bytes(raw[16:32], "little")
    return free / 1e18


def load_miners(min_turns):
    rows = get(MESH).get("data", [])
    ok = {}
    for r in rows:
        if not r.get("ready") or not r.get("endpoint"):
            continue
        if r.get("offerOnly") or r.get("gasPaused"):
            continue
        if (r.get("maxTurns") or 0) < min_turns:
            continue
        if not r.get("capacity_fits") or (r.get("capacity_free_slots") or 0) <= 0:
            continue
        ok[r["miner"]] = r
    return len(rows), ok


def load_offers(pages):
    out = []
    for i in range(pages):
        d = get(f"{OFFERS}?minExpiry=1&limit=100&offset={i * 100}")
        out += d.get("data", [])
        if not d.get("pagination", {}).get("hasMore"):
            break
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--addr", required=True, help="agent wallet ss58")
    ap.add_argument("--pages", type=int, default=6, help="offer pages of 100 to scan")
    ap.add_argument("--min-turns", type=int, default=8,
                    help="reject miners with fewer turns (1 = silent miner, LOCKED channel)")
    ap.add_argument("--fee-reserve", type=float, default=0.4,
                    help="estimated non-refundable tx fee as a fraction of escrow")
    ap.add_argument("--top", type=int, default=12)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    try:
        total_miners, miners = load_miners(a.min_turns)
        offers = load_offers(a.pages)
        chans = get(f"{CHANNELS}?agent={a.addr}").get("data", [])
        spend = get(SPEND.format(addr=a.addr))
        limits = get(LIMITS).get("faucet", {}).get("agent", {})
    except Exception as e:  # network / parse
        print(f"ERROR: {type(e).__name__}: {e}", file=sys.stderr)
        return 3

    free = None
    # NOTE: do NOT use testnet-reader.flop.network here. That endpoint reads the
    # `balances` pallet, whose `free` field is BROKEN on this chain (it always
    # returns 0 -- the same quirk documented in check-balance.mjs). It made this
    # scanner report "NONE is affordable" for a wallet holding 1.54 FLOP.
    # The authoritative read is System.Account.data.free, which needs the
    # storage key twox128("System")+twox128("Account")+blake2_128(pk)+pk.
    try:
        acct = get(f"https://testnet-reader.flop.network/api/accounts/{a.addr}")
        reader_free = flop(acct.get("balance"))
    except Exception:
        reader_free = None
    try:
        sys_free = system_account_free(a.addr)
        free = sys_free if sys_free is not None else reader_free
    except Exception:
        free = reader_free

    paid = [c for c in chans if c.get("paymentStatus") == "PAID"]
    refunded = [c for c in chans if c.get("paymentStatus") == "REFUNDED"]
    locked = [c for c in chans if c.get("paymentStatus") == "LOCKED"]
    settled_spend = flop(spend.get("totalSpentRaw"))
    need = limits.get("minimumRefillSpendFlop")
    need = float(need) if need is not None else None
    shortfall = None if (need is None or settled_spend is None) else max(0.0, need - settled_spend)

    cands, rejected = [], []
    for x in offers:
        o = x.get("offer", x)
        m = miners.get(o.get("miner"))
        esc = flop(o.get("minEscrow"))
        if esc is None:
            continue
        if m is None:
            rejected.append((esc, o.get("miner"), "miner fails filters / not in mesh"))
            continue
        floor = float(m.get("recommendedEscrowFlop") or m.get("minEscrowFlop") or 0)
        if floor and esc < floor * 0.5:
            rejected.append((esc, m.get("name"), f"offer escrow far below mesh floor {floor}"))
            continue
        cands.append({
            "escrow": esc,
            "dur": int(o.get("maxDuration") or 0),
            "turns": int(o.get("maxTurns") or 0),
            "miner": o.get("miner"),
            "name": m.get("name"),
            "endpoint": m.get("endpoint"),
            "model": m.get("model"),
            "rec": floor,
            "lat": m.get("latencyMs"),
            "free_slots": m.get("capacity_free_slots"),
            "in_progress": m.get("in_progress"),
        })
    cands.sort(key=lambda c: (c["escrow"], c["lat"] or 9999))

    affordable = []
    for c in cands:
        if free is None:
            continue
        cost = c["escrow"] * (1 + a.fee_reserve)
        c["est_cost"] = cost
        if cost <= free:
            affordable.append(c)

    report = {
        "wallet": a.addr,
        "free_flop": free,
        "miners_total": total_miners,
        "miners_passing": len(miners),
        "offers_scanned": len(offers),
        "candidates": len(cands),
        "affordable": len(affordable),
        "channels": {"total": len(chans), "PAID": len(paid), "REFUNDED": len(refunded),
                     "LOCKED": len(locked)},
        "settled_spend_flop": settled_spend,
        "min_refill_spend_flop": need,
        "refill_shortfall_flop": shortfall,
        "top": cands[:a.top],
        "affordable_top": affordable[:a.top],
        "rejected_samples": [{"escrow": e, "who": w, "why": y} for e, w, y in rejected[:8]],
    }

    if a.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"wallet            {a.addr}")
        print(f"free              {free} FLOP")
        print(f"miners            {len(miners)}/{total_miners} pass filters (maxTurns>={a.min_turns})")
        print(f"offers            {len(offers)} scanned -> {len(cands)} joinable candidates")
        print(f"channels          {len(chans)} total | PAID {len(paid)} | REFUNDED {len(refunded)} | LOCKED {len(locked)}")
        print(f"settled spend     {settled_spend} FLOP (faucet-counted, totalSpentRaw)")
        if need is not None:
            print(f"refill gate       need {need} FLOP -> shortfall {shortfall} FLOP")
        print()
        if cands:
            print("cheapest candidates (escrow + est. fee reserve):")
            for c in cands[:a.top]:
                print(f"  esc={c['escrow']:>8.4f} cost~{c.get('est_cost', 0):>8.4f} "
                      f"dur={c['dur']:>5} turns={c['turns']:>5} lat={c['lat']}ms "
                      f"slots={c['free_slots']} inprog={c['in_progress']} "
                      f"{str(c['name'])[:24]:24} {c['model']}  {c['endpoint']}")
        else:
            print("no candidate passes the filters right now")
        if rejected:
            print("\nrejected samples:")
            for e, w, y in rejected[:8]:
                print(f"  esc={e:>8.4f} {str(w)[:24]:24} {y}")
        print()
        if affordable:
            print(f"VERDICT: {len(affordable)} candidate(s) affordable -- preview the spend "
                  f"and get explicit approval first (fee is non-refundable).")
        elif cands:
            print("VERDICT: candidates exist but NONE is affordable with the current free "
                  "balance. Need more capital or a cheaper serving miner.")
        else:
            print("VERDICT: nothing usable right now -- re-run later, do not burn fees.")

    if affordable:
        return 0
    return 1 if cands else 2


if __name__ == "__main__":
    sys.exit(main())
