---
name: tiktok-download-nowm
description: Use when downloading a TikTok video without watermark.
---

# Download TikTok tanpa watermark

## Trigger
User sends a TikTok link (`https://vt.tiktok.com/XXXX/`, `vm.tiktok.com`, or `www.tiktok.com/@user/video/ID`) and asks to download it, especially "tanpa wm" (no watermark).

## Workflow (verified 2026-10-23)

### Step 1 — Resolve short link
```bash
curl -sL -A "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0 Safari/537.36" \
  "https://vt.tiktok.com/XXXX/" -o /tmp/tt.html -w "HTTP:%{http_code} URL:%{url_effective}\n"
```
`url_effective` gives the canonical `https://www.tiktok.com/@user/video/<ID>`.

### Step 2 — Get a working cookie jar (CRITICAL)
TikTok CDN returns **403** on direct CDN fetches without cookies. Do this:
```bash
UA='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
curl -sL -c /tmp/tt_cookies.txt -b /tmp/tt_cookies.txt -A "$UA" \
  "https://www.tiktok.com/@user/video/<ID>" -o /tmp/tt2.html -w "%{http_code}"
```
This sets `msToken`, `ttwid`, `tt_chain_token`, `tt_csrf_token`. **Always** pass `-b /tmp/tt_cookies.txt` on later CDN curls.

### Step 3 — Extract URLs from `__UNIVERSAL_DATA_FOR_REHYDRATION__`
In the page HTML there is a JSON blob. Python regex:
```python
import re
def unesc(u): return u.replace('\\u002F','/').replace('\\u0026','&').replace('\\/','/')
html = open('/tmp/tt2.html', encoding='utf-8', errors='ignore').read()
m = re.search(r'"bitrateInfo":(\{.*?\})', html, re.S)
seg = html[m.start(): m.start()+20000]
# each block: "QualityType":24,"BitrateFPS":30,"GearName":"lower_540_0","PlayAddr":{"DataSize":"...","Width":768,"Height":576,...,"UrlList":[...]}
for b in seg.split('"Bitrate":')[1:]:
    gear = re.search(r'"GearName":"([^"]+)"', b)
    urls = [unesc(u) for u in re.findall(r'"(https:[^"]+)"', b)]
```
Key fields:
- `downloadAddr` → **has** watermark (TikTok logo + @username bottom-right)
- `playAddr` / `bitrateInfo[].PlayAddr.UrlList[0]` → **no** watermark
- Gear names seen: `lower_540_0` (768x576), `adapt_lower_720_1` (960x720), `adapt_540_1`

### Step 4 — Backup: tikwm API
```bash
curl -s --max-time 25 -A "Mozilla/5.0" \
  "https://www.tikwm.com/api/?url=https://www.tiktok.com/@user/video/<ID>&hd=1" -o /tmp/tikwm.json
```
JSON keys: `data.play` (no WM), `data.wmplay` (with WM), `data.hdplay` (highest res, usually 720p no WM).
**No auth needed.** Works even when the TikTok page itself 403s or yt-dlp fails.

### Step 5 — yt-dlp often FAILS
`yt-dlp "https://vt.tiktok.com/..."` → `ERROR: [TikTok] Unexpected response from webpage request`. Don't rely on it; the manual method above works.

### Step 6 — Download with cookies
```bash
curl -sL -b /tmp/tt_cookies.txt -c /tmp/tt_cookies.txt -A "$UA" \
  -e "https://www.tiktok.com/" "<CDN_URL>" -o out.mp4 -w "%{http_code} %{size_download}"
```
tikwm CDN URLs work with just `-A` + `-e` referer (no cookie needed).

### Step 7 — Transcode to H.264 for phones (IMPORTANT)
TikTok serves HEVC (`hevc`) for the 720p no-WM stream. Many Android players (esp. MIUI/HyperOS on Xiaomi) stutter or fail on HEVC in MP4. Convert:
```bash
ffmpeg -y -i in.mp4 -c:v libx264 -profile:v high -level 4.0 -preset medium -crf 23 \
  -pix_fmt yuv420p -c:a aac -b:a 96k -movflags +faststart out_h264.mp4
```
`-movflags +faststart` matters for instant playback on Telegram/mobile.

### Step 8 — Verify no watermark
Extract frames and check visually:
```bash
ffmpeg -y -loglevel error -ss 30 -i out.mp4 -frames:v 1 check.png
```
Then `vision_analyze` on the PNG asking specifically about the **bottom-right corner** — that is where the TikTok logo + @username watermark sits. Check several timestamps (2s, 15s, 30s, 50s). Note: text burned into the creator's own video (captions, "FANS" overlay) is NOT a TikTok watermark — don't confuse them.

## Pitfalls
- **403 on first attempt** = missing cookies. Always bootstrap the cookie jar from the video page first.
- `\u002F` / `\u0026` escapes inside the JSON blob MUST be unescaped before use in curl.
- Highest available no-WM resolution is usually **720p**; 1080p+ exists only on the watermarked `downloadAddr`. The `adapt_lower_720_1` gear is the sweet spot.
- The no-WM 720p stream has a *lower* bitrate than the watermarked one — size is not a quality signal here.
- `api16-normal-c-useast1a.tiktokv.com/aweme/v1/aweme/detail/` returns HTTP 200 with **0 bytes** — don't bother with the mobile API.
- `www.tiktok.com/oembed` → 429 rate limited.
- Deliver with `MEDIA:/absolute/path/to/file` in the final response.

## Verification checklist
- [ ] `ffprobe` shows h264 / 960x720 / ~57s / aac stereo
- [ ] Frame at 2s, 15s, 30s, 50s → no TikTok logo bottom-right
- [ ] File size 3–8 MB (telegram-friendly)
- [ ] Copy to `/root/.openclaw/workspace/output/` before sending
