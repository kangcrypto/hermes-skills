# Qwen4-35B-A3B on Apple Silicon — measured data & estimation method

Worked example for the `local-llm-model-selection` workflow. Model:
`AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF` (abliterated, "scale 1.8" edit).
Base: `Qwen/Qwen4-35B-A3B` (Apache 2.0, released 2026-12-04).

## Architecture — why the numbers are strange

| Part | Params | Note |
|:--|--:|:--|
| MoE backbone | 35B | 40 layers, 256 experts, 8 active/token, 2 KV heads |
| PLE n-gram embedding table | 20B | **lookup table — read a few rows/token, never fully resident** |
| MTP head | 2B | multi-token prediction, powers speculative decoding |
| **Total / active** | **56.8B / 3B** | native ctx 1,048,576 |

Config: `layer_types` hybrid (Gated DeltaNet linear attention + Qwen Sparse
Attention) → KV cache ≈ **20 KB/token**. 32K ctx ≈ 640 MB.

## Actual file sizes (HF API, `?blobs=true` — NOT the README table)

```
AD-IQ2_XXS   23.14 GB
AD-IQ2_XS    24.23 GB
AD-IQ3_S     31.09 GB
AD-IQ4_XS    35.43 GB
AD-Q4_K_M    38.58 GB
AD-Q5_K_M    43.65 GB
AD-Q6_K      54.14 GB  (2 shards: 44.79 + 9.35)
AD-Q8_0      59.99 GB  (2 shards: 44.91 + 15.08)
mmproj F16 / BF16  0.90 GB each (vision projector — separate download)
```

Repo: 751 likes / 472K downloads / modified 2026-12-05. Size table on the
README matched the API here — but always HEAD-verify (`x-linked-size`).

## Ground truth from the GGUF headers (both builds parsed, 2026-12-06)

Header-parsed with `pip install gguf` — see
`gguf-header-parsing-and-bytes-per-token.md` for the method.

| | **AD-IQ2_XXS** | **AD-IQ3_S** |
|:--|--:|--:|
| `general.file_type` | 19 | 26 |
| File size | 23.14 GB | 31.09 GB |
| **`per_layer_token_embd.weight` (PLE)** | **11.520 GB** | **11.520 GB** — *identical* |
| Expert FFN total (`ffn_*_exps`) | 9.345 GB | **16.417 GB** (+76%) |
| Always-read / token | 2.244 GB | 3.113 GB (+39%) |
| **Active bytes / token** | **2.859 GB** | **3.949 GB** (+38%) |
| `expert_count` / `expert_used_count` | 256 / 8 | 256 / 8 |
| `block_count` | 41 | 41 |
| `context_length` | 1,048,576 | 1,048,576 |

**Key insight:** the PLE table is **not re-quantized** between builds — it is
the same 11.520 GB in both. All the size difference is in the expert FFN
tensors. So going IQ2_XXS → IQ3_S costs **+38% active bytes/token**, not the
+34% you would get by scaling the whole file.

### Consequences for a 16GB Mac (derived from the parsed bytes)

| | AD-IQ2_XXS | AD-IQ3_S |
|:--|--:|--:|
| Theoretical @ 153 GB/s | 53.5 tok/s | 38.7 tok/s |
| Realistic (77% eff., same-RAM-class anchor) | **32–39 tok/s** | **27–32 tok/s** |
| Sustained (thermals) | ~33–35 | ~26–28 |
| Paging (file − RAM) | 15.6 GB | 23.6 GB |
| Prefill (prompt read) | ~380–395 tok/s | ~180–250 tok/s |

⇒ On a 16GB Mac the IQ3_S build's heavier paging eats more than its
+38% active-bytes penalty: expect **~7–9 tok/s slower**, not ~15.

**Also worth quoting: AD-IQ2_XS (24.23 GB)** — only +1.1 GB over IQ2_XXS but
top-1 79.8% (vs 76.8%) and KLD 0.338 (vs 0.426) at essentially the same speed.
It is the "slightly better than IQ2_XXS with no speed loss" option.

### KV cache for Qwen4 (11 full-attention layers × 2 KV heads)

| ctx | KV size |
|--:|--:|
| 8,192 | 185 MB |
| 16,384 | 369 MB |
| 32,768 | 738 MB |
| 131,072 | 2,953 MB |

⇒ On a 16GB Mac keep ctx at **8192** and give the headroom to the expert
cache instead.

## Abliteration quality — the honest numbers

