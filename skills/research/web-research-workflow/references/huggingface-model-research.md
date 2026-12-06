# HuggingFace Model Deep-Research Recipe

When Boss asks about a specific HF model (e.g. `huihui-ai/Huihui-Qwythos-9B-Claude-Mythos-5-1M-abliterated-GGUF`), use this 4-call recipe to extract canonical spec without hallucinating.

## Step 1: Full metadata JSON

```bash
curl -sS "https://huggingface.co/api/models/<author>/<model>" -H "Accept: application/json" \
  -o /tmp/hf-meta.json
```

Returns:
- `id`, `author`, `tags[]`, `pipeline_tag`, `library_name`
- `downloads`, `likes`, `gated`, `disabled`, `sha`
- `cardData.base_model[]` — the base model chain (foundation → fine-tune → abliterated → GGUF)
- `gguf` block: `architecture`, `context_length`, `total` (bytes), `chat_template` (huge — usually skip)
- `transformersInfo.auto_model`
- `config` block (sometimes populated)

Key fields to grep for:

```python
import json
d = json.load(open("/tmp/hf-meta.json"))
print("Base model:", d.get("cardData", {}).get("base_model"))
print("Tags:", d.get("tags"))
print("Downloads:", d.get("downloads"))
print("GGUF ctx:", d.get("gguf", {}).get("context_length"))
print("Architecture:", d.get("gguf", {}).get("architecture") or d.get("transformersInfo", {}).get("auto_model"))
```

## Step 2: Raw README.md

```bash
curl -sS "https://huggingface.co/<author>/<model>/raw/main/README.md" \
  -o /tmp/hf-readme.md
```

The README is **gold** — typically has:
- Model description + headline capabilities
- Benchmark tables (vs. base model)
- Hardware requirements (VRAM per tier)
- Sampling parameter recommendations (temp, top_p, etc.)
- Pitfalls / failure modes
- License, citation, contact

Read at minimum: the first 100 lines + any section titled "Headline", "Capabilities", "Sampling", "Practical notes".

## Step 3: Raw config.json (for technical entities)

```bash
curl -sS "https://huggingface.co/<author>/<model>/raw/main/config.json" \
  -o /tmp/hf-config.json
```

Critical fields per model family:

| Field | Meaning |
|---|---|
| `architectures` | Model class (e.g. `Qwen3_5ForConditionalGeneration`) |
| `model_type` | Family identifier (e.g. `qwen3_5`, `glm_moe_dsa`) |
| `num_hidden_layers`, `hidden_size`, `num_attention_heads` | Architecture depth/width |
| `max_position_embeddings` | Native context length (before rope-scaling) |
| `rope_parameters` / `rope_theta` | RoPE config — look for `rope_type: "yarn"` indicating long-context extension |
| MoE: `n_routed_experts`, `num_experts_per_tok`, `moe_intermediate_size` | Active vs total params |
| `vocab_size` | Tokenizer vocab |

## Step 4: Cross-reference base model chain

If `cardData.base_model` is set, follow the chain to understand lineage:

```python
import json, subprocess
d = json.load(open("/tmp/hf-meta.json"))
base = d.get("cardData", {}).get("base_model", [])
if isinstance(base, str):
    base = [base]
for b in base:
    print(f"\n--- Base: {b} ---")
    out = subprocess.run([
        "curl", "-sS",
        f"https://huggingface.co/api/models/{b}",
        "-H", "Accept: application/json"
    ], capture_output=True, text=True, timeout=10)
    bd = json.loads(out.stdout)
    print("  Author:", bd.get("author"))
    print("  Downloads:", bd.get("downloads"))
    print("  Likes:", bd.get("likes"))
    print("  Tags:", bd.get("tags", [])[:10])
    print("  Pipeline:", bd.get("pipeline_tag"))
```

For each level, fetch its README to confirm what changed at each step (data, fine-tune type, RLHF, etc.).

## Worked example: huihui-ai/Huihui-Qwythos-9B-Claude-Mythos-5-1M-abliterated-GGUF

Chain discovered:
```
Qwen/Qwen3.5-9B (foundation)
   ↓ full fine-tune, 500M tokens Claude traces
empero-ai/Qwythos-9B-Claude-Mythos-5-1M (reasoning + agentic)
   ↓ "abliteration" (safety filter removed)
huihui-ai/Huihui-Qwythos-9B-...-abliterated (uncensored)
   ↓ GGUF quantization
huihui-ai/Huihui-Qwythos-9B-...-abliterated-GGUF
```

Key spec from config:
- 9B params (full fine-tune, not distill)
- 1,048,576-token context (YaRN factor=4.0 from native 262K)
- architecture: `qwen35`
- Tags: `reasoning`, `uncensored`, `long-context`, `1M-context`, `function-calling`, `tool-use`, `sft`, `full-fine-tune`, `cybersecurity`, `biomedical`, `agentic`, `abliterated`, `GGUF`, `MTP`
- License: Apache 2.0
- New (0 downloads) — recently published

## Author pattern recognition

If the author is `huihui-ai`, recognize the **abliterated models aggregator** pattern. List their other models to confirm:

```bash
curl -sS "https://huggingface.co/api/models?author=huihui-ai&limit=30" \
  -H "Accept: application/json" \
  | python3 -c "
import json, sys
d = json.load(sys.stdin)
for m in d:
    print(f\"{m['id']:80s} | {m.get('downloads',0):6d} DL | {m.get('likes',0):3d} like\")
"
```

Their typical portfolio: take a strong model (Qwen3.x, Gemma-4, GLM-5.x, DeepSeek-V4), remove safety filter via "abliteration" (post-processing technique), republish as GGUF quant. Warning disclaimers in every README.

## What to extract vs. what to skip

**Extract (cheap, high-signal):**
- tags[], base_model, downloads, likes, license, model_type
- First 50 lines of README (capabilities + headline)
- max_position_embeddings + rope config (from config.json)
- gguf context_length, architecture, total bytes

**Skip (high-volume, low-signal):**
- chat_template (hundreds of lines of Jinja — only needed if debugging tokenization)
- Full git history of the model repo (most "models" are single-commit snapshots)
- safetensors.index.json (just for weight file enumeration — irrelevant for research)

## One-liner: full recipe

```bash
# Save to /tmp as you go
MODEL="huihui-ai/Huihui-Qwythos-9B-Claude-Mythos-5-1M-abliterated-GGUF"
curl -sS "https://huggingface.co/api/models/$MODEL" -H "Accept: application/json" -o /tmp/hf.json
curl -sS "https://huggingface.co/$MODEL/raw/main/README.md" -o /tmp/hf.md
curl -sS "https://huggingface.co/$MODEL/raw/main/config.json" -o /tmp/cfg.json
# Then python3 -m json.tool /tmp/hf.json | head -50
```
