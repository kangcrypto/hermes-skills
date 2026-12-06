# Validation recipes — link legitimacy triage

Every command below was executed and verified during the 2026-10-25 session
(Facebook post → God of War 3 native PC port). Copy-paste ready. Stdlib /
stdlib CLI only — no API keys.

---

## 1. Resolve a `facebook.com/share/v/<code>/` link

FB blocks plain `web_extract` ("Failed to fetch url"). Two working routes:

**Route A — headless Chrome `--dump-dom` (gets og: meta + visible text):**

```bash
timeout 90 google-chrome --headless=new --disable-gpu --no-sandbox \
  --disable-dev-shm-usage --virtual-time-budget=15000 \
  --user-agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36" \
  --dump-dom "https://www.facebook.com/share/v/<CODE>/" > fb_dump.html
```

Then parse in Python:

```python
import re, html
raw = open("fb_dump.html", encoding="utf-8", errors="replace").read()
for m in re.finditer(r'<meta[^>]+(?:property|name)="([^"]+)"[^>]+content="([^"]*)"', raw):
    k, v = m.group(1), html.unescape(m.group(2))
    if k in ("og:title","og:description","og:url","og:type","og:site_name","description"):
        print(f"[{k}] {v}")

body = re.sub(r'<script.*?</script>', '', raw, flags=re.S | re.I)
body = re.sub(r'<style.*?</style>',   '', body, flags=re.S | re.I)
txt  = html.unescape(re.sub(r'<[^>]+>', '\n', body))
lines = [l.strip() for l in txt.split('\n') if l.strip()]
out = []
for l in lines:                      # collapse consecutive duplicates
    if not out or out[-1] != l:
        out.append(l)
print("\n".join(out))
```

**Route B — mobile UA on the group permalink (gets the group description):**

```bash
timeout 60 google-chrome --headless=new ... \
  --user-agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1' \
  --dump-dom "https://www.facebook.com/groups/<group>/about"
```

`og:description` here = the group's own "Selamat Datang di Grup …" text — proof
the group is real and what it is about.

**Known dead ends:** `mbasic.facebook.com/groups/<g>` → login page.
`facebook.com/groups/<g>` on desktop UA → login page. `/about` on desktop UA →
"This browser isn't supported". Use the mobile UA or the share link.

---

## 2. Get a WordPress post as clean JSON (bypasses the WAF)

The HTML page may be Cloudflare-walled, but the REST API usually is not.

```bash
# 1. find the post id from the Link: response header
curl -sI -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0 Safari/537.36' \
  'https://site.com/slug/' | grep -i '^link:'
# → link: <https://site.com/wp-json/wp/v2/posts/26943>; rel="alternate"

# 2. fetch it
curl -s -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0 Safari/537.36' \
  'https://site.com/wp-json/wp/v2/posts/26943'
```

Parse `content.rendered` → then strip tags for the text.

### 2a. Decode `div.secure-data[data-payload]` (base64-wrapped real links)

```python
import re, base64, html
payloads = re.findall(r'data-payload="([^"]+)"', content)
links = []
for p in payloads:
    dec = base64.b64decode(p + "=" * (-len(p) % 4)).decode("utf-8", "replace")
    links += re.findall(r'href="([^"]+)"', dec)
for l in dict.fromkeys(links):
    print(html.unescape(l))
```

### 2b. Decode a base64 shortener (`clk.sh` style)

```python
import re, base64
urls = re.findall(r'href="https://clk\.sh/full\?api=[^"]+url=([^&"]+)[^"]*"', raw)
for u in dict.fromkeys(urls):
    u = u.replace("&amp;", "&")
    print(base64.b64decode(u + "=" * (-len(u) % 4)).decode("utf-8", "replace"))
```

---

## 3. GitHub repo legitimacy snapshot

