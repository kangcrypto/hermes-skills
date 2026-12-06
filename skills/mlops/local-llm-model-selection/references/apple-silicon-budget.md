# Apple Silicon Memory Budgets

Rules for turning "I have a Mac with N GB" into "this model fits / doesn't fit", plus the chip speed table.

## The 75% rule

macOS reserves a portion of unified memory for the OS, GPU driver, window server, and other processes, leaving the Metal GPU allocation at roughly **75% of total unified memory** in practice.

| Mac unified memory | Realistic model budget | Usable GPU allocation |
|--:|--:|--:|
| 8 GB | ~5 GB | ~6 GB |
| 16 GB | **~10–12 GB** | ~12 GB |
| 24 GB | ~18 GB | ~18 GB |
| 32 GB | ~24 GB | ~24 GB |
| 48 GB | ~36 GB | ~36 GB |
| 64 GB | ~48 GB | ~48 GB |
| 96 GB | ~72 GB | ~72 GB |
| 128 GB | ~96 GB | ~96 GB |
| 256 GB | ~192 GB | ~192 GB |
| 512 GB | ~384 GB | ~384 GB |

**Workable budget ≈ 0.6–0.75 × nominal RAM for weights alone**, and you still need ~1.5GB for KV cache + runtime overhead. On a 16GB Mac that means: **target ≤10GB of weights**, absolute ceiling ~12GB before you start swapping to SSD.

The failure mode is nasty rather than graceful: when the model exceeds the Metal budget, macOS silently spills to swap, generation speed collapses from ~50 tok/s to ~2 tok/s, and the machine becomes unusable. Always verify fit *before* recommending.

## RAM upgrade paths (the escape hatch)

Always quantify this — it is frequently the highest-value advice.

| Machine | Base | Max | Upgrade cost | What it unlocks |
|:--|:--|:--|:--|:--|
| Mac mini M6 | 16GB | 32GB | ~$200/8GB | Whole 4-bit tier for 27–30B models |
| Mac mini M5 Pro | 24GB | 64GB | ~$200/8GB | 6–8-bit for 30B MoE |
| MacBook Pro M5 | 16GB | 32GB | ~$200/8GB | Same as mini |
| MacBook Pro M5 Pro | 24GB | 64GB | ~$200/8GB | 8-bit for 30B MoE |
| Mac Studio M5 Max | 36GB | 128GB | ~$500/24GB | 8-bit for 70B+ |
| Mac Studio M5 Ultra | 96GB | 512GB | varies | 4-bit for 300B+ |

**A +$200 memory upgrade usually beats a $200 GPU upgrade** for local LLMs on Apple Silicon, because unified memory *is* the VRAM.

## Chip bandwidth and speed

Generation speed ceiling ≈ memory bandwidth ÷ bytes read per token, with real runs reaching 45–80% of that ceiling.

| Chip | Bandwidth | RAM options | Model tier that fits |
|:--|--:|:--|:--|
| M1 | 100 GB/s | 8–16GB | ≤5GB (2-bit 9B) |
| M2 / M2 Pro | 100 / 200 GB/s | 8–24GB | ≤6GB / ≤14GB |
| M2 Max | 400 GB/s | 16–96GB | ≤18GB / 8-bit 20B |
| M3 | 100 GB/s | 8–24GB | ≤6GB |
| M3 Pro / Max | 150 / 300 / 400 GB/s | 18–64GB | ≤12GB / 8-bit 30B |
| M4 / M4 Pro / M4 Max | 120 / 273 / 410 GB/s | 16–64GB | ≤12GB / 8-bit 30B |
| **M5 / M6 (base)** | **153 GB/s** | **16–32GB** | **≤10GB (4-bit 9B–14B)** |
| M5 Pro | 307 GB/s | 24–64GB | ≤24GB (8-bit 30B) |
| **M5 Max 32-core GPU** | **460 GB/s** | 36GB | ≤30GB (4-bit 35B MoE) |
| **M5 Max 40-core GPU** | **614 GB/s** | 48–128GB | ≤48GB (8-bit 70B) |
| M5 Ultra | 1.2 TB/s | 96–512GB | ≤192GB (4-bit 300B) |

At 24GB+ the M5/M6 base jumps to 170 GB/s. The M5 Pro is 307 GB/s — 2× the base.

⚠️ **"M5 Max" is sold in TWO bandwidth tiers — check the GPU core count.**
32-core GPU = **460 GB/s**, 40-core GPU = **614 GB/s**. Same name, 1.33× the
speed difference, ~25% on decode for large models. The 460 GB/s variant is
often quoted by reviewers as "the M5 Max" because it's the cheaper config —
so a headline number sourced from an M5 Max review may be 25% optimistic for
the user's actual machine.

### Interpolating a speed estimate

Measured reference points (MLX int4, 1024-token prompt):

| Chip | Qwen3.5-9B dense | gpt-oss-20b | GLM-4.7-Flash |
|:--|--:|--:|--:|
| M4 Pro | 39 tok/s | 88 tok/s | 62 tok/s |
| M5 Max | 79 tok/s | — | 96 tok/s |
| M5 (base) | **~50–55 tok/s** | **~60–70 tok/s** | **~65–75 tok/s** |

Base M5 ≈ 60–70% of M5 Max. MoE models read only their active subset per token, so they run faster than a dense model of the same total size — but they still need the *full* size in RAM.

## Verifying specs from Apple directly

Do not recall these numbers; scrape them.

```bash
for page in macbook-air macbook-pro mac-mini mac-studio; do
  curl -sL "https://www.apple.com/$page/specs/" -o "/tmp/$page.html"
done
```

Then strip tags and grep for the bandwidth/memory strings (see the SKILL.md snippet). Apple's pages render specs as plain text inside the HTML, so regex over tag-stripped text works well.

## Discrete GPU / CPU boxes

- **NVIDIA/AMD**: no 75% cap. Budget = VRAM − display output (~0.5–1GB) − driver overhead. Speed depends on memory bandwidth too (RTX 3090 ≈ 936 GB/s, 4090 ≈ 1008 GB/s).
- **CPU-only**: budget = system RAM − OS. Speed is single-digit tok/s for 7B-class models; usable only for small models (1–4B) or as an offload target.
- **Windows**: same VRAM rules as Linux, but GPU allocation is fully user-controlled (no 75% cap).

## Context length reality

A model advertising 200K context does not give you 200K on a 16GB Mac. KV cache grows linearly with context, and on 16GB you have ~1.5GB of headroom for it.

| Budget | Practical context |
|:--|:--|
| 16 GB Mac | 8K–16K |
| 24 GB Mac | 16K–32K |
| 32 GB Mac | 32K–64K |
| 64 GB+ | 64K–128K |

Models with **hybrid attention** (linear_attention + periodic full_attention, as in Qwen3.5 and GLM-5.3) have much cheaper KV, so they hold long context in far less memory than dense-attention models of equal parameter count. Check `layer_types` in config.json when context matters.

## Pitfalls

- **Nominal RAM ≠ budget.** The single most common error. 16GB Mac ≠ 16GB for the model.
- **"16GB/512GB" is a MacBook Pro M5 config** — the 512GB is SSD, irrelevant to model fit except as download/disk space.
- **There is no "Mac Pro" M-series.** Mac mini and Mac Studio are the desktops. A MacBook Pro M5 and a Mac mini M5 have the *same* chip (10-core CPU, 10-core GPU, 153 GB/s) — the answer is identical for both.
- **Watch the thermal design.** A MacBook Pro under sustained load throttles; a Mac mini sustains clocks better. Expect 10–20% lower sustained throughput on a laptop.
- **8GB machines**: only 2-bit 9B-class models fit. Assume 30–60 tok/s and degraded quality.
