# X / Twitter: Reading Posts with Embedded Media (Images & Videos)

`bird read` returns the tweet text and metadata, but does **not** transcribe or extract content from attached images / videos / GIFs. When a post's payload IS the media (changelog graphic, demo video, code screenshot, music preview, etc.), you need a separate pipeline.

## When to use this

`bird read` returned something like:
- "Changelog below: <video>" with no usable text
- An image attachment and the body says "see image" / "see graphic"
- A long video (≥ 1 min) where visual content carries the meaning

## Pipeline: Embedded Video

### 1. Get the video URL

The browser snapshot's `Embedded video` element usually links to a `video.twimg.com/...mp4` URL. Faster path: scrape the tweet page HTML directly.

```bash
curl -s "https://x.com/USER/status/TWEET_ID" -H "User-Agent: Mozilla/5.0" \
  | grep -oE 'https://video[^"]*\.mp4' | sort -u
```

Twitter serves multiple bitrates (320x320, 540x540, 720x720, 1440x1440). Grab the highest.

### 2. Download

```bash
cd /tmp && curl -sL "VIDEO_URL" -o clip.mp4
```

### 3. Sample frames

For changelogs/announcement videos, **1 frame per 2.5 seconds** is the sweet spot — dense enough to catch every slide, sparse enough to keep OCR cost low. For a 2-min video that gives ~50 frames.

```bash
mkdir -p /tmp/frames
ffmpeg -i /tmp/clip.mp4 -vf "fps=1/2.5" /tmp/frames/key_%03d.png -y
```

Adjust the divisor:
- `fps=1` — every second (~120 frames/min) — only if slides advance slowly or you need fine detail
- `fps=1/3` — 1 per 3s — for slow-paced content with long-held frames
- `fps=1/60` — 1 per minute — for sparse visual anchors in speech-heavy tutorials (combine with audio pipeline below)

### 4. OCR / Vision

Use `vision_analyze` in **parallel batches of 4** to keep context lean. Ask explicitly for "exhaustive list of ALL text content" — the default summaries miss small captions, footer labels, and figure numbers that are critical for changelog reconstruction.

```python
# In execute_code, glob frames and dispatch
import glob, subprocess
frames = sorted(glob.glob('/tmp/frames/key_*.png'))
# Then call vision_analyze on each batch of 4 in one tool block
```

## Pipeline: Embedded Image (Static)

The vision tool via browser often has UI overlays (cookie banners, login prompts) covering the image. The `browser_vision` call returns the screenshot with banner overlay **on top** of the changelog image — and the AI reports it as "obscured".

Workarounds, in order of preference:

1. **Click "Refuse non-essential cookies" first** (button usually `e10` after page load) — this dismisses the overlay without triggering a login wall.
2. **Click into the image element** to open the media modal, then re-snapshot. The modal viewer often hides the page chrome.
3. **Direct image URL**: X image URLs are CDN-hosted (`pbs.twimg.com/media/...`). Extract via:
   ```bash
   curl -s "https://x.com/USER/status/TWEET_ID" -H "User-Agent: Mozilla/5.0" \
     | grep -oE 'https://pbs\.twimg\.com/media/[^"]*\.(jpg|png|webp)' | head -3
   ```
   Then `vision_analyze` the direct URL — no overlay, no banner.

## Audio Pipeline: Long-Form Video (≥ 10 min, speech-heavy)

When the video is a **tutorial, walkthrough, or commentary** (not a slide deck), the audio carries most of the meaning. Frame extraction alone misses narration. Run **both** pipelines: frames for visual context (screenshots, code, diagrams) + audio transcription for speech.

### When to use this

- Body says "watch the video", "tutorial lengkap", "32 menit", "full walkthrough"
- Video is talking head + screen recording (e.g. Indonesian dev tutorial, English coding walkthrough)
- You need both what's shown AND what's said

### Step-by-step

**1. Extract audio (mono, 16kHz, MP3):**

```bash
ffmpeg -i /tmp/clip.mp4 -vn -acodec libmp3lame -ar 16000 -ac 1 -b:a 64k /tmp/audio.mp3 -y
```

16kHz mono is enough for speech recognition and cuts file size ~10x.

**2. Install faster-whisper in a venv (if not already):**

```bash
# uv is the standard tool on this system
uv venv /tmp/whisper-env --python 3.12
source /tmp/whisper-env/bin/activate
uv pip install faster-whisper
```

Why `faster-whisper` over openai-whisper: ~4-5x faster on CPU via CTranslate2 quantization, no PyTorch dependency.

**3. Chunk audio into 2-min segments:**

```bash
mkdir -p /tmp/chunks
ffmpeg -i /tmp/audio.mp3 -f segment -segment_time 120 -acodec copy /tmp/chunks/chunk_%03d.mp3 -y
```

Why chunk: (a) isolates crashes — one bad segment doesn't lose the whole transcript, (b) lets you parallelize, (c) easier to debug which timestamp has a transcription error.

**4. Transcribe each chunk with `tiny` model + language hint:**

