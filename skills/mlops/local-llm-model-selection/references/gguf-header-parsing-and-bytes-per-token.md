# Reading ground truth from a GGUF header (without downloading the model)

Reusable method for the `local-llm-model-selection` workflow. A model card's
size table and architecture claims are marketing; the **file header is ground
truth**. Fetching only the first few tens of MB and parsing it gives you:

- exact file size, quant type, block count, expert count, experts-used
- the **byte size of every tensor**, so you can compute real
  **bytes-read-per-token** instead of guessing from parameter count
- whether a huge lookup/engram table is baked into the same file

Verified on `AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF` (AD-IQ2_XXS, 23.14 GB).

## Step 1 — exact size from the HF API

`?blobs=true` adds a `size` field per file. This is authoritative and instant;
do NOT `curl -I` a 23 GB URL (it can hang past the approval timeout).

```bash
curl -sL "https://huggingface.co/api/models/<repo_id>?blobs=true" \
| python3 -c "
import sys,json,collections
d=json.load(sys.stdin)
print('likes',d.get('likes'),'downloads',d.get('downloads'),'modified',(d.get('lastModified') or '')[:10])
agg=collections.defaultdict(float)
for s in d.get('siblings') or []:
    f=s['rfilename']; sz=s.get('size') or 0
    if f.endswith('.gguf') and sz>1_000_000:
        agg[f.split('-of-')[0]]+=sz          # merge shards
for k,v in sorted(agg.items(), key=lambda x:x[1]):
    print(f'{v/1e9:7.2f} GB  {k}')
"
```

## Step 2 — fetch ONLY the header

The GGUF header (magic, tensor directory, KV metadata) sits in the first few
MB. A ranged GET is enough.

```bash
URL="https://huggingface.co/<repo_id>/resolve/main/<file>.gguf"
SIZE=23140000000            # from step 1
curl -sL --max-time 90 -H 'Range: bytes=0-40000000' "$URL" -o /tmp/h.head

# Sparse file of the FULL size, with the header written into it.
# GGUFReader seeks to tensor offsets; sparse holes read as zeros, which is
# fine because we only need the directory + metadata.
truncate -s $SIZE /tmp/full.gguf
dd if=/tmp/h.head of=/tmp/full.gguf conv=notrunc bs=1M 2>/dev/null
```

## Step 3 — parse with the OFFICIAL package

```bash
pip install gguf        # 0.19.0 at time of writing
```

```python
from gguf import GGUFReader
r = GGUFReader("/tmp/full.gguf", "r")
for k, f in sorted(r.fields.items()):
    v = f.contents()
    print(k, "=", (v[:6] if isinstance(v, list) and len(v) > 8 else v))
```

### ⚠️ Do NOT hand-roll a GGUF parser

Two attempts failed before switching to `gguf-py`. The traps:

- The tensor-info record is `name_len(u64) | name | n_dims(u32) | dims(u64 ×
  n_dims) | type(u32) | offset(u64)`. **`n_dims` varies per tensor** — assuming
  a fixed 8 dims desynchronises the byte offset and you read garbage keys.
- **KV keys are prefixed with the architecture name**, which is whatever
  `general.architecture` says — for Qwen4 that is `qwen4exp.`, so keys look
  like `qwen4exp.expert_count`, not `qwen4.expert_count`.
- `general.architecture` values are not the names you expect
  (`qwen4exp`, not `qwen4`).

`pip install gguf` and let it handle the format.

## Step 4 — group tensors and compute bytes/token

```python
import re, collections
groups, sizes = collections.Counter(), collections.defaultdict(float)
for t in r.tensors:
    key = re.sub(r"blk\.\d+\.", "blk.N.", t.name)
    groups[key] += 1
    sizes[key] += t.n_bytes
for k, v in sorted(sizes.items(), key=lambda x: -x[1]):
    if v/1e9 > 0.0005:
        print(f"{k:56s} n={groups[k]:4d} {v/1e9:8.3f} GB")
```

