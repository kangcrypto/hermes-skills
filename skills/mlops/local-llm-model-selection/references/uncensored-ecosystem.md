# The Uncensored / Abliterated Model Ecosystem

How to find, judge, and recommend uncensored local models. Nothing here is about *creating* them (see the `obliteratus` skill for that) — this is about **picking** one that already exists and fits the hardware.

## Terminology

| Term | Meaning |
|:--|:--|
| **Abliteration** | Surgical removal of refusal directions from model weights (the general family of techniques) |
| **Heretic** | A specific optimization-based abliteration tool (p-e-w/heretic). Reports refusals-rate + KL divergence |
| **Heretic2** | A later iteration |
| **OBLITERATUS** | Another method (diff-in-means / SVD family) — see `obliteratus` skill |
| **Uncensored / derestricted** | Output-formatting labels; not a guarantee of behavior change |
| **APT / APEX** | Unrelated marketing labels some publishers add |
| **"Anti-refusal prompt" (ARP) / system prompt jailbreak** | No weight change at all — just a prompt. Not the same thing. |

**Distinguish weight-level from prompt-level.** If a repo's README only mentions a recommended system prompt, it is not abliterated.

## How to judge an abliterated model

Read the model card for these numbers. Repos using the Apostate/Heretic pipeline report them:

| Metric | Good | Warning |
|:--|:--|:--|
| Refusals (out of 100 test prompts) | < 10, ideally ~5-6 | > 15% = ablation didn't take |
| **KL divergence** | **< 0.01** | > 0.05 = behavior materially shifted from the base model |
| Rounds | 1 | more rounds = more drift |

A clean example: `ThalisAI/GLM-4.7-Flash-heretic` reports **refusals 6/100, KL divergence 0.0071, rounds 1** — that is a *good* ablation, and worth saying so explicitly.

Also check:
- **Which layers were ablated.** Some publishers ablate only layers 15–35 and leave the rest intact (e.g. the huihui GLM-5.3-Flash card states this). Usually fine; occasionally leaves refusals in.
- **Base model identity.** `base_model: zai-org/GLM-4.7-Flash` in cardData confirms lineage.
- **Whether experts were ablated.** For MoE models, ablation that skips expert modules can behave differently from the dense equivalent.

## Publisher trust map

Verified snapshot (downloads / likes at time of writing — re-check via API, these drift):

| Publisher | Strengths | Typical style |
|:--|:--|:--|
| **`huihui-ai`** | Most systematic abliterated publisher. Layer-targeted, documents which layers, publishes GGUF + bf16 + MLX. Very high download counts (millions) | Clean, conservative, well-documented |
| **`DavidAU`** | Huge variant count, imatrix-quantized, many naming tiers (NEO-CODE-MAX, HERETIC, NEO-Plus). Popular | Aggressive merges, "turbo/brilliance" blends |
| **`mradermacher`** | Broad catalog, `i1` = imatrix quantizations, consistent naming | Systematic, per-model GGUF conversions |
| **`llmfan46`** | Smaller, cleaner, fewer variants. "ultra-uncensored-heretic" line | Conservative — good when you want less contamination |
| **`nightmedia`** | MLX-focused conversions, `q8-hi` quality quants | MLX-native, good for Apple Silicon |
| **`xtools-at`** | Very high likes on some repos — check whether the repo is genuinely popular or newly boosted | Verify before trusting |
| **`mlx-community`** | Official MLX conversions, many `*heretic*` variants | Best MLX coverage |

**Curiosity:** `xtools-at/DeepSeek-V4-Pro-Qwen3.5-9B-UNCENSORED-heretic` shows 48,778 downloads / **6,698 likes** — by far the highest like ratio observed. Worth verifying with a fresh API call before recommending on that basis.

## Verified repos that fit a 16GB Mac

Sizes are **HEAD-verified actual bytes**, not README claims.

### Under 7GB (very safe, leave room for context)

