# Flash-split & MLX-native runtimes — a second class of local-model artifact

Companion to `gguf-header-parsing-and-bytes-per-token.md`. That reference
covers **GGUF** files. But a user who shares a link often shares something
that is **not GGUF at all** — and then the whole GGUF-header method is the
wrong tool. This file covers the other class.

Verified 2026-12-06 on `shinmegamiboson/Qwen4-35B-A3B-LookAtMyQuant-*`
(LookAtMyQuant / "LAMQ"), surfaced via an X post by @TeksEdge.

---

## 1. Check the format BEFORE choosing a method

A shared repo can be any of:

| Format | Runtime | How to size it |
|:--|:--|:--|
| GGUF | llama.cpp / Ollama / LM Studio | ranged GET + `pip install gguf` → per-tensor bytes |
| MLX safetensors | `mlx-lm` | HF API `?blobs=true`, sum `.safetensors` |
| **Flash-split MLX** (hot + cold) | **custom runtime** | HF API, sum **safetensors AND `.bin`** |

**The trap:** a flash-split repo's *resident* weight files and its *cold*
flash files are different file types. Summing only `.safetensors` under-reports
the disk footprint by ~5×.

Measured on `Qwen4-35B-A3B-LookAtMyQuant-3.5-10.6GB`:

```
safetensors only  →  3.09 GB   ← WRONG (this is the resident slice)
actual on disk    → 18.56 GB   ← .safetensors + .bin + ple_ngram.bin
```

### File taxonomy of a flash-split repo

```
layer_NN_packed.safetensors   hot / resident  (dense + hot experts)
layer_NN_cold.bin             cold / streamed via os.pread() from flash
ple_ngram.bin                 the big n-gram lookup table (6.71 GB here)
ple_ngram_index.bin           index for the above (163 MB)
steering.safetensors          switchable routers (stock / fast modes)
embed_packed.safetensors      input embedding
head_packed.safetensors       output head
layer_NN_meta.json            per-layer metadata
```

So: `resident RAM` = the packed safetensors; `flash` = the cold `.bin` files.

---

## 2. The bottleneck axis flips: SSD read, not RAM bandwidth

This is the single most important conceptual difference.

**GGUF on a Mac** → decode speed ≈ `unified_memory_bandwidth ÷ active_bytes_per_token`.

**Flash-split** → decode speed ≈ the *slowest* of two stages:

```
time_per_token = hot_bytes / RAM_bandwidth  +  cold_bytes / SSD_random_read
```

The cold stage is brutal: an internal NVMe does ~3 GB/s random read vs
153 GB/s (M5 base) or 614 GB/s (M5 Max) of unified memory. **A flash-split
model can be I/O-bound even on a Mac Studio.**

Flash-split runtimes therefore publish **cold flash read per token** as the
headline number. LAMQ's router modes:

| Router mode | Cold flash read/token | Accuracy |
|:--|--:|--:|
| `stock` (default) | **141.0 MB** | 85.17% |
| `fast` | **59.3 MB** (2.4× less I/O) | 74.90% |

⇒ For a 16GB M5 MacBook Pro (153 GB/s RAM, ~3 GB/s SSD), the
`3.5-10.6GB` split build (2.90 GB hot resident):

```
stock: 2.90/153 GB/s + 141 MB/3 GB/s  = 18.9 ms + 47.0 ms = 65.9 ms → ~15 tok/s
fast : 2.90/153 GB/s + 59.3 MB/3 GB/s = 18.9 ms + 19.8 ms = 38.7 ms → ~26 tok/s
```

⚠️ These are **derived** upper bounds, not measurements — the actual number
also depends on how much of the hot slice is touched per token. Verify with
the runtime's own `--stats` flag. Always label the derivation as derived.

---

## 3. The LAMQ Qwen4-35B-A3B lineup (measured, 2026-12-06)

Benchmark: 263-item unclipped long-reasoning suite, high thinking effort,
14,336-token thinking budget. "KL" = next-token divergence vs the original
across 0–16K long-thinking traces.

