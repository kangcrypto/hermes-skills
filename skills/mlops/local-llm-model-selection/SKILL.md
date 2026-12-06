---
name: local-llm-model-selection
description: "Use when picking a local LLM that fits a device RAM budget."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [LLM-Selection, Apple-Silicon, RAM-Budget, Quantization, GGUF, MLX, HuggingFace, Local-Inference, Uncensored, Hardware-Fit]
    related_skills: [gguf-quantization, obliteratus, unsloth]
---

# Local LLM Model Selection

Pick a local LLM that actually **runs on the user's device** — not one that technically exists but won't fit in RAM. Use when someone asks "which model should I run on my Mac/RTX/machine?", "does this model fit my RAM?", "what uncensored model can I run locally?", or shares a model repo and asks if it's worth it.

## The core discipline

**A model that doesn't fit is a model that doesn't exist.** Most bad answers here come from comparing *parameter count* against *RAM* instead of comparing *actual bytes on disk + KV cache* against *usable unified memory*. Never recommend from spec-sheet memory — measure the files.

## Workflow

### Step 1 — Establish the real device budget

Do not trust the product name. Resolve it to concrete numbers.

**Verify the product exists.** Apple has no "Mac Pro" M-series; the desktops are Mac mini / Mac Studio. If the user names a product that doesn't exist (e.g. "Mac Pro M5"), correct it in one sentence and map to the closest real SKU — the rest of the answer is unaffected.

**Apple Silicon unified memory rules:**
- macOS caps the GPU's Metal allocation at roughly **75% of unified memory**. A 16GB Mac → ~**12GB usable** for weights + KV cache + runtime overhead.
- The Mac's *nominal* RAM is not the budget. A "16GB" machine plans for **~10–12GB of model**, not 16GB.
- Discrete-GPU boxes (NVIDIA/AMD) have no such cap — budget is real VRAM minus display overhead.
- CPU-only boxes: budget is system RAM minus OS, and speed is DRAM-bound.

**Bandwidth determines speed, not TOPS.** Generation speed ceiling ≈ memory bandwidth ÷ bytes read per token. Apple ships these bandwidths:

| Chip | Bandwidth | Notes |
|:--|:--|:--|
| M5 / M6 (base) | 153 GB/s | 16GB config; 170 GB/s at 24GB+ |
| M5 / M6 at 24GB+ | 170 GB/s | |
| M5 Pro | 307 GB/s | 24GB base, up to 64GB |
| M5 Max **32-core GPU** | **460 GB/s** | 36GB config only |
| M5 Max **40-core GPU** | **614 GB/s** | 48GB–128GB |
| M5 Ultra | 1.2 TB/s | 96GB–512GB |

⚠️ **Two traps in the M5/M5 Max naming — resolve the exact SKU before quoting any tok/s.**

1. **"MacBook Pro M5" is a family name, not a chip.** It covers base M5 (10-core
   GPU, 153 GB/s), M5 Pro (307 GB/s), and M5 Max (460 or 614 GB/s). A user
   saying "MacBook Pro M5" has NOT told you the bandwidth, and the spread is
   **4×** (153 → 614 GB/s). Ask for the GPU core count, or give a table keyed
   by core count. Never assume "M5 Max" just because the box is big.
2. **"M5 Max" has TWO bandwidth tiers, both sold as "M5 Max".** The 32-core
   GPU is **460 GB/s**; the 40-core GPU is **614 GB/s**. The ratio is 1.33× —
   a ~25% decode-speed difference on large models, for the same silicon
   family name. Verify the GPU core count, not the marketing tier. This is
   the same trap as M4 Max 410 vs 546 GB/s.

Source of truth: scrape Apple's spec page rather than recall it.
```bash
curl -sL "https://www.apple.com/macbook-air/specs/" | python3 -c "
import re,html,sys
t=sys.stdin.read()
txt=html.unescape(re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ',t)))
for m in re.finditer(r'memory bandwidth', txt):
    print(txt[max(0,m.start()-240):m.start()+20].strip()[-260:]); print('--')
"
```

### Step 2 — Budget math for MoE vs dense

