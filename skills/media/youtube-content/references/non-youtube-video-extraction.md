# Extracting Insights from Non-YouTube Videos (X, Twitter, Loom, .mp4 links)

When the user shares a link that is **not** a YouTube URL (X/Twitter video post, direct .mp4, Loom, etc.), `youtube-transcript-api` cannot help. Fall back to a download + local-transcribe pipeline.

## When YouTube doesn't apply

- X / Twitter status URL containing a video (`https://x.com/<user>/status/<id>` or `t.co/<short>`)
- Direct `.mp4` link
- Loom share link
- Facebook / Instagram video
- Any video URL the user drops that isn't `youtube.com` or `youtu.be`

## Step 1 — Resolve & extract the direct video URL

**For X/Twitter posts:**
1. Fetch the tweet HTML with a real browser User-Agent:
   ```bash
   curl -sL "https://x.com/<user>/status/<id>" \
     -A "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36" \
     -o /tmp/tweet.html
   ```
2. Grep for `video.twimg.com` MP4 URLs (Twitter embeds multiple bitrates):
   ```bash
   grep -oE 'https://video\.twimg\.com/amplify_video/[^"]+\.mp4' /tmp/tweet.html | sort -u
   ```
3. Pick the highest bitrate (look for `1920x1080`, then `1280x720`, then `640x360`).
4. Download:
   ```bash
   curl -L -o video.mp4 "<chosen.mp4_url>" -A "<same UA>"
   ```
   Twitter's CDN requires the browser UA — bare `curl` gets blocked or 403.

**For `t.co` short links:** the body is a stub HTML page that JavaScript-redirects to `https://twitter.com/<user>/status/<id>/video/1`. A bare `curl -L` reads the stub and `url_effective` stays as `t.co/...` because the redirect is client-side. Two ways to handle:

- `curl -sL <t.co_url>` and parse the `<title>https://twitter.com/...</title>` from the body — that's the real target.
- Or skip the t.co indirection entirely and `curl -sL https://x.com/<user>/status/<id>` if you already have the canonical URL (the `grep` step works on the canonical tweet page, no need to hit `/video/1`).

The MP4 `grep` pattern `https://video\.twimg\.com/amplify_video/[^"]+\.mp4` works on both the canonical tweet page and the `/video/1` page; canonical is faster.

**For other sources** (Loom, direct .mp4): just `curl -L -o video.mp4 <url>`.

## Step 2 — Extract audio

```bash
ffmpeg -i video.mp4 -vn -acodec libmp3lame -ar 16000 -ac 1 -b:a 64k audio.mp3 -y
```

16kHz mono is the sweet spot for speech-to-text (Whisper is trained on 16kHz).

## Step 3 — Transcribe with faster-whisper (CPU-friendly)

### Install (gotcha: `uv tool install faster-whisper` fails)

The package has no entrypoints, so `uv tool install` aborts with `No executables are provided by package faster-whisper`. **Do not try** `faster-whisper[cli]` either — the `[cli]` extra does not exist. Workaround: install into a venv.

```bash
uv venv .venv --python 3.12
source .venv/bin/activate
uv pip install faster-whisper
```

The library imports fine; we drive it from our own Python script (no CLI needed).

### Choose model by duration / accuracy trade-off

| Model  | CPU speed (rough) | Quality (Indonesian) | Use when |
|--------|-------------------|----------------------|----------|
| tiny   | ~10x real-time    | Wobbly on technical terms | >60-min video, or background jobs |
| base   | ~5x real-time     | OK for clear speech     | 20-40 min videos |
| small  | ~2x real-time     | Solid for English/Indonesian | <20 min, quality matters |
| medium | ~0.5x real-time   | Best CPU quality        | <10 min, near-realtime ok |

For a 32-minute video on a 4-core VPS with no GPU, **small runs ~4-5 hours end-to-end**; tiny finishes in ~50 minutes. Big gap.

### Strategy: chunk + parallel for long videos

For videos >15 min, **never run tiny/small end-to-end on CPU** — takes hours. Instead:

1. **Split audio into 2-min segments:**
   ```bash
   mkdir -p chunks
   ffmpeg -i audio.mp3 -f segment -segment_time 120 -acodec copy chunks/chunk_%03d.mp3
   ```
2. **Run `tiny` per chunk in a sequential bash loop** (parallel hurts — thermal throttles on small VPS):
   ```bash
   for i in 000 001 002 ...; do
     offset=$((10#$i * 120))
     python transcribe_chunk.py chunks/chunk_${i}.mp3 $offset
   done
   ```
3. **Offset timestamps by chunk start** so the assembled transcript has absolute times.

