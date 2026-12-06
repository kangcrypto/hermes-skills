# Rate Limiting & Cache — Lessons from the Brave API Session

Concrete data from `iqbalmh18/brave-api` wrapped on Boss Adam's VPS
(`95.111.246.174:8888`), June 2026. Same patterns recur with any
shared-IP scrape-based library (DuckDuckGo, Whoogle scrapers, etc.)

## Empirical Limits (one VPS, one public IP)

| Test pattern | Result | Notes |
|---|---|---|
| 1 request, sleep 5s, repeat | 3/3 OK | Comfortable margin |
| 5 concurrent from `asyncio.gather` | ~3/5 OK | Sub-tools start 429-ing |
| 20 concurrent | 6/20 OK, 14/20 fail | `429` on `tap/v1/new` |
| 30 sequential (1 thread) | ~600s+ wall, partial success | Single-thread also slow because each ask = 15–45s streaming |
| 30 sequential clean (jeda 2s) | Failed at #2 | **IP reputation is sticky** — leftover from concurrent test held the block |

## Key Behaviors

1. **Sub-tool 429 is the canary.** Library logs `augment_with_web failed: HTTP 429`,
   `augment_with_infobox failed: HTTP 429`, `augment_with_videos failed: HTTP 429`,
   etc., on responses that **still succeed at the top level**. The user-visible
   answer is degraded (missing infobox, missing images/videos), but the request
   "succeeded." When you see these in logs, you've already lost — IP reputation
   is degraded.

2. **Cooldown is real and slower than you think.** After a burst test, even
   sequential requests kept failing for ~60s. Don't assume "a few seconds rest"
   is enough after getting 429'd. The throttle pattern uses **15 minutes cooldown
   as a one-shot**, not retry-storm with backoff.

3. **Filter redactions are server-side.** Brave AI redacts entity names
   (e.g. `Soekarno` → `****`) regardless of how clean your code is. Don't
   waste turns trying to "fix" this in your Flask layer.

## Throttle Pattern (the one we shipped)

```python
MIN_INTERVAL_SEC = 4.0           # 4-sec gap
COOLDOWN_AFTER_429_SEC = 15 * 60 # 15-min cooldown after 429
CACHE_TTL_SEC = 30 * 60          # 30-min cache per (mode, query)
```

Stored as `scripts/throttle.py` (importable `Throttle` class with
`cache`, `cooldown_remaining()`, `call(mode, q, fn)`).

### Where it lives in the Flask app

- Per-request `_cache_get` check first — hits return in ~ms.
- Else: gate on `_last_request_at` (gap ≥ MIN_INTERVAL) AND `_cooldown_until`.
- On success: cache it.
- On 429: set cooldown, return friendly error.
- On other errors: return immediately, do NOT retry (let boss see the real error).

### Why these numbers?

- **4 second min interval**: worst-case observed when library runs 20 concurrent
  + utility flake from human UI clicks. 4s gives 25 req ceiling; our real rate
  is ~1 req per 30s for personal use, so we're nowhere near limits.
- **15 min cooldown**: matches how long IP reputation appears to take to clear
  in our tests. Shorter (e.g. 60s) is wishful thinking.
- **30 min cache**: long enough that re-typing/clicking a popular query is free,
  short enough that news/trending queries don't go stale.

## Verification

- `scripts/rate_probe.py` fires N concurrent then M sequential and checks
  the throttle held. Adapted from the session:
  ```bash
  /opt/brave-api-venv/bin/python rate_probe.py http://127.0.0.1:8888 \
      --concurrent 20 --sequential 3 --query-prefix "test" --endpoint /api/search
  ```
- Expect: `cached_queries: N` in `/health`, inter-request gap ≥ MIN_INTERVAL_SEC,
  zero `429` messages on the sequential run after cooldown clears.

## Boss's Preferences Confirmed

- "boleh tuh kalo nanti pakai itu tambah delay 3-5 detikan kalo search nya banyak"
  — when wrapping any scrape-based library, **add throttle+cache by default**.
- Don't gate on whether Boss asks. He confirmed the option before I made the
  change; the default of "ship thin, throttle later" would have generated a
  429 in production within hours.
- Surface throttle state to UI (`⚡ dari cache`, `⏳ cooldown`) and to `/health`
  (`cooldown_sec_remaining`, `cached_queries`) so he can see it's working.

## Future Wrappers — Same Pattern

For any new wrapper on a shared-IP scrape library:

1. Install + test the lib (`/tmp/test_lib.py`).
2. Wrap in Flask with `Throttle` instance as app-level singleton.
3. Add `/health` showing `cooldown_sec_remaining` + `cached_queries`.
4. Run `rate_probe.py` once to verify.
5. **Then** declare done.

If a future wrapper doesn't trigger 429 in normal use (e.g. paid API with
quotas), skip the throttle and add an explicit quota-counter instead.