```python
# /tmp/transcribe_chunk.py
import sys
from faster_whisper import WhisperModel

model = WhisperModel('tiny', device='cpu', compute_type='int8')
segments, info = model.transcribe(
    sys.argv[1],                    # chunk path
    language='id',                  # 'en' for English, 'zh' for Chinese
    beam_size=1,                    # beam=5 is 5x slower for marginal gain
    vad_filter=True,                # skip silence — big speedup on paused tutorials
)
for seg in segments:
    abs_start = seg.start + float(sys.argv[2])   # chunk offset
    abs_end = seg.end + float(sys.argv[2])
    print(f'[{abs_start:7.2f} -> {abs_end:7.2f}] {seg.text}', flush=True)
```

```bash
source /tmp/whisper-env/bin/activate
python /tmp/transcribe_chunk.py /tmp/chunks/chunk_000.mp3 0      # 0-120s
python /tmp/transcribe_chunk.py /tmp/chunks/chunk_001.mp3 120    # 120-240s
# ...etc
```

### CRITICAL Pitfalls (these will burn your time budget if ignored)

- **NEVER use `small` or `medium` whisper model on CPU for >10 min videos.** Real-world throughput is ~5-10x realtime → a 32-min video takes 3-5 HOURS. Use `tiny` (4x realtime) and accept the slightly lower accuracy. For Indonesian with proper-noun heavy content, expect ~10-15% word error rate but the structural meaning is preserved.
- **Do NOT call `model.transcribe()` in a single foreground call.** It WILL exceed the 60s tool timeout on videos >5 min. Always chunk + loop, or run as a background process with `notify_on_complete=true`.
- **`pkill -9 -f transcribe_chunk.py` is safe and required.** Stale transcribe processes from killed batches leave orphan Python processes holding model in RAM. Clean up before starting a new batch.
- **Indonesian + proper nouns = transcription carnage.** "Meteora" → "metere aura", "blockchain" → "blokcain", "wallet" → "warat". The transcript will be ~85% accurate. When analyzing, look at *surrounding context* to disambiguate. Better yet: cross-reference with code/visual content from the frames pipeline.
- **`language='id'` works for Indonesian-English code-switched content** (the lingua franca of Indo dev tutorials). Don't use auto-detect; it's slower and often wrong on mixed code-switching.
- **For very long videos (>60 min), split into TWO background processes** on separate model instances to use multiple CPU cores. The default `int8` compute type uses ~1 core per model.

### Combining audio + frames + source code

The killer combo for "boss shares a dev tutorial video" pattern:

1. Run audio transcription pipeline above
2. Run frames pipeline at 1/60s (1 frame per minute) for visual reference — don't need dense frames, just visual anchors
3. **Search for the project mentioned in the video** — most dev tutorials reference a public repo. Clone it and read the source directly. Source code is the ground truth; transcript and frames are just context.
4. Cross-reference: if the audio says "user-config.json" and the frame at minute 8 shows a code editor, go read `user-config.json` in the cloned repo.

This 3-pronged approach (audio + visual + source) compresses a 32-min tutorial into actionable insights in ~5 minutes of analysis.

## Pitfalls

- **Don't trust `bird read` for video tweets.** It gives you metadata, not content. If the tweet body is "Changelog below:" with a video, plan to extract frames.
- **Low-contrast dark theme.** Nous Research (and many AI/tech accounts) ship changelog videos in dark theme with low-contrast text. Vision models frequently report "text is not legible" when they actually CAN read it with effort. Push for exhaustive transcription — ask twice if needed.
- **Time budget.** A 2-min video → 50 frames → 50 vision calls. Run them in parallel batches of 4 (~12 turns) to keep the conversation moving.
- **Resolution selection.** 1440x1440 mp4 is overkill for text OCR but is the only source for small body text. 720x720 is usually enough.
- **Audio alternative.** If `whisper` or `whisper.cpp` is installed (`which whisper`), extract audio with `ffmpeg -i clip.mp4 -vn -acodec pcm_s16le audio.wav` and transcribe. For changelogs that are **mostly visual** (text-on-screen), frame extraction is faster and more reliable than speech-to-text. For long-form speech-heavy tutorials, use the **Audio Pipeline** section above (chunked `tiny` faster-whisper on CPU).

## Verified recipe: Hermes Agent v0.16.0 changelog video

Source: https://x.com/NousResearch/status/2063075092859637888
- 2:07 min, 127 raw frames
- Sampled at 1/2.5s → 51 key frames
- 4-frames-per-batch vision analysis
- Recovered 10+ slides covering: desktop app, web dashboard, remote gateway, skill changes, new models, onboarding flow, /undo control

## Verified recipe: 32-min Indonesian DLMM agent tutorial

Source: https://x.com/0xyunss/status/2063802287806693459
- 32:10 min, 1080p @ 30fps, 237MB mp4
- Speech: Indonesian-English code-switched, ~85% accuracy with `tiny` model
- Pipeline: download 1080p mp4 → extract 15MB mp3 → chunk 17× 2min → transcribe sequentially (background) → sparse frames at 1/60s (32 frames)
- Cross-referenced transcript with cloned upstream repo (`github.com/yunus-0x/meridian`, branch `experimental`) — read config.js, agent.js, screening.js, pool-memory.js directly
- Result: 12 critical missing features identified (trailing TP, 3-tier cooldown, Darwinian signal weighting, HiveMind, etc.), full comparison with user's own `/root/meridian/` config
- Total analysis time: ~5 min after transcript + clone completed