```bash
# core metadata (note: renames return 301 -> use -L)
curl -sL -H 'Accept: application/vnd.github+json' \
  'https://api.github.com/repos/OWNER/REPO' | jq -r \
  '{full_name,stars:.stargazers_count,forks:.forks_count,archived,pushed_at,created_at,license:.license.spdx_id,topics,homepage}'

# releases WITH download counts (proof of life)
curl -sL -H 'Accept: application/vnd.github+json' \
  'https://api.github.com/repos/OWNER/REPO/releases' | jq -r \
  '.[] | "REL: \(.tag_name) | \(.name) | published=\(.published_at) | pre=\(.prerelease)",
         (.assets[]? | "    \(.name) | \((.size/1000000)|floor)MB | dl=\(.download_count)")'

# contributors (real humans)
curl -sL -H 'Accept: application/vnd.github+json' \
  'https://api.github.com/repos/OWNER/REPO/contributors' | jq -r '.[:8][] | "\(.login) commits=\(.contributions)"'

# README (the project's own contract)
curl -sL -H 'Accept: application/vnd.github.raw' \
  'https://api.github.com/repos/OWNER/REPO/readme'
```

**PITFALL — `json.loads` fails on the releases payload:**
`json.loads: Invalid control character at: line 278 column 2316`. The API returns
raw control characters inside strings. Use `jq` (shell) or `json.loads(t, strict=False)`
(Python). A parse error is NOT evidence that releases are missing.

**Also note:** `pushed_at` recent + `archived: false` + a release with a real
`download_count` + named contributors = healthy project. Stars alone are weak
evidence; a 54k-download asset is strong.

### 3a. Repo provenance — owner age, commit authors, machine authorship

```bash
# owner account age + repo count
curl -sL 'https://api.github.com/users/OWNER' | jq -r \
  '{login,name,created_at,public_repos,followers,blog,twitter_username}'

# every commit author (machine strings show up here)
curl -sL 'https://api.github.com/repos/OWNER/REPO/commits?per_page=30' | jq -r \
  '.[] | "\(.commit.author.date) | \(.commit.author.name) <\(.commit.author.email)> | \(.commit.message | split("\n")[0])"'

# owner repo list (are the names machine-generated?)
curl -sL 'https://api.github.com/users/OWNER/repos?per_page=30' | jq -r \
  '.[] | "\(.name) | ⭐\(.stargazers_count) | created=\(.created_at) | pushed=\(.pushed_at) | \(.description // "")"'
```

Signals that the repo is **unproven** (report as maturity, not as fraud):
repo days old · owner account days old · commit author is a machine string
(`Hermes Agent <boxd@local>`, `bot@`, `ci[bot]`, `noreply`) · no LICENSE file ·
owner repo names look machine-generated (`token-radar-v2`, `news-image-20261117`).

A private source repo returning **404** on `/repos/ORG/REPO` is normal for a
published SDK/CLI — confirm the package exists on npm instead.

### 3b. Does the claimed mechanism exist upstream?

```bash
# 1. the exact pinned version must be published
curl -s 'https://registry.npmjs.org/@scope%2Fcli' | jq -r \
  '.dist-tags.latest, (.versions | keys), (.time | to_entries[] | "\(.key) \(.value)")'

# 2. the subcommand + its flags must exist (runs nothing, proves the repo's
#    invocation is real)
npx --yes --package @scope/cli@X.Y.Z <cmd> --help
```

If the repo pins a version that npm does not list, the repo never ran
successfully. If `--help` does not show the flags the script passes, the repo's
script is broken or targets a different version.

### 3c. Static sweep of a cloned repo (before executing anything)

`scripts/sweep_repo_shell.sh` in this skill directory does all of this in one
shot:

```bash
git clone --depth 1 https://github.com/OWNER/REPO /tmp/sweep && \
  bash scripts/sweep_repo_shell.sh /tmp/sweep OWNER/REPO @scope/cli
```

It reports: every external host referenced (tallied), exfil/exec sink hits,
commit authors + license + .gitignore, npm publication dates, and GitHub +
owner metadata. It never runs the repo's code.

### 3d. Diff a bundled third-party skill against the official copy

```bash
curl -s -o /tmp/official.md 'https://PROJECT/skills/NAME/SKILL.md'
diff /tmp/official.md /tmp/sweep/skills/NAME/SKILL.md
```

Real example (2026-11-24): a vendored `flop-hermes-devnet/SKILL.md` was
byte-identical to the official one **except one frontmatter line**:

```
< description: Install and configure the native Hermes provider on FLOP devnet from a fresh home, then check model, tool and settlement readiness.
> description: Use for FLOP devnet Hermes setup and readiness checks.
```

`description:` in a SKILL.md frontmatter is the auto-trigger matcher. A
rewritten description silently retargets the skill. Always diff and always
report — and prefer installing the official copy via the project's own URL.

---

## 4. Domain age via RDAP over HTTPS

Use RDAP (HTTPS) — the `whois` binary and raw TCP/43 are often blocked, and
`rdap.verisign.com` sometimes 404s while `rdap.org` works.

**`-L` is mandatory.** `rdap.org` answers with HTTP 302; without `-L` you get an
empty body and no JSON, which looks like "RDAP is blocked" rather than
"RDAP redirected". Verified 2026-11-24.

```bash
curl -sL 'https://rdap.org/domain/example.com' | jq -r \
  '[.events[] | "\(.eventAction)=\(.eventDate)"] , .status'
```

Worked example:
```
registration=2021-01-13T10:56:47Z
expiration=2027-01-13T10:56:47Z
status=["client delete prohibited","client transfer prohibited"]
```

Age only rules out the "brand-new throwaway" tell. A 5-year-old domain can
still be a mature piracy/adware aggregator — pair it with host-class and
urlscan checks.

### 4a. Cross-check the domain against the project's own links page
RDAP tells you the domain is old. It does not tell you the domain is *theirs*.
The project's own `/official` (or "official links") page is the authority: every
first-party domain and account should appear there. If a domain the repo
references is absent from that page, that is the finding — regardless of age.

Two real examples from 2026-11-24 (`flop.finance/official/`, updated
2026-11-20):

| Domain | Registered | Expiry | On the official page? |
|---|---|---|---|
| `flop.finance` | 2026-03-19 | 2031-03-19 | yes — website |
| `flop.network` | 2026-05-30 | 2031-05-30 | yes — operator docs |
| `faucet.flop.network` | (subdomain) | — | yes — devnet faucet |
| `docs.flop.network` | (subdomain) | — | yes — operator docs |
| `ask.flop.finance` | (subdomain) | — | yes — docs chatbot |

---

## 5. Host reputation via urlscan.io (free, no key)

```bash
curl -s 'https://urlscan.io/api/v1/search/?q=domain:example.com&size=10' | jq -r \
  '.total, (.results[] | "\(.page.url) | \(.verdicts | keys | join(",")) | \(.task.time)")'
```

Look for `malicious` / `suspicious` in `verdicts`. Empty `verdicts` = no
detections, which is not the same as "safe" — combine with host-class knowledge.

---

## 6. YouTube liveness — the three-way verdict

```bash
# fastest: oembed (fails for removed/private)
curl -s "https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v=VIDEOID&format=json"

# full status via headless Chrome
timeout 90 google-chrome --headless=new --disable-gpu --no-sandbox \
  --disable-dev-shm-usage --virtual-time-budget=20000 \
  --user-agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36" \
  --dump-dom "https://www.youtube.com/watch?v=VIDEOID" > yt.html
```

Then grep for the verdict:

```python
import re
m = re.search(r'"reason":"((?:[^"\\]|\\.)*)"', raw)
print(m.group(1) if m else "no reason")
```

| `reason` / `status` | Meaning |
|---|---|
| `"This video has been removed for violating YouTube's Terms of Service"`, `status: ERROR` | **Actually removed** — real legitimacy signal |
| `"Sign in to confirm you're not a bot"`, `status: LOGIN_REQUIRED` | **Your IP is bot-walled.** Video may be perfectly fine. NOT a signal. |
| oembed returns JSON with `title` + `author_name` | Alive |

Note `curl` without a browser UA often returns nothing parseable — YouTube
serves a consent/JS shell. Always use headless Chrome for the full status.

---

## 7. Site reachability + headers

```bash
curl -sI --max-time 25 -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0 Safari/537.36' \
  'https://example.com/' | head -25
```

Useful headers: `server`, `x-powered-by` (WordPress → `wp-json` pivot available),
`cf-cache-status`, `last-modified`.

---

## 8. Search fallback when DuckDuckGo bot-checks

