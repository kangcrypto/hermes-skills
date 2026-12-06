# Benchmark Sources for Local LLM Speed & Quality

Where measured tok/s and quality numbers come from, and how to use them without over-claiming.

## The rule

**Never quote a tok/s figure without naming the chip it was measured on.** A bare "62 tok/s" is meaningless — it may be an M5 Max or an M4 mini. If you interpolate for the user's chip, say it's an estimate.

## Source 1 — mlx-coding-bench (best structured table)

`https://raw.githubusercontent.com/weklund/mlx-coding-bench/main/README.md`

Publishes per-chip tables with three columns: **RAM (int4 footprint), Quality %, Gen tok/s**. The quality metric is an 81-problem suite (coding, reasoning, tool calling, math, writing) with majority vote across 3 runs; the reference point is Claude Opus 4.6 scoring 86.7% on the same suite via API.

Sections are headed `### M4 Pro 64GB`, `### M5 Max 128GB`, etc. The `†` marker flags rows whose token-budget multiplier differed from the default 1× — treat those as not strictly comparable.

Verified snapshot (M4 Pro 64GB / M5 Max 128GB):

| Model | RAM | Quality (M4 Pro) | tok/s (M4 Pro) | tok/s (M5 Max) |
|:--|--:|--:|--:|--:|
| Qwen 3.6-27B (dense) | 17.0 GiB | 90.1% | 16 | 32 |
| Qwen 3.6-35B-A3B (MoE) | 20.7 GiB | 86.2% | 86 | 133 |
| gpt-oss-20b | 11.8 GiB | 67.0% | 88 | — |
| Qwen 3.5-9B (dense) | 7.3 GiB | 61.6% | 39 | 79 |
| GLM-4.7-Flash (MoE) | 17.6 GiB | 45.3% | 62 | 96 |
| phi-4 | 9.2 GiB | 66.0% | 28 | — |
| gemma 4 26B-A4B-it (MoE) | 15.3 GiB | 64.1% | 65 | 110 |
| LFM2-24B-A2B (MoE) | 14.2 GiB | 67.3% | 117 | 180 |

Speed-only rows (no quality yet) live inside a `<details>` block with the same columns.

Parsing note: the tables are standard markdown — split on `|` and skip the separator row. Use `re.finditer(r'^###\s*(.+)$', text, re.M)` to enumerate hardware sections.

## Source 2 — mlx.app (memory-per-precision table)

`https://mlx.app/run/<model-slug>`

Publishes, per precision: **weights bytes**, **weights + context bytes**, and the **smallest Mac** that runs it well. Plus a per-chip tok/s range table.

Example (GLM-4.7-Flash):

| Version | Weights | With context | Smallest Mac |
|:--|--:|--:|--:|
| 8-bit | 31.9 GB | 34.5 GB | 48 GB |
| 6-bit | 24.4 GB | 26.4 GB | 36 GB |
| 4-bit | 16.9 GB | 18.4 GB | 32 GB |
| 3-bit | 13.1 GB | 14.6 GB | 24 GB |
| 2-bit | 9.4 GB | 10.9 GB | 16 GB |

**"Smallest Mac" already encodes the 75% rule** — the 2-bit row says 16 GB, not 11 GB. Useful as a cross-check on your own math.

Also lists chip tiers with tok/s ranges, e.g. M5 base 41–72 tok/s at 4-bit, M5 Pro 43–77 at 8-bit.

Site has an open data export: `https://mlx.app/data` (JSON, CSV).

## Source 3 — oMLX benchmark pages

`https://omlx.ai/benchmarks/performance/<id>`

Single-session runs with full detail: PP tok/s (prefill), TG tok/s (generation), TTFT in ms, peak memory in GB, batch scaling, thermal state, and the exact model settings.

Verified example — GLM-4.7-Flash on M4 (10c) 32GB, 4-bit, oMLX 0.2.10, macOS 26.3.1:

| Context | PP tok/s | TG tok/s | Peak mem |
|--:|--:|--:|--:|
| 1k | 334.7 | 35.8 | 16.3 GB |
| 4k | 272.0 | 28.5 | 17.4 GB |
| 8k | 214.6 | 22.3 | 18.9 GB |

Note how peak memory grows with context and TG tok/s drops — this is the KV-cache tax in action, and the reason "200K context" claims are meaningless on small-RAM machines.

Second verified example — GLM-4.7-Flash-MLX-8bit on M5 Max (40c) 64GB: 1k → 2,993 PP / 76.0 TG / 30.3 GB peak; 4k → 2,928 PP / 63.9 TG / 31.3 GB.

## Source 4 — 368-model benchmark on a 16GB Mac mini

HF dataset `Manojb/macmini-16gb-bench-gguf-mlx`, analysis at
`https://huggingface.co/datasets/Manojb/macmini-16gb-bench-gguf-mlx/blob/main/ANALYSIS.md`

Hardware: **Apple M4, 16GB unified memory, 10 GPU cores**, macOS 26.3. Runtimes: `llama-server` (GGUF) and `mlx_lm.server` (MLX). Suite: GSM8K (20 problems) + MMLU (60 questions), perf at ctx 1024/4096, concurrency 1/2. **368 models total** (331 GGUF + 37 MLX).

**The 16GB memory wall finding**: ~12.4GB recommended working set for the GPU; models exceeding it fall back to CPU-only inference, which is 10–100× slower.

GLM-4.7-Flash family results from that run:

| Model | Quant | TPS avg | TTFT(1k) | R-MMLU |
|:--|:--|--:|--:|--:|
| GLM-4.7-Flash-Uncen-Hrt-NEO-CODE-MAX-imat | IQ3_M | 2.2 | 1.89s | 16.7% |
| GLM-4.7-Flash-Uncen-Hrt-NEO-CODE-MAX-imat | IQ2_M | 2.9 | 1.20s | 7.0% |
| glm-4.7-flash-claude-4.5-opus | IQ3_XS | 9.0 | 0.87s | 33.3% |
| glm-4.7-flash-claude-4.5-opus | Q3_K_S | 12.8 | 0.96s | 17.5% |
| gpt-oss-20b-glm-4.6-distill | Q8_0 | 9.2 | 3.13s | 53.3% |

**The lesson this table teaches**: at low quant, speed collapses *and* accuracy collapses. A model running at 2.2 tok/s with 16.7% R-MMLU is worse than useless — no human waits 20 minutes for a wrong answer. Prefer a smaller model at 4-bit over a bigger model at 2-bit.

**Access caveat**: the `datasets-server` rows API returns "does not exist or is not accessible" for this public dataset. Fetch the raw file from the repo web UI / `resolve/main` path instead.

## Source 5 — oMLX blog measurements

`https://ondeviceworks.com/glm-4-7-flash-benchmarks-mac-pc.html`

Independent measured table (M5 10-core GPU 32GB, macOS 26.3, oMLX 0.2.11, 4-bit, 1k test point): **587.4 PP tok/s, 45.9 TG tok/s, 1.743s TTFT, 16.3GB peak**. At 4k: 641.2 PP, 36.7 TG, 17.3GB peak.

Also includes RTX 3090 (24GB, Ollama 0.31.1, Q4_K_M): 4.32 PP, 134.6 TG, 24.3s TTFT.

Caveat: the page states these are third-party measurements it did not run itself, and that PP and TG numbers come from different workload settings — do not read them as one end-to-end request.

## Source 6 — Apple Silicon hardware specs (authoritative bandwidth table)

Apple's own spec pages are the source of truth for memory bandwidth. The
number that matters is **memory bandwidth**, not TOPS or core count.

