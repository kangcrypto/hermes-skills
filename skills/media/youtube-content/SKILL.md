---
name: youtube-content
description: "Video transcripts to summaries, threads, blogs (YouTube first, X/Loom/.mp4 fallback)."
platforms: [linux, macos, windows]
---

# Video Content Tool

## When to use

Use when the user shares a video URL or video link — YouTube, X/Twitter, Loom, or a direct .mp4 — and wants the content extracted as a transcript, summary, thread, blog post, or insight report. Transforms transcripts into structured content (chapters, summaries, threads, blog posts).

**Source-aware pipeline:**
- YouTube → `youtube-transcript-api` (instant, no model download)
- X/Twitter / Loom / direct .mp4 / anything else → see `references/non-youtube-video-extraction.md` for the download + faster-whisper chunked pipeline

Trigger examples: "summarize this video", "extract insights from this tweet with a video", "transcribe this loom", "apa isi video ini".

Extract transcripts from YouTube videos and convert them into useful formats.

## Setup

```bash
pip install youtube-transcript-api
```

## Helper Script

`SKILL_DIR` is the directory containing this SKILL.md file. The script accepts any standard YouTube URL format, short links (youtu.be), shorts, embeds, live links, or a raw 11-character video ID.

```bash
# JSON output with metadata
python3 SKILL_DIR/scripts/fetch_transcript.py "https://youtube.com/watch?v=VIDEO_ID"

# Plain text (good for piping into further processing)
python3 SKILL_DIR/scripts/fetch_transcript.py "URL" --text-only

# With timestamps
python3 SKILL_DIR/scripts/fetch_transcript.py "URL" --timestamps

# Specific language with fallback chain
python3 SKILL_DIR/scripts/fetch_transcript.py "URL" --language tr,en
```

## Output Formats

After fetching the transcript, format it based on what the user asks for:

- **Chapters**: Group by topic shifts, output timestamped chapter list
- **Summary**: Concise 5-10 sentence overview of the entire video
- **Chapter summaries**: Chapters with a short paragraph summary for each
- **Thread**: Twitter/X thread format — numbered posts, each under 280 chars
- **Blog post**: Full article with title, sections, and key takeaways
- **Quotes**: Notable quotes with timestamps
- **Gap analysis** (tutorial / code-walkthrough videos): if the user has an existing project in the same domain, do a side-by-side diff — what the video covers vs. what they already have, then list missing features prioritized by impact. Pair each gap with the exact upstream file path and a short patch sketch. This is the right format when the video is a tutorial for something the user already builds (e.g. "another team open-sourced an agent like yours — here's what to port"). When picking the format: ask "is the user the audience, or are they the implementer of something the video is about?" — gap analysis answers the second case.

## Workflow

1. **Fetch** the transcript using the helper script with `--text-only --timestamps`.
2. **Validate**: confirm the output is non-empty and in the expected language. If empty, retry without `--language` to get any available transcript. If still empty, tell the user the video likely has transcripts disabled.
3. **Chunk if needed**: if the transcript exceeds ~50K characters, split into overlapping chunks (~40K with 2K overlap) and summarize each chunk before merging.
4. **Transform** into the requested output format. If the user did not specify a format, default to a summary.
5. **Verify**: re-read the transformed output to check for coherence, correct timestamps, and completeness before presenting.

## Error Handling

- **Transcript disabled**: tell the user; suggest they check if subtitles are available on the video page.
- **Private/unavailable video**: relay the error and ask the user to verify the URL.
- **No matching language**: retry without `--language` to fetch any available transcript, then note the actual language to the user.
- **Dependency missing**: run `pip install youtube-transcript-api` and retry.

## Non-YouTube sources

For X/Twitter videos, Loom, .mp4 links, or any non-YouTube source, see `references/non-youtube-video-extraction.md` for the full download → ffmpeg → faster-whisper → frames pipeline (including the `uv tool install` pitfall on this VPS — install into a venv instead).

**Disk hygiene for non-YouTube downloads:** X/Twitter videos at 1080p come in at ~200-250 MB, but you only need the audio + frames for the insight pipeline. Once `chunks/*.json` is filled, you can `trash video.mp4 audio.mp3` to reclaim ~250 MB. Keep the per-chunk JSON and the frames/ directory until the user is done with the insight.