MoE total parameters still all live in RAM; only the *active* subset is read per token. So **total params × bits/weight** is the memory rule for BOTH — activation size affects speed, not footprint.

| Precision | Weight bytes/param | 9B model | 27B model | 30B MoE | 128B MoE |
|:--|:--|--:|--:|--:|--:|
| 2-bit | 0.25 B | 2.3 GB | 6.8 GB | 7.5 GB | 32 GB |
| 3-bit | 0.375 B | 3.4 GB | 10.1 GB | 11.3 GB | 48 GB |
| 4-bit | 0.5 B | 4.5 GB | 13.5 GB | 15 GB | 64 GB |
| 6-bit | 0.75 B | 6.8 GB | 20.3 GB | 22.5 GB | 96 GB |
| 8-bit | 1.0 B | 9 GB | 27 GB | 30 GB | 128 GB |

Add **~1.5GB for KV cache + runtime** at moderate context. Context scales KV cost, so a "200K context" model at 16GB is fiction — plan for **8K–16K** effective context on a 16GB Mac.

**Rule of thumb:** target weights ≤ (usable budget − 2GB). On a 16GB Mac → ≤10GB of weights.

#### ⚠️ A model file can be MUCH larger than its RAM footprint

Some recent MoE architectures bolt on a huge **lookup/prediction table** that is
*read a few rows per token* and never needs to be resident. The file is
"mostly table", and macOS memory-maps it, leaving the table on the SSD.

**Qwen4-35B-A3B is the canonical example** (56.8B total: 35B MoE + a **20B PLE
n-gram embedding table** + a 2B MTP head, only 3B active per token):

| Build | File on disk | Actual resident (16K ctx) | Why |
|:--|--:|--:|:--|
| Q4_K_M | 35.2 GB | **23.7 GiB** | 11.5 GB n-gram table stays on SSD |
| IQ3_XXS | 28.7 GB | **17.7 GiB** | same |

⇒ A 4-bit build of a "35B" model runs on a **48GB** Mac, and a 3-bit build on
a 32GB Mac. Judging fit by file size alone would wrongly reject both.

**Check before recommending:** does the architecture have a `per_layer_token_embd`
/ engram / n-gram table, and does the runtime support leaving it off-GPU?
Look for `--ple`, `--lazy-mode`, `-ot per_layer_token_embd=CPU`, or an
`mmproj`-style second file. When it exists, the *resident* figure — not the
download size — is what must fit in RAM.

**⚠️ But the flip side: on a small-RAM Mac this does NOT make it fast.**
When the file still exceeds RAM, the weights the GPU needs every token get
evicted and paged back from SSD. Decode speed then **flattens** — a bigger
file is not faster, just slower to load. Measured on a 16GB M4 mini: IQ1_S
(21.3 GB) → 33.9 tok/s and IQ2_XXS (23.0 GB) → 32.3 tok/s; a 31GB IQ3_S build
did not beat them. **Past the RAM ceiling, more bytes ≠ more speed.**

### Step 2b — Classify the artifact FIRST (GGUF vs MLX vs flash-split)

**Do not assume the artifact is a GGUF.** A shared repo can be GGUF, MLX
safetensors, or a **flash-split** (hot-resident + cold-streamed) checkpoint, and
each needs a different sizing method *and a different bottleneck model*.

| Format | Runtime | Bottleneck for decode speed |
|:--|:--|:--|
| GGUF | llama.cpp / Ollama / LM Studio | `unified_bandwidth ÷ active_bytes_per_token` |
| MLX safetensors | `mlx-lm` | same as GGUF, but weights fully resident |
| **flash-split** | **custom runtime** | **SSD random read of cold files** — the axis flips |

**Flash-split sizing trap:** the resident weights and the cold flash files are
different file types. Summing only `.safetensors` under-reports the disk
footprint by ~5×. Measured on `Qwen4-35B-A3B-LookAtMyQuant-3.5-10.6GB`:
safetensors-only = 3.09 GB, **actual on disk = 18.56 GB**.