| Build | RAM | Disk | Accuracy | KL | Repeat loops |
|:--|--:|--:|--:|--:|--:|
| [19.1GB](https://huggingface.co/shinmegamiboson/Qwen4-35B-A3B-LookAtMyQuant-19.1GB) | 19.1 GB | 26.13 GB | **90.11%** | 0.0206 | — |
| [14.7GB](https://huggingface.co/shinmegamiboson/Qwen4-35B-A3B-LookAtMyQuant-14.7GB) | 14.7 GB | 21.69 GB | **88.59%** | 0.0495 | — |
| [11.4GB](https://huggingface.co/shinmegamiboson/Qwen4-35B-A3B-LookAtMyQuant-11.4GB) | 11.4 GB | 18.45 GB | **85.17%** | 0.0922 | **13.1%** |
| [5.3–13.5GB split](https://huggingface.co/shinmegamiboson/Qwen4-35B-A3B-LookAtMyQuant-5.3-13.5GB) | 5.3 GB | 17.07 GB | 84.41% / 88.59% | 0.0813 / 0.0495 | — |
| [3.5–10.6GB split](https://huggingface.co/shinmegamiboson/Qwen4-35B-A3B-LookAtMyQuant-3.5-10.6GB) | 3.5 GB | 15.62 GB | 85.17% / 74.90% | 0.0922 / 0.1284 | — |
| [4-bit drafter](https://huggingface.co/shinmegamiboson/Qwen4-35B-A3B-LookAtMyQuant-drafter) | 51.9 MB | 51.9 MB | lossless | 0.0000 | 1.87 tok/verify |

### Versus the GGUF line, same model

| Model | RAM | Disk | Accuracy | Repeat loops |
|:--|--:|--:|--:|--:|
| **LAMQ 19.1GB** | 19.1 | 26.13 | **90.11%** | — |
| BF16 original | 69 GB | — | 87.07% | — |
| Unsloth UD-Q3_K_XL GGUF | 19.36 | 30.87 | 87.45% | — |
| LAMQ 14.7GB | 14.7 | 21.69 | 88.59% | — |
| **LAMQ 11.4GB** | **11.4** | **18.45** | **85.17%** | **13.1%** |
| Unsloth UD-IQ2_XXS GGUF | 11.88 | 23.39 | 79.85% | 23.0% |
| LAMQ 3.5–10.6GB (stock) | 3.5 | 15.62 | 85.17% | — |

⇒ LAMQ 11.4GB beats Unsloth's same-memory IQ2_XXS by **+5.32 points** while
using *less* RAM and *less* disk. LAMQ 19.1GB **exceeds the BF16 teacher**
(90.11% vs 87.07%) — post-training quantization + distillation can genuinely
improve a model, not just shrink it.

Factual recall (300-item PopQA + SimpleQA, v2 100M-token n-gram table):
PopQA **16.7% → 25.6%**, SimpleQA **22.3% → 28.7%**, recovering ~86% of the
gap to BF16 (29.7% / 26.7%) — at **0 MB extra RAM**.

---

## 4. Runtime install

Not Ollama / LM Studio / llama.cpp — a custom runtime.

```sh
pip install git+https://github.com/ShinMegamiBoson/lookatmyquant.git

# all-resident build
lamq generate shinmegamiboson/Qwen4-35B-A3B-LookAtMyQuant-11.4GB \
    -p "What is 17 times 23? Show the steps." --stats

# flash-split build, I/O-light router mode
lamq generate shinmegamiboson/Qwen4-35B-A3B-LookAtMyQuant-3.5-10.6GB \
    --router-mode fast \
    -p "What is 17 times 23? Show the steps." --stats

# + lossless 4-bit speculative drafter
lamq generate shinmegamiboson/Qwen4-35B-A3B-LookAtMyQuant-3.5-10.6GB \
    --router-mode fast \
    --drafter shinmegamiboson/Qwen4-35B-A3B-LookAtMyQuant-drafter \
    -p "..." --stats

# NVIDIA
lamq generate <repo> --device cuda -p "..." --stats
```

Python API (Apple Silicon MLX):

```python
from runtime_mlx import Runtime
rt = Runtime.load("shinmegamiboson/Qwen4-35B-A3B-LookAtMyQuant-11.4GB",
                  drafter="shinmegamiboson/Qwen4-35B-A3B-LookAtMyQuant-drafter")
for chunk in rt.stream("Solve 3x + 4y = 31 and 5x - 2y = 17.", max_tokens=512, thinking=True):
    print(chunk.text, end="")
```

Repo: `github.com/ShinMegamiBoson/lookatmyquant` — 788 stars, 46 forks,
MIT, created 2026-10-31. Tags: `mlx`, `cuda`, `trellis`, `moe`,
`flash-offload`, `mobile`, `turbo4` (speculative decoding), `ios`/`swift`.
Also publishes an Inkling-2-Mini LAMQ family (26.4B/5.4B active) in 3.9–12.8 GB
builds plus a 3.9+5.6 GB flash split, and "Sentinel" local monitors.

---

## 5. ⚠️ LAMQ is NOT an uncensored build

`base_model: Qwen/Qwen4-35B-A3B` — the stock model. No refusal ablation.

If the user asked for "uncensored", LAMQ does not satisfy that, however good
its numbers are. Say so plainly and offer the trade explicitly rather than
silently substituting it (or silently ignoring the requirement). The
complementary choice:

| User's actual requirement | Build |
|:--|:--|
| uncensored | AtomicChat AD-IQ2_XXS / AD-IQ3_S (GGUF, llama.cpp) |
| quality + fits 16GB | LAMQ 11.4GB (MLX, custom runtime) |
| maximum speed on 16GB | LAMQ 5.3–13.5GB split, `--router-mode fast` + drafter |

---

## 6. Sizing a flash-split repo from the HF API

```python
import json, urllib.request, collections

def sizes(repo):
    with urllib.request.urlopen(
        f"https://huggingface.co/api/models/{repo}?blobs=true", timeout=45) as f:
        d = json.load(f)
    resident = cold = 0
    for s in d.get("siblings") or []:
        fn, sz = s.get("rfilename"), s.get("size") or 0
        if not fn or sz < 1_000_000:
            continue
        if fn.endswith(".safetensors"):
            resident += sz
        elif fn.endswith(".bin"):
            cold += sz
    return resident / 1e9, cold / 1e9, d.get("likes"), d.get("downloads")

r, c, l, dl = sizes("shinmegamiboson/Qwen4-35B-A3B-LookAtMyQuant-3.5-10.6GB")
print(f"resident {r:.2f} GB | cold flash {c:.2f} GB | likes {l} | dl {dl}")
```

⚠️ `config.json` for these repos is nearly empty (`model_type` only) — the
real shape lives in `manifest.json`, `layer_NN_meta.json`,
`ple_ngram_meta.json`, `embed_meta.json`, `head_meta.json`. Don't conclude
"no architecture info" from `config.json`.

---

## 7. How to answer a "is this the same as what I shared?" follow-up

When the user shares a second repo and asks whether it is the same thing:

1. **Answer THAT question first** — same model? same format? same goal?
   Say plainly: same base model, **different artifact class**, different
   runtime, and in this case **not** uncensored.
2. **Then** give the head-to-head that matters (RAM / disk / accuracy /
   bottleneck axis), because that is what the comparison is *for*.
3. Do **not** re-answer the original question at length — the user already
   has that answer.

## Pitfalls

- **Summing only `.safetensors` under-reports a flash-split repo by ~5×.**
  Always count the cold `.bin` files.
- **`config.json` is not the manifest** for custom-format repos.
- **Router modes change the answer.** `stock` vs `fast` is a 2.4× I/O
  difference *and* a 10-point accuracy difference — always name which mode a
  number assumes.
- **The I/O ceiling is the SSD, not the GPU.** On a base-M5 MacBook the
  flash stage is ~50× slower than unified memory; a "3.5GB RAM" model can
  be slower than a "11.4GB RAM" one.
- **External drives are a trap here.** Cold-expert reads are random-access;
  a USB SSD's random read is far slower than the internal NVMe's. Same
  warning as the GGUF-on-SSD case, but more acute.
- **Cold files still need disk space.** 18.56 GB total for a "3.5 GB" model
  — the label is RAM, not storage.