| Build | top-1 | mean KLD | EN refusals | XSTest |
|:--|--:|--:|--:|--:|
| AD-IQ2_XXS | 76.8% | 0.426 | 0/20 | 0/20 |
| AD-IQ2_XS | 79.8% | 0.338 | 0/20 | 0/20 |
| AD-IQ3_S | 86.5% | 0.139 | 1/20 | 0/20 |
| AD-IQ4_XS | 88.0% | 0.111 | 0/20 | 0/20 |
| AD-Q4_K_M | 88.8% | 0.105 | 1/20 | 0/20 |
| AD-Q5_K_M | 89.7% | 0.095 | 0/20 | 0/20 |
| AD-Q6_K | 89.7% | 0.095 | pending | — |
| AD-Q8_0 | 89.5% | 0.091 | pending | — |

Baseline BF16 refusals: 19/20 EN, 1/20 XSTest. **The refusal win is real at
every quant, but the IQ2 build is a genuinely damaged model** (76.8% top-1).
Q6/Q8 rows were still running — say so rather than quoting them as settled.

## Resident memory vs file size (the key insight)

On an M4 Max 64GB with llama.cpp v1.1.1, Metal, 16K ctx:

| Build | File | Resident |
|:--|--:|--:|
| UD-Q4_K_M | 35.2 GB | **23.7 GiB** |
| UD-IQ3_XXS | 28.7 GB | **17.7 GiB** |

The 11.5 GB n-gram table stayed on the SSD (mmap + lazy read; only ~321 MB
resident of a 10.7 GB mapped table). This is why a "35B" 4-bit model runs on
a 48GB Mac and 3-bit on 32GB.

Runtime flags that enable it: `--ple <engram.gguf>`, `--lazy-mode on`,
`-ot per_layer_token_embd=CPU`, `--load-mode mmap`. The AtomicChat builds are
single-file (table baked in) — the `--ple` path is for split builds like
Unsloth's.

## Measured anchors (llama.cpp / Metal, decode tok/s)

| Machine | Bandwidth | Build | tok/s | Notes |
|:--|--:|:--|--:|:--|
| M1 Max | 400 | Q4_K_M | 50.0 | llama-bench tg128 |
| M1 Max | 400 | Q8_0 | 41.9 | |
| **M4 mini 16GB** | 120 | IQ1_S (21.3GB) | **33.9** | pp 256 |
| **M4 mini 16GB** | 120 | IQ2_XXS (23GB) | **32.3** | pp 304 |
| **M5 MBP 24GB** | 153 | IQ2_M + PLE on SSD | **~40** | pp ~495 |
| **M5 Air 24GB** | 153 | IQ3 (oMLX) | **45 fresh → 35 warm** | |
| M4 Max | 546 | Q4_K_M | 65.4 sust. (71.8 cool) | 23.7 GiB res, 16K ctx |
| M4 Max | 546 | IQ3_XXS | 70.9 | 3-bit FASTER than 4-bit |
| M4 Max | 546 | Q4_K_M | 83.2 | +MTP depth 1 on code (1.26×) |
| **M5 Max 40-core 64GB** | 614 | Q4_K_M | **88.9** | llama.cpp; Ollama 90, MLX 78 |
| M5 Max 40-core 64GB | 614 | Q4_K_M | 204 | 4 parallel requests, llama.cpp |
| M5 Max 40-core 64GB | 614 | Q4_K_M | 93 → 83 | 10 min sustained (throttle) |
| M5 Max 40-core 128GB | 614 | UD-Q4_K_XL | 91.2 | Unsloth; +MTP → 118.5 |
| M5 Max 40-core 128GB | 614 | Q4_K_M (oMLX) | 80.5 | +MTP oMLX → 173.8 |
| Mac Studio M4 Max 128GB | 546 | Q4_K_M (oMLX) | 173.8 | peak 198.0 |

### Derived calibration constant

`tok/s ≈ bandwidth × K`, K ≈ **0.137–0.149** at 4-bit (llama.cpp/Metal).

### Quant multipliers (vs 4-bit Q4_K_M = 1.00)

IQ2_XXS 1.18 · IQ2_XS 1.15 · IQ3_S 1.08 · IQ4_XS/Q4_K_M 1.00 ·
Q5_K_M 0.92 · Q6_K 0.86 · Q8_0 0.80

### Worked estimate — MacBook Pro M5 base 16GB / 512GB

Bandwidth 153 GB/s → 4-bit base **21–23 tok/s** theoretical; damped by RAM
pressure and thermals → **~32–38 tok/s** for the IQ2/IQ3 builds that are the
only realistic fits.

