# X.com Video Scraping (no API, no auth)

When you have a tweet URL like `https://x.com/<user>/status/<id>` and need the actual video file (not just a thumbnail), this works without Twitter API or auth:

## Method 1: Direct HTML scrape (works with curl)

```bash
curl -sL "https://x.com/<user>/status/<id>" \
  -A "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36" \
  | grep -oE 'https://video\.twimg\.com/amplify_video/[^"]+\.mp4' | head -5
```

Returns multiple resolution variants, typically:
- 480x270 (lowest)
- 640x360
- 1280x720
- 1920x1080 (highest, ~2x file size)

Pick the LAST one for full HD. The URL is the direct .mp4 — no auth, no cookies needed for download.

## Method 2: Browser navigation (fallback)

If curl returns empty (Twitter HTML is JS-heavy), use `browser_navigate` to load the page, then `browser_console` with JavaScript to extract video URLs from the page state.

## Resolving t.co shortlinks

Tweet body links often use `t.co`. To resolve:
```bash
curl -sL -o /dev/null -w "%{url_effective}\n" "https://t.co/SHORTCODE" -A "Mozilla/5.0..."
```

The `url_effective` shows the final redirect target.

For tweet body video links specifically, they often just resolve back to the tweet itself (e.g. `https://twitter.com/<user>/status/<id>/video/1`). The actual mp4 is in the tweet's HTML, not at the linked URL.

## Downloading the video

```bash
curl -L -o video.mp4 "<mp4_url>" -A "Mozilla/5.0..." 2>&1 | tail -3
```

For a 32-min 1080p video, expect ~236MB. Speed is typically 20-25 MB/s.

## Audio extraction (for transcription)

```bash
ffmpeg -i video.mp4 -vn -acodec libmp3lame -ar 16000 -ac 1 -b:a 64k audio.mp3
```

16kHz mono is enough for Whisper. 32-min video → ~15MB MP3.

## Frame extraction (for visual context)

```bash
ffmpeg -i video.mp4 -vf "fps=1/60" -q:v 4 frames/frame_%04d.jpg
```

One frame per minute is enough for finding specific UI moments. 32-min video → 32 frames at ~100-130KB each.
