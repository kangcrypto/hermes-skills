---
name: web-research-workflow
description: "Multi-source deep research on unknown entities — companies, startups, AI models, open-source projects, products, protocols. Trigger when Boss shares a URL and asks 'coba cari tau', 'jelasin ini', 'apa ini?', 'emang bener?', 'deep research dong projek X', 'jelasin tweet ini', or any 'what is this thing' question. Output: Telegram-friendly briefing with verifiable evidence. Distinct from `crypto-protocol-due-diligence` (which is crypto-specific and assumes on-chain + audit data) and `agent-reach` (which is per-platform mechanics — Twitter, Reddit, YouTube — not the workflow). Use this skill to assemble the briefing itself."
version: 0.2.0
author: Hermes Agent (Boss Adam, fleaksead)
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [research, due-diligence, deep-dive, briefing, osint, web]
    related: [crypto-protocol-due-diligence, agent-reach, domain-intel, blogwatcher]
---

# Web Research Workflow

## Overview

Boss regularly pastes a URL or names an entity and asks "what is this?" — could be a fintech startup (Ornn), a HuggingFace model (Huihui-Qwythos-9B), a closed-source AI product (GLM-5.2), a tweet linking to a long-form announcement, or a brand-new open-source project on GitHub. This skill is the **fast-path assembly playbook**: how to pull enough verifiable data to write a credible 1-page briefing in one session, without hallucinating.

**Core principle:** Treat the entity's *own surface* (homepage, README, config files) as the **source of truth**. Everything else (news, social, third-party) is **corroboration or context**. If the entity says X and three sources disagree, report X as primary and the disagreement as context.

## When to Use

Trigger when Boss asks any of:
- "coba cari tau" / "jelasin ini" / "apa ini?" / "apa projek ini?"
- "deep research dong projek X" (non-crypto entity)
- "emang bener [URL]?" / "ini legit ga?"
- "jelasin tweet ini" / "coba baca link ini"
- "siapa di belakang X?" / "X funded by siapa?"
- "spec X gimana?" (technical entity like a model or library)
- Shares a single URL and asks for context (not "post this to Telegram")

**Skip / defer:**
- Live price action on a token → use `solana-wallet-token-monitoring` or `polymarket`
- Crypto protocol with on-chain audit question → use `crypto-protocol-due-diligence` (it has the deeper on-chain probe recipe)
- **Crypto-bounty / "crack this seed.ct" / FHE challenge audit** → load `references/crypto-bounty-audit.md` for the git-archaeology + test-suite workflow (this is ciphertext-only crypto, not on-chain DD)
- Single tweet media transcription → use `agent-reach` directly
- "Read this paper / arXiv" → use `arxiv` or `ml-paper-writing`

## The 5-Layer Research Stack

Run layers **in parallel where possible**. Each layer has a "good enough" stop point — don't grind after you have 3 sources confirming the same fact.

### Layer 1 — Entity's own surface (always first, ~5 min)

The entity's homepage, README, config files, and docs are the canonical source. Don't go to news first.

**Generic URL probing — try in this order:**
```bash
URL="https://example.com"
for path in / /about /about-us /team /blog /docs /whitepaper /token /roadmap \
            /pricing /product /manifesto /faq /careers /contact /insights /trust; do
  code=$(curl -sS -A "Mozilla/5.0" --max-time 8 -o /dev/null \
    -w "%{http_code}|%{size_download}" "${URL}${path}")
  printf "%-12s %s\n" "$path" "$code"
done
```

- `200 | <300KB` → real content page (extract)
- `200 | 7000-8000B` → likely a Next.js "404 page" with 200 status (still try it)
- `404` → confirmed not present
- `301/302` → follow redirects

**Per entity type, the canonical subpages differ:**

| Entity type | Critical pages |
|---|---|
| **Startup / company** | `/`, `/about`, `/product`, `/team`, `/careers`, `/contact`, `/blog` or `/insights` |
| **Open-source repo** | `README.md`, `LICENSE`, `config.json`, `package.json`, `pyproject.toml`, `requirements.txt` |
| **AI/ML model (HF)** | `README.md`, `config.json`, `/raw/main/config.json`, model card tags, `base_model` chain |
| **AI/ML model (GitHub)** | `README.md`, `model_card.md`, `requirements.txt`, `inference.py`, sample output |
| **Closed-source product** | `/docs`, `/api-docs`, `/pricing`, `/changelog`, `/blog`, `/trust` |
| **Web3 protocol (non-crypto-DD)** | `/docs`, `/whitepaper`, `/audit`, `/blog`, `/grants` |

