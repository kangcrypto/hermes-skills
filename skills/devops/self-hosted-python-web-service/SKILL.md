---
name: self-hosted-python-web-service
description: "Wrap a Python async library as a self-hosted web service on Adam's VPS — small Flask/FastAPI app that exposes the library as both a web UI and JSON API, bound to a fixed port (often 8888 or similar), persisted with a nohup manager script when systemd requires sudo. Use when Boss wants to host anything from a Python async lib without paying for a hosted service: private search engines (Brave API), AI proxies, image generators, transcription, scrapers, lightweight replacements for SaaS. Triggers: 'self host', 'host di VPS', 'bungkus jadi web', 'replace [searxng/whoogle/etc] dengan', 'private [search/ai/something]', 'expose library', 'run as web service', 'jalanin di port', 'pake flask/fastapi', 'ganti [hosted service] jadi self-hosted'."
version: 0.1.0
author: Hermes Agent (Boss Adam, fleaksead)
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [flask, fastapi, python, vps, self-hosted, web-service, nohup, async, brave-api]
    related_skills: [interactive-web-app-scaffolding, plan, requesting-code-review, heroku-alt, github-repo-management]
---

# Self-Hosted Python Web Service on VPS

## Overview

Boss regularly wants to host small web services on his VPS that wrap a Python async library — a private search engine, an AI proxy, an image generator, a scraper, whatever. The pattern is always the same:

1. Pick a Python library that has the behavior Boss wants (often: no API key required, "unofficial" / scrape-based — e.g. `iqbalmh18/brave-api`)
2. Test the library with a `python /tmp/test.py` script
3. Wrap it in Flask / FastAPI as a web UI + JSON API
4. Persist it with a nohup manager script (NOT systemd, because sudo isn't available in non-interactive shells)
5. Bind to a fixed port Boss already knows (often 8888 from a prior service)
6. Verify via curl + (optionally) browser vision

This skill is the end-to-end blueprint for that workflow, with the gotchas that bit me in the first instance (Brave API web UI, replacing the old SearXNG on port 8888, June 2026).

## When to Use

Use this skill when:
- Boss says "self-host X", "host di VPS aja", "bungkus library jadi web", "replace [SearXNG/Whoogle/<something>] dengan [library Python]"
- The intent is a personal/private replacement for a hosted service (search engine, AI, scraper, transcriber, etc.)
- The library exists on PyPI or GitHub and is importable into a venv
- A web UI + JSON API shape fits the use case (vs. CLI / cron / Telegram bot)
- VPS is the target — Boss already has the `95.111.246.174` IP and a fixed port convention

Skip this skill when:
- Boss wants a Next.js / React / TypeScript web app → `interactive-web-app-scaffolding`
- It's a one-shot CLI tool (no web layer) → `spike` first
- It's a Flutter / mobile app → `flutter-video-clipper`
- It's a long-running daemon (model server, scraper cron) — those use `terminal(background=true)`, not Flask
- The service needs auth, multi-user, or persistent storage (SQLite/Postgres) — that's a real backend project, use `plan` first

## The Pattern — 7 Steps

### Step 1: Verify the library works first

**Before writing Flask**, confirm the library can actually do what we want. Write a quick test script in `/tmp/test_lib.py`:

```python
import asyncio
from <library> import <Client>

async def main():
    async with <Client>() as client:
        result = await asyncio.wait_for(client.<method>("test query"), timeout=30)
        print("OK:", result.<field>[:200])

asyncio.run(main())
```

Run it from the venv: `/opt/<service>-venv/bin/python /tmp/test_lib.py`. If it errors or returns nothing useful, **stop** — no Flask layer will fix a broken library.

### Step 2: uv venv + git+https install (Adam's VPS pattern)

Adam's VPS has `uv` but Python 3.12 has no `pip` module + PEP 668 blocks system installs. The reliable install sequence:

```bash
cd /opt
uv venv <service>-venv --python 3.12
VIRTUAL_ENV=/opt/<service>-venv uv pip install \
    "git+https://github.com/<owner>/<repo>.git" \
    flask                # or fastapi + uvicorn
```

Note: `uv venv` creates a venv with **no `pip` binary** — only `python`, `python3`, `python3.12`. Don't waste a turn looking for `/opt/<service>-venv/bin/pip`. Use `uv pip` with `VIRTUAL_ENV` set, or invoke pip via `python -m ensurepip` (which doesn't exist on uv venv either).

### Step 3: Flask app structure — routes for both UI and JSON

A self-hosted service should expose:

| Route | Purpose |
|---|---|
| `GET /` | HTML UI (full-page form + result list) |
| `GET /<mode>?q=<query>` | UI handler — same `/` route, mode=ask vs mode=search |
| `GET /api/<verb>?q=<query>` | JSON endpoint (for cron, bots, curl, other services to call) |
| `GET /health` | Liveness probe (returns `{"status":"ok"}`) |

Run `async` library functions from `sync` Flask routes with this helper:

```python
def run_async(coro):
    loop = asyncio.new_event_loop()
    try: return loop.run_until_complete(coro)
    finally: loop.close()
```

Don't try to make Flask async (`flask[async]`, Quart) — the async-via-threadpool pattern with `run_async` works, has no event loop conflict, and dies predictably on errors. Async Flask is overkill for a self-hosted service that gets ~10 req/min.

For HTML UI: keep all CSS inlined in one `INDEX_HTML` string + `render_template_string`. No static folder needed. Dark theme + mobile-first viewport meta + no JS framework — vanilla `<script>` for tab switching is enough.

### Step 4: Manager script — start/stop/restart/status

**Don't use systemd**. Adam's non-interactive shell can't `sudo tee /etc/systemd/system/*.service` — interactive sudo blocks the command, and there's no `~/.netrc`-style workaround for systemd. Use nohup + PID file:

```bash
#!/bin/bash
PIDFILE=/var/run/<service>.pid
LOGFILE=/var/log/<service>.log
APP=/opt/<service>/app.py
PYTHON=/opt/<service>-venv/bin/python

case "$1" in
  start)
    [ -f "$PIDFILE" ] && kill -0 "$(cat $PIDFILE)" 2>/dev/null && { echo "already running"; exit 0; }
    nohup "$PYTHON" "$APP" >> "$LOGFILE" 2>&1 &
    echo $! > "$PIDFILE"
    sleep 2
    kill -0 "$(cat $PIDFILE)" 2>/dev/null && echo "started (pid $(cat $PIDFILE))" || { echo "failed"; tail -20 "$LOGFILE"; exit 1; }
    ;;
  stop)    [ -f "$PIDFILE" ] && kill "$(cat $PIDFILE)" && rm -f "$PIDFILE" && echo "stopped" ;;
  restart) "$0" stop; "$0" start ;;
  status)  [ -f "$PIDFILE" ] && kill -0 "$(cat $PIDFILE)" 2>/dev/null && echo "running (pid $(cat $PIDFILE))" || echo "not running" ;;
  *) echo "usage: $0 {start|stop|restart|status}" ;;
esac
```

Place the script at `/opt/<service>/<service>.sh`, `chmod +x`, and log to `/var/log/<service>.log`. If `/var/log/` isn't writable, use `/opt/<service>/service.log` instead.

This handles ~all the lifecycle Boss will ask for. Gaps:
- **Not reboot-persistent** — if VPS restarts, run `start` again. For `@reboot` persistence, drop a line in the user's crontab (`crontab -e`, add `@reboot /opt/<service>/<service>.sh start`). Don't try systemd.
- **No process supervisor** — if the process crashes between restarts, nothing respawns it. For higher availability, wrap with `while true; do ./start.sh; sleep 5; done` in a separate tmux session.

### Step 5: Port + bind

Adam's services run on `0.0.0.0:<port>` so they're reachable from his phone at `http://95.111.246.174:<port>`. Conventions seen so far:

| Port | Service |
|---|---|
| 8888 | SearXNG (now Brave Search Web), misc web tools |
| 22 | SSH (system) |
| 53 | systemd-resolved (system) |

Before binding, check `ss -tlnp | grep :8888` to confirm the port is free. If you replaced a dead service (`/var/run/<old>.pid` orphaned, port TIME_WAIT), `kill -9` the old PID first.

If your Flask app uses Flask's built-in server (`app.run(host="0.0.0.0", port=8888)`), set `debug=False` and `threaded=True`. For higher traffic, swap to `waitress` (`pip install waitress && waitress-serve --port=8888 app:app`) — but only if Boss hits the simple server's request limit, which is unlikely for personal tools.

### Step 6: Verify — curl first, vision only when needed

Don't open a browser just to confirm a JSON API works. Two cheap curl checks before any vision:

```bash
# 1. Health (proves the server bound the port)
curl -s --max-time 5 http://127.0.0.1:8888/health
# Expected: {"status":"ok","service":"<name>"}

# 2. Functional smoke (proves the library is wired right)
curl -s --max-time 60 "http://127.0.0.1:8888/api/ask?q=<simple%20query>" | head -c 400
# Expected: JSON with non-empty answer/text field
```

If both 200, the service is alive and useful. Now — and only now — open a browser vision check if the UI is new and Boss wants the layout confirmed:

```python
browser_navigate(url="http://95.111.246.174:8888/?mode=ask&q=...")
browser_vision(question="Does the dark theme render? Are tabs visible? Mobile layout OK?")
```