| Build | File | Resident | 16GB? | tok/s est | top-1 |
|:--|--:|--:|:--|--:|--:|
| AD-IQ2_XXS | 23.1 GB | ~13.6 GB | pas-pasan | 32–38 | 76.8% |
| AD-IQ2_XS | 24.2 GB | ~14.7 GB | pas-pasan | 32–38 | 79.8% |
| AD-IQ3_S | 31.1 GB | ~21.6 GB | swap | 30–36 | 86.5% |
| AD-IQ4_XS | 35.4 GB | ~25.9 GB | swap | 26–32 | 88.0% |
| AD-Q4_K_M | 38.6 GB | ~29.1 GB | swap | 24–30 | 88.8% |

**Past the RAM ceiling speed flattens** — the resident memory that matters is
the *active experts*, which get evicted and paged from SSD. Bigger file ≠
faster.

### The honest recommendation for a 16GB M5

IQ2_XXS runs at ~32–38 tok/s but is a **76.8% top-1 damaged model**. A dense
**Qwen3-14B Q4_K_M (9 GB)** is fully resident, ~10 tok/s, and far sharper
(94%+). **Qwen3-8B Q4_K_M (5.2 GB)** ≈ 18 tok/s, ~92% quality. Also worth
noting: MacBook Pro M5 RAM is upgradeable to 24/32GB (~$200–300) — at 32GB the
IQ3_S build fits properly (top-1 86.5%).

## Working run command (16GB-class Mac)

```bash
brew install cmake git
git clone https://github.com/ggml-org/llama.cpp && cd llama.cpp
cmake -B build -DLLAMA_METAL=ON -DLLAMA_CURL=OFF && cmake --build build -j8

huggingface-cli download AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF \
  Qwen4-35B-A3B-Uncensored-AD-IQ2_XXS.gguf --local-dir ~/models/qwen4

./build/bin/llama-server \
  -m ~/models/qwen4/Qwen4-35B-A3B-Uncensored-AD-IQ2_XXS.gguf \
  -ngl all -c 8192 -np 1 \
  --load-mode mmap --lazy-mode on \
  -ot per_layer_token_embd=CPU \
  --chat-template-kwargs '{"reasoning_effort":"medium"}' \
  --port 8080
```

**Homebrew llama.cpp 0.4.1 fails** with `unknown pre-tokenizer type: 'qwen4'`
→ must build from source. Model on the **internal** SSD (random reads matter
for the SSD-paged table). 512GB SSD ⇒ keep ≥53 GB free (23 GB model + swap).

## Other measured sources found (worth revisiting)

| Source | What it gives |
|:--|:--|
| `github.com/eppser/qwen4-mac-bench` | MacBook Pro M5 Max 64GB, Ollama vs llama.cpp vs MLX, power/thermals, tool-calling pass rates |
| `github.com/Weschera/Qwen4-35B-A3B-Mac-and-DGX-Spark` | oMLX 0.8.5 + MTP = 173.8 tok/s on Mac Studio M4 Max; MTP flags |
| `github.com/ggml-org/llama.cpp/discussions/33832` | 24GB M5 MacBook, 128K ctx, UD-IQ2_M, MTP depth 1, ~40 tok/s |
| `github.com/lifeidle/Qwen4-35B-A3B-Benchmarks` | Cross-hardware matrix (RTX 3090/5090, M5 Max, M5 Ultra) |
| `github.com/Lihaila/qwen4-mac` | 16GB Apple Silicon, `--ngl 35 -np 1` = 22.5 tok/s, MTP on/off |
| `ai-on-mac.com/articles/qwen4-35b-a3b-mac-en` | Per-chip tok/s per GB/s derivation, 16/24/32GB guidance |
| `modelfit.io/blog/qwen4-35b-a3b-mac-memory-requirements/` | RAM-tier verdict table, KV math (20 KB/tok) |

## Pitfalls

- **The 1015/Cloudflare-style trap does not apply here** — but the *"3-bit
  faster than 4-bit"* result is counterintuitive and real (M4 Max: 70.9 vs
  65.4). Do not assume lower quant = slower.
- **MTP is not a free win**: +30% decode on some setups, −10% on others.
- **Tool-calling accuracy varies by runtime**: on the M5 Max, Ollama passed
  100% tool-call tests, llama.cpp 90–100%, MLX 100% — but the reasoning
  levels differed (high/low).
- **Model card said "16 GB Linux CPU test" peaked at 12.83–13.93 GB** for
  IQ2_XXS/IQ2 with PLE locked out of RAM — consistent with the mmap finding.