**Flash-split speed model** — the slow stage wins:
```
time_per_token = hot_bytes / RAM_bandwidth + cold_bytes / SSD_random_read
```
An internal NVMe does ~3 GB/s random read vs 153 GB/s (M5 base) of unified
memory, so a flash-split model can be **I/O-bound even on a Mac Studio**.
Runtimes publish "cold flash read per token" as their headline number
(LAMQ: 141 MB/token `stock` vs 59.3 MB/token `fast`) — use it, and label any
resulting tok/s as **derived**, not measured.

⇒ Full method, file taxonomy, and the LAMQ Qwen4 lineup:
→ [Flash-split & MLX-native runtimes](references/flash-split-and-mlx-native-runtimes-2026-12-06.md)

### Step 3 — Discover candidates via the HuggingFace API

Skip web search. The HF API is exact, instant, and free — no quota, no scraping.

```bash
# Repo metadata + per-file sizes (the ?blobs=true is what adds `size`)
curl -sL "https://huggingface.co/api/models/<repo_id>?blobs=true" | python3 -c "
import sys,json
d=json.load(sys.stdin)
print('downloads:',d.get('downloads'),'likes:',d.get('likes'))
print('created:',d.get('createdAt','')[:10],'modified:',d.get('lastModified','')[:10])
print('tags:',d.get('tags'))
for s in d.get('siblings') or []:
    if s['rfilename'].endswith(('.gguf','.safetensors')):
        print(f\"  {(s.get('size') or 0)/1e9:6.2f} GB  {s['rfilename']}\")
"
```

Search endpoints that work without auth:
```bash
curl -sL "https://huggingface.co/api/models?search=<term>&limit=50&sort=likes&direction=-1"
curl -sL "https://huggingface.co/api/models?author=<publisher>&search=<term>&limit=50&sort=likes&direction=-1"
```

`downloads` + `likes` are the trust signal. **Likes matter more than downloads** — downloads inflate with mirrors and auto-pullers. A repo with 7K downloads and 1 like is a hobby upload; 42K downloads and 452 likes is a maintained distribution channel.

Use `scripts/hf_model_sizes.py` to run this for many repos at once and aggregate split-file folders.

### Step 4 — Verify ACTUAL sizes (README tables lie)

**Do not trust the model card's size table.** Verified discrepancy from a real repo: README claimed `Q4_K_M 16.89 GB / Q6_K 22.92 GB / Q8_0 31.80 GB`; the actual files were **18.13 / 24.61 / 31.84 GB**. The README rounded to GiB and mislabeled it GB, and Q4_K_M was off by 1.2GB — enough to flip a "fits" verdict.

#### ⭐ Better still: read the GGUF header — it is ground truth

For the file the user will actually download, the **header contains the exact
byte size of every tensor**. A ranged GET of the first ~40 MB plus
`pip install gguf` gives you block count, expert count, quant type, and
per-tensor byte sizes — enough to compute **bytes-read-per-token** and a
theoretical tok/s ceiling directly, with no parameter-count guesswork.

```bash
pip install gguf
URL="https://huggingface.co/<repo>/resolve/main/<file>.gguf"
curl -sL --max-time 90 -H 'Range: bytes=0-40000000' "$URL" -o /tmp/h.head
truncate -s <exact_size> /tmp/full.gguf          # size from ?blobs=true
dd if=/tmp/h.head of=/tmp/full.gguf conv=notrunc bs=1M
```

```python
from gguf import GGUFReader
r = GGUFReader("/tmp/full.gguf", "r")
for k, f in sorted(r.fields.items()): print(k, "=", f.contents())
```

Verified on Qwen4-35B-A3B AD-IQ2_XXS: 41 blocks, 256 experts, 8 used/token,
`per_layer_token_embd.weight` = **11.520 GB** (the PLE table, baked into the
same file), and **active bytes/token = 2.859 GB** ⇒ ceiling = bandwidth ÷
2.859.

⚠️ Use the official `gguf` package — a hand-rolled parser desynchronises
because `n_dims` varies per tensor, and KV keys are prefixed with the
architecture name (`qwen4exp.*`, not `qwen4.*`).

Full method, the bytes/token formula, and the interpolation-damping rule:
→ [GGUF header parsing & bytes-per-token](references/gguf-header-parsing-and-bytes-per-token.md)