| Repo | Quant | Size | Notes |
|:--|:--|--:|:--|
| `llmfan46/gemma-4-E4B-it-ultra-uncensored-heretic-GGUF` | Q4_K_M | 5.34 GB | 4.5B dense, 162K dl / 358 likes. Q6_K 6.22GB, Q8_0 8.03GB |
| `mlx-community/Qwen3-4B-Thinking-2507-heretic-4bit` | 4-bit | 2.26 GB | Smallest useful |
| `huihui-ai/Huihui-Qwen3-8B-abliterated-v2` | bf16 | 16.4 GB | ❌ too big for 16GB Mac |

### 7–11GB (the sweet spot for 16GB)

| Repo | Quant | Size | Notes |
|:--|:--|--:|:--|
| `mlx-community/DeepSeek-V4-Pro-Qwen3.5-9B-UNCENSORED-heretic-OptiQ-4bit` | 4-bit | **8.20 GB** | Multimodal + MTP. 5.6K dl. Base `DeepSeek-V4-Pro-Qwen3.5-9B` has 6.7K likes |
| `mlx-community/DeepSeek-V4-Pro-Qwen3.5-9B-UNCENSORED-heretic-oQ4h-mtp` | oQ4h | 6.53 GB | Compact MTP variant |
| `DavidAU/Qwen3.5-9B-The-Defiant-Fable-Uncensored-Heretic-NEO-IMATRIX-MAX-MTP-GGUF` | IQ4_XS | 6.40 GB | **2.1M dl / 2288 likes** — most popular. Q4_K_M 6.83GB, Q5_K_M 7.67GB, Q6_K 8.56GB, Q8_0 10.48GB |
| `mradermacher/Qwen3.8-9B-Distill-uncensored-heretic-GGUF` | Q4_K_M | 5.78 GB | 88K dl / 45 likes. Q6_K 7.56GB, Q8_0 9.79GB |
| `huihui-ai/Huihui-Qwen3.8-27B-abliterated-GGUF` | IQ2_XS | 8.42 GB | **4.7M dl / 2789 likes**. Ternary-Bonsai-PTQ1_0 6.61GB, PQ2_0 7.70GB. 27B MoE survives low-bit better than dense |
| `llmfan46/gemma-4-12B-it-uncensored-heretic-GGUF` | Q4_K_M | 8.54 GB | Q6_K 9.79GB, Q8_0 12.67GB. 12B dense, clean lineage |
| `DavidAU/GLM-4.7-Flash-Uncensored-Heretic-NEO-CODE-Imatrix-MAX-GGUF` | IQ2_M | **10.31 GB** | 42K dl / 452 likes. The GLM-4.7-Flash pick for 16GB |

### 11–13GB (tight)

| Repo | Quant | Size | Notes |
|:--|:--|--:|:--|
| `nightmedia/OpenAI-gpt-oss-20B-INSTRUCT-Heretic-Uncensored-MXFP4-q8-hi-mlx` | MXFP4 | 12.19 GB | gpt-oss-20b (21B/3.6B active), 131K ctx. 67% quality, 88 tok/s on M4 Pro |
| `DavidAU/OpenAi-GPT-oss-20b-abliterated-uncensored-NEO-Imatrix-gguf` | IQ4_NL | 11.82 GB | 48K dl / 569 likes. Q5_1 15.73GB ❌ on 16GB |

### Models that DON'T fit 16GB regardless of quant

| Model | Smallest available | Why |
|:--|--:|:--|
| `ThalisAI/GLM-4.7-Flash-heretic` | Q4_K_M 18.13 GB | Repo has **no** sub-4-bit quant. 30B MoE. Needs 32GB |
| `huihui-ai/Huihui-GLM-5.3-Flash-abliterated-GGUF` | UD-IQ1_S 93.09 GB | 320B/18B active — needs 96GB+ Mac Studio |
| `huihui-ai/Huihui-Qwen3.5-9B-abliterated` | bf16 19.32 GB | bf16 only; use the GGUF line instead |
| `mlx-community/Huihui-Qwen3.5-9B-Claude-4.6-Opus-abliterated-4bit` | 18.82 GB | ❌ |
| `mlx-community/MiniMax-M2.5-Uncensored-4bit` | 128.66 GB | ❌ |

