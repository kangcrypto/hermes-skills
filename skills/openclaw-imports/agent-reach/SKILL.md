---
name: agent-reach
description: >
  Give your AI agent eyes to see the entire internet.
  Search and read 17 platforms: Twitter/X, Reddit, YouTube, GitHub, Bilibili,
  XiaoHongShu, Douyin, Weibo, WeChat Articles, Xiaoyuzhou Podcast, LinkedIn,
  V2EX, Xueqiu, RSS, Exa web search, and any web page.
  Zero config for 8 channels. Use when user asks to search, read, or interact
  on any supported platform, shares a URL, or asks to search the web.
  Triggers: "搜推特", "搜小红书", "看视频", "搜一下", "上网搜", "帮我查",
  "search twitter", "youtube transcript", "search reddit", "read this link",
  "B站", "bilibili", "抖音视频", "微信文章", "公众号", "微博", "V2EX",
  "小宇宙", "播客", "podcast", "雪球", "股票", "stock quote",
  "web search", "research", "帮我安装".
metadata:
  openclaw:
    homepage: https://github.com/Panniantong/Agent-Reach
---

# Agent Reach — Usage Guide

Upstream tools for 13+ platforms. Call them directly.

Run `agent-reach doctor` to check which channels are available.

## ⚠️ Workspace Rules

**Never create files in the agent workspace.** Use `/tmp/` for temporary output and `~/.agent-reach/` for persistent data.

## Web — Any URL

```bash
curl -s "https://r.jina.ai/URL"
```

## Web Search (Exa)

```bash
mcporter call 'exa.web_search_exa(query: "query", numResults: 5)'
mcporter call 'exa.get_code_context_exa(query: "code question", tokensNum: 3000)'
```

## Twitter/X (bird)

```bash
bird search "query" -n 10                  # search
bird read URL_OR_ID                        # read tweet (supports /status/ and /article/ URLs)
bird user-tweets @username -n 20           # user timeline
bird thread URL_OR_ID                      # full thread
```

### Fallback when `bird` is unavailable (no cookies / not installed)

When `bird` fails with auth errors or `agent-reach doctor` shows 🔒 for Twitter, fall back to the **Twitter syndication API** — no auth, returns JSON for any public tweet ID:

```bash
# Get full tweet JSON for any public tweet ID
curl -sS "https://cdn.syndication.twimg.com/tweet-result?id=<TWEET_ID>&lang=en&token=a"

# Example fields you can grep from the JSON:
#   text                — tweet body (truncated at 170 chars for "display_text_range")
#   user.screen_name    — author handle
#   user.name           — author display name
#   user.is_blue_verified — verification status
#   favorite_count      — like count
#   conversation_count  — reply count
#   mediaDetails[].media_url_https  — attached images
#   mediaDetails[].video_info.variants[].url — attached video URLs (pick highest bitrate)
#   article.title       — if the tweet links to an X Article (long-form post)
#   article.preview_text — first chars of the article body
#   entities.urls[].expanded_url — all links in the tweet
```

**Why it works:** Twitter's `syndication.twimg.com` is the same endpoint `platform.twitter.com/embed/Tweet.html` hits; it serves a JSON payload for any public tweet without auth. No rate limit observed for normal use.

**Limitations:**

- ❌ **Article body** beyond `preview_text` requires login — when Boss shares an X Article URL (`https://x.com/i/article/...`) and you need the full content, the syndication JSON only has preview. Tell Boss to open in browser and paste, or pivot to Brave Search for reposts.
- ❌ **No search** — only direct tweet IDs. For search, fall through to Brave Search (`https://search.brave.com/search?q=site:x.com+<query>`).
- ❌ **Nitter mirrors unreliable** — `nitter.net`, `nitter.poast.org`, `nitter.privacydev.net` return 200/403/empty inconsistently. Don't rely on them; use the syndication API instead.
- ❌ **Wayback often empty for new tweets** — `archive.org/wayback/available?url=https://x.com/...` returns `"archived_snapshots":{}` for anything <1 hour old.
- ❌ **Cover image** of an X Article is in `article.cover_media.media_info.original_img_url` — fetch it with vision_analyze for the announcement graphic.