Ground truth via HEAD request:
```bash
curl -sIL "https://huggingface.co/<repo_id>/resolve/main/<file>" \
  | grep -iE "^(content-length|x-linked-size)" | tr -d '\r'
```
`x-linked-size` is the authoritative byte count (LFS-backed files).

**Split-file trap:** many GGUF repos store one logical model across `NNN-of-NNN` shards inside a per-quantization folder. Summing every file's size double-counts nothing but listing per-file sizes makes a 0.01GB shard look like the whole model. Aggregate by folder:
```bash
curl -sL "https://huggingface.co/api/models/<repo>?blobs=true" | python3 -c "
import sys,json,collections
d=json.load(sys.stdin)
agg=collections.defaultdict(float)
for s in d.get('siblings') or []:
    f=s['rfilename']
    if f.endswith('.gguf') and (s.get('size') or 0) > 1_000_000:
        agg[f.split('/')[0]] += s['size']
for k,v in sorted(agg.items(), key=lambda x:x[1]):
    print(f'{v/1e9:7.2f} GB  {k}')
"
```

Also: `mmproj-*.gguf` files are the **vision projector** — separate download, add to the total if the model is multimodal. And `bf16/` subfolders mean a full-precision copy exists that a naive file listing will balloon.

### Step 5 — Get real speed numbers, then interpolate

Never quote a bare tok/s figure without the hardware it came from. Sources that publish measured data (all free, no key):

| Source | What it gives |
|:--|:--|
| `github.com/weklund/mlx-coding-bench` (raw README) | Per-chip tables: RAM footprint, quality %, gen tok/s |
| `mlx.app/run/<model-slug>` | Weights+context bytes per precision, per-chip tok/s ranges, smallest viable Mac |
| `omlx.ai/benchmarks/performance/<id>` | Single-run PP tok/s, TG tok/s, TTFT, peak mem per chip |
| HF dataset `Manojb/macmini-16gb-bench-gguf-mlx` | 368 models on a Mac mini M4 16GB — TPS + GSM8K/MMLU quality |

**Interpolate for the user's chip.** Base M5 ≈ 60–70% of M5 Max throughput; M4 Pro ≈ half of M5 Max. State the estimate as an estimate.

#### ⚠️ Damp the bandwidth ratio when the anchor has the SAME RAM class

The naive interpolation `measured × (new_bw / old_bw)` **over-predicts** when
the user's machine has the same RAM class as your anchor: paging pressure is
unchanged, so part of the extra bandwidth is spent on evictions rather than on
streaming weights. Damp the gain:

```
full   = measured × (new_bw / old_bw)
damped = measured + 0.55..0.75 × (full - measured)
```

Worked example — MacBook Pro M5 base 16GB (153 GB/s), anchor = Mac mini
**M4 16GB** (120 GB/s, same RAM class) @ IQ2_XXS = 32.3 tok/s:
ratio 1.275 → full 41.2 → damped **37–39** → minus 10–15% for sustained
thermals → **33–35 tok/s**. Always name the anchor you used.

**Prefer an anchor with the same RAM class over one with the same bandwidth** —
the RAM class is what creates the paging penalty, and it is the thing that
actually caps speed on a small Mac.

#### The tok/s-per-GB/s calibration method (use this, not a vague tier ratio)

Decode speed on Apple Silicon is memory-bandwidth-bound, so it scales almost
linearly with bandwidth *for a fixed quant and a fixed model*. That makes a
**calibration constant** the most reliable estimator:

```
tok/s ≈ memory_bandwidth_GB/s × K        # K ≈ 0.137–0.149 at 4-bit (llama.cpp, Metal)
```

Derive `K` from the closest **measured** anchor you can find, then scale by
bandwidth. Verified anchors for Qwen4-35B-A3B at 4-bit:

| Machine | Bandwidth | Measured | K |
|:--|--:|--:|--:|
| M1 Max | 400 GB/s | 50.0 tok/s | 0.125 |
| M4 Max | 546 GB/s | 74.8 tok/s | 0.137 |
| M4 Max (app run) | 546 GB/s | 65.4 tok/s | 0.120 |
| M5 Max 40-core | 614 GB/s | 91.2 tok/s | 0.149 |
| M5 Max 40-core (app run) | 614 GB/s | 88.9 tok/s | 0.145 |
| M5 Max 40-core (oMLX) | 614 GB/s | 80.5 tok/s | 0.131 |

