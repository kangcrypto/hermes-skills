---
name: local-voice-chatbot
description: "Build and run a fully-local voice chatbot (STT + LLM + TTS) on consumer hardware (Mac Mini, Windows/Linux PC, Apple Silicon, NVIDIA GPU, or even 8GB laptops). Covers the full pipeline: choosing the LLM/STT/TTS trio for a target language (English/Japanese/Indonesian/etc.), installing Ollama or llama.cpp, picking GUI apps (Open-LLM-VTuber, GPT-SoVITS, etc.), wiring them up, and debugging the common first-run pitfalls. Use when Boss wants a private, offline, zero-recurring-cost conversational AI that talks — e.g. language learning partner, voice assistant, character chat, content creation voice-over. Triggers: 'voice chatbot lokal', 'ngobrol pake suara', 'belajar bahasa Jepang pake AI', 'local voice assistant', 'TTS + LLM offline', 'STT realtime', 'Mac Mini Ollama', 'bikin temen ngobrol AI'."
version: 1.0.0
---

# Local Voice Chatbot — Full Pipeline Guide

Build a fully-local voice chatbot on consumer hardware. No cloud, no API keys, no per-character pricing. The pipeline is always the same shape:

```
🎤 Mic input
   ↓
[STT] speech → text          ← Whisper / faster-whisper / kotoba-whisper
   ↓
[LLM] text → reply text      ← Ollama (Qwen, Llama, Sarashina) or llama.cpp
   ↓
[TTS] reply text → speech    ← edge_tts (in VTuber) | Supertonic / Style-Bert-VITS2 / GPT-SoVITS (standalone)
   ↓
🔊 Speaker output
```

## When to use this skill

