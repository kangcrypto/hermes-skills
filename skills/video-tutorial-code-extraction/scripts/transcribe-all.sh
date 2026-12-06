#!/bin/bash
# Run chunked Whisper transcription in 3 parallel batches.
# Usage: ./transcribe-all.sh <audio.mp3>
# Output: chunks/chunk_*.json, each with [{start, end, text}] for that segment
set -e

AUDIO="$1"
if [ -z "$AUDIO" ]; then
  echo "Usage: $0 <audio.mp3>"
  exit 1
fi

# 1. Chunk audio into 2-min segments
mkdir -p chunks
DURATION=$(ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 "$AUDIO")
echo "Audio duration: $DURATION seconds"

ffmpeg -i "$AUDIO" -f segment -segment_time 120 -acodec copy chunks/chunk_%03d.mp3 -y > /dev/null 2>&1
echo "Chunked into $(ls chunks/chunk_*.mp3 | wc -l) segments"

# 2. Setup venv with faster-whisper
if [ ! -d .venv ]; then
  echo "Creating venv..."
  uv venv .venv --python 3.12 > /dev/null
  source .venv/bin/activate
  uv pip install faster-whisper > /dev/null
else
  source .venv/bin/activate
fi

# 3. Transcribe script (writes to chunks.log)
cat > transcribe_chunk.py << 'PYEOF'
import sys, json
from faster_whisper import WhisperModel
model = WhisperModel('tiny', device='cpu', compute_type='int8')
seg, info = model.transcribe(sys.argv[1], language='id', beam_size=1, vad_filter=True)
results = []
for s in seg:
    abs_s = s.start + float(sys.argv[2])
    abs_e = s.end + float(sys.argv[2])
    print(f'[{abs_s:7.2f} -> {abs_e:7.2f}] {s.text}', flush=True)
    results.append({'start': abs_s, 'end': abs_e, 'text': s.text})
with open(sys.argv[1].replace('.mp3', '.json'), 'w') as f:
    json.dump(results, f, indent=2)
PYEOF

# 4. Run in 3 parallel batches (each is a sequential loop)
CHUNKS=$(ls chunks/chunk_*.mp3 | sort)
TOTAL=$(echo "$CHUNKS" | wc -l)
BATCH_SIZE=$((TOTAL / 3 + 1))

# Split into 3 batches
B1=$(echo "$CHUNKS" | head -n $BATCH_SIZE)
B2=$(echo "$CHUNKS" | head -n $((BATCH_SIZE * 2)) | tail -n $BATCH_SIZE)
B3=$(echo "$CHUNKS" | tail -n +$((BATCH_SIZE * 2 + 1)))

transcribe_batch() {
  for f in $1; do
    name=$(basename "$f" .mp3)
    num=${name#chunk_}
    offset=$((10#$num * 120))
    python transcribe_chunk.py "$f" $offset >> chunks.log 2>&1
  done
  echo "BATCH_DONE" >> chunks.log
}

# Run all 3 batches as background jobs
echo "Starting batch 1..."
transcribe_batch "$B1" &
PID1=$!
echo "Starting batch 2..."
transcribe_batch "$B2" &
PID2=$!
echo "Starting batch 3..."
transcribe_batch "$B3" &
PID3=$!

# Wait for all
wait $PID1 $PID2 $PID3
echo "All batches complete"

# 5. Stitch final transcript
python3 -c "
import json, glob
all_segs = []
for f in sorted(glob.glob('chunks/chunk_*.json')):
    try:
        data = json.load(open(f))
        if isinstance(data, list):
            all_segs.extend(data)
    except: pass
all_segs.sort(key=lambda x: x['start'])
with open('transcript_final.json', 'w') as f:
    json.dump(all_segs, f, indent=2)
with open('transcript_final.txt', 'w') as f:
    for s in all_segs:
        f.write(f'[{s[\"start\"]:7.2f} -> {s[\"end\"]:7.2f}] {s[\"text\"]}\n')
print(f'Stitched {len(all_segs)} segments, {sum(len(s[\"text\"]) for s in all_segs)} chars')
"
