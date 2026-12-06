#!/usr/bin/env python3
"""Inspect a GGUF model's header without downloading the whole file.

Reports the architecture parameters and the ACTIVE BYTES PER TOKEN — the
number that determines decode speed (tok/s ≈ memory_bandwidth ÷ active_bytes).

Usage:
    # one-shot: fetch header + parse + report
    python3 gguf_inspect.py <repo_id> <gguf_filename>

    # against a local file
    python3 gguf_inspect.py --local /path/to/model.gguf

Requires: pip install gguf
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import urllib.request

GGUF_MAGIC = b"GGUF"


def fetch_header(repo_id: str, filename: str, dest: str, head_bytes: int = 40_000_000) -> int:
    """Range-GET the first `head_bytes` of the file. Returns the real size."""
    api = f"https://huggingface.co/api/models/{repo_id}?blobs=true"
    with urllib.request.urlopen(api, timeout=60) as r:
        meta = json.load(r)
    size = None
    for s in meta.get("siblings") or []:
        if s["rfilename"] == filename:
            size = s.get("size")
            break
    if size is None:
        raise SystemExit(f"file not found in repo: {filename}")

    url = f"https://huggingface.co/{repo_id}/resolve/main/{filename}"
    req = urllib.request.Request(url, headers={"Range": f"bytes=0-{head_bytes - 1}"})
    with urllib.request.urlopen(req, timeout=120) as r, open(dest, "wb") as f:
        f.write(r.read())
    return size


def build_sparse(dest: str, header_path: str, size: int) -> str:
    """Sparse file of the full size with the header written in, for GGUFReader."""
    with open(dest, "wb") as f:
        f.truncate(size)
    with open(header_path, "rb") as src, open(dest, "r+b") as dst:
        dst.write(src.read())
    return dest


def parse(path: str) -> tuple[dict, list]:
    from gguf import GGUFReader

    reader = GGUFReader(path, "r")
    kv = {}
    for k, f in reader.fields.items():
        try:
            v = f.contents()
        except Exception:
            v = "<array>"
        kv[k] = v
    return kv, list(reader.tensors)


def analyse(kv: dict, tensors: list) -> dict:
    arch = kv.get("general.architecture", "")
    pre = f"{arch}."

    def g(suffix, default=None):
        return kv.get(pre + suffix, default)

    out = {
        "architecture": arch,
        "file_type": kv.get("general.file_type"),
        "blocks": g("block_count"),
        "expert_count": g("expert_count"),
        "expert_used": g("expert_used_count"),
        "context_length": g("context_length"),
        "embedding_length": g("embedding_length"),
    }

    # Group tensor bytes by normalised name pattern.
    import collections
    import re

    groups, sizes = collections.Counter(), collections.defaultdict(float)
    for t in tensors:
        key = re.sub(r"blk\.\d+\.", "blk.N.", t.name)
        groups[key] += 1
        sizes[key] += t.n_bytes

    expert_total = sum(
        v for k, v in sizes.items() if "exps" in k
    )
    always = sum(
        v for k, v in sizes.items()
        if "exps" not in k and "per_layer_token_embd" not in k
    )
    ple = sizes.get("per_layer_token_embd.weight", 0.0)

    n_exp = out.get("expert_count") or 0
    n_used = out.get("expert_used") or 0
    expert_active = expert_total * (n_used / n_exp) if n_exp else 0.0

    # PLE rows touched per token: measured ~2.8% of the table on Qwen4.
    ple_read = ple * 0.028

    active = expert_active + always + ple_read
    out.update(
        expert_total_gb=expert_total / 1e9,
        expert_active_gb=expert_active / 1e9,
        always_read_gb=always / 1e9,
        ple_table_gb=ple / 1e9,
        ple_read_gb=ple_read / 1e9,
        active_bytes_per_token=active,
        tensor_groups={
            k: {"count": groups[k], "gb": v / 1e9}
            for k, v in sorted(sizes.items(), key=lambda x: -x[1])
            if v / 1e9 > 0.0005
        },
    )
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("repo_id", nargs="?")
    ap.add_argument("filename", nargs="?")
    ap.add_argument("--local", help="inspect a local .gguf file")
    ap.add_argument("--bandwidth", type=float, default=None,
                    help="memory bandwidth in GB/s, to print a tok/s ceiling")
    args = ap.parse_args()

    tmpdir = tempfile.mkdtemp(prefix="gguf_inspect_")
    try:
        if args.local:
            path = args.local
        elif args.repo_id and args.filename:
            hdr = os.path.join(tmpdir, "head.bin")
            size = fetch_header(args.repo_id, args.filename, hdr)
            path = build_sparse(os.path.join(tmpdir, "full.gguf"), hdr, size)
            print(f"# {args.repo_id}/{args.filename}  ({size / 1e9:.2f} GB)")
        else:
            ap.error("need <repo_id> <filename> or --local")

        kv, tensors = parse(path)
        info = analyse(kv, tensors)

        print("\n=== ARCHITECTURE ===")
        for k in ("architecture", "file_type", "blocks", "expert_count",
                  "expert_used", "context_length", "embedding_length"):
            print(f"  {k:24s} = {info.get(k)}")

        print("\n=== BYTES PER TOKEN ===")
        print(f"  expert FFN total        {info['expert_total_gb']:8.3f} GB")
        print(f"  active experts/token    {info['expert_active_gb']:8.3f} GB")
        print(f"  always-read             {info['always_read_gb']:8.3f} GB")
        print(f"  PLE table (in file)     {info['ple_table_gb']:8.3f} GB")
        print(f"  PLE rows read/token     {info['ple_read_gb']:8.3f} GB")
        print(f"  >>> ACTIVE/TOKEN        {info['active_bytes_per_token']:8.3f} GB")

        print("\n=== LARGEST TENSOR GROUPS ===")
        for k, v in info["tensor_groups"].items():
            print(f"  {k:56s} n={v['count']:4d}  {v['gb']:8.3f} GB")

        if args.bandwidth:
            ceiling = args.bandwidth * 1e9 / info["active_bytes_per_token"]
            print(f"\n=== CEILING @ {args.bandwidth} GB/s ===")
            print(f"  {ceiling:.1f} tok/s (theoretical; apply the "
                  f"paging/thermal derating from SKILL.md)")

        print("\n# NOTE: resident RAM ≈ file_size - PLE_table + KV + runtime.")
        print("# The PLE table can stay on SSD via --lazy-mode on")
        print("# + -ot per_layer_token_embd=CPU.")
        return 0
    finally:
        subprocess.run(["rm", "-rf", tmpdir], check=False)


if __name__ == "__main__":
    sys.exit(main())