⇒ **K ≈ 0.137–0.149** for llama.cpp/Metal at 4-bit. MTP speculative decoding
adds **~×1.3** on top (Unsloth: M5 Max 91.2 → 118.5 tok/s), though one
MacBook Pro M5 Max benchmark measured MTP *lowering* normal generation ~10% —
so present MTP as a tunable, not a guarantee.

**Adjust for the situation, in this order:**

1. **Quant multiplier** (relative to 4-bit Q4_K_M = 1.00): IQ2 ≈ 1.15–1.18,
   IQ3 ≈ 1.08, Q4 = 1.00, Q5 ≈ 0.92, Q6 ≈ 0.86, Q8 ≈ 0.80. Measured M4 Max:
   3-bit (70.9) was *faster* than 4-bit (65.4) — lower quant is not always
   slower, but it is always lower quality.
2. **RAM pressure** — if the file exceeds the Mac's budget, apply a
   derating and expect flat speed (see the lookup-table pitfall above).
3. **Laptop thermals** — fanless designs throttle. Measured M5 Air 24GB:
   **45 tok/s fresh → 35 tok/s warm** (−22%). MacBook Pro M5 Max:
   93 → 83 tok/s over 10 minutes. Always quote a *sustained* number.
4. **Runtime** — same weights, same Mac: llama.cpp ≈ Ollama ≈ MLX within
   ~15%, but **llama.cpp wins hard under parallel load** (204 vs 92 vs 75
   tok/s at 4 concurrent requests on an M5 Max).

**Prefill (prompt read) scales differently** — roughly `bandwidth × 2.3–2.9`
tok/s, so an M5 base does ~350–440 tok/s prefill vs ~21–23 tok/s decode.
Quote prefill and decode separately; never mix them in one table.

**Quality vs. speed is a real trade.** Low-bit quantization does not just shrink a model, it damages it. Measured on a 16GB Mac mini M4: a 30B MoE at 3-bit scored 9–12 tok/s with R-MMLU collapsed to 20–36%. A 9B dense at 4-bit is usually the better deal in that budget than a 27B at 2-bit.

### Step 6 — Present the answer

**Answer about the model the user actually named.** If they shared a specific
repo, every headline number must be for *that* model. Alternative models are
a short "if you want better quality per token, consider…" footnote — never
the lead. Do not silently swap in a different model family because it fits
the budget better; state the trade and let the user decide.

Structure that works (matches how Boss consumes this):
1. **Verdict up front** — fits or doesn't, in one line.
2. **Table**: model | actual size | est. tok/s | quality | fit rating.
3. **Tiers** — best pick, runner-up, "if you upgrade RAM".
4. **The RAM-upgrade escape hatch** — quantify it (+$200 for 16→32GB on Mac mini unlocks the whole 4-bit tier).
5. **Install commands** for both runtimes (MLX for Apple Silicon, llama.cpp/Ollama for GGUF).
6. **Caveats** — context ceiling, bf16 never on 16GB, swap death.
7. **TL;DR** one-liner.

**Show the derivation, not just the verdict.** Boss responds well to a table
of the *measured anchors* you interpolated from, with the arithmetic visible
(measured × bandwidth ratio → damped → thermals). It is the difference
between a number he can trust and one he has to take on faith. Name the
anchor machine for every estimate.

#### ⚠️ When the user follows up with a SECOND repo, answer THAT question first

Common shape: the user shares a link and asks *"is this the same as what I
shared?"* (or *"pake model yang ini"*). Do **not** re-answer the original
question at length — they already have it.

Correct sequence:
1. **Answer the comparison question in one line**: same base model? same
   artifact format? same goal (uncensored vs not)? Say what differs.
2. **Then give the head-to-head that the comparison is for** — a table of
   the dimensions that decide the choice (RAM, disk, quality metric, speed
   on *their* hardware).
3. **Then the recommendation**, with the trade stated plainly.

⚠️ If the second repo does **not** satisfy a requirement the user stated
originally (e.g. they asked for "uncensored" and the new repo ships the stock
model), say so explicitly. Silently substituting it — or silently ignoring
the requirement — is the failure mode this step exists to prevent.