This gets a 32-min Indonesian video fully transcribed in ~30-40 min on a 4-core VPS, vs 4-5 hours end-to-end with `small`.

### Transcription script (offset-aware)

```python
import sys, json
from faster_whisper import WhisperModel

model = WhisperModel("tiny", device="cpu", compute_type="int8")
segments, info = model.transcribe(
    sys.argv[1], language="id", beam_size=1, vad_filter=True,
)
for seg in segments:
    print(f"[{seg.start + float(sys.argv[2]):7.2f} -> {seg.end + float(sys.argv[2]):7.2f}] {seg.text}")
```

### Pitfalls

- **tiny model butchered technical terms** in Indonesian: "Meteora" → "metere aura", "OpenRouter" → "open router" garbled, "blockchain" → "blog can". Expect ~70% accuracy on jargon-heavy videos. If the user is OK with that, fine. For accuracy-critical work, use `base` or `small` and accept the time.
- **First-run model download**: faster-whisper pulls the model from HuggingFace on first use. Budget an extra ~1-2 min and ~150MB for `small`, ~75MB for `tiny`. No way around it.
- **`int8` compute type** halves memory + speeds up 2x with negligible quality loss on CPU. Always use it.

### Recovery: when a long transcribe stalls or you picked the wrong model

If a chunk loop is mid-run and you need to stop (timeout, wrong model choice, interrupted by user message), Whisper has no resume. Two recovery patterns:

1. **Switch model mid-way**: kill the loop, then loop only the missing chunks. Save per-chunk JSON next to the .mp3 (e.g. `chunks/chunk_005.json`), so you can rerun just the gaps:
   ```python
   # In the per-chunk script, save the JSON so reruns are idempotent:
   with open(sys.argv[1].replace('.mp3', '.json'), 'w') as f:
       json.dump([{'start': s.start + off, 'end': s.end + off, 'text': s.text} for s in segments], f)
   ```
2. **Rebatch the gaps**: when the loop exits, count `chunks/*.json` vs `chunks/*.mp3`, build a list of missing chunk indices, and loop just those.

Key trick: stagger the loop with `batches of 4-6 chunks` per background process (3-7 min per batch on a 4-core VPS) rather than one giant 17-chunk loop. That way, when you realize chunk 7 has a problem, you've only lost 3-4 chunks of work, not 12.

## Step 4 — Visual context (parallel with transcription)

While Whisper runs, **also extract frames** to give yourself visual context for correlating on-screen text with spoken narration:

```bash
mkdir -p frames
ffmpeg -i video.mp4 -vf "fps=1/60" -q:v 4 frames/frame_%04d.jpg
```

`fps=1/60` = one frame per minute, ~30-50 frames for a 32-min video. 1/30 or 1/20 if the video is screenshot-heavy (code, configs, slides). Use `vision_analyze` on key frames to recover screen content the narration skips.

## Step 5 — Stitch transcript + insights

1. Concatenate all chunk JSON outputs, sort by start time.
2. Note where frame extraction caught the same timestamp (correlate via `ffprobe` for accurate frame→time mapping if needed).
3. Write the insight summary in the user's language, using the transcript as the base and frames to disambiguate / add detail.

## Full pipeline (copy-paste)

```bash
# Inputs: <video_url> <workdir>
WORKDIR="${1:-.}"
mkdir -p "$WORKDIR" && cd "$WORKDIR"

# Download (replace with proper extraction for non-X sources)
curl -L -o video.mp4 "<video_url>" -A "Mozilla/5.0 Chrome/120.0.0.0"

# Audio
ffmpeg -i video.mp4 -vn -acodec libmp3lame -ar 16000 -ac 1 -b:a 64k audio.mp3 -y

# Chunks
mkdir -p chunks
ffmpeg -i audio.mp3 -f segment -segment_time 120 -acodec copy chunks/chunk_%03d.mp3

# Frames (1/min)
mkdir -p frames
ffmpeg -i video.mp4 -vf "fps=1/60" -q:v 4 frames/frame_%04d.jpg

# Whisper (run in venv set up per the install section)
source .venv/bin/activate
for f in chunks/chunk_*.mp3; do
  name=$(basename "$f" .mp3)
  offset=$(echo "$name" | sed 's/chunk_//' | sed 's/^0*//')
  offset=$((offset * 120))
  python transcribe_chunk.py "$f" "$offset" >> transcript.txt
done
```

## When this approach loses to YouTube

- If the source is on YouTube, **always prefer** `youtube-transcript-api` — it's instant, no model download, no chunking.
- Use this pipeline only when YouTube is not the source.
- For long videos (>60 min), consider running `tiny` end-to-end with `beam_size=1` overnight, or chunking to disk first.
