"""Reusable throttle + in-memory cache for wrapped async libraries.

Default settings match the empirically-validated config from the Brave API
web-service session (June 2026):
  - MIN_INTERVAL_SEC = 4.0           # 4-sec gap between calls to upstream
  - COOLDOWN_AFTER_429_SEC = 15 * 60 # 15-min backoff after a 429
  - CACHE_TTL_SEC = 30 * 60          # 30-min cache per query

Usage in a Flask route:

    from throttle import Throttle

    throttle = Throttle()  # singleton, or app.config['throttle']

    def _do_ask():
        r = run_async(_ask(q))
        return {"text": r.text, "followups": r.followups or []}

    payload, err = throttle.call("ask", q, _do_ask)
    if err:
        return jsonify({"error": err}), 429 if "Rate-limited" in err else 500

    # In /health:
    return {
        "cooldown_sec_remaining": throttle.cooldown_remaining(),
        "cached_queries": len(throttle.cache),
    }

Patterns enforced:
  - thread-safe (threading.Lock) — Flask runs threaded
  - cache hit short-circuits the throttle (and the upstream call)
  - on 429: set cooldown, return friendly error; do NOT raise
  - on other errors: return error string immediately, no retry storms
  - keys are case-insensitive on query, scoped per mode (ask/search/etc.)

This is intentionally small — no async.Lock, no Redis, no TTL-on-lazy-get
background task. In-memory dict + clock is fine for ~10 req/min personal use.
"""
from __future__ import annotations

import threading
import time
from typing import Any, Callable, Optional


class Throttle:
    def __init__(
        self,
        min_interval_sec: float = 4.0,
        cooldown_after_429_sec: float = 15 * 60,
        cache_ttl_sec: float = 30 * 60,
    ):
        self.min_interval_sec = min_interval_sec
        self.cooldown_after_429_sec = cooldown_after_429_sec
        self.cache_ttl_sec = cache_ttl_sec
        self._lock = threading.Lock()
        self._last_request_at = 0.0
        self._cooldown_until = 0.0
        self.cache: dict = {}

    def _key(self, mode: str, q: str) -> str:
        return f"{mode}:{q.strip().lower()}"

    def _cache_get(self, mode: str, q: str) -> Optional[Any]:
        k = self._key(mode, q)
        item = self.cache.get(k)
        if not item:
            return None
        expires_at, payload = item
        if time.time() > expires_at:
            self.cache.pop(k, None)
            return None
        return payload

    def _cache_put(self, mode: str, q: str, payload: Any):
        self.cache[self._key(mode, q)] = (time.time() + self.cache_ttl_sec, payload)

    def cooldown_remaining(self) -> float:
        with self._lock:
            return max(0.0, self._cooldown_until - time.time())

    def call(
        self,
        mode: str,
        q: str,
        fn: Callable[[], Any],
    ) -> tuple[Optional[Any], Optional[str]]:
        """Return (payload, error_str). Exactly one is non-None on success."""
        cached = self._cache_get(mode, q)
        if cached is not None:
            return cached, None

        while True:
            with self._lock:
                now = time.time()
                if now < self._cooldown_until:
                    wait = self._cooldown_until - now
                else:
                    delta = now - self._last_request_at
                    wait = max(0.0, self.min_interval_sec - delta)

            if wait > 0:
                time.sleep(wait)
                continue

            try:
                payload = fn()
            except Exception as e:
                msg = str(e)
                if "429" in msg or "Too Many" in msg:
                    with self._lock:
                        self._cooldown_until = time.time() + self.cooldown_after_429_sec
                    return None, f"Rate-limited oleh upstream. Auto-retry dalam {int(self.cooldown_after_429_sec // 60)} menit. ({type(e).__name__})"
                return None, f"{type(e).__name__}: {msg}"

            with self._lock:
                self._last_request_at = time.time()
            self._cache_put(mode, q, payload)
            return payload, None
