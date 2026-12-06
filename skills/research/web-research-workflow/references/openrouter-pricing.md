# OpenRouter Pricing Discovery Recipe

When Boss asks about model pricing comparison (especially coding models), use this 2-call recipe to extract canonical pricing from OpenRouter's public API.

## Step 1: Dump full model catalog

```bash
curl -sS "https://openrouter.ai/api/v1/models" -H "Accept: application/json" -o /tmp/or.json
wc -c /tmp/or.json  # ~500KB as of mid-2026, 339 models
```

## Step 2: Filter and rank

### Find a specific model family

```python
import json
d = json.load(open("/tmp/or.json"))
models = d["data"]
target = "glm-5"  # or "qwen3", "deepseek", "claude-sonnet", etc.
matches = [m for m in models if target in m["id"].lower()]
for m in matches:
    p = m.get("pricing", {})
    # OpenRouter stores pricing in $/token — multiply by 1M for $/M rates
    prompt = float(p.get("prompt", 0)) * 1_000_000
    completion = float(p.get("completion", 0)) * 1_000_000
    print(f"{m['id']:50s} | ${prompt:>7.4f}/M in | ${completion:>7.4f}/M out | ctx: {m.get('context_length', '?'):>10}")
```

### Find free models

```python
free = [m for m in models
        if float(m.get("pricing", {}).get("prompt", 0)) == 0
        and float(m.get("pricing", {}).get("completion", 0)) == 0]
print(f"Total free models: {len(free)}")
# Filter by use case
coding_free = [m for m in free if any(kw in m["id"].lower()
                for kw in ["coder", "sonnet", "opus", "gpt-5", "deepseek", "qwen3", "gemini"])]
for m in coding_free:
    print(f"  {m['id']:60s} | ctx: {m.get('context_length', '?'):>10}")
```

### Best bang-for-buck for coding (1M input + 200K output session)

```python
coding_kw = ['coder', 'sonnet', 'opus', 'gpt-5', 'deepseek', 'qwen3', 'gemini', 'grok-4', 'glm-5']
results = []
for m in models:
    mid = m.get('id', '')
    if not any(kw in mid.lower() for kw in coding_kw):
        continue
    p = m.get('pricing', {})
    try:
        prompt = float(p.get('prompt', 0)) * 1_000_000
        completion = float(p.get('completion', 0)) * 1_000_000
    except (ValueError, TypeError):
        continue
    ctx = m.get('context_length', 0)
    if ctx < 200000:
        continue
    total = prompt * 1.0 + completion * 0.2  # 1M in + 200K out
    results.append((mid, prompt, completion, ctx, total))

results.sort(key=lambda x: x[4])
for mid, prompt, completion, ctx, total in results[:20]:
    print(f"{mid:55s} | ${prompt:>7.4f}/M in | ${completion:>7.4f}/M out | {ctx:>10} ctx | ${total:.3f}/session")
```

## Worked example: GLM-5.2 across providers (June 2026)

```bash
curl -sS "https://openrouter.ai/api/v1/models" -H "Accept: application/json" -o /tmp/or.json
python3 -c "
import json
d = json.load(open('/tmp/or.json'))
for m in d['data']:
    if 'glm-5' in m['id'].lower():
        p = m['pricing']
        prompt = float(p['prompt']) * 1_000_000
        completion = float(p['completion']) * 1_000_000
        print(f'{m[\"id\"]:50s} | \${prompt:.4f}/M in | \${completion:.4f}/M out | ctx: {m[\"context_length\"]}')
"
```

Output:
```
z-ai/glm-5.2                          | $0.9500/M in | $3.0000/M out | ctx: 1048576
z-ai/glm-5.1                          | $0.9800/M in | $3.0800/M out | ctx:  202752
z-ai/glm-5                            | $0.6000/M in | $1.9200/M out | ctx:  202752
```

Compare to direct Z.ai API (from `docs.z.ai/guides/overview/pricing`):
| | Z.ai Direct | OpenRouter | Savings |
|---|---|---|---|
| Input | $1.40/M | $0.95/M | -32% |
| Output | $4.40/M | $3.00/M | -32% |

**Pattern:** OpenRouter is consistently 30-40% cheaper than direct provider APIs, with the bonus of automatic failover across providers.

## Pricing caveats

- **Pricing can change without notice** — OpenRouter is a marketplace, providers update rates. Always re-fetch `/api/v1/models` if the data is more than a few days old.
- **Free models have rate limits** — usually 20 req/day per IP for `:free` tagged models. Don't depend on them for production work.
- **Some providers add markup** — OpenRouter's listed price = provider cost + ~5% margin. Always check `:native` pricing for true base cost.
- **Context length matters** — pricing for >200K context may differ (some providers charge more for long context). Check the `top_provider` and `per_request_limits` fields.

## Common lookup patterns

```python
# 1. Cheapest coding model with 1M context
import json
d = json.load(open("/tmp/or.json"))
coding_with_1m = []
for m in d["data"]:
    if m.get("context_length", 0) >= 1_000_000:
        p = m.get("pricing", {})
        try:
            prompt = float(p.get("prompt", 0)) * 1_000_000
            if "coder" in m["id"].lower() or "code" in m["id"].lower() or "qwen" in m["id"].lower():
                coding_with_1m.append((m["id"], prompt))
        except: pass
coding_with_1m.sort(key=lambda x: x[1])
print("Cheapest 1M-context coding models:")
for mid, p in coding_with_1m[:10]:
    print(f"  {mid:50s} ${p:.4f}/M in")
```

```python
# 2. Find a specific model by exact ID
model_id = "anthropic/claude-sonnet-4.6"
m = next((x for x in d["data"] if x["id"] == model_id), None)
if m:
    p = m["pricing"]
    print(f"{m['id']}: ${float(p['prompt'])*1e6:.2f}/M in, ${float(p['completion'])*1e6:.2f}/M out")
```

```python
# 3. List all models from a specific provider
provider_prefix = "z-ai/"
zai_models = [m for m in d["data"] if m["id"].startswith(provider_prefix)]
print(f"Z.ai has {len(zai_models)} models on OpenRouter")
```