## GLM-4.7-Flash specifically

Base: `zai-org/GLM-4.7-Flash` — 31.2B total / ~3B active, 200K ctx, MIT, released 2026-01-19, MIT-licensed open weights.

**Abliterated variants and their smallest quant:**

| Repo | Smallest | Size | dl / likes |
|:--|:--|--:|:--|
| `DavidAU/GLM-4.7-Flash-Uncensored-Heretic-NEO-CODE-Imatrix-MAX-GGUF` | IQ2_M | 10.31 GB | 42K / 452 |
| `mradermacher/GLM-4.7-Flash-Derestricted-i1-GGUF` | IQ1_M | 6.86 GB | 1.2K / 14 |
| `juanml82/GLM-4.7-Flash-heretic-gguf` | MXFP4_MOE | 16.97 GB | 238 / 0 |
| `ThalisAI/GLM-4.7-Flash-heretic` | Q4_K_M | 18.13 GB | 7.1K / 1 |
| `huihui-ai/Huihui-GLM-4.7-Flash-abliterated` | bf16 | ~61 GB | 1.1K / 98 |

**Quality caveat:** GLM-4.7-Flash scores only **45–48%** on mlx-coding-bench — well below Qwen3.5-9B (61–64%). At 2–3 bit on 16GB it drops further. If the user's goal is quality, a 9B dense at 4-bit beats a 30B MoE at 2-bit.

## Practical guidance

**If the user wants uncensored AND good quality on 16GB:**
1. 9B dense at 4-bit (Q4_K_M / IQ4_XS) — best quality-per-GB.
2. 27B MoE at IQ2/Ternary — more "raw power", lower precision, still often competitive.

**If the user wants uncensored AND maximum reasoning:**
- `gpt-oss-20b` MXFP4 — native MXFP4 quantization, 131K ctx, strong reasoning; 12.19GB fits but is tight.

**If the user can upgrade to 32GB:**
- Everything opens up: GLM-4.7-Flash Q4_K_M 18.13GB, Qwen3.8-27B Q4_K 16.81GB, gpt-oss-20b Q5_1.

**Install patterns:**
```bash
# MLX (Apple Silicon, fastest)
mlx_lm.chat --model mlx-community/DeepSeek-V4-Pro-Qwen3.5-9B-UNCENSORED-heretic-OptiQ-4bit

# Ollama with a GGUF
ollama run hf.co/DavidAU/Qwen3.5-9B-The-Defiant-Fable-Uncensored-Heretic-NEO-IMATRIX-MAX-MTP-GGUF:Q4_K_M

# llama.cpp direct
llama-cli -hf DavidAU/Qwen3.5-9B-The-Defiant-Fable-Uncensored-Heretic-NEO-IMATRIX-MAX-MTP-GGUF:Q4_K_M -c 8192
```

## Legal / safety notes to surface

- **Licensing:** base models are often MIT, but abliterated derivatives frequently re-license as `other` (proprietary). Check `cardData.license`. ThalisAI's repo is `other`.
- **Publisher warnings:** huihui's cards carry explicit warnings about sensitive output and legal responsibility. Surface this once — the user is the one responsible.
- **Derivative lineage:** many "uncensored" repos are merges of several bases plus a distillation. If the user cares about provenance, check `base_model` in cardData.

## Pitfalls

- **"Uncensored" in the name proves nothing.** Check for actual ablation metrics or `abliterated`/`heretic` tags.
- **Downloads ≠ quality.** The most-downloaded uncensored repos are frequently IQ2/IQ3 — fast to download, slow to run, dumb to talk to.
- **Never recommend a bf16 repo on a 16GB Mac.** Check the actual bytes before recommending; several popular "abliterated" repos ship bf16 only.
- **Model-card sizes lie** (see `hf-api-discovery.md`).
- **Re-verify popularity before recommending.** These numbers change; re-query the API.
- **Architecture support gates everything.** GLM-5.3-Flash needed an unsloth llama.cpp fork at release; gemma-4 and Qwen3.8 need recent llama.cpp. An old llama.cpp will fail to load a newer arch even if the file size fits perfectly.