### Verified result for AD-IQ2_XXS (41 blocks, 256 experts, 8 used)

| Tensor group | Count | Total |
|:--|--:|--:|
| `per_layer_token_embd.weight` (PLE table) | 1 | **11.520 GB** — dims `[128, 160003584]` |
| `blk.N.ffn_down_exps.weight` | 41 | 3.339 GB |
| `blk.N.ffn_gate_exps.weight` | 41 | 3.003 GB |
| `blk.N.ffn_up_exps.weight` | 41 | 3.003 GB |
| `blk.N.attn_qkv_gate.weight` | 30 | 0.619 GB |
| `output.weight` / `token_embd.weight` | 1 each | 0.417 / 0.286 GB |
| `blk.N.ssm_out.weight` | 30 | 0.206 GB |

### The bytes-per-token formula

```
active_bytes_per_token =
      (expert_FFN_bytes × experts_used / experts_total)     # MoE router
    + always_read_bytes                                     # attn, SSM, shared experts, router, emb/output
    + PLE_table_bytes × p_rows_touched_per_token            # from SSD, not resident
```

Plugged in for AD-IQ2_XXS:

```
experts   9.345 GB × 8/256 (3.125%)  = 0.292 GB
always-read                          = 2.244 GB
PLE rows (assume ~2.8% of table)     = 0.323 GB
                                  total = 2.859 GB/token
```

⇒ theoretical ceiling = `memory_bandwidth ÷ active_bytes_per_token`.

## Step 5 — cross-check against measured anchors

Compute `efficiency = measured_tok/s ÷ (bandwidth ÷ active_bytes_per_token)`:

| Machine | Bandwidth | Build | Measured | Efficiency |
|:--|--:|:--|--:|--:|
| Mac mini M4 16GB | 120 | IQ2_XXS | 32.3 | **77%** |
| MBP M5 24GB | 153 | IQ2_M + PLE SSD | ~40 | 75% |
| MacBook Air M5 24GB | 153 | IQ3 (oMLX) | 35 warm | 65% |
| MBP M5 Max 64GB | 614 | Q4_K_M | 89 | 41% |

Note the efficiency figure is **quant-specific** (different always-read bytes
per quant), so it does not transfer across quants the way the simpler
`tok/s ≈ bandwidth × K` constant does. Use it as a sanity check and to
explain *why* a number is what it is, not as the estimator itself.

## Interpolation rule: damp the bandwidth ratio when RAM class matches

When the user's chip is faster than your nearest measured anchor, the naive
move is `measured × (new_bw / old_bw)`. That over-predicts when both machines
have the **same RAM class**, because paging pressure is unchanged and the
extra bandwidth is partly spent on evictions rather than on streaming weights.

Damp the gain:

```
full    = measured × (new_bw / old_bw)
damped  = measured + 0.55..0.75 × (full - measured)
```

Worked example (MacBook Pro M5 base 16GB, target 153 GB/s):
- anchor: Mac mini **M4 16GB** @ IQ2_XXS = 32.3 tok/s (same 16GB RAM class)
- ratio 153/120 = 1.275 → full = 41.2 tok/s
- damped 55–75% → **37.2 – 39.0 tok/s**
- minus 10–15% for sustained thermals → **33 – 35 tok/s**

Always present the damped number as the estimate and name the anchor it came
from.

## Gotchas

- **Range-GET the header, not the whole file.** A 23 GB download to read
  metadata is wasteful and will hit the approval timeout.
- **Clean up the sparse file afterwards** — `truncate` creates a file whose
  *apparent* size is 23 GB; on a 145 GB VPS that is fine, but on a small
  scratch disk check `df -h` first.
- **Two `curl` chains in one `terminal()` call can be cancelled wholesale**
  by the approval timeout, leaving zero files behind. Fetch one build per
  call, and prefer the HF API for sizes so you only need one ranged GET.
- **`execute_code` inherits the session kernel** — a `{...}` written where a
  dict was meant, or a tuple table written as a set, throws at runtime. Use
  lists of tuples for tabular data.