**Title extraction** (works for any HTML):
```bash
curl -sS "$URL" -A "Mozilla/5.0" | \
  grep -oE '<title>[^<]+</title>|<meta[^>]+name="description"[^>]+>|<meta[^>]+property="og:[^"]+"[^>]+content="[^"]+"' | head -10
```

**Text extraction** (strip scripts/styles/tags):
```python
import re, html
raw = open("/tmp/entity.html").read()
raw = re.sub(r'<script[^>]*>.*?</script>', '', raw, flags=re.DOTALL)
raw = re.sub(r'<style[^>]*>.*?</style>', '', raw, flags=re.DOTALL)
text = re.sub(r'<[^>]+>', ' ', raw)
text = html.unescape(re.sub(r'\s+', ' ', text)).strip()
print(text[:5000])
```

### Layer 2 — Domain intel + GitHub org (always, ~2 min)

For URL-based entities, `domain-intel` skill covers the WHOIS/DNS/SSL probes. Pair with GitHub org lookup for code-credible entities:

```bash
# GitHub org
curl -sS "https://api.github.com/orgs/$HANDLE/repos" -H "Accept: application/vnd.github+json" \
  | python3 -c "import json,sys; d=json.load(sys.stdin); [print(r['name'], '|', r.get('stargazers_count',0), '★ |', r.get('language','?')) for r in d]"

# Single repo
curl -sS "https://api.github.com/repos/$OWNER/$REPO" -H "Accept: application/vnd.github+json" \
  | python3 -c "import json,sys; d=json.load(sys.stdin); \
print('stars:', d.get('stargazers_count')); \
print('license:', d.get('license',{}).get('spdx_id')); \
print('created:', d.get('created_at')); \
print('size KB:', d.get('size')); \
print('lang:', d.get('language'))"
```

### Layer 3 — HuggingFace / OpenRouter / GitHub APIs (entity-specific, ~2 min)

**HuggingFace model research (most-reusable recipe):**
```bash
# Full metadata — returns tags, base_model chain, downloads, GGUF details, license, chat_template
curl -sS "https://huggingface.co/api/models/$AUTHOR/$MODEL" -H "Accept: application/json" \
  | python3 -m json.tool

# Raw README + config (canonical spec)
curl -sS "https://huggingface.co/$AUTHOR/$MODEL/raw/main/README.md"
curl -sS "https://huggingface.co/$AUTHOR/$MODEL/raw/main/config.json"

# Cross-reference base_model chain to understand lineage
# E.g. Qwen3.5-9B → empero-ai/Qwythos-9B → huihui-ai/...-abliterated → GGUF quant
```

**OpenRouter pricing discovery (339 models, free tier included):**
```bash
# All models with prompt/completion pricing in $/token (multiply by 1M for /M rates)
curl -sS "https://openrouter.ai/api/v1/models" -H "Accept: application/json" -o /tmp/or-models.json
python3 << 'EOF'
import json
d = json.load(open("/tmp/or-models.json"))
models = d["data"]
# Find specific model family
target = "glm-5"
matches = [m for m in models if target in m["id"].lower()]
for m in matches:
    p = m.get("pricing", {})
    prompt = float(p.get("prompt", 0)) * 1_000_000
    completion = float(p.get("completion", 0)) * 1_000_000
    print(f"{m['id']:50s} | ${prompt:.4f}/M in | ${completion:.4f}/M out | ctx: {m.get('context_length', '?')}")
EOF
```

**GitHub user/author profile (verify entity author is real):**
```bash
curl -sS "https://api.github.com/users/$USERNAME" -H "Accept: application/vnd.github+json" \
  | python3 -c "import json,sys; d=json.load(sys.stdin); print(d['login'], '|', 'created:', d.get('created_at'), '|', 'public_repos:', d.get('public_repos'), '|', 'followers:', d.get('followers'))"
```

### Layer 4 — Web search (Brave + DDG fallback, ~3 min)

Brave Search returns richer first-paragraph snippets than DDG for product/company queries. DDG is the fallback when Brave returns empty or rate-limits.

```bash
# Brave Search (HTML scrape)
curl -sS --max-time 15 -A "Mozilla/5.0" \
  "https://search.brave.com/search?q=%22<entity>%22+<keywords>&source=web" -o /tmp/brave.html

# Extract relevant snippets
python3 << 'EOF'
import re, html
h = open("/tmp/brave.html").read()
h = re.sub(r'<script[^>]*>.*?</script>', '', h, flags=re.DOTALL)
text = html.unescape(re.sub(r'<[^>]+>', ' ', h))
text = re.sub(r'\s+', ' ', text)
for kw in ['<entity>', '<founders>', '<funding keyword>']:
    matches = re.findall(r'.{0,60}' + kw + r'.{0,180}', text, re.IGNORECASE)
    for m in matches[:3]:
        print('→', m.strip()[:280])
EOF
```