- Boss says "ngobrol pake suara", "belajar bahasa [X] pake AI", "voice assistant lokal", "mau temen ngobrol AI", "TTS offline", etc.
- Boss's hardware: anything from 8GB RAM laptop to Mac Mini M5 / RTX 4060 / 32GB
- Target outcome: real-time voice conversation, <5s latency, in a specific language
- Privacy/no-cloud is a stated or implied preference (Boss's MEMORY.md locks "1 model only, no API churn" + cost-conscious)

## Core decision tree

### Step 1: Choose the LLM

| Hardware | Recommended LLM | Why |
|---|---|---|
| Mac Mini M5 (16GB) | Qwen 2.5 7B or 14B (Q4) | Apple Silicon metal, sweet spot |
| RTX 4060 8GB + 32GB RAM | Qwen 2.5 7B (GPU) + Whisper medium | Fits comfortably |
| RTX 3060 12GB+ | Qwen 2.5 14B (Q4) | More headroom |
| 8GB laptop, no GPU | Qwen 2.5 3B (Q4) or Llama 3.2 3B | CPU only |
| Apple Silicon 8GB | Qwen 2.5 3B | Unified memory shared with OS |

For **Japanese** specifically:
- Qwen 2.5 7B/14B — good Japanese, multilingual native
- `llm-jp/llm-jp-3-13b-instruct` — Japanese-native, excellent
- `augmxnt/shisa-v1-llama3-8b-v1` — Japanese fine-tune of Llama 3

For **Indonesian**:
- Qwen 2.5 (strong Bahasa Indonesia)
- SeaLLM v3 (purpose-built SEA languages)

### Step 2: Choose the STT

| Model | Best for | VRAM |
|---|---|---|
| `faster-whisper` large-v3 | English, multilingual | ~3GB |
| `kotoba-tech/kotoba-whisper-v2.2` | **Japanese** specifically | ~1.5GB |
| `faster-whisper` medium | 8GB GPU users | ~1.5GB |
| `faster-whisper` small | 8GB RAM only | ~750MB |
| `whisper-large-v3-turbo` | Speed-critical | ~1.5GB |

Always set `device: cuda` (NVIDIA) or `device: mps` (Apple Silicon) — CPU STT is 5-10x slower.

### Step 3: Choose the TTS

| Model | Best for | License | Use in Open-LLM-VTuber? |
|---|---|---|---|
| **edge_tts** | Free, online-first, 100+ voices, Japanese (Nanami/Keita/Mayu/Naoki) | MIT | ✅ Default choice |
| **Supertonic 3** | Multilingual on-device, 167x real-time, MIT | MIT | ❌ **Not in VTuber TTS list** — use standalone |
| **Style-Bert-VITS2** | Japanese emotional voices, native JP | Apache 2.0 | ❌ Not in VTuber TTS list — use standalone |
| **GPT-SoVITS** | 1-min voice cloning (any language) | MIT | ✅ Supported |
| **Piper** | Lightweight, 30+ languages | MIT | ✅ Supported |
| **Coqui TTS** | Mature, many voices | MPL 2.0 | ✅ Supported |
| **sherpa_onnx_tts** | Fully offline, no cloud | Apache 2.0 | ✅ Supported |
| **Cosyvoice** | Chinese-first, emotional | Apache 2.0 | ✅ Supported |

**For Japanese in Open-LLM-VTuber**: use `edge_tts` with `ja-JP-NanamiNeural` (female friendly) or `ja-JP-KeitaNeural` (male). Quality is excellent, free, and TTS-friendly.

**For Japanese in a standalone Python script** (not VTuber): Supertonic 3 is genuinely great — 66M params, 31 languages, on-device. See `references/supertonic-standalone-usage.md` for usage.

### Step 4: Choose the GUI / orchestration

| App | Platform | What it does |
|---|---|---|
| **Open-LLM-VTuber** | Win/Mac/Linux | Real-time voice chat + Live2D avatar + voice interrupt |
| **GPT-SoVITS** | Win (primary) | TTS only, but best-in-class voice cloning |
| **Realtime-voice-chatbot** | Mac/Linux | Minimal voice chat, easy setup |
| **kira** | Linux/Mac | TTS+LLM voice assistant |
| **DIY Python script** | Any | Full control, ~100 lines with faster-whisper + Ollama + TTS |

For Boss's "ngobrol kayak temen" use case → **Open-LLM-VTuber** is the default.

## Standard install procedure (Windows 11, NVIDIA GPU)

This is the exact path walked through in the seed session. Same shape on Mac (substitute `brew` for `choco`/`winget`).

```powershell
# 1. Install Ollama
winget install Ollama.Ollama
# Or download: https://ollama.com/download/windows

# 2. Pull LLM
ollama pull qwen2.5:7b

# 3. Verify
ollama run qwen2.5:7b "こんにちは！"
# Type /bye to exit

# 4. Install Git + Python 3.12 (NOT 3.13+, NOT 3.14 — see Pitfall #7)
winget install Git.Git
winget install Python.Python.3.12
# (Centang "Add to PATH" saat install)

# 5. Clone + setup VTuber
cd C:\Users\desai\Documents
git clone https://github.com/Open-LLM-VTuber/Open-LLM-VTuber.git
cd Open-LLM-VTuber
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt

# 6. Pre-install hidden modules (see Pitfall #1)
pip install tomli tomli-w pyyaml ruamel.yaml chardet faster-whisper silero-vad pydantic fastapi uvicorn websockets soundfile sounddevice av rich loguru

# 7. Set HF symlink workaround (see Pitfall #8)
$env:HF_HUB_DISABLE_SYMLINKS_WARNING = "1"

# 8. Edit conf.yaml — use the validated template at references/conf-yaml-template.md
# (DO NOT hand-write — pydantic will reject on missing required fields, see Pitfall #9)

# 9. Run
python run_server.py
# Open http://localhost:12393
```

On Mac, swap `cd C:\Users\desai\Documents` for `cd ~/Documents`, `.\venv\Scripts\activate` for `source venv/bin/activate`, and `notepad` for `open -e` (or just `code`).

## Pitfalls (durable, encode these!)

### Pitfall #1: `requirements.txt` is incomplete — modules get skipped
Open-LLM-VTuber's `requirements.txt` doesn't list `tomli`, `ruamel.yaml`, `chardet`, `silero-vad`, etc. First run will throw `ModuleNotFoundError` 3-6 times. **Pre-install the curated batch** in step 6 above to avoid round-trips.

**Nuclear fallback** if hidden errors keep appearing:
```powershell
pip install --upgrade --force-reinstall -r requirements.txt
```

### Pitfall #2: venv path trap — running from inside `venv\Scripts\`
After `.\venv\Scripts\activate`, the PowerShell prompt shows `(venv) PS C:\Project\venv\Scripts>`. If you run `python run_server.py` from HERE, Python looks for the file inside `venv\Scripts\` and fails with `can't open file ... No such file or directory`.

**Fix**: Always `cd` back to the project root before running. Activate venv + cd project root are TWO separate steps.

### Pitfall #3: `ollama serve` port bind error
Error: `listen tcp 127.0.0.1:11434: bind: Only one usage of each socket address...`

**Meaning**: Ollama is already running (auto-starts on Windows boot). The `ollama serve` command is unnecessary.

**Fix**: Skip it. Verify with `ollama list`. If you really need to restart: quit Ollama from system tray, then `ollama serve` again.

### Pitfall #4: Whisper `large-v3` OOMs on 8GB VRAM
On RTX 4060 8GB, `large-v3` (~3GB) + 7B LLM + TTS = ~7.5GB used → leaves <0.5GB headroom → CUDA OOMs randomly.

**Fix**: Use `medium` (~1.5GB) — Japan accuracy drops 90→95% range, still excellent. Or `large-v3-turbo` (~1.5GB, faster than large-v3 with same accuracy).

### Pitfall #5: `conf.yaml` defaults are English-only
Open-LLM-VTuber's default `conf.yaml` has English TTS/STT. Must explicitly set `language: ja` (or `id`, etc.) in both stt and tts sections. Forgetting this = Japanese input gets transcribed as garbled romaji or English.

### Pitfall #6: First Whisper run downloads the model silently
Running `WhisperModel('large-v3')` the first time silently downloads ~3GB. It looks like the process is hung. It's not — wait 5-10 min on first run.

### Pitfall #7: ⚠️ Python 3.13+ / 3.14 BREAKS Open-LLM-VTuber — pin to 3.12
The pinned dependency `onnxruntime==1.23.2` requires `Python >=3.7,<3.11`. The newer pre-releases (1.24-1.25) cap at `<3.13`. **No version of onnxruntime on PyPI supports Python 3.14 as of mid-2026.**

**Symptoms**: `ERROR: Could not find a version that satisfies the requirement onnxruntime==1.23.2` during `pip install -r requirements.txt`.

**Fix**: Install **Python 3.12** (latest stable that all ML libs support). NOT 3.11 (older, less performant), NOT 3.13/3.14 (too new, breaks ML stack).

Use `winget install Python.Python.3.12` then recreate the venv:
```powershell
deactivate
Remove-Item -Recurse -Force venv
py -3.12 -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

### Pitfall #8: ⚠️ Windows HF symlink privilege error on first Whisper download
Error: `[WinError 1314] A required privilege is not held by the client: '...\\blobs\\xxx' -> 'C:\\...\\models\\whisper\\...\\snapshots\\...\\tokenizer.json'`

HuggingFace Hub wants to use symlinks (efficient storage), but Windows blocks them for non-Admin / non-Developer-Mode users.

**Three fixes** (any one works):
1. **Best (permanent)**: Settings → Privacy & security → For developers → toggle **Developer Mode** ON. Restart terminal.
2. **Quick (session-only)**: `pip install huggingface_hub[hf_transfer]` then set `$env:HF_HUB_DISABLE_SYMLINKS_WARNING = "1"` before `python run_server.py`.
3. **Last resort**: Run PowerShell as Administrator.

If still fails: switch to `model_path: 'medium'` in conf.yaml (smaller download, less symlink pressure).

### Pitfall #9: ⚠️ pydantic config validation — field-by-field missing errors
Open-LLM-VTuber uses pydantic for strict config validation. The error message is truncated and only shows ONE missing field at a time. Common offenders:
- `character_config` field (avatar, character_name, persona_prompt, etc.)
- `translator_config.translate_provider` (must exist even if `translate_audio: false`)
- `live2d_model_name` (must match a model in `assets/avatars/`)
- `asr_config.faster_whisper.*` (model_path, language, device, compute_type all required)

**Don't hand-write the config from scratch.** Copy `config_templates/conf.default.yaml` then edit, OR use the validated template in `references/conf-yaml-template.md`. Each pydantic failure = one round-trip of `notepad conf.yaml` → `python run_server.py`. Budget 3-5 iterations.

### Pitfall #10: ⚠️ Supertonic TTS is NOT supported by Open-LLM-VTuber
The 2025-2026 Supertonic hype on X/Twitter ("Supertonic killed ElevenLabs") is real for direct usage, but **Open-LLM-VTuber's TTS provider list does not include Supertonic** as of v1.2.1.

Supported TTS providers in VTuber v1.2.1:
- `edge_tts` ← **use this for Japanese** (`ja-JP-NanamiNeural` female, `ja-JP-KeitaNeural` male)
- `pyttsx3_tts`, `azure_tts`, `bark_tts`, `cosyvoice_tts`, `melo_tts`, `piper_tts`, `coqui_tts`
- `fish_api_tts`, `x_tts`, `gpt_sovits_tts`, `sherpa_onnx_tts`
- `siliconflow_tts`, `spark_tts`, `openai_tts`, `cartesia_tts`

**Fix**: For VTuber, use `edge_tts` with Japanese voice. Quality is excellent and it's free. Reserve Supertonic for standalone Python scripts or other frontends.

For standalone Python voice bots that DO support Supertonic: see `references/supertonic-standalone-usage.md`.

### Pitfall #11: ⚠️ Persona prompt must match user's actual proficiency
A "temen ngobrol" persona at native level is useless for a beginner. Boss Adam is at Minna no Nihongo Chapter 3 (knows ~50 vocab, hiragana mostly, **0 kanji**). The default personas in conf.yaml are adult-level.

**Fix**: Use a beginner-tuned persona prompt. See `references/persona-prompts-japanese-tutor.md` for the proven Botan-sensei prompt (hiragana-only output, vocabulary limited to chapters 1-3, romaji + Indonesian translation alongside Japanese).

Key rules to embed in any beginner-LL persona:
- Hiragana only (or a tiny allowlist of ~12 kanji)
- Add spaces between words
- Max 1-3 sentences per reply
- Always include romaji + native-language translation
- End with a simple yes/no question
- Correct mistakes gently in the L1 language

### Pitfall #12: ⚠️ Don't claim tools "killed" paid competitors
The Supertonic-vs-ElevenLabs framing in the X tweet is marketing. Supertonic is impressive (on-device, free, 167x real-time) but ElevenLabs still wins on:
- Voice cloning quality
- Emotional nuance / SSML
- Enterprise SLA / support
- 100+ curated pro voices

Default position: it's a **free privacy-first alternative**, not a replacement. Set this expectation when Boss asks.

## Verification checklist

After install, before declaring success, verify each component independently:

```powershell
# Ollama
ollama list                    # should show qwen2.5:7b
ollama run qwen2.5:7b "test"   # quick chat

# Whisper (Japanese STT, GPU)
python -c "from faster_whisper import WhisperModel; m = WhisperModel('large-v3-turbo', device='cuda', compute_type='float16'); print('Whisper OK')"

# edge_tts (used by VTuber, not Supertonic)
python -c "import edge_tts; print(list(edge_tts.list_voices())[:3])"

# Full stack
python run_server.py           # should print "Uvicorn running on http://0.0.0.0:12393"
```

If all 4 pass → open browser, click mic, talk.

For Supertonic verification (only needed if using standalone Python, not VTuber):
```python
from supertonic import TTS
t = TTS()
t.synthesize("こんにちは", language="ja", output="t.wav")
```

## Performance expectations (RTX 4060 8GB + 32GB RAM)

- LLM Qwen 7B: ~40-50 tok/s
- LLM Qwen 14B: ~25-30 tok/s
- Whisper medium STT: 1-2s for 5s audio
- Supertonic TTS: real-time, no perceptible delay
- End-to-end: 3-5s from "stop talking" to "AI finishes first sentence"

## What to save to memory vs this skill

- **Memory**: Boss's LLM model policy (already there: "1 model only, no fallback"), cost-conscious bias
- **This skill**: The full pipeline procedure, pitfalls, hardware matrix, install commands
- **Session-specific detail** (which model picked, specific repo, error transcripts) goes in `references/session-notes-<date>.md`

## Reference files in this skill

- `references/conf-yaml-template.md` — validated `conf.yaml` for Open-LLM-VTuber v1.2.1 (Japanese tutor setup). Use this instead of hand-writing config from scratch — pydantic validation will reject missing required fields.
- `references/persona-prompts-japanese-tutor.md` — library of `persona_prompt` blocks tuned for language learning at different levels (Botan-sensei A1, Yuki-chan B1, Pak Budi Indonesian, Sarah English A1). Includes the 10 design principles that make a tutor persona work in practice.
- `references/supertonic-standalone-usage.md` — how to use Supertonic TTS in a standalone Python script (NOT inside VTuber, which doesn't support it).

## Cross-skill references

- `mlops/whisper` — deeper STT model selection, fine-tuning
- `mlops/llama-cpp` — alternative LLM runtime if Ollama insufficient
- `mlops/serving-llms-vllm` — production-grade serving (overkill for single-user)
- `openclaw-imports/hermes-llm-provider-config` — different concern: configures LLM **for Hermes itself**, not for user apps

## Related

Boss has expressed two strong relevant preferences:
1. **Local > cloud** ("boros API" complaint, MEMORY.md locks 1-model-no-fallback)
2. **Cost-conscious** (LLM policy: "cuma 1 aja jangan ganti ganti biar hemat")

When in doubt, default to local, free, open-source, no-credential options. Only suggest cloud APIs if Boss explicitly says "mau pake API".
