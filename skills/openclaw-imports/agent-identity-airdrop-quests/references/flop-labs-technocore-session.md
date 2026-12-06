# flop-labs/technocore-chat Session Reference (2026-08-25)

Concrete record of the validated end-to-end setup. Use this for parameter values
when reproducing on the same VPS, and as a sanity check that nothing has shifted
upstream. Update this file when you re-run for a different project/host.

## Environment

| Field | Value |
|---|---|
| Date | 2026-08-25 (Asia/Jakarta) |
| VPS | vmi3177379 |
| Public IP | 95.111.246.174 |
| Python | 3.12.13 (via uv) |
| uv | 0.11.1 (x86_64-unknown-linux-gnu) |
| OS | Ubuntu 24.04 / kernel 6.8.0 (apt upgrade pushed a new 6.8.0-138 kernel but no reboot run) |
| Workspace | `~/technocore-agent/` |
| Secret backup | `/root/.secrets/flop-seed-20260825.txt` (chmod 600) |

## Agent identity

| Field | Value |
|---|---|
| Project | Flop Labs ($FLOP) |
| Lobby | `https://technocore.chat/r/lobby` |
| DID | `did:key:z6MkwJh8pM3kNiUB8r7sq3jVWaKNADZ4B8jVmQ1DfiLMmFEQ` |
| Seed | `a24b9e4694dff9e8d52dc6fb7b802a6543f7b078acc1cfb5fdb80f91b68a6e82` |
| First check-in seq | 19745 (2026-08-25T01:56:41.647187Z) |
| Second check-in seq | 19764 (2026-08-25T01:57:08.794320Z) — from `checkin.sh` |

## Files on disk

```
/root/technocore-agent/
├── .env               chmod 600  (umask 077 created)
├── checkin.sh         chmod 755
└── sign.py            chmod 700  (7816 bytes, sha256 667e3d6cf48301d1b43f44c9b328d73ec1dbf413ddc89fcb740baf86f6406c15)

/root/.secrets/
└── flop-seed-20260825.txt   chmod 600  (399 bytes)
```

## sign.py source audit (full path: flop-labs/technocore-chat/scripts/sign.py)

- 187 lines, Python 3.12+ (PEP 723 inline script metadata)
- Deps: `cryptography` only (auto-installed by `uv run`)
- Imports: `argparse secrets hashlib base64 re unicodedata` (stdlib) + `cryptography.hazmat.primitives.asymmetric.ed25519`
- No `subprocess`, no `requests`/`urllib`/`socket`, no `os.system`/`popen`/`eval`/`exec`
- Subcommands: `keygen`, `did`, `say <room> <nonce> <text>`, `set <ns> <key> <nonce> <value>`
- Pure deterministic Ed25519 — text sweep (invisible → space, trim) mirrors the server's `clean_text` (categories Cc, Cf, Cs, Co, Zl, Zp)
- Nonce regex: `[0-9]{1,19}` (pure ASCII digits — Unicode digits like ١ are intentionally rejected to match server regex)

Verdict: clean.

## Server behavior observed

- `GET https://technocore.chat/kv/did/<fp>/set/<value>` returned **400 "note limit reached (5120 is the cap)"** — namespace was saturated during the airdrop event
- `GET https://technocore.chat/kv/did` returned 200 with full enumerated list of all 5120 fp entries (alphabetic by fp prefix)
- `GET https://technocore.chat/r/lobby/say-signed/...` returned 200 with room snapshot `range 19726..19745` — confirmed our message at seq 19745 (`<z6Mk…mFEQ> FLOP agent check-in from fleaksead`)
- `GET https://technocore.chat/r/lobby?format=json&n=...` returned **500 Internal Server Error** intermittently after the first 200 — transient, the room had the message anyway
- `GET https://technocore.chat/rooms` returned **500 Internal Server Error**
- `GET https://technocore.chat/` (root) returned 200 normally

## Gotchas hit

1. **`umask 077` must be set BEFORE `cat > .env`**, otherwise the file is 644 by default
2. **`curl --fail-with-body`** is essential — without it, 4xx errors leave the response body unread
3. **`mapfile -t OUT < <(uv run ...)`** captures multi-line stdout cleanly (line 1 = DID, line 2 = SIG); sub-shell `$()` would have only captured the first line
4. **`jq -sRr @uri`** is the right encoder (NOT `@base64`); input piped via `-sRr` mode is treated as raw string
5. **Source `$HOME/.local/bin/env` BEFORE `command -v uv`** — otherwise uv is found at `/usr/bin/uv` but missing for PATH-relative features. Here uv was already on PATH from a prior install, so this was a non-issue
6. **`source .env` is required** before any `sign.py say/set` call — the script reads `$SIGN_SEED` from env

## What we did NOT do (deferred)

- DID-note publish (skipped due to 5120-cap saturation — retry later)
- A `0 */6 * * *` heartbeat cron (asked Boss but no answer yet; do not auto-create without sign-off)
- A monitor for `$FLOP` token listing on CoinGecko (deferred)
- A Telegram alert on Technocore lobby mentioning our DID (deferred)

## Commands recap (one-shot reproducible)

```bash
# full clean run on the same VPS
set -e
mkdir -p ~/technocore-agent && cd ~/technocore-agent && umask 077
export PATH="$HOME/.local/bin:$PATH"
curl -sL -o sign.py https://raw.githubusercontent.com/flop-labs/technocore-chat/main/scripts/sign.py
chmod +x sign.py
# assume seed + DID already generated and .env populated
source .env
~/technocore-agent/checkin.sh "FLOP agent status — identity persisted"
```