**Re-anchor the estimate when the model changes.** The tok/s ceiling is
`bandwidth ÷ active_bytes_per_token` — a different build has a *different*
denominator. Re-parse the new build's header rather than reusing the old
number; a bigger quant can mean more bytes/token (slower) even though it
means better quality.

## Runtimes

**Apple Silicon → MLX** (fastest; uses unified memory directly):
```bash
pip install mlx-lm
mlx_lm.chat   --model <repo-id>
mlx_lm.generate --model <repo-id>
mlx_lm.server --model <repo-id> --port 8080   # OpenAI-compatible API
```

**GGUF → llama.cpp / Ollama / LM Studio:**
```bash
ollama run hf.co/<publisher>/<repo>:<quant-tag>
llama-cli -hf <publisher>/<repo>:<quant> -c 8192
```

Architecture support is version-gated. GLM-4.7-Flash and GLM-5.3-Flash needed main-branch llama.cpp / an unsloth fork at release; Qwen3.5/3.8 and gemma-4 needed recent llama.cpp too. Check the model card for the required build before recommending.

## Pitfalls

1. **Never recommend from parameter count.** Convert to bytes at the target precision, then compare to ~75% of unified memory (Apple) or real VRAM (NVIDIA).
2. **README size tables are unreliable** — HEAD-verify. Verified off-by-1.2GB on a Q4_K_M file.
3. **Split-file folders** — aggregate by folder or you'll misreport by 100×.
4. **MoE total ≠ active for memory.** 30B-A3B still needs 30B worth of RAM; only speed benefits from 3B active. **But check for a lookup/engram table** — some MoE models ship a file far larger than their RAM footprint (Qwen4-35B-A3B: 35.2 GB file → 23.7 GiB resident). Judge fit by *resident* size, not download size.
5. **Context is not free.** Plan 8K–16K on a 16GB Mac; KV cache grows linearly.
6. **bf16 on 16GB = swap = unusable.** Always 4-bit or lower.
7. **Likes > downloads** as a trust signal; also check `lastModified` for maintenance.
8. **Check the abliteration report** on uncensored models: refusals rate + KL divergence. KL < 0.01 = clean ablation; high KL = the model's behavior was wrecked. **Also read top-1 agreement** — an "uncensored" build at IQ2 with 76.8% top-1 / KLD 0.43 is not "the same model, unfiltered", it is a *damaged* model. At 2-bit the refusal win is real but the capability loss is large; say so explicitly instead of selling the size win.
9. **Abliteration quality varies by layer.** Some publishers ablate only layers 15–35 and leave the rest intact — usually fine, but read the card.
10. **Benchmarks are hardware-specific.** Never quote a tok/s number without naming the chip — *and the GPU core count* when the chip family has two bandwidth tiers (M5 Max 32-core = 460 vs 40-core = 614 GB/s).
11. **`web_search` quota is not needed** for HF work — use the API directly. Cheaper, exact, and it doesn't burn the shared search quota that other tasks need.
12. **Don't recommend an "upgrade to 32GB" without verifying the machine supports it** (Mac mini M5/M6: yes, up to 32GB; M5 Pro: 64GB; M5 Max: 128GB).
13. **"16GB/512GB" is a config, not a model constraint** — 512GB is the SSD. The SSD size matters for (a) storing the model plus swap headroom and (b) random-read speed for SSD-paged tables. Put the model on the **internal** SSD, never an external drive.
14. **A small dense model can beat a big MoE at 2-bit.** On a 16GB Mac, a 9B dense at 4-bit is fully resident and far sharper than a 35B MoE at IQ2 (76.8% top-1). Compare *quality per token*, not parameter count — and offer this trade-off explicitly rather than only presenting the big-model option.
15. **Homebrew llama.cpp is often too old for new architectures.** Qwen4 needed a source build (`unknown pre-tokenizer type: 'qwen4'` on Homebrew 0.4.1). Check the model card for the minimum build, and tell the user to compile from source with `-DLLAMA_METAL=ON` rather than assuming `brew install llama.cpp` works.
16. **Always report speed per quant, not one headline number.** The same machine spans 20–108 tok/s across the quant ladder — a single "90 tok/s" for the model is misleading.
17. **Don't download a model to inspect it.** Range-GET the first ~40 MB and parse the GGUF header with `pip install gguf` — exact per-tensor bytes, real bytes/token, no 23 GB download. See [GGUF header parsing](references/gguf-header-parsing-and-bytes-per-token.md).
18. **A "bigger RAM Mac" is often the best upgrade, not a bigger model.** When the only build that fits is IQ2-class (top-1 ~77%), upgrading RAM to 32 GB lets the IQ3/Q4 build run — same speed, ~10 points of quality. Offer that trade explicitly instead of presenting the 2-bit build as a fine outcome.
19. **Quote the SSD-size constraint when the user's config has a small disk.** A 512 GB SSD holding a 23 GB model + swap needs ≥53 GB free; when the disk nears full, the SSD-paged lookup table stops caching and decode speed collapses.
20. **Don't assume the shared repo is a GGUF.** Check the file types first. A flash-split repo's resident slice is `.safetensors` and its cold slice is `.bin` — counting only safetensors under-reports disk by ~5×, and the bottleneck is SSD random read rather than RAM bandwidth.
21. **A flash-split repo's headline number is RAM, not storage.** "3.5 GB" can mean 18.56 GB on disk. Report both.
22. **Check whether a "same model" alternative is actually the same product.** A different quantization runtime may be a *different goal* (e.g. LookAtMyQuant ships the stock model; AtomicChat ships the abliterated one). If the user asked for "uncensored", say plainly that the new repo is not, and give the head-to-head rather than silently substituting it.
23. **When the user shares a second repo asking "is this the same as what I shared?", answer THAT question first** — same base model? same format? same goal? Then the comparison table. Do not re-answer the original question at length; they already have it.
24. **`config.json` is not the manifest for custom-format repos.** Flash-split checkpoints keep their real shape in `manifest.json` + `layer_NN_meta.json` + `ple_ngram_meta.json`. Don't conclude "no architecture info" from `config.json`.
25. **Name the router/config mode behind any published number.** Flash-split runtimes have selectable modes (LAMQ `stock` 141 MB/token vs `fast` 59.3 MB/token) that differ by ~2.4× in I/O *and* ~10 points of accuracy. A number without its mode is meaningless.