**Fallback to DDG HTML search:**
```bash
curl -sS --max-time 10 -A "Mozilla/5.0" \
  "https://html.duckduckgo.com/html/?q=%22<entity>%22+<keywords>" -o /tmp/ddg.html
```

**Important limits:**
- Crunchbase / PitchBook / LinkedIn → 403 from VPS IPs without cookies. Don't waste turns; tell Boss to check from his browser.
- Google Search → redirect to "sorry" CAPTCHA. Avoid.
- Bloomberg / WSJ / FT → paywall after 1-2 paragraphs; first paragraph usually has the key facts.
- Wayback Machine → often empty for <1h-old content but reliable for older.

### Layer 5 — Cross-reference + decide (always last, ~5 min)

After Layers 1-4, you have:
- Entity's own claims (homepage + README)
- Independent confirmation (GitHub stars, downloads, Brave snippets, news mentions)
- Discrepancies (entity says X, news says Y)

**The 3-question filter:**
1. **What does the entity claim it is?** (their words, verbatim where possible)
2. **What do independent sources confirm?** (news, GitHub stars, downloads, real users mentioned)
3. **What can't I verify?** (team backgrounds, financials, internal claims)

Write the briefing to make these three layers **visible** to Boss. Don't blur them.

## Output Template (Telegram-friendly)

Match the `crypto-protocol-due-diligence` structure but skip crypto-specific rows (TVL, audits, multisig):

```
## 🎯 Headline (1 line)
<What is it, in plain language>

## 📋 Identitas
- Domain, registrar (via domain-intel), legal entity, HQ, founded (if known)
- Twitter / LinkedIn / GitHub handles
- Total funding (latest round) + lead investor + date

## 🧬 Produk / Spec (technical entities)
For each product/module: name, what it does, key params

## 👥 Tim
CEO/CTO/etc with role + name. Note if backgrounds unverified.

## 💰 Funding (if entity is startup/project)
| Investor | Round | Amount | Date | Source |

## 🔒 Open-source signals (if applicable)
- License (SPDX)
- GitHub stars/forks/contributors
- Recent commit activity
- First commit vs latest commit dates

## 📊 Comparable / Landscape
2-3 peers, how entity differs

## ⚠️ Yang gak bisa di-verify dari VPS
- Team LinkedIn backgrounds (rate-limited)
- Crunchbase financials (403)
- [Specific claim] that would need [source]

## 💡 Trading/Investment Lens (only if Boss's pattern suggests it)
- Public proxy: <stock or token to watch>
- Watchlist signals: <what news to track>
```

For a **tweet / article** (not entity), output a much shorter template:

```
## 📰 Tweet: <author handle>
<verbatim tweet text>

## 📖 Article (X Article / blog)
- Title: <from preview_text>
- Preview: <preview_text verbatim>
- Cover image: <vision_analyze summary>
- Full body: <"Boss perlu baca manual" or partial Brave mention>

## 🎯 Context (only if relevant)
<2-3 lines on what this means>
```

## Pitfalls from Real Sessions

### "Page exists" ≠ "Page has content"

Many modern sites serve 200 OK for any path with a generic "page not found" template. Don't trust `200` alone — also check size. Patterns:

- `200 | 7000-8000B` → likely Next.js/Framer 404 page served with 200 status
- `200 | <300KB` → real content (extract)
- `404` → confirmed missing

Verify the actual content with a grep for entity-specific strings:
```bash
curl -sS "$URL" | grep -c "entity-name-specific-string"
# 0 = probably 404 served as 200
# ≥1 = real page
```

### X Article body is not accessible from VPS

Long-form X posts (tweets linking to `x.com/i/article/<id>`) only return **preview_text** + **cover image** via the syndication API. The full body needs Twitter login.

**Working with what's available:**
1. `preview_text` (usually first 200-300 chars) tells you what it's about
2. `cover_media.original_img_url` → fetch + `vision_analyze` for the announcement graphic
3. `article.title` for the headline
4. Cross-reference title with Brave Search → often finds reposts, news coverage, or author's blog with full text
5. If critical, ask Boss to paste the article body

Don't pretend to have read the article — Boss will catch it.

