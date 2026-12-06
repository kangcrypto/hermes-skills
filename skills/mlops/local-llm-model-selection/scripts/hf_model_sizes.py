#!/usr/bin/env python3
"""
hf_model_sizes.py — enumerate REAL file sizes for HuggingFace model repos.

Answers the question that model cards get wrong: "how big is this model
actually on disk, per quantization?"

Handles the three traps:
  1. README size tables lie (GiB labeled as GB)      -> use API bytes
  2. Split-file repos (NNN-of-NNN shards per quant)   -> aggregate by folder
  3. mmproj / bf16 side-files inflate naive totals   -> report separately

Usage:
    python3 hf_model_sizes.py <repo_id> [<repo_id> ...]
    python3 hf_model_sizes.py --search "<term>" --sort likes --limit 25
    python3 hf_model_sizes.py --author mlx-community --search GLM-4.7
    python3 hf_model_sizes.py --verify <repo_id> <file.gguf>   # HEAD-verify one file

Output is compact text on stdout. Exit 0 on success, 1 if any repo failed.
"""

import argparse
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict

API = "https://huggingface.co/api"
UA = {"User-Agent": "hf-model-sizes/1.0 (local-llm-model-selection skill)"}

# Files that are auxiliary, not the main weight payload.
AUX_PREFIXES = ("mmproj", "imatrix", "patch-")


def _get(url, timeout=30):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _get_json(url, timeout=30):
    return json.loads(_get(url, timeout=timeout).decode("utf-8"))


def repo_info(repo_id, with_blobs=True):
    """Fetch repo metadata. With blobs=True, siblings carry a `size` field."""
    url = f"{API}/models/{repo_id}" + ("?blobs=true" if with_blobs else "")
    return _get_json(url)


def head_size(repo_id, filename):
    """Authoritative byte count for one file via HEAD on the resolve URL."""
    url = f"https://huggingface.co/{repo_id}/resolve/main/{filename}"
    req = urllib.request.Request(url, headers=UA, method="HEAD")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            sizes = []
            for key in ("x-linked-size", "content-length"):
                v = r.headers.get(key)
                if v and v.isdigit():
                    sizes.append(int(v))
            # x-linked-size is authoritative for LFS files; fall back to content-length.
            linked = r.headers.get("x-linked-size")
            if linked and linked.isdigit():
                return int(linked)
            return max(sizes) if sizes else None
    except urllib.error.HTTPError as e:
        print(f"    ! HEAD failed {e.code}: {filename}", file=sys.stderr)
    except Exception as e:  # noqa: BLE001
        print(f"    ! HEAD error: {e}", file=sys.stderr)
    return None


def split_aux(entries):
    """Partition (name, size) pairs into (payload, auxiliary)."""
    payload, aux = [], []
    for name, size in entries:
        base = name.rsplit("/", 1)[-1]
        if base.lower().startswith(AUX_PREFIXES):
            aux.append((name, size))
        else:
            payload.append((name, size))
    return payload, aux


def aggregate_folders(entries):
    """Group files by their top-level folder (the quantization label)."""
    agg = defaultdict(float)
    count = defaultdict(int)
    for name, size in entries:
        folder = name.split("/")[0] if "/" in name else "(root)"
        agg[folder] += size
        count[folder] += 1
    return {k: (v, count[k]) for k, v in agg.items()}


