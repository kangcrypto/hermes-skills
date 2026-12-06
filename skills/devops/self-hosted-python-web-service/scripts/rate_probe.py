"""Rate probe for scrape-based libraries wrapped by self-hosted-python-web-service.

Fires N concurrent then M sequential requests at a wrapped endpoint, and reports:
  - success/fail counts
  - interval between requests (should equal throttle config)
  - response sizes (catch degraded 200-OK-with-empty-body responses)
  - 429 substring count in any returned errors

Usage:
    # Default: hit /api/search 20x concurrent, 3x sequential
    /opt/<service>-venv/bin/python rate_probe.py http://127.0.0.1:8888

    # Custom:
    /opt/<service>-venv/bin/python rate_probe.py URL --concurrent 20 --sequential 3 \
        --query-prefix "topic" --endpoint /api/ask

Saved so each new wrapper-self-host session can verify the throttle+cache is
actually doing its job before declaring done. Cheap (seconds), deterministic.

Pattern from the Brave API session: 20 concurrent yielded 14/20 fail with HTTP 429
once we fired too many, and log lines started showing
'augment_with_<tool> failed: HTTP 429' even on responses that succeeded — those
partial failures matter for libraries that fan out to sub-tools.
"""
import argparse
import asyncio
import sys
import time
from urllib.parse import urlencode

import urllib.request


def hit(url: str, label: str) -> tuple[float, int, str]:
    t0 = time.time()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "rate-probe/1.0"})
        with urllib.request.urlopen(req, timeout=60) as r:
            body = r.read().decode("utf-8", errors="replace")
            return time.time() - t0, len(body), ""
    except Exception as e:
        return time.time() - t0, 0, f"{type(e).__name__}: {str(e)[:120]}"


async def concurrent(urls: list[str]):
    loop = asyncio.get_event_loop()
    return await asyncio.gather(*[loop.run_in_executor(None, hit, u, f"c{i}") for i, u in enumerate(urls, 1)])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("base_url", help="e.g. http://127.0.0.1:8888")
    p.add_argument("--concurrent", type=int, default=20)
    p.add_argument("--sequential", type=int, default=3)
    p.add_argument("--query-prefix", default="rate probe test")
    p.add_argument("--endpoint", default="/api/search")
    args = p.parse_args()

    print(f"=== {args.concurrent} concurrent @ {args.endpoint} ===")
    urls = [f"{args.base_url}{args.endpoint}?{urlencode({'q': f'{args.query_prefix} {i}'})}"
            for i in range(1, args.concurrent + 1)]
    t0 = time.time()
    results = asyncio.run(concurrent(urls))
    total = time.time() - t0
    ok = sum(1 for r in results if not r[2])
    n429 = sum(1 for r in results if "429" in r[2])
    for i, (dt, sz, err) in enumerate(results, 1):
        marker = "OK " if not err else "FAIL"
        print(f"  #{i:>2} {marker} {dt:5.1f}s  size={sz:>5}  {err[:60]}")
    print(f"  -- {ok}/{args.concurrent} OK, {n429} got 429, total {total:.1f}s --\n")

    print(f"=== {args.sequential} sequential with ~natural pace ===")
    for i in range(1, args.sequential + 1):
        url = f"{args.base_url}{args.endpoint}?{urlencode({'q': f'{args.query_prefix} seq{i}'})}"
        dt, sz, err = hit(url, f"s{i}")
        marker = "OK " if not err else "FAIL"
        print(f"  seq{i} {marker} {dt:5.1f}s  size={sz:>5}  {err[:60]}")
        time.sleep(0.5)

    print(f"\n=== Health check ===")
    dt, sz, err = hit(f"{args.base_url}/health", "health")
    print(f"  health: {marker} {dt:.2f}s  body={sz}b  {err[:60]}")


if __name__ == "__main__":
    main()