Skip vision if Boss only cares about the API (e.g. cron consumer). visionAnalyzes cost extra tokens — use for layout debugging, not "does it respond".

### Step 7: Tell Boss the access URL + management commands

After the service is up, end the response with:

- The exact URL Boss can hit from his phone
- The full set of management commands (`./service.sh start|stop|restart|status`)
- Where the logs live (`/var/log/service.log` or `/opt/service/service.log`)
- A note about reboot persistence (run `start` again, or set up crontab @reboot)

Boss's memory says he prefers terse Indonesian deliverables — not multi-step back-and-forth. Status = one tight message with URL + commands. He'll come back if he wants tweaks.

## Pitfalls

### `sudo` blocks in non-interactive shells — confirmed for system paths

**Don't try systemd for this pattern.** Commands writing to `/etc/systemd/system/*.service` (and other `/etc/*` paths the agent doesn't own) will get blocked by the shell's safety guard before even asking for sudo — typically `BLOCKED: Command timed out without user response` after the agent has hung on the prompt for the inter-turn user-check window.

Confirmed in the Brave API session: `sudo tee /etc/systemd/system/brave-web.service > /dev/null << 'EOF' ...` returned `BLOCKED` immediately. The agent's `write_file` tool has the same protection — it refused `/etc/systemd/system/brave-web.service` with "Refusing to write to sensitive system path. Use the terminal tool with sudo if you need to modify system files."

**Skip systemd — use the nohup manager script below.** Cron `@reboot` covers persistence if needed.

If Boss asks specifically for systemd, tell him the path forward (manual `sudo tee` from his shell, or set up during initial VPS setup), don't burn turns fighting it.

### Library name = GitHub repo name

When installing from GitHub with `uv pip install git+https://github.com/<owner>/<repo>.git`, the **import name** is often different from the repo name. Verify with:

```bash
ls /opt/<service>-venv/lib/python3.12/site-packages/ | head -20
# Look for the import name, not the repo name
```

For `iqbalmh18/brave-api` (repo = `brave-api`), the import is `from brave_api import BraveClient`. Underscores replace hyphens, sometimes suffixes change. Quick check: `python -c "import <guess>; print(<guess>)"` and try variations.

### Async library from sync route — use `run_async`

Don't try `asyncio.run()` directly in Flask — it creates a new event loop per request, which can interact badly if Flask is itself multithreaded. The `run_async` pattern above creates and closes a fresh loop each call — predictable, no cross-request state.

Don't try to share a single `BraveClient()` instance across requests either — its internal connection state can leak between concurrent calls. `async with BraveClient() as client:` per-request is the right scope.

### Output redaction: filter is in the library, not the app