def describe(repo_id, show_files=False):
    """Print a size breakdown for one repo."""
    try:
        d = repo_info(repo_id)
    except urllib.error.HTTPError as e:
        print(f"{repo_id}\n  !! HTTP {e.code} — repo missing/private/gated")
        return False
    except Exception as e:  # noqa: BLE001
        print(f"{repo_id}\n  !! {e}")
        return False

    siblings = d.get("siblings") or []
    entries = [
        (s["rfilename"], s.get("size") or 0)
        for s in siblings
        if s["rfilename"].endswith((".gguf", ".safetensors", ".bin"))
    ]
    payload, aux = split_aux(entries)

    print(f"\n{repo_id}")
    print(
        f"  dl={d.get('downloads')} likes={d.get('likes')} "
        f"created={str(d.get('createdAt'))[:10]} mod={str(d.get('lastModified'))[:10]}"
    )
    tags = d.get("tags") or []
    interesting = [t for t in tags if ":" not in t]
    if interesting:
        print(f"  tags: {', '.join(interesting[:12])}")

    gguf_meta = d.get("gguf") or {}
    if gguf_meta:
        ctx = gguf_meta.get("context_length")
        arch = gguf_meta.get("architecture")
        bits = [
            f"context={ctx}" if ctx else "",
            f"arch={arch}" if arch else "",
        ]
        line = "  gguf: " + " ".join(b for b in bits if b)
        if line.strip() != "gguf:":
            print(line)

    # Grouped by folder — the reliable way to read split-file repos.
    folders = aggregate_folders(payload)
    if folders:
        print("  -- by quantization folder (sum of shards) --")
        for folder, (size, n) in sorted(folders.items(), key=lambda x: x[1][0]):
            multi = f" [{n} shards]" if n > 1 else ""
            print(f"     {size/1e9:7.2f} GB  {folder}{multi}")

    # Single-file repos: list each file individually.
    if len(payload) <= 6 or show_files:
        print("  -- individual files --")
        for name, size in sorted(payload, key=lambda x: x[1]):
            print(f"     {size/1e9:7.2f} GB  {name}")

    if aux:
        print("  -- auxiliary (add to total if needed) --")
        for name, size in sorted(aux, key=lambda x: x[1]):
            print(f"     {size/1e9:7.2f} GB  {name}")

    total_payload = sum(s for _, s in payload)
    total_aux = sum(s for _, s in aux)
    print(
        f"  TOTAL payload {total_payload/1e9:.2f} GB"
        + (f" (+{total_aux/1e9:.2f} GB aux)" if aux else "")
    )
    return True


def search(term, author=None, sort="likes", limit=25):
    """Search the HF model index."""
    params = [f"search={urllib.parse.quote(term)}", f"limit={limit}"]
    if author:
        params.append(f"author={urllib.parse.quote(author)}")
    if sort in ("likes", "downloads", "createdAt", "lastModified"):
        params.extend([f"sort={sort}", "direction=-1"])
    url = f"{API}/models?{'&'.join(params)}"
    try:
        results = _get_json(url)
    except Exception as e:  # noqa: BLE001
        print(f"search failed: {e}", file=sys.stderr)
        return []
    print(f"\n== search '{term}'"
          + (f" author={author}" if author else "")
          + f" sorted by {sort} ==")
    for m in results:
        print(f"  {m.get('id',''):70s} dl:{m.get('downloads',0):>9} likes:{m.get('likes',0)}")
    return results


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repos", nargs="*", help="repo ids to size")
    ap.add_argument("--search", help="search term")
    ap.add_argument("--author", help="restrict search to a publisher")
    ap.add_argument("--sort", default="likes", choices=["likes", "downloads", "createdAt", "lastModified"])
    ap.add_argument("--limit", type=int, default=25)
    ap.add_argument("--files", action="store_true", help="always list individual files")
    ap.add_argument("--verify", nargs=2, metavar=("REPO", "FILE"), help="HEAD-verify one file size")
    args = ap.parse_args()

    if args.verify:
        repo, fname = args.verify
        size = head_size(repo, fname)
        if size is None:
            print("verify failed")
            return 1
        print(f"{repo}/{fname}\n  {size} bytes = {size/1e9:.2f} GB ({size/2**30:.2f} GiB)")
        return 0

    if args.search:
        search(args.search, args.author, args.sort, args.limit)

    if args.repos:
        ok = True
        for r in args.repos:
            ok = describe(r, show_files=args.files) and ok
        return 0 if ok else 1

    if not args.search:
        ap.print_help()
    return 0


if __name__ == "__main__":
    import urllib.parse  # noqa: E402  (used inside search())

    sys.exit(main())