| Page | URL |
|:--|:--|
| MacBook Pro 14"/16" (M5 family) | `https://support.apple.com/en-us/126318` / `126319` |
| MacBook Pro 13" | `https://www.apple.com/macbook-pro-13/specs` |
| Mac mini | `https://www.apple.com/mac-mini/specs` |

Verified M5-line bandwidths (2026): base M5 **153 GB/s**, M5 Pro **307 GB/s**,
M5 Max 32-core **460 GB/s**, M5 Max 40-core **614 GB/s**, M5 Ultra **1.2 TB/s**.
Base M5 has 16/24/32 GB unified memory; 24GB+ configs run at 170 GB/s.

Scrape it rather than recall it:
```bash
curl -sL "https://www.apple.com/macbook-pro/specs" | python3 -c "
import re,html,sys
t=sys.stdin.read()
txt=html.unescape(re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ',t)))
for m in re.finditer(r'(\d+)GB/s memory bandwidth', txt):
    print(m.group(0), '|', txt[max(0,m.start()-90):m.start()].strip()[-90:])
"
```

## Source 7 — X/Twitter posts as *discovery* pointers, not as data

A user often shares an X post announcing a new quantization. The post itself
is a **pointer**; the data lives in the linked HF repo + GitHub runtime.

**Pattern that worked (2026-12-06):** @TeksEdge post →
`shinmegamiboson/Qwen4-35B-A3B-LookAtMyQuant-*` on HF →
`github.com/ShinMegamiBoson/lookatmyquant` runtime.

How to mine it:
1. `web_extract` the post URL — `x.com/<user>/status/<id>` extracts fine and
   returns the text plus **replies**, which often contain the HF/GitHub links.
2. **Always read the replies** — the post body says "links in ALT" and the
   actual repos are usually in the reply thread.
3. Enumerate the publisher's whole catalog via the HF API:
   `https://huggingface.co/api/models?author=<author>&limit=50`
   (25 repos found for `shinmegamiboson` — a whole quantization family, not
   just the one in the post).
4. The **repo README** carries the real benchmark table (accuracy, KL,
   router modes, RAM vs disk). That is your measured data.
5. The **GitHub README** carries the runtime install command and the
   methodology.

⚠️ A viral X post is a **trust signal, not a measurement**. Prefer the repo's
own published benchmark over the post's headline number, and prefer your own
parse of the artifact over both.

## How to interpolate

1. Find the user's chip in the mlx-coding-bench or mlx.app tables. If absent, pick the nearest chip by **memory bandwidth**, not by marketing tier.
2. Scale by bandwidth ratio: `target_tps ≈ source_tps × (target_bw / source_bw)`.
3. Apply a derating factor for laptops (thermal throttling): ~0.8–0.9× sustained.
4. Check the quality column for the same model at the same quantization — that's the number that tells you whether the speed is usable.
5. Present as a range, e.g. "~50–55 tok/s (estimated from M4 Pro 39 @ 273 GB/s vs M5 153 GB/s…)".

## The quality question nobody asks

Speed is only half of it. Before recommending a model, check **what quality actually survives at the quantization you need**. The 16GB M4 dataset shows R-MMLU collapsing to 7–33% for aggressive low-bit quants. Report the quality number alongside the speed number so the user can judge.

## Pitfalls

- **Estimates are not measurements.** mlx.app explicitly says "these are estimates, not measurements" and derives them from bandwidth ÷ bytes-per-token × a 45–80% efficiency band. Label them as estimates.
- **Different tools, different numbers.** MLX and llama.cpp differ by ~15–20% on the same weights (MLX typically faster on Apple Silicon).
- **Context length affects speed.** Always state the context the number was measured at.
- **Prefill and generation are different metrics.** PP tok/s can be 5–10× higher than TG tok/s. Don't mix them in one table.
- **Batch size changes generation speed materially.** oMLX measured 1.2–1.5× from batch 1→8 on a 4-bit 30B MoE.
- **int8 results are a separate table** in mlx-coding-bench and not comparable to the int4 rows.
