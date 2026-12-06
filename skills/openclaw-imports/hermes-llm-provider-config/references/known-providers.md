# Hermes Known LLM Providers

From `hermes doctor` output, the full list of provider ids that
Hermes accepts in `model.provider` without being flagged as
"unrecognised". Anything else gets the runtime "Unknown provider"
error even if it's correctly set in `config.yaml`.

| Provider id              | Env var(s)                | Auth type         | Notes |
|--------------------------|---------------------------|-------------------|-------|
| `alibaba`                | `DASHSCOPE_API_KEY`       | API key           | DashScope (Qwen) |
| `alibaba-coding-plan`    | `DASHSCOPE_API_KEY`       | API key           | Plan variant |
| `anthropic`              | `ANTHROPIC_API_KEY`       | API key           | Direct Anthropic |
| `arcee`                  | (their env)               | API key           | |
| `auto`                   | n/a                       | Auto-detect       | Tries OpenRouter, then fallbacks |
| `azure-foundry`          | (their env)               | API key           | |
| `bedrock`                | AWS env                   | AWS creds         | |
| `copilot`                | `COPILOT_GITHUB_TOKEN`    | Token             | NOTE: gh auth token does NOT work for Copilot API — must use `hermes model` → Copilot OAuth |
| `copilot-acp`            | `COPILOT_CLI_PATH`        | External CLI      | ACP-based |
| `custom`                 | any                       | OpenAI-compatible | Generic OpenAI-compatible |
| `custom:minimax`         | any                       | OpenAI-compatible | Variant of custom — example of colon-namespace |
| `deepseek`               | `DEEPSEEK_API_KEY`        | API key           | |
| `gemini`                 | `GOOGLE_API_KEY` / `GEMINI_API_KEY` | API key   | |
| `gmi`                    | (their env)               | API key           | |
| `google-gemini-cli`      | (their env)               | OAuth             | |
| `huggingface`            | `HF_TOKEN`                | Token             | |
| `kilocode`               | `KILOCODE_API_KEY`        | API key           | |
| `kimi-coding`            | `KIMI_API_KEY`            | API key           | |
| `kimi-coding-cn`         | (CN env)                  | API key           | |
| `lmstudio`               | `LM_API_KEY`              | Local             | LM Studio at `http://localhost:1234/v1` |
| `minimax`                | `MINIMAX_API_KEY`         | API key           | MiniMax direct |
| `minimax-cn`             | `MINIMAX_CN_API_KEY`      | API key           | MiniMax CN |
| `minimax-oauth`          | OAuth                     | OAuth             | `hermes auth add minimax-oauth` |
| `nous`                   | OAuth                     | OAuth             | Nous Portal — `hermes auth` |
| `novita` / `novita-ai` / `novitaai` | (their env)   | API key           | Multiple aliases |
| `nvidia`                 | (their env)               | API key           | |
| `ollama-cloud`           | (their env)               | API key           | Ollama hosted |
| `openai-api`             | `OPENAI_API_KEY`          | API key           | |
| `openai-codex`           | OAuth                     | OAuth             | `hermes auth add openai-codex` |
| `opencode-go`            | `OPENCODE_GO_API_KEY`     | API key           | |
| `opencode-zen`           | `OPENCODE_ZEN_API_KEY`    | API key           | |
| `openrouter`             | `OPENROUTER_API_KEY`      | API key           | **Use this + base_url override for arbitrary OpenAI-compatible aggregators** |
| `qwen-oauth`             | OAuth                     | OAuth             | `hermes auth add qwen-oauth` |
| `stepfun`                | (their env)               | API key           | |
| `tencent-tokenhub`       | (their env)               | API key           | |
| `xai`                    | `XAI_API_KEY`             | API key           | xAI / Grok direct |
| `xai-oauth`              | OAuth                     | OAuth             | SuperGrok / Premium+ |
| `xiaomi`                 | `XIAOMI_API_KEY`          | API key           | |
| `zai`                    | `GLM_API_KEY` / `ZAI_API_KEY` | API key        | Z.AI / GLM |

## Adding a new provider not in this list

**Don't.** The agent is hardcoded to reject unknown provider ids at
runtime. Three options:

1. **Use `custom` or `custom:<name>` as the provider** — the `custom`
   id is explicitly in the list. Combine with base_url override and
   env var name. Note: `custom:minimax` is in the list, so the
   `custom:<name>` colon-namespacing pattern works.
2. **Alias to an existing OpenAI-compatible provider** — set
   `model.provider` to `openrouter` and override `model.base_url`.
   Put the key in the `OPENROUTER_API_KEY` env slot. The transport
   (`chat_completions`) is the same. Discovered working pattern.
3. **File an issue against Hermes** to add a new provider id to the
   known list.

Pattern (2) is the pragmatic one. Tested with TokenRouter on
2026-06-11.

## Sources

List verified against `hermes doctor` output on 2026-06-11. Will
drift as the bundled `hermes-agent` skill updates. Re-run `hermes
doctor` to refresh.
