# OpenRouter Model Routing Investigation

**Date:** 2026-06-09
**Issue:** Logs show `MiniMax-M3` when `LLM_MODEL=minimax/minimax-m2.5` in .env

## Investigation Log

```
Logs showed:
- Using model: MiniMax-M3
- apiKey prefix: sk-or-v1-9 (confirmed OpenRouter)
- LLM_MODEL env: minimax/minimax-m2.5 (what we set)
- DEFAULT_MODEL: minimax/minimax-m2.5
```

## Findings

1. **API Key:** Confirmed using OpenRouter (`sk-or-v1-...` prefix)
2. **Config:** `.env` has `LLM_MODEL=minimax/minimax-m2.5` and `LLM_BASE_URL=https://openrouter.ai/api/v1`
3. **agent.js:** Correctly reads from env, passes model to OpenAI client
4. **OpenRouter behavior:** Server-side routing of model aliases

## Conclusion

OpenRouter routes `minimax/minimax-m2.5` to MiniMax-M3 internally. The request is correctly sent to OpenRouter, but their infrastructure executes with M3 and returns M3 in the response (which agent.js logs as `activeModel`).

## Boss's Decision (2026-06-09)

Keep using M2.5 via OpenRouter. TokenPlan shows 100% usage so billing likely correct. The log display is cosmetic.

## Alternative Models (if needed later)

- `qwen/qwen-2.5-72b-instruct` - non-aliased, clear pricing
- `anthropic/claude-3-haiku` - cheap, reliable
- `deepseek/deepseek-chat` - cost-effective

## Verification Commands

```bash
# Check current logs
pm2 logs meridian --lines 20 | grep "Using model"

# Verify .env
grep LLM_ /root/meridian/.env

# Check if fallback still exists (should return nothing)
grep -n FALLBACK /root/meridian/agent.js
```

## Related Files

- `/root/meridian/agent.js` - LLM client initialization
- `/root/meridian/.env` - Provider configuration
- `/root/meridian/config.js` - Model settings