If you wrap a library that has its own entity-safety / content filters (e.g. Brave's AI redacts certain names to `****`), don't try to "fix" it in the Flask layer. The filter is server-side and unavoidable. Surface it to Boss as "library behavior, not a bug," and move on.

### Scrape-based libraries WILL get 429'd — add throttle + cache by default

If the library scrapes a public endpoint with no API key (Brave Search, DuckDuckGo, etc.), the VPS shares one public IP. **There is no published daily quota**, but there IS a sliding-window IP-reputation limit. Empirically (measured on `iqbalmh18/brave-api`, June 2026):

| Pattern | Result |
|---|---|
| Sequential 1 req / 10s | OK indefinitely |
| Sequential 3 req / 5s gap | OK |
| Concurrent 5+ requests | Partial success, sub-tool 429s |
| Concurrent 20+ | ~14/20 fail with HTTP 429 |
| Repeat bursts after a 429 | IP stays throttled 1–15 minutes |

**Symptom to grep for**: log lines like `augment_with_xxx failed: HTTP 429` from the library mean it's already being rate-limited but partial answers still come back (degraded, not failing). Real failure: `HTTPStatusError: GET .../tap/v1/new failed: HTTP 429` or `TimeoutError`.

**Boss's expectation** (June 2026): when wrapping a scrape-based library, add throttle + cache **by default** — confirmed this in the Brave API session with "boleh tuh kalo nanti pakai itu tambah delay 3-5 detikan kalo search nya banyak." Don't wait for him to ask.

Default config that worked well:

```python
MIN_INTERVAL_SEC = 4.0           # gap between upstream calls
COOLDOWN_AFTER_429_SEC = 15 * 60 # backoff after 429
CACHE_TTL_SEC = 30 * 60          # cache by (mode, query_lower)

_lock = threading.Lock()
_last_request_at = 0.0
_cooldown_until = 0.0
_cache: dict = {}

def _throttled_call(mode, q, fn):
    cached = _cache_get(mode, q)
    if cached is not None:
        return cached, None
    # ... wait until cooldown cleared + min interval met, then call ...
    # on 429: set _cooldown_until = now + COOLDOWN_AFTER_429_SEC
    # on success: cache for CACHE_TTL_SEC
```

Surface cache hits (`from_cache=True`) and cooldown (`retry_in_sec=N`) to the UI/JSON so Boss sees the throttle is working, not broken. `/health` should report `cooldown_sec_remaining` and `cached_queries` count — cheap monitoring for a service he shares with his phone.

**Test the throttle before declaring done.** Don't trust config — write `/tmp/rate_test.py` that fires N concurrent then N sequential requests and confirm the cache+gap behavior. Cheap, deterministic, catches misconfigs that would silently 429 in production. Empirical validation in this session:

```text
req1 -> req2: 1s, req2 -> req3: 5s    # gap enforced
{"cached_queries": 4, "cooldown_sec_remaining": 0}
2nd same-query request: 46ms (cache hit)
```

If `cache_queries` doesn't grow when expected, or inter-request gap < `MIN_INTERVAL_SEC`, the throttle isn't wired — fix before saying "done."

### Replacing a dead service — kill orphans first

If a previous version of the service (or some other process) was bound to the port and left a stale PID, a fresh `start` will silently fail to bind. Symptoms: log says "Running on http://0.0.0.0:8888" but `curl http://127.0.0.1:8888` times out.

Fix:

```bash
ss -tlnp | grep :8888   # find the PID bound to the port
fuser -k 8888/tcp       # nuke it
/opt/<service>/<service>.sh start
```

For SearXNG-style dead containers, `docker ps -a` to confirm.

### Logs are your friend when curl hangs

If curl times out after the manager says "started", check the log first:

```bash
tail -30 /var/log/<service>.log
```

Common log lines that mean "started but broken":
- `Address already in use` → port conflict, kill old process
- `ModuleNotFoundError` → venv wasn't activated, install path is wrong
- `TypeError: ...` → library API changed since the README, fix or downgrade
- No log lines at all → process didn't start (check `kill -0 $(cat $PIDFILE)`)

### Curl `--max-time` matters

When testing long-running async calls (AI answer can take 10-30s), `curl --max-time 5` will time out before the answer arrives. Use 60-90s for AI endpoints, 30s for web search endpoints. The Flask route itself should also have a Python-level timeout (`asyncio.wait_for(..., timeout=60)`) so a hung library doesn't pin a worker.

## Reference Files & Templates

The full working artifacts from the first instance live at:

- **`/opt/brave-web/app.py`** — Flask app wrapping `iqbalmh18/brave-api` (HTML UI + JSON API). Copy + edit for new async-library wrappers. Key bits to keep:
  - `render_template_string(INDEX_HTML, ...)` — single-page dark-theme with mobile-first viewport, vanilla JS tab switcher
  - `run_async(coro)` helper that creates a fresh event loop per request
  - Per-request `async with <Client>()` so connection state doesn't leak between requests
  - `/health` JSON endpoint for cheap liveness probes
  - HTML escaped via `{{ q }}` (Flask auto-escapes) — no manual `html.escape` needed
- **`/opt/brave-web/brave-web.sh`** — nohup manager with start/stop/restart/status. Copy + replace `<service>` placeholders.
- **`/opt/brave-api-venv/`** — the `uv venv` with `brave_api`, `flask`, `pydantic`, `curl_cffi`, `pillow` installed.

Future sessions reusing this skill should add these support files under the skill directory:

- `scripts/throttle.py` — importable `Throttle` class (4-sec min interval, 15-min 429 cooldown, 30-min cache). Drop into any new scrape-based wrapper. See "Scrape-based libraries WILL get 429'd" pitfall above.
- `scripts/rate_probe.py` — fires N concurrent + M sequential requests at the local service and reports OK/fail counts, intervals, and 429 substring matches. Run before declaring a throttle-wrapped service done.
- `references/rate-limiting-2026-06.md` — concrete empirical limits measured on Brave API, the throttle pattern that shipped, and Boss's confirmed preferences. Read this before adding throttle to a new wrapper.

## When You Can't Reach the Library Docs

If `pip install` succeeds but the library's import / API doesn't match the README (e.g. the README is 6+ months old, the API drifted):

1. Check the repo's tags page / Releases — pick the version that ships with your install
2. `python -c "import lib; help(lib)"` — introspection shows actual class/method names
3. Look at `site-packages/lib/__init__.py` — the source is the source of truth when docs lie
4. If the library's `search()` and `ask()` don't match the README at all, just write what works and note the discrepancy in your reply to Boss — don't waste 5 turns trying to match a stale README