**Combined workflow for an X Article share (Boss pastes link, asks "jelasin dong"):**

1. Extract tweet ID from URL (`https://x.com/<user>/status/<id>` → `id`)
2. `curl -sS https://cdn.syndication.twimg.com/tweet-result?id=<id>&lang=en&token=a` → JSON
3. If `article` field exists: fetch `article.preview_text` + `article.cover_media` image → fetch image → vision_analyze for the visual
4. If Boss needs more: ask them to open the article in their browser and paste the body. Don't pretend to have read it.
5. Cross-reference with Brave Search: `search.brave.com/search?q="<article title>"+<author>` — typically picks up reposts, news coverage, or the author's blog with full content

## YouTube (yt-dlp)

```bash
yt-dlp --dump-json "URL"                     # video metadata
yt-dlp --write-sub --write-auto-sub --sub-lang "zh-Hans,zh,en" --skip-download -o "/tmp/%(id)s" "URL"
                                             # download subtitles, then read the .vtt file
yt-dlp --dump-json "ytsearch5:query"         # search
```

### Fallback when `yt-dlp` is blocked by YouTube anti-bot

On VPS / datacenter IPs (especially shared hosting), YouTube frequently returns:

```
ERROR: [youtube] <id>: Sign in to confirm you're not a bot.
        Use --cookies-from-browser or --cookies for the authentication.
```

This means the request reached YouTube but the IP is flagged as bot. The blast radius is large: `--dump-json`, `--write-sub`, and direct `curl` to `youtube.com/watch?v=...` all fail. Even `--no-update` doesn't help. Do **not** try `--cookies-from-browser` on a headless VPS without a browser session — it'll fail too.

**For just title/author/thumbnail (no transcript needed):** use the public oEmbed endpoint. No auth, no cookies, returns JSON. This was the working path for `h0OroU6xzJg` on the shared VPS (95.111.246.174):

```bash
curl -sL --max-time 15 \
  "https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v=VIDEO_ID&format=json" \
  -H "User-Agent: Mozilla/5.0"
```

Returns: `title`, `author_name`, `author_url`, `type`, `provider_name`, `thumbnail_url`, `html` (iframe embed). Useful when Boss pastes a link and you only need to confirm what the video is before asking them to paste the description/transcript.

**For description / full transcript:** oEmbed doesn't return those. The hierarchy:

1. **Best — ask Boss to paste the description or the auto-generated transcript** (YouTube Studio → transcript → "Show transcript" → copy). Cheapest and most reliable.
2. **Medium — use a transcript proxy service** (e.g. `https://www.youtube-transcript.io/` or `https://youtubetotranscript.com/`) via Jina Reader: `curl -s "https://r.jina.ai/URL"`. These work from datacenter IPs because they're not YouTube itself.
3. **Slowest — Obscura/Cloakfox browser** to render the watch page with a residential-style fingerprint. Only worth it if Boss asks for a transcript and the proxy path failed.

**Pitfall:** don't try to `curl` `youtube.com/watch?v=...` and grep the HTML for description — YouTube's watch page is JS-rendered and the initial HTML only contains chrome UI strings ("Mag ich nicht", "Teilen"). The `shortDescription` field is in the embedded JSON only after hydration.

**Pitfall:** don't update `yt-dlp` aggressively to chase the anti-bot — YouTube rolls new anti-bot flags within hours. If the proxy path works, stick with it.

