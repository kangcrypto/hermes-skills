# External Intel Gathering for Crypto Challenges

Techniques for finding attack reports, prior bounties, and discussion that the maintainer has deleted or hidden but search engines have cached. Used as Layer 8 in `crypto-challenge-audit`.

## Why this layer matters

Crypto bounty maintainers routinely:
- Delete GitHub issues after paying the winner (to keep the attack method private)
- Publish "winning solution" repos elsewhere (gist, blog, mirror)
- Discuss attacks on social media but then delete the posts
- Have private Slack/Discord channels (inaccessible, but search sometimes catches quotes)

The attack vector **name** itself (e.g. "R² Information Leak in Z2 Noise Tuple Generation") is high-signal — it tells you exactly which code path in the crypto library to audit. Even 100 chars of cached snippet is gold.

## GitHub API returns 410 for deleted issues, search engines don't

```bash
# Direct API — fails for deleted
curl -s https://api.github.com/repos/octra-labs/pvac_hfhe_cpp/issues/155
# → {"message": "This issue was deleted", "status": 410}

# But search engines still have title + snippet
curl -sL "https://search.brave.com/search?q=%22pvac_hfhe_cpp%22+attack" \
  -A "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120.0.0.0"
# → result link with title "Solution day 2 bounty · Issue #155 · octra-labs/pvac_hfhe_cpp"
# → snippet "...Vulnerability Found R² Information Leak in Z2 Noise Tuple Generation..."
```

## Brave Search HTML parsing recipe

The HTML uses anchor tags `<a href="...issues/<N>" ...>Title</a>` followed by `<div class="snippet">content</div>`. Parse with:

```python
import re
html = open('/tmp/brave.html').read()
# Find all URLs in result blocks
for m in re.finditer(r'href="(https://github\.com/[^"]+)"[^>]*>(.*?)</a>', html, re.DOTALL):
    url, body = m.group(1), m.group(2)
    if 'issues' in url:
        # Get larger context (next 2-4K chars)
        chunk = html[m.start():m.start()+4000]
        text = re.sub(r'<[^>]+>', ' ', chunk)
        text = re.sub(r'\s+', ' ', text).strip()
        print(f"{url}\n  {text[:1500]}\n")
```

Brave gives ~1500 chars of context per result. Enough to extract: title, attack vector name, claim (e.g. "sum = 12345"), and brief vulnerability description.

## Wayback Machine — usually empty for crypto bounties

```bash
curl -s "https://archive.org/wayback/available?url=github.com/<owner>/<repo>/issues/<N>"
# → {"archived_snapshots": {}} means no cache
```

Maintainers often `git rm` and push immediately after deletion, so Wayback didn't catch it. Still worth checking — sometimes the snapshot is there from before deletion.

## Sister repos in same org

```bash
# List all repos in the org
curl -s "https://api.github.com/orgs/<owner>/repos?per_page=100" | python3 -c "
import json, sys
for r in json.load(sys.stdin):
    print(f\"  {r['name']:30s} {r.get('description') or ''}\")"
```

For each repo, check issues + commits. Especially useful repos:
- **`wallet-gen`** / **`webcli`** / related implementation repos
- Older or deprecated versions of the crypto library
- "examples" repos with usage patterns that might leak key material

## Nitter alternative frontends

`nitter.net` is dead since 2023. Try these alternative instances:

```bash
for host in nitter.poast.org nitter.privacydev.net nitter.1d4.us; do
  curl -sL --max-time 10 "https://$host/search?q=<lib>+attack&f=tweets"
done
```

**Hit rate:** `nitter.poast.org` still alive as of mid-2026. Others return 0 bytes. Zero hits on all instances = "no public social discussion" (often true for new challenges).

## Search query patterns for finding attack reports

```bash
# Specific attack vector keywords
"octra bounty" attack exploit decrypt
"<lib-name>" "plaintext leak"
"<commit-sha>" exploit  
"<fund-wallet-address>" decrypt
"<challenge-prize-amount>" "<challenge-name>" solution

# Adversarial framing
"<lib-name>" backdoor
"<lib-name>" vulnerable
"<lib-name>" CVE
"<lib-name>" weakness
```

Multiple specific queries get better hits than one generic query. Quote-string the library name and key terms to avoid noise.

## Real example — Octra HFHE Challenge (7 Jul 2026)

4 deleted issues found in `pvac_hfhe_cpp`:

| Issue | Attack class | Key insight |
|---|---|---|
| #155 | R² leak in Z2 noise tuple generation | Specific code path: `N2Edge::build` with `sa, sb` correlation |
| #101 | Nonce correlation | `make_nonce128()` may have been deterministic, not CSPRNG |
| #110 | Linear homomorphic addition | Noise not re-randomized after add; sum cipher leaks sum directly |
| #105 | Ciphertext not random (interpretable as ints) | Indicates structural / serialization weakness |

These 4 attacks shaped the audit: the new `hfhe-challenge` (7 Jul 2026) was checked against each vector. Nonce correlation and sum-leak don't apply (single-cipher, not multi). R² leak was regression-tested with `bounty_r2_attack.cpp` — PASS, fixed.

## Pitfalls

- **Search snippets may be misleading.** Brave caches page text; verify the deleted issue was actually about the crypto library, not spam.
- **Wayback returns 200 ≠ content preserved.** Sometimes the snapshot is a redirect to "issue not found" page, captured after deletion.
- **Nitter instances die.** Always test multiple. Zero hits ≠ zero discussion, just no public mirror caught.
- **Brave Search has regional bias.** Try with different languages (`attack`, `exploit`, `脆弱性` for Japanese, `漏洞` for Chinese) — bounties sometimes discussed in non-English communities.

## When NOT to do this layer

Skip Layer 8 if:
- Challenge is < 1 week old (no time for search engines to cache discussion)
- Maintainer has < 100 stars / no prior bounties (no history to mine)
- Prize is so small ($1k) that effort > expected value

Layer 8 is highest-yield for **established bounty programs with multiple iterations** (Octra HFHE had bounty 1, 2, 3; each iteration leaves traces).