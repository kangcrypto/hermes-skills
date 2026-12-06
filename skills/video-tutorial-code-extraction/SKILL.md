---
name: video-tutorial-code-extraction
description: Download a coding tutorial video (X/YouTube/Loom), transcribe it locally, and extract actionable code/config deltas. Triggered by Boss asking to "jelasin ini" or "kasih insight" about a coding video link, or any URL to a tutorial that needs to be converted into concrete changes to a local project.
---

# Video Tutorial → Code Extraction

## When to use
Boss drops a link to a coding tutorial and asks to:
- "jelasin ini", "extract insight", "pelajari", "kasih tau isinya"
- Convert a tutorial's content into concrete changes to a local project
- Compare what's shown in a video vs what's in the local repo
- "Bikin versi kit dari tutorial ini"

Works for any video on a coding topic (X, YouTube, Loom, raw .mp4 URL).

## Workflow (5 phases)

### Phase 1: Resolve the video URL
- If X/Twitter URL, look up the embedded video URL via curl (HTML scrape)
- Resolve `t.co` shortlinks via `curl -I` (Location header)
- For X videos specifically, grep `video.twimg.com/amplify_video/*.mp4` from the status page HTML
- For YouTube/Loom, just visit the page or use yt-dlp for download
- Pick the **highest resolution variant available** (typically 1080p) — needed for legible frames later

```bash
curl -sL "https://x.com/<user>/status/<id>" \
  -A "Mozilla/5.0..." | grep -oE 'https://video\.twimg\.com/[^"]+\.mp4' | head -5
```

### Phase 2: Download + extract assets
- Download with curl (NOT yt-dlp for X — yt-dlp has Cloudflare issues on X)
- Extract audio (mp3, 16kHz mono is enough for Whisper)
- Extract frames at 1/N fps (1/60s for short videos, 1/120s for long ones)
- Keep all artifacts on disk for re-analysis

```bash
ffmpeg -i video.mp4 -vn -acodec libmp3lame -ar 16000 -ac 1 -b:a 64k audio.mp3
ffmpeg -i video.mp4 -vf "fps=1/60" -q:v 4 frames/frame_%04d.jpg
```

### Phase 3: Transcribe (chunked Whisper)
**Whisper is slow on CPU** — 32-min video at "small" model = 4-5 hours. Strategy:
1. Chunk audio into 2-min segments with ffmpeg
2. Use `faster-whisper` with `tiny` model + `int8` compute (4x faster, slightly less accurate)
3. Run chunks sequentially OR in parallel batches of 3-6
4. Stitch timestamps using chunk offset

Install: `uv venv .venv && source .venv/bin/activate && uv pip install faster-whisper`

Run multiple batches in parallel as background processes. Check progress with `process(action='poll')` and `process(action='wait')`.

**Pattern (batched parallel transcription):**
```python
# transcribe_chunk.py <chunk_file> <offset_seconds>
from faster_whisper import WhisperModel
import sys, json
model = WhisperModel('tiny', device='cpu', compute_type='int8')
seg, info = model.transcribe(sys.argv[1], language='id', beam_size=1, vad_filter=True)
results = []
for s in seg:
    abs_start = s.start + float(sys.argv[2])
    abs_end = s.end + float(sys.argv[2])
    print(f'[{abs_start:7.2f} -> {abs_end:7.2f}] {s.text}', flush=True)
    results.append({'start': abs_start, 'end': abs_end, 'text': s.text})
with open(sys.argv[1].replace('.mp3', '.json'), 'w') as f:
    json.dump(results, f, indent=2)
```

```bash
# Run in 3 batches in parallel (terminal background=true)
for i in 000 001 002 003 004 005; do
  offset=$((10#$i * 120))
  python transcribe_chunk.py chunks/chunk_${i}.mp3 $offset
done
```

### Phase 4: Find the upstream source (if applicable)
- For tutorial videos that reference a GitHub repo, **clone it** to compare with the local project
- Look at config.js, agent.js, screening.js (or equivalents) — most of the actionable deltas live in config defaults
- Use git to checkout specific branches (`git checkout experimental`)
- Cross-reference transcript mentions ("agent ini support X") with actual code

### Phase 5: Synthesize actionable deltas
Output a comparison report with three sections:
1. **What's already in our project** (we're up-to-date on this)
2. **What we can port from upstream** (concrete config/code deltas)
3. **Priority ordering** (what's most impactful first)

For each "we can port" item, give:
- File path to modify
- Exact field name + default value
- Why it matters
- Estimated effort to port

## Pitfalls

### X.com video scraping returns multiple resolutions
Pick the highest. The pattern is `https://video.twimg.com/amplify_video/<id>/vid/avc1/<W>x<H>/<hash>.mp4`. Grep all and pick the last (1080p) or 4th (720p).

### Box-drawing characters in .env files
UTF-8 multi-byte chars (─ │ etc.) display weird in plain `cat` output. Use `wc -l` and `awk` to verify file structure, not visual inspection.

### Whisper may produce nonsense mid-video
- Disable `beam_size=1` for slight quality boost
- Watch for hallucinated silence segments
- Cross-reference transcript with frames if anything seems off

### Don't try to watch the video
- Audio transcription is faster than video comprehension
- 32-min video → 5-10 min to read transcript vs 32 min to watch
- Frames are for verifying UI/code shown, not for following the narrative

### `bun set +m` (job control) is needed for parallel background batches
Without it, background process groups can interfere. Use `source .venv/bin/activate` followed by nohup-style batching.

## Support Files
- `references/x-video-scraping.md` — curl-based X.com video URL extraction (no API/auth needed)
- `scripts/transcribe-all.sh` — full pipeline: chunk audio + 3 parallel Whisper batches + stitch final transcript

## Verification
After transcription, check:
- All chunks have a `.json` file
- Total duration covered ≈ original audio duration
- Total chars > 1000 (sanity check it's not empty garbage)
- Spot-check 2-3 random transcript segments against frames

After code extraction, check:
- Every "we can port" item has a concrete file path + field name
- Priority ranking is explicit (P1/P2/P3)
- Estimated effort is in minutes/hours, not vague
