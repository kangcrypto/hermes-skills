#!/usr/bin/env python3
"""
onchain_probe.py — one-shot on-chain token contract probe.

Usage:
    python3 scripts/onchain_probe.py <contract_address> [--rpc URL] [--chain-id 1]

Reads totalSupply, name, symbol, decimals, owner, admin (Timelock) in one call.
Works on any EVM chain by pointing --rpc at the chain's public RPC.

Returns JSON to stdout.
"""
import argparse
import json
import sys
import urllib.request


def call(rpc_url: str, to: str, data: str) -> str:
    payload = json.dumps({
        "jsonrpc": "2.0",
        "method": "eth_call",
        "params": [{"to": to, "data": data}, "latest"],
        "id": 1,
    }).encode()
    req = urllib.request.Request(
        rpc_url, data=payload,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=12) as resp:
        d = json.loads(resp.read().decode())
    if "error" in d:
        raise RuntimeError(f"RPC error: {d['error']}")
    return d.get("result", "0x" + "0" * 64)


def decode_string(hex_str: str) -> str:
    """Decode ABI-encoded string: offset(32) + length(32) + data."""
    h = hex_str[2:]
    if len(h) < 128:
        return ""
    length = int(h[64:128], 16)
    data_hex = h[128:128 + length * 2]
    return bytes.fromhex(data_hex).decode("utf-8", "replace")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("address")
    p.add_argument("--rpc", default="https://ethereum-rpc.publicnode.com")
    p.add_argument("--label", default="contract")
    args = p.parse_args()
    addr = args.address.lower()
    if not addr.startswith("0x") or len(addr) != 42:
        print(json.dumps({"error": "bad address"}))
        sys.exit(1)

    out = {"address": addr, "label": args.label, "rpc": args.rpc}

    # totalSupply
    try:
        ts_raw = call(args.rpc, addr, "0x18160ddd")
        ts = int(ts_raw, 16)
        out["totalSupply_raw"] = ts
    except Exception as e:
        out["totalSupply_error"] = str(e)

    # name
    try:
        out["name"] = decode_string(call(args.rpc, addr, "0x06fdde03"))
    except Exception as e:
        out["name_error"] = str(e)

    # symbol
    try:
        out["symbol"] = decode_string(call(args.rpc, addr, "0x95d89b41"))
    except Exception as e:
        out["symbol_error"] = str(e)

    # decimals
    try:
        out["decimals"] = int(call(args.rpc, addr, "0x313ce567"), 16)
    except Exception as e:
        out["decimals_error"] = str(e)

    # owner (OZ Ownable)
    try:
        owner_raw = call(args.rpc, addr, "0x8da5cb5b")
        if int(owner_raw, 16) != 0:
            out["owner"] = "0x" + owner_raw[-40:]
    except Exception:
        pass

    # admin (Timelock)
    try:
        admin_raw = call(args.rpc, addr, "0xf851a440")
        if int(admin_raw, 16) != 0:
            out["admin"] = "0x" + admin_raw[-40:]
    except Exception:
        pass

    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()