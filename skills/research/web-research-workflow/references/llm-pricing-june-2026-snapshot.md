# LLM Pricing Snapshot — Late June 2026

Captured 2026-06-26 via OpenRouter API. Use as a quick reference when Boss asks
"mana yang worth it" / "GLM-5.2 vs Sonnet" / coding model recommendations.
Refresh by re-running the OpenRouter probe in `web-research-workflow`.

## Top coding models on OpenRouter (1M in + 200K out typical session)

Sorted by total session cost. Free tier highlighted.

| Model | Input $/M | Output $/M | Context | Total $/session |
|---|---|---|---|---|
| `qwen/qwen3-coder:free` ⭐ | $0 | $0 | **1M** | **$0** |
| `qwen/qwen3-next-80b-a3b-instruct:free` | $0 | $0 | 262K | $0 |
| `qwen/qwen3-235b-a22b-2507` | $0.090 | $0.100 | 262K | $0.110 |
| `qwen/qwen3.5-flash-02-23` | $0.065 | $0.260 | 1M | $0.117 |
| `qwen/qwen3-235b-a22b-thinking-2507` | $0.100 | $0.100 | 262K | $0.120 |
| `deepseek/deepseek-v4-flash` | $0.090 | $0.180 | 1M | $0.126 |
| `qwen/qwen3.5-9b` | $0.100 | $0.150 | 262K | $0.130 |
| `openai/gpt-5-nano` | $0.050 | $0.400 | 400K | $0.130 |
| `google/gemini-2.5-flash-lite-preview` | $0.100 | $0.400 | 1M | $0.180 |
| `qwen/qwen3-coder-next` | $0.110 | $0.800 | 262K | $0.270 |
| `z-ai/glm-5.2` | **$0.95** | **$3.00** | **1M** | **$1.55** |
| `anthropic/claude-sonnet-4.6` | $3.00 | $15.00 | 1M | $6.00 |
| `anthropic/claude-opus-4.8` | $5.00 | $25.00 | 1M | $10.00 |

## Direct API pricing (for comparison)

| Provider/Model | Input $/M | Output $/M |
|---|---|---|
| Z.ai GLM-5.2 (direct) | $1.40 | $4.40 |
| Z.ai GLM-5.1 | $1.40 | $4.40 |
| Z.ai GLM-5 | $1.00 | $3.20 |
| Z.ai GLM-5-Turbo | $1.20 | $4.00 |
| Z.ai GLM-4.7-FlashX | $0.07 | $0.40 |

**Insight:** OpenRouter's `z-ai/glm-5.2` is **32% cheaper than Z.ai direct**
($0.95 vs $1.40 input, $3.00 vs $4.40 output). And OpenRouter adds provider
failover — if Z.ai down, routes to backup.

## Free coding tier strategy

Two free models on OpenRouter carry meaningful capability:

1. **`qwen/qwen3-coder:free`** — 1M context, coding-specialized, ~20 req/day
   fair-use limit. Use for: boilerplate, unit tests, CRUD, simple refactor,
   doc generation.
2. **`qwen/qwen3-next-80b-a3b-instruct:free`** — 262K context, 80B MoE (active
   ~3B). General purpose + coding. Higher rate limit than `qwen3-coder:free`.

Boss's recommended tier routing (smart mix, ~$20-50/month for power user):
- **80% tasks** → free models
- **15% tasks** → `qwen3-235b-thinking` or `deepseek-v4-flash` ($0.10-0.20/session)
- **5% tasks** → `z-ai/glm-5.2` for heavy 1M-context ($1.55/session)
- **Critical only** → Claude Sonnet/Opus ($6-10/session)

## Notable absentees from this snapshot

- `qwen/qwen3-coder:free` is on OpenRouter, **not** on Z.ai or Anthropic direct.
  This is the single biggest free-LLM deal as of 2026-06.
- Anthropic `claude-fable-5` ($10/$50) and `claude-fable-latest` exist but are
  rumored internal preview — likely not general-access.

## Refreshing this snapshot

```bash
curl -sS "https://openrouter.ai/api/v1/models" -H "Accept: application/json" \
  -o /tmp/or-models.json
python3 << 'EOF'
import json
d = json.load(open("/tmp/or-models.json"))
models = d["data"]
print(f"Total models: {len(models)}")
# Top free coding models
free_coding = [m for m in models
               if float(m.get("pricing", {}).get("prompt", 1)) == 0
               and float(m.get("pricing", {}).get("completion", 1)) == 0
               and any(kw in m["id"].lower() for kw in ["coder", "code", "qwen", "deepseek"])]
for m in sorted(free_coding, key=lambda x: -x.get("context_length", 0))[:10]:
    print(f"  {m['id']:60s} | ctx: {m.get('context_length','?'):>10}")
EOF
```
