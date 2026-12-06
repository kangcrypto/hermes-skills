# HuggingFace API Discovery for Model Selection

The HF API is the primary discovery tool for local model selection. It is exact, instant, free, and needs no key — always prefer it over web search for repo facts.

## Core endpoints

All are unauthenticated GET requests.

| Endpoint | Purpose |
|:--|:--|
| `GET /api/models/<repo_id>` | Repo metadata: tags, downloads, likes, dates, base_model, gguf block |
| `GET /api/models/<repo_id>?blobs=true` | Same **plus per-file `size`** — this is what you need for fit math |
| `GET /api/models?search=<term>` | Full-text search over repo IDs/names |
| `GET /api/models?author=<publisher>&search=<term>` | Restrict to one publisher |
| `GET /api/models?search=<term>&sort=likes&direction=-1` | Sort by likes (trust signal) |
| `GET /api/models?search=<term>&limit=N` | Page size (default 10, max ~100) |
| `GET /api/models/<repo_id>/raw/main/README.md` | Model card markdown |
| `GET /api/models/<repo_id>/raw/main/config.json` | Architecture: hidden_size, layers, experts, vocab, max_position_embeddings |
| `GET /api/datasets/<ds_id>` | Dataset file listing |

**`?blobs=true` is the single most important flag.** Without it, `siblings` entries have no `size` field and you cannot do fit math.

## Response fields worth reading

```
id, downloads, likes, createdAt, lastModified, gated, private, disabled
tags[]                     # 'uncensored','abliterated','heretic','gguf','base_model:...'
pipeline_tag
siblings[]                 # rfilename + size (only with blobs=true)
gguf{architecture, context_length, total, chat_template, bos_token, eos_token}
cardData{license, base_model, tags}
```

`lastModified` distinguishes a maintained distribution channel from a one-shot upload. `gguf.total` is the aggregate GGUF byte count when the repo is GGUF-tagged.

## Trust heuristics

- **Likes > downloads.** Downloads inflate from mirrors and automated pullers. 7,113 downloads / 1 like = hobby upload. 42,190 downloads / 452 likes = maintained channel.
- **`lastModified` recency** — a repo untouched for many months may target an old llama.cpp.
- **`license` field** — base models are often MIT but the abliterated derivative re-licenses as `other`. Flag this to the user.
- **Tag conjunction** — `abliterated` + `uncensored` + `heretic` together mean the pipeline was run, not hand-merged.

## Efficient batch enumeration

Rather than one curl per repo, write files to disk and parse in Python. `scripts/hf_model_sizes.py` does this for an arbitrary list.

```bash
# search, then filter by likes and print top repos
curl -sL "https://huggingface.co/api/models?search=heretic-GGUF&limit=40&sort=likes&direction=-1" \
| python3 -c "
import sys,json
for m in json.load(sys.stdin):
    print(f\"{m['id']:70s} dl:{m.get('downloads'):>9} likes:{m.get('likes')}\")
"
```

## Split-file aggregation

Quantization repos commonly shard one model across `NNN-of-NNN` files inside a per-quant folder. Aggregate by top-level folder:

```python
import json, collections
agg = collections.defaultdict(float)
for s in d.get('siblings') or []:
    f = s['rfilename']
    if f.endswith('.gguf') and (s.get('size') or 0) > 1_000_000:
        agg[f.split('/')[0]] += s['size']
```

The `> 1_000_000` filter drops tiny shard-index or placeholder files that would otherwise add noise.

## HEAD-verifying a single file

The API's `size` and the README can disagree. Ground truth:

```bash
curl -sIL "https://huggingface.co/<repo_id>/resolve/main/<file>" \
  | grep -iE "^(content-length|x-linked-size)" | tr -d '\r'
```

`x-linked-size` is authoritative for LFS-backed files; `content-length` mirrors it. On a redirect the first `content-length` is the redirect body length — take the **last** match.

## Vision projector files

`mmproj-*.gguf` / `mmproj-model-*.gguf` are the multimodal projector — a **separate download** required for vision. Add its size to the footprint total when the model is multimodal. It is usually 0.6–1.0GB.

## Config introspection for architecture facts

```bash
curl -sL "https://huggingface.co/Qwen/Qwen3.5-9B/raw/main/config.json" | python3 -c "
import sys,json
c=json.load(sys.stdin)
tc=c.get('text_config', c)
for k in ['architectures','model_type','hidden_size','num_hidden_layers',
          'num_experts','n_routed_experts','num_experts_per_tok',
          'max_position_embeddings','vocab_size']:
    if tc.get(k) is not None: print(f'  {k} = {tc[k]}')
"
```

Newer models nest real settings under `text_config`; always fall back to it. `layer_types` lists `linear_attention` vs `full_attention` positions — hybrid-attention models (Qwen3.5, GLM-5.3) have far cheaper long-context KV, which is why they tolerate big context windows better than dense-attention models of the same size.

## Worked example: the size-verification trap

Repo `ThalisAI/GLM-4.7-Flash-heretic` README claimed:

| Quant | README says | HEAD says | Delta |
|:--|--:|--:|--:|
| Q4_K_M | 16.89 GB | **18.13 GB** | +1.24 GB |
| Q6_K | 22.92 GB | **24.61 GB** | +1.69 GB |
| Q8_0 | 31.80 GB | **31.84 GB** | +0.04 GB |

The README computed in GiB but labeled it GB. On a 16GB Mac the Q4_K_M verdict flips from "fits (barely)" to "does not fit" because of that 1.24GB error.

## Pitfalls

- **Missing `?blobs=true`** → no `size` fields → you resort to guessing from filenames.
- **Sorting by downloads** surfaces mirror farms. Sort by `likes` for curation, downloads for reach.
- **`siblings` can be truncated** on very large repos. Cross-check with a HEAD request on the file you actually care about.
- **Search is not exact** — `search=GLM-4.7-Flash` returned 60+ results including 0.5B test repos and unrelated merges. Filter by `base_model` tag and by `downloads` before trusting a hit.
- **Some repos return `Invalid username or password`** for private/nonexistent ids. Treat that as "not public", not "tool broken".
- **`datasets-server` rows API** is often gated even for public datasets (`Manojb/macmini-16gb-bench-gguf-mlx` returned "does not exist or is not accessible"). Fall back to fetching the dataset's raw files from the repo directly.