### Twitter/X syndication API is the FIRST attempt for any tweet URL

Don't go through `agent-reach` or try to scrape `x.com` directly. The syndication endpoint returns full JSON for any public tweet without auth:

```bash
# Extract tweet ID from URL: https://x.com/<handle>/status/<ID>
TWEET_ID="2069858982437564642"
curl -sS "https://cdn.syndication.twimg.com/tweet-result?id=$TWEET_ID&lang=en&token=a" \
  | python3 -c "
import json, sys
d = json.load(sys.stdin)
print('text:', d.get('text', '(empty - might be article link)'))
print('author:', d.get('user', {}).get('name'), '(@' + d.get('user', {}).get('screen_name', '') + ')')
print('likes:', d.get('favorite_count'), '| replies:', d.get('conversation_count'))
print('created:', d.get('created_at'))
print('lang:', d.get('lang'))
# Article preview
article = d.get('article', {})
if article:
    print('article_title:', article.get('title'))
    print('article_preview:', article.get('preview_text'))
# Media (videos/images)
for m in d.get('mediaDetails', []) or []:
    print('media:', m.get('type'), m.get('media_url_https') or m.get('expanded_url'))
"
```

What you get:
- ✅ Full tweet text (including @mentions, hashtags)
- ✅ Author info + verified status
- ✅ Like/reply/retweet counts
- ✅ Media URLs (images + video variants — pick the highest bitrate MP4)
- ✅ Quoted tweet reference
- ✅ For X Articles: `preview_text` (first ~280 chars) + cover image

What you DON'T get (need browser/login):
- ❌ Full thread replies
- ❌ Full X Article body (only preview)
- ❌ Protected tweets
- ❌ Direct messages

Common tweet URL forms (extract the 19-digit ID):
- `https://x.com/<handle>/status/<ID>?s=46`
- `https://twitter.com/<handle>/status/<ID>`
- `https://x.com/i/article/<ARTICLE_ID>` → different endpoint (article body via API, not just syndication)

If the tweet text is just a URL like `https://t.co/xxx`, that's an X Article — fetch the syndication result and look at `entities.urls[].expanded_url` for the article ID.

### Reddit / Crunchbase / LinkedIn return 403 from VPS

These services aggressively rate-limit or block datacenter IPs. Don't waste 5+ retries. Use these workarounds:

- **LinkedIn profiles** → Brave Search `<name> site:linkedin.com` often returns the bio paragraph even without profile access
- **Crunchbase / PitchBook** → skip; tell Boss to check from his browser
- **Reddit** → Reddit JSON API `https://www.reddit.com/r/X/hot.json` often 403s from VPS; fallback to Exa or Brave Search `site:reddit.com`

### PageRank via Wayback Machine

For "kapan projek ini mulai?" questions, Wayback Machine tells you the first snapshot date:

```bash
curl -sS "http://archive.org/wayback/available?url=example.com" | python3 -c "
import json, sys
d = json.load(sys.stdin)
snap = d.get('archived_snapshots', {}).get('closest', {})
if snap: print('First snapshot:', snap.get('timestamp'), '|', snap.get('url'))
else: print('No snapshot yet (too new)')
"
```

For very new entities (< 1 month), Wayback often returns empty — that's a signal the entity is genuinely new, not a glitch.

### "Boss says jalanin/run this repo" → Inspect-then-confirm gate

