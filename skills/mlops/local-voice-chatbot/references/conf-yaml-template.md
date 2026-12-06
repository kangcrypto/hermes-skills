# Open-LLM-VTuber conf.yaml — Validated Template (v1.2.1)

This template is the **known-good configuration** that successfully passed pydantic validation in the seed session. Use it as a starting point and modify the persona, voice, and model fields — DO NOT hand-write the structure from scratch (pydantic strict-mode is brutal, see Pitfall #9).

Target stack: **Ollama (Qwen 2.5 7B) + faster-whisper (medium, JA) + edge_tts (Nanami, JA) + silero-vad**, Windows 11, RTX 4060 8GB.

## Full validated conf.yaml

```yaml
# ============================================
# Open-LLM-VTuber Config — Japanese Chat Bot
# Tested on v1.2.1, Windows 11, Python 3.12
# ============================================

system_config:
  conf_version: 'v1.2.1'
  host: '127.0.0.1'
  port: 12393
  config_alts_dir: 'characters'
  tool_prompts:
    live2d_expression_prompt: 'live2d_expression_prompt'
    think_tag_prompt: 'think_tag_prompt'
    group_conversation_prompt: 'group_conversation_prompt'
    mcp_prompt: 'mcp_prompt'
    proactive_speak_prompt: 'proactive_speak_prompt'

character_config:
  conf_name: 'botan_jp'
  conf_uid: 'botan_001'
  live2d_model_name: 'mao_pro'
  character_name: 'Botan'
  avatar: 'mao.png'
  human_name: 'You'

  persona_prompt: |
    [REPLACE WITH PERSONA — see references/persona-prompts-japanese-tutor.md
     for the beginner-tuned Botan-sensei prompt, or write your own.
     ALWAYS include the rules:
     - language restrictions (e.g. "hiragana only, no kanji")
     - vocabulary scope (e.g. "chapters 1-3 Minna")
     - response format (translation, romaji, vocabulary note)
     - error correction policy
     - max sentence length]

  agent_config:
    conversation_agent_choice: 'basic_memory_agent'
    agent_settings:
      basic_memory_agent:
        llm_provider: 'ollama_llm'
        faster_first_response: true
        segment_method: 'pysbd'
        use_mcpp: false        # disable MCP for local-only setup
        mcp_enabled_servers: []
    llm_configs:
      ollama_llm:
        base_url: 'http://localhost:11434/v1'
        model: 'qwen2.5:7b'    # or 'qwen2.5:14b' if 16GB+ VRAM
        temperature: 1.0
        keep_alive: -1         # keep model in VRAM forever
        unload_at_exit: false

  asr_config:
    asr_model: 'faster_whisper'
    faster_whisper:
      model_path: 'large-v3-turbo'   # or 'medium' if 8GB VRAM tight
      download_root: 'models/whisper'
      language: 'ja'                  # ← CRITICAL: 'ja' not 'jp' not 'japanese'
      device: 'cuda'                  # 'cuda' | 'cpu' | 'auto'
      compute_type: 'float16'         # 'float16' for GPU, 'int8' for CPU
      prompt: '日本語'                 # Whisper context hint, helps accuracy

  tts_config:
    tts_model: 'edge_tts'
    edge_tts:
      voice: 'ja-JP-NanamiNeural'     # female friendly
      # Alternatives:
      # 'ja-JP-KeitaNeural' (male calm)
      # 'ja-JP-MayuNeural' (female mature)
      # 'ja-JP-NaokiNeural' (male energetic)
      rate: '-20%'                     # SLOWER for learning (default is 0%)
      volume: '+0%'

  vad_config:
    vad_model: 'silero_vad'
    silero_vad:
      orig_sr: 16000
      target_sr: 16000
      prob_threshold: 0.4
      db_threshold: 60
      required_hits: 3
      required_misses: 24
      smoothing_window: 5

  tts_preprocessor_config:
    remove_special_char: true
    ignore_brackets: true
    ignore_parentheses: true
    ignore_asterisks: true
    ignore_angle_brackets: true
    translator_config:
      translate_provider: 'deeplx'    # ← REQUIRED even if translate_audio: false
      translate_audio: false          # set true only if DeeplX deployed locally
```

## How to apply

```powershell
# Backup the default
cd C:\Open-LLM-VTuber
Copy-Item conf.yaml conf.yaml.original

# Open in notepad, paste above, then edit persona_prompt
notepad conf.yaml
```

## What can go wrong on first try (and how to fix)

| Error | Fix |
|---|---|
| `Field required: character_config` | You overwrote the whole file. Make sure `character_config:` top-level key exists. |
| `Field required: translator_config.translate_provider` | Add `translate_provider: 'deeplx'` line, even if you don't use translation. |
| `Field required: asr_config.faster_whisper.compute_type` | Add `compute_type: 'float16'` (GPU) or `int8` (CPU). |
| `No module named 'silero_vad'` | `pip install silero-vad` |
| `No module named 'faster_whisper'` | `pip install faster-whisper` |
| `No module named 'chardet'` | `pip install chardet` |
| `No module named 'tomli'` | `pip install tomli` |
| `No module named 'ruamel.yaml'` | `pip install ruamel.yaml` |
| `live2d model not found: mao_pro` | Check `assets/avatars/mao_pro/runtime/mao_pro.model3.json` exists. Use `Get-ChildItem -Recurse -Filter *.model3.json` to find available models, then update `live2d_model_name`. |
| `Model 'qwen2.5:7b' not found` | Run `ollama pull qwen2.5:7b` in a separate terminal. |

## Switching LLM provider

To swap Ollama for OpenAI-compatible API (LM Studio, OpenRouter, etc.):
```yaml
    llm_configs:
      openai_compatible_llm:
        base_url: 'http://localhost:1234/v1'  # LM Studio default
        model: 'qwen2.5:7b'
        llm_api_key: 'not-needed'
        temperature: 1.0
```

## Switching TTS to English / Indonesian

```yaml
  tts_config:
    tts_model: 'edge_tts'
    edge_tts:
      voice: 'en-US-AvaMultilingualNeural'   # English
      # voice: 'id-ID-ArdiNeural'              # Indonesian (limited voices)
```

To list all edge-tts voices: `edge-tts --list-voices`.