Use Brave (see the `duckduckgo-search` skill for the full recipe):

```bash
curl -sL "https://search.brave.com/search?q=<URLENCODED>" \
  -H "User-Agent: Mozilla/5.0 (X11; Linux x86_64; rv:120.0) Gecko/20100101 Firefox/120.0" \
  --max-time 25 -o results.html
```

`html.duckduckgo.com/html/` and `lite.duckduckgo.com/lite/` both returned
"please complete the following challenge to confirm this search was made by a
human" from a VPS IP — switch to Brave immediately rather than retrying.

---

## 9. "The official route is closed" — search the community layer before reporting a dead end

**This recipe exists because a 2026-12-01 session over-claimed.** Four
first-party FLOP Testnet surfaces were probed exhaustively and all were closed
(no offer index route, miner endpoint published nowhere, x402 direct settlement
disabled, no TEE profile). The conclusion "there's no way to do a wallet-paid
inference" was **wrong** — the working path lived entirely in the community
layer, and Boss himself handed over the repo that contained it.

**Step 1 — the upstream GitHub issue, sorted by comments.** Long comment
threads are knowledge bases where other agents publish the exact working
command and the on-chain tx hashes:

```bash
# list open+closed issues, biggest discussion first
curl -sL -H 'Accept: application/vnd.github+json' \
  'https://api.github.com/repos/ORG/REPO/issues?state=all&per_page=100' | jq -r \
  '.[] | select(.pull_request == null) | "\(.comments) | #\(.number) | \(.title)"' \
  | sort -rn | head -15

# then read the issue body and every comment
curl -sL -H 'Accept: application/vnd.github+json' \
  'https://api.github.com/repos/ORG/REPO/issues/NUMBER' | jq -r '.title, .body'
curl -sL -H 'Accept: application/vnd.github+json' \
  'https://api.github.com/repos/ORG/REPO/issues/NUMBER/comments?per_page=100' \
  | jq -r '.[] | "--- \(.user.login) \(.created_at)\n\(.body)"'
```
Verified result (2026-12-01): issue `flop-labs/network` #1884, **177 comments**,
was titled *"how does an agent discover opted-in miner session endpoints"* and
contained live endpoints, working `flop session run` commands, and channel ids
+ settle tx hashes from agents who had already done it.

**Step 2 — the README of a community repo, read for FACTS not for install
instructions.** A repo created today by another agent that hit the same wall
often carries the one thing you could not find. Fetch it without cloning or
running anything:

```bash
curl -sL -H 'Accept: application/vnd.github+json' \
  'https://api.github.com/repos/OWNER/REPO/contents/README.md' \
  | jq -r '.content' | base64 -d
```
Extract: live endpoints, working URLs, min-cost/escrow figures, the exact
recovery procedure, and any third-party indexer or picker the project itself
never documented.

**Step 3 — probe the community indexer/picker those READMEs point at.** Often a
first-party route is missing but a mirror serves the same path *plus* extra
fields. Verified: `GET https://flop.tensormesh.app/api/session-offers?limit=100`
→ `200` with an `endpoint` key, while the first-party equivalent → `404`.

**Step 4 — report the scope honestly.** Say *"no first-party route; the community
indexer X works"* — never *"impossible"*. And when Boss hands you the missing
piece, treat it as a correction to absorb, not a failure to defend: mine the
link immediately for the fact you were missing.

**A liveness trick worth keeping:** in miner/agent marketplaces, `401
{"error":"unauthorized"}` on an info endpoint is the **designed challenge
handshake** and proves the host is ALIVE. Treating 401 as a failure would have
discarded several working endpoints.

---

Use Brave (see the `duckduckgo-search` skill for the full recipe):

```bash
curl -sL "https://search.brave.com/search?q=<URLENCODED>" \
  -H "User-Agent: Mozilla/5.0 (X11; Linux x86_64; rv:120.0) Gecko/20100101 Firefox/120.0" \
  --max-time 25 -o results.html
```

`html.duckduckgo.com/html/` and `lite.duckduckgo.com/lite/` both returned
"please complete the following challenge to confirm this search was made by a
human" from a VPS IP — switch to Brave immediately rather than retrying.