When Boss asks you to clone + run a GitHub repo (especially one you haven't seen before), treat it as a **research task first, execution task second**. The ritual-agent case (zunmax/ritual-agent-deployment, 2026-06-26) was a near-miss: created <2h before Boss asked, owner account with no history, PowerShell-only 35KB repo, "self-funding sovereign agent" marketing. The inspect-then-flag pattern that worked:

```bash
# 1. Cheap repo metadata
curl -sS "https://api.github.com/repos/$OWNER/$REPO" -H "Accept: application/vnd.github+json" \
  | python3 -c "
import json, sys
d = json.load(sys.stdin)
print('created:', d.get('created_at'))
print('pushed:', d.get('pushed_at'))
print('stars:', d.get('stargazers_count'), '| forks:', d.get('forks_count'))
print('size KB:', d.get('size'), '| lang:', d.get('language'))
print('license:', d.get('license',{}).get('spdx_id'))
print('default_branch:', d.get('default_branch'))
"

# 2. Inspect script content BEFORE running (clone --no-checkout, or curl raw)
curl -sS "https://raw.githubusercontent.com/$OWNER/$REPO/main/run.sh" -o /tmp/script.sh
grep -nE 'curl |wget |eval |base64|reverse|/dev/tcp|nc |/tmp/' /tmp/script.sh
# Patterns to flag as red:
#   - curl | bash from non-canonical URL (paradigm.xyz, astral.sh OK; random IP = bad)
#   - eval / bash -c with downloaded content
#   - base64 -d piped to bash
#   - reverse shell patterns: bash -i >& /dev/tcp/...
#   - downloads from pastebin / unknown IPs
```

Red flags that warrant explicit Boss confirmation before running:
- Repo < 24h old (especially if Boss found it on Twitter/Discord)
- Owner account < 30 days old OR < 5 public repos
- No LICENSE or unusual license (custom "source-available" != OSI-approved)
- "Airdrop", "testnet farming", "claim rewards", "1-click" marketing
- Script asks for private key / seed phrase (even if testnet — bad habit)
- Script downloads binaries from URLs that aren't canonical (paradigm.xyz, github releases, pypi)
- Source bigger than the README would suggest (packed executables, obfuscated code)

When you find these, **don't refuse** — flag them concisely and ask Boss to confirm. Boss often knows the context ("oh yeah I got it from the team Discord"). Format:

```
⚠️ Red flags:
- 🆕 Repo created X jam ago
- 👤 Owner account baru
- 📜 License: <type>
- 🔍 <specific concern from script inspection>

Saya pause sebentar, mau konfirmasi dulu sebelum eksekusi.
```

After Boss confirms ("udah tau, jalanin"), proceed. The flag is for transparency, not refusal.

### "Coba cari tau" ≠ "Write a thesis"

Boss's "coba cari tau" / "jelasin ini" pattern usually wants:
- What is it (1 line)
- Who built it
- What's notable / different
- Is it worth caring about (only if Boss's pattern suggests trading/investment lens)

NOT:
- 10-section investor thesis
- Risk scorecard with 8 dimensions
- Comparable analysis across 5 peers

If Boss wants the deep dive, he'll say "deep research dong" or "buatin analisis lengkap". Match the ask.

### Hero numbers in OG meta tags

Modern sites put their pitch in the OpenGraph `og:description` and `og:title` — usually the cleanest 1-2 sentences:

```bash
curl -sS "$URL" | grep -oE '<meta[^>]+property="og:[^"]+"[^>]+content="[^"]+"'
# → og:title: "Ornn | Financial Products for Compute"
# → og:description: "Financial markets for the world's most important resource"
# → og:image: "https://framerusercontent.com/images/...jpg" (fetch + vision_analyze)
```

This is often a better summary than scraping the full homepage.

### Brave Search snippets are often the first 1-2 sentences of news articles

Brave's HTML results page includes the article's first paragraph in the snippet. Even if the article itself is paywalled, the snippet usually has:
- The "what" (what was announced)
- The "who" (lead investor, founded by, etc.)
- The "how much" (round size, valuation)
- The "when" (date)

That's 80% of the briefing right there. Don't keep clicking through to paywalls.

### Verification matrix for marketing claims ("emang bener?")

When Boss asks to verify a tweet/post claiming a feature or product:

```bash
# 1. Does the code exist?
grep -rE "feature_name" /root/.hermes/hermes-agent/   # if local install

# 2. Is it on main?
git log --all --oneline | grep <feature>
git branch --contains <commit>         # empty = feature branch, not main

# 3. Does it actually work?
<feature_command> --help               # look for "invalid choice" or "not found"

# 4. What does the official doc say?
curl -sS <official_doc_url> | grep -i <feature>
```

Then score per claim:
- ✅ **Live on main + matches docs** — fully true
- ⚠️ **Documented but only in feature branch** — announcement ahead of release
- ❌ **Marketing-only, no code/doc** — aspirational
- 🔍 **Config/command syntax wrong** — concept real, exact command wrong (mark the correct version)

Boss wants per-claim verdict, not a generic "kayaknya bener" / "nggak bisa verify".

## Reference Files

- `references/entity-url-probe-cheatsheet.md` — quick reference for what sub-pages to probe per entity type
- `references/news-search-snippet-extraction.md` — Brave/DDG snippet extraction patterns
- `references/llm-pricing-june-2026-snapshot.md` — captured OpenRouter pricing table (GLM-5.2, Qwen3, Claude) for Boss's "mana yang worth" coding questions
- `references/crypto-bounty-audit.md` — workflow for "crack-me" crypto challenges (FHE/ZK/cipher): git archaeology of the crypto library, regression test execution, structured audit report template
- `templates/briefing-output.md` — the full Telegram-friendly briefing template