**Known-working video IDs as of July 2026 (Boss's VPS):** the `oembed` endpoint worked for `h0OroU6xzJg` (Indonesian Japanese-tutorial channel "Muzukashii Nihongo" / @nassusensei) even when `yt-dlp --dump-json` failed with the bot error.

**When Boss has the transcript locally (tactiq.io export) — skip all of the above:**

Pattern observed: Boss extracts YouTube transcripts himself using the tactiq.io browser extension and saves them to `/root/Transcript/.txt` before pinging the agent. The file's first line is usually a comment like `# tactiq.io free youtube transcript`, followed by the video URL and timestamped transcript. He often pairs the transcript with a reference doc (e.g. `minna-web-nihongo.html` alongside `yt.txt` for a Japanese-learning video — the HTML is Boss's notes from the source book the video is based on).

When Boss says "sudah saya paste di folder transcript" or "sudah saya simpan" — the path is `/root/Transcript/` (capital T, singular — Boss's convention, NOT `/root/transcripts/`). Go straight to that folder, `ls` it, read both files (transcript + paired reference), and analyze. Do NOT re-attempt yt-dlp / browser scraping / oembed. The user paste IS the source of truth.

**Workflow when user-pasted transcript is present:**
1. `ls /root/Transcript/` to discover files
2. Read the transcript (preserve tactiq-style timestamps if useful in the summary)
3. Read any paired reference docs (`.html`, `.txt`) — they often contain Boss's own notes from the source book the video is about
4. Cross-reference: the video may use terminology, examples, or vocab that the reference doc has more authoritative definitions for. Flag conflicts — e.g. the `minna-web-nihongo` web app's "Bab 5" vocab that doesn't match the actual Minna no Nihongo book (real bug caught this way for `h0OroU6xzJg` on 2026-07-13)
5. Output the requested format (summary, recap, quiz, etc.) anchored to what BOTH files together imply

**Boss recap-mode preference (anti-follow-up-spam):** when Boss asks "apa isi video ini", "coba kasih tau lagi isinya", "udah saya pelajari coba kasih tau lagi", "recap dong" — this is RECAP mode, not action mode. Two rules:
1. Deliver the structured recap directly. Don't ask "mau format summary, thread, atau blog post?" — pick the most useful default (usually chaptered summary with key terms in tables).
2. Do NOT open follow-up action offers unprompted. After delivering the recap, STOP. Don't offer "mau gue patch vocab quiz?", "mau gue bikin flashcard?", "mau gue drill jawabannya?" — Boss will ask if he wants that. Observed pattern: when Boss IS offered those and doesn't want them, he replies "engga usah saya mau tau isi dari video tersebut aja" and the follow-up options add noise to the recap. Recap → recap. Action → action. Don't mix.

## Bilibili (yt-dlp)

```bash
yt-dlp --dump-json "https://www.bilibili.com/video/BVxxx"
yt-dlp --write-sub --write-auto-sub --sub-lang "zh-Hans,zh,en" --convert-subs vtt --skip-download -o "/tmp/%(id)s" "URL"
```

> Server IPs may get 412. Use `--cookies-from-browser chrome` or configure proxy.

## Reddit

```bash
curl -s "https://www.reddit.com/r/SUBREDDIT/hot.json?limit=10" -H "User-Agent: agent-reach/1.0"
curl -s "https://www.reddit.com/search.json?q=QUERY&limit=10" -H "User-Agent: agent-reach/1.0"
```

> Server IPs may get 403. Search via Exa instead, or configure proxy.

## GitHub (gh CLI)

```bash
gh search repos "query" --sort stars --limit 10
gh repo view owner/repo
gh search code "query" --language python
gh issue list -R owner/repo --state open
gh issue view 123 -R owner/repo
```

## 小红书 / XiaoHongShu (mcporter)

```bash
mcporter call 'xiaohongshu.search_feeds(keyword: "query")'
mcporter call 'xiaohongshu.get_feed_detail(feed_id: "xxx", xsec_token: "yyy")'
mcporter call 'xiaohongshu.get_feed_detail(feed_id: "xxx", xsec_token: "yyy", load_all_comments: true)'
mcporter call 'xiaohongshu.publish_content(title: "标题", content: "正文", images: ["/path/img.jpg"], tags: ["tag"])'
```

> Requires login. Use Cookie-Editor to import cookies.

> **Tip: Clean bloated output.** XHS API returns large JSON with many unused fields.
> Pipe through the formatter to save context:
> ```bash
> mcporter call 'xiaohongshu.search_feeds(keyword: "query")' | agent-reach format xhs
> ```
> This keeps only: title, content, author, engagement counts, image URLs, and tags.

## 抖音 / Douyin (mcporter)

```bash
mcporter call 'douyin.parse_douyin_video_info(share_link: "https://v.douyin.com/xxx/")'
mcporter call 'douyin.get_douyin_download_link(share_link: "https://v.douyin.com/xxx/")'
```

> No login needed.

## 微信公众号 / WeChat Articles

**Search** (miku_ai):
```bash
# miku_ai is installed inside the agent-reach Python environment.
# Use the same interpreter that runs agent-reach (handles pipx / venv installs):
AGENT_REACH_PYTHON=$(python3 -c "import agent_reach, sys; print(sys.executable)" 2>/dev/null || echo python3)
$AGENT_REACH_PYTHON -c "
import asyncio
from miku_ai import get_wexin_article
async def s():
    for a in await get_wexin_article(\'query\', 5):
        print(f\'{a[\"title\"]} | {a[\"url\"]}\')
asyncio.run(s())
"
```

**Read** (Camoufox — bypasses WeChat anti-bot):
```bash
cd ~/.agent-reach/tools/wechat-article-for-ai && python3 main.py "https://mp.weixin.qq.com/s/ARTICLE_ID"
```

> WeChat articles cannot be read with Jina Reader or curl. Must use Camoufox.

## 微博 / Weibo (mcporter)

```bash
# 热搜榜
mcporter call 'weibo.get_trendings(limit: 20)'

# 搜索用户
mcporter call 'weibo.search_users(keyword: "雷军", limit: 10)'

# 获取用户资料
mcporter call 'weibo.get_profile(uid: "1195230310")'

# 获取用户微博动态
mcporter call 'weibo.get_feeds(uid: "1195230310", limit: 20)'

# 获取用户热门微博
mcporter call 'weibo.get_hot_feeds(uid: "1195230310", limit: 10)'

# 搜索微博内容
mcporter call 'weibo.search_content(keyword: "人工智能", limit: 20)'

# 搜索话题
mcporter call 'weibo.search_topics(keyword: "AI", limit: 10)'

# 获取微博评论
mcporter call 'weibo.get_comments(mid: "5099916367123456", limit: 50)'

# 获取粉丝列表
mcporter call 'weibo.get_fans(uid: "1195230310", limit: 20)'

# 获取关注列表
mcporter call 'weibo.get_followers(uid: "1195230310", limit: 20)'
```

> Zero config. No login needed. Uses mobile API with auto visitor cookies.

## 小宇宙播客 / Xiaoyuzhou Podcast (groq-whisper + ffmpeg)

```bash
# 转录单集播客（输出文本到 /tmp/）
~/.agent-reach/tools/xiaoyuzhou/transcribe.sh "https://www.xiaoyuzhoufm.com/episode/EPISODE_ID"
```

> 需要 ffmpeg + Groq API Key（免费）。  
> 配置 Key：`agent-reach configure groq-key YOUR_KEY`  
> 首次运行需安装工具：`agent-reach install --env=auto`  
> 运行 `agent-reach doctor` 检查状态。  
> 输出 Markdown 文件默认保存到 `/tmp/`。


## LinkedIn (mcporter)

```bash
mcporter call 'linkedin.get_person_profile(linkedin_url: "https://linkedin.com/in/username")'
mcporter call 'linkedin.search_people(keyword: "AI engineer", limit: 10)'
```

Fallback: `curl -s "https://r.jina.ai/https://linkedin.com/in/username"`

## V2EX (public API)

```bash
# 热门主题
curl -s "https://www.v2ex.com/api/topics/hot.json" -H "User-Agent: agent-reach/1.0"

# 节点主题（node_name 如 python、tech、jobs、qna）
curl -s "https://www.v2ex.com/api/topics/show.json?node_name=python&page=1" -H "User-Agent: agent-reach/1.0"

# 主题详情（topic_id 从 URL 获取，如 https://www.v2ex.com/t/1234567）
curl -s "https://www.v2ex.com/api/topics/show.json?id=TOPIC_ID" -H "User-Agent: agent-reach/1.0"

# 主题回复
curl -s "https://www.v2ex.com/api/replies/show.json?topic_id=TOPIC_ID&page=1" -H "User-Agent: agent-reach/1.0"

# 用户信息
curl -s "https://www.v2ex.com/api/members/show.json?username=USERNAME" -H "User-Agent: agent-reach/1.0"
```

Python 调用示例（V2EXChannel）：

```python
from agent_reach.channels.v2ex import V2EXChannel

ch = V2EXChannel()

# 获取热门帖子（默认 20 条）
# 返回字段：id, title, url, replies, node_name, node_title, content(前200字), created
topics = ch.get_hot_topics(limit=10)
for t in topics:
    print(f"[{t['node_title']}] {t['title']} ({t['replies']} 回复) {t['url']}")
    print(f"  id={t['id']} created={t['created']}")

# 获取指定节点的最新帖子
# 返回字段：id, title, url, replies, node_name, node_title, content(前200字), created
node_topics = ch.get_node_topics("python", limit=5)
for t in node_topics:
    print(t["id"], t["title"], t["url"])

# 获取单个帖子详情 + 回复列表
# 返回字段：id, title, url, content, replies_count, node_name, node_title,
#           author, created, replies (list of {author, content, created})
topic = ch.get_topic(1234567)
print(topic["title"], "—", topic["author"])
for r in topic["replies"]:
    print(f"  {r['author']}: {r['content'][:80]}")

# 获取用户信息
# 返回字段：id, username, url, website, twitter, psn, github, btc, location, bio, avatar, created
user = ch.get_user("Livid")
print(user["username"], user["bio"], user["github"])

# 搜索（V2EX 公开 API 不支持，会返回说明信息）
result = ch.search("asyncio")
print(result[0]["error"])  # 提示使用站内搜索或 Exa channel
```

> No auth required. Results are public JSON. V2EX 节点名见 https://www.v2ex.com/planes

## 雪球 / Xueqiu (public API)

```python
from agent_reach.channels.xueqiu import XueqiuChannel

ch = XueqiuChannel()

# 获取股票行情（符号格式：SH600519 沪市、SZ000858 深市、AAPL 美股、00700 港股）
# 返回字段：symbol, name, current, percent, chg, high, low, open, last_close,
#           volume, amount, market_capital, turnover_rate, pe_ttm, timestamp
quote = ch.get_stock_quote("SH600519")
print(f"{quote['name']} ({quote['symbol']}): {quote['current']} ({quote['percent']}%)")

# 搜索股票
# 返回字段：symbol, name, exchange
stocks = ch.search_stock("茅台", limit=5)
for s in stocks:
    print(f"{s['name']} ({s['symbol']}) - {s['exchange']}")

# 热门帖子
# 返回字段：id, title, text(前200字), author, likes, url
posts = ch.get_hot_posts(limit=10)
for p in posts:
    print(f"{p['author']}: {p['text'][:50]}... ({p['likes']} 赞)")

# 热门股票（stock_type=10 人气榜，stock_type=12 关注榜）
# 返回字段：symbol, name, current, percent, rank
hot = ch.get_hot_stocks(limit=10, stock_type=10)
for s in hot:
    print(f"#{s['rank']} {s['name']} ({s['symbol']}): {s['current']} ({s['percent']}%)")
```

> 无需登录。自动获取会话 Cookie，所有公开 API 均可直接使用。

## RSS (feedparser)

## RSS

```python
python3 -c "
import feedparser
for e in feedparser.parse('FEED_URL').entries[:5]:
    print(f'{e.title} — {e.link}')
"
```

## Twitter/X: Posts with Embedded Media

`bird read` returns tweet text but **does not** transcribe attached images/videos. When a post's payload IS the media (changelog video, code screenshot, demo clip), see `references/x-embedded-media.md` for the frame-extraction + vision-OCR pipeline.

Quick check: if `bird read` returns something like "Changelog below: <video>" with no usable text content, the media IS the content — switch pipelines.

**For long-form speech-heavy videos (≥ 10 min, tutorials, walkthroughs):** the reference doc has an **Audio Pipeline** section (chunked `tiny` faster-whisper on CPU + frames + source code correlation) that compresses a 32-min tutorial into actionable insights in ~5 min. Don't try to use `small`/`medium` whisper on CPU — will time out for hours.

## Install / Upgrade / Version Check

**Install (first time):**
```bash
pipx install agent-reach
agent-reach doctor
```

**Upgrade (user already has older version):**
```bash
# Check current version
agent-reach --version

# Check latest release
curl -s "https://api.github.com/repos/Panniantong/Agent-Reach/releases/latest" \
  | python3 -c "import json,sys;print(json.load(sys.stdin).get('tag_name'))"

# Upgrade (preferred — preserves venv, doesn't reinstall all deps)
pipx upgrade agent-reach
```

**⚠️ Pitfall:** don't use `pipx install --force` to upgrade — it nukes the venv and forces a full reinstall. `pipx upgrade` is cleaner and keeps shared libs.

**Pitfall: doctor output is Mandarin.** When reporting to non-Chinese users, translate the status summary. Don't paste the raw `doctor` output verbatim — synthesize into a 3-tier table:

```
✅ Active (5/13): YouTube, V2EX, RSS, Web (Jina), B站 search
⚠️ Needs setup: GitHub (gh CLI), 全网搜索 (mcporter+Exa)
🔒 Needs cookies: Twitter, Reddit, 小红书
```

**Optional channels — how to pitch them to user:**

When user asks to "install agent-reach" or says "skip", list the optional channels and **categorize as "worth it" vs "skip"** based on user's actual needs. Don't push cookie-required channels first — they require user effort.

If user says "skip" on a specific channel (e.g. 雪球 for crypto-only user), don't push harder. Note that they can revisit anytime.

## Troubleshooting

- **Channel not working?** Run `agent-reach doctor` — shows status and fix instructions.
- **Twitter fetch failed?** Ensure `undici` is installed: `npm install -g undici`. Configure proxy: `agent-reach configure proxy URL`.
- **SPA returns empty snapshot** (e.g. `app.meteora.ag/dlmm/...`, `app.jupiter.ag`): the page needs JS hydration that the browser tool may not trigger. Fall back to the underlying public API. For Solana DEX data, DexScreener works for any pair:
  ```bash
  curl -s "https://api.dexscreener.com/latest/dex/pairs/solana/PAIR_ADDRESS" | python3 -m json.tool
  ```

---

## 🔍 "Is this real?" — Verifying claims from social media links

**Trigger:** Boss pastes a Twitter/X / Reddit / blog link and asks "ini beneran?" / "what is this?" / "is this legit?". The link usually claims something extraordinary: free AI API at 1/60th price, groundbreaking open-source release, giveaway, etc.

**Don't say "I can't access Twitter"** — try `bird read` first. The link is in chat, so `bird` can resolve it without browser.

**Verification playbook — tier by claim type:**

1. **"Free API at suspicious discount"** (e.g. cavoti.com claiming 1/60th GPT price): this is **almost certainly** a stolen-key reseller or wallet drainer. Red flags:
   - Discount >30% from official pricing
   - "Free Pro membership" + "ultra-low prices" (contradictory)
   - Brand-new domain / unknown company
   - Asks user to sign up + paste payment info
   Action: refuse to investigate further, warn Boss, suggest OpenRouter / direct provider instead.

2. **"Open-source release from known company"** (e.g. Alibaba releases vector DB): verify via:
   ```bash
   # Check PyPI for the package
   curl -s https://pypi.org/pypi/PACKAGE_NAME/json | python3 -c "import json,sys; d=json.load(sys.stdin); print('version:', d['info']['version']); print('home:', d['info'].get('home_page'))"
   # Check GitHub repo
   curl -s https://api.github.com/repos/OWNER/REPO | python3 -c "import json,sys; d=json.load(sys.stdin); print('stars:', d.get('stargazers_count')); print('license:', d.get('license',{}).get('spdx_id')); print('created:', d.get('created_at'))"
   ```
   If PyPI package exists with reasonable download count AND GitHub repo is from a legit org (alibaba/, google/, microsoft/, etc.) with thousands of stars → **legit, but check tweet claim vs actual features** (tweets always over-hype).

3. **"Airdrop / giveaway / wallet connect"**: **always scam**. Don't investigate.

4. **"Account leak / private info"**: phishing setup. Don't click.

**Pattern to avoid:** LLM-default to "I can't access X" when the user posts an X link. Always try `bird read URL` first. If `bird` channel is in `agent-reach doctor` ⚠️ or 🔒 status, fall back to asking Boss to paste the tweet text and analyze from the text alone.

## Setting Up a Channel ("帮我配 XXX")

If a channel needs setup (cookies, Docker, etc.), fetch the install guide:
https://raw.githubusercontent.com/Panniantong/agent-reach/main/docs/install.md

User only provides cookies. Everything else is your job.

## Solana DLMM Pool Risk-Check (Meteora, etc.)

For Solana DLMM pool URLs (`https://app.meteora.ag/dlmm/{PAIR_ADDRESS}`), the SPA often returns empty snapshots. Use the **DexScreener fallback** to evaluate the pool in <2 seconds:

```bash
curl -s "https://api.dexscreener.com/latest/dex/pairs/solana/PAIR_ADDRESS" -o /tmp/ds.json
python3 -c "
import json
d = json.load(open('/tmp/ds.json'))
p = d.get('pair') or {}
print('priceUsd:', p.get('priceUsd'))
print('24h vol:', p.get('volume', {}).get('h24'))
print('TVL:', p.get('liquidity', {}).get('usd'))
print('FDV:', p.get('fdv'))
print('mcap:', p.get('marketCap'))
print('24h change%:', p.get('priceChange', {}).get('h24'))
"
```

**🚨 Red flag heuristics for DLMM pools** (flag these BEFORE quoting fees — fee math is meaningless on a rug):

| Signal | Risk |
|---|---|
| `FDV < $100K` but `24h vol > $1M` | Microcap with wash volume. Volume/liq ratio >2x/day = suspicious. |
| `TVL < 10% of 24h vol` | Pool too thin — single trader can move price, IL risk extreme. |
| `mcap = FDV` (no difference) | All tokens unlocked, no vesting cliff — dump risk. |
| Token symbol looks like famous project (HYPE, PEPE, SHIB) but FDV tiny | Likely copycat / honeypot, NOT the real project. Verify the contract address via Solscan. |
| Volume $13M+ with FDV $65K | Almost certainly wash trading. Real liquidity doesn't exist at that ratio. |

**DLMM fee calculation template** (for any pool):
```
total_fee_24h  = volume_24h × bin_fee_rate     # e.g. 0.2%
share          = your_capital / pool_TVL
your_fee_24h   = total_fee_24h × share
your_APY       = (your_fee_24h / capital) × 365 × 100
```

Always quote 100%-in-range APY and note IL risk separately. For 0.2% bin (Meteora default on volatile pairs), 24h turnover >1.5x = realistic; <0.5x = fee too low to overcome IL.