## References

- **[HF API discovery](references/hf-api-discovery.md)** — endpoints, params, publisher trust map, current uncensored model inventory
- **[Apple Silicon budgets](references/apple-silicon-budget.md)** — unified-memory rules, chip tables, RAM→model mapping
- **[Benchmark sources](references/benchmark-sources.md)** — where measured tok/s and quality come from, how to interpolate
- **[Uncensored ecosystem](references/uncensored-ecosystem.md)** — publishers, how to judge an abliterated model, verified repos
- **[Qwen4-35B-A3B on Apple Silicon](references/qwen4-35b-a3b-apple-silicon-2026-12-06.md)** — full worked example: measured tok/s per chip, the PLE-table resident-memory trick, abliteration quality ladder, calibration constants, 16GB-class run command
- **[GGUF header parsing & bytes-per-token](references/gguf-header-parsing-and-bytes-per-token.md)** — read ground truth from the model file without downloading it: ranged GET + `pip install gguf`, per-tensor byte sizes, the active-bytes-per-token formula, and the interpolation-damping rule for same-RAM-class anchors
- **[Flash-split & MLX-native runtimes](references/flash-split-and-mlx-native-runtimes-2026-12-06.md)** — the *other* artifact class: hot/cold file taxonomy, the SSD-random-read bottleneck model (vs RAM bandwidth), the LookAtMyQuant Qwen4-35B-A3B lineup with measured accuracy/KL, and how to size a flash-split repo from the HF API
- `scripts/hf_model_sizes.py` — enumerate real file sizes across many repos, aggregate split folders, HEAD-verify

## Complementary skills

- `gguf-quantization` — format, conversion, and quantization toolchain (use after selection)
- `obliteratus` — make your own uncensored model (use when no existing build fits)
- `unsloth` — fast local fine-tuning / quantization
