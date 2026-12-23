#!/usr/bin/env python3
"""Search via Tavily's keyless REST API — no API key required.

Verified 2026-09-20 in this environment:
    POST https://api.tavily.com/search
    header: X-Tavily-Access-Mode: keyless
(Without that header the API answers 401 "missing or invalid API key",
 so the header is what unlocks keyless access.)

Keyless mode accepts the same filter params as the keyed MCP tool
(all verified 2026-09-20): topic, time_range, start_date/end_date,
include_domains/exclude_domains, exact_match. Keyless mode has its own hourly request cap, independent of the API
key's credit pool (verified 2026-11-19: the keyed /usage counters stay
flat while keyless traffic runs; ~28 requests hit the cap in one burst).
On HTTP 429 (`hourly_cap_reached`) honor `Retry-After`, wait, retry once,
then fall back to the Tavily MCP tool if available — don't hammer the
keyless endpoint.

Usage:
    python tavily_search.py [options] "query1" ["query2" ...]

Options (unknown --flags are rejected, not swallowed):
    --depth basic|advanced     search_depth (default: basic)
    --max N                    max results per query (default: 8)
    --topic general|news       "news" ranks fresh news higher
    --time-range day|week|month|year
    --start-date YYYY-MM-DD    only results after this date
    --end-date YYYY-MM-DD      only results before this date
    --include-domains a.com,b.com
    --exclude-domains a.com,b.com
    --exact-match              query must contain a "quoted phrase",
                               otherwise the API answers 400 by design

Output (numbered):
    N. <title>
       <url>
       <content — full snippet as returned by the API, untruncated>
    [response_time: Xs]
"""
import json
import sys
import urllib.error
import urllib.request

API = "https://api.tavily.com/search"
UA = "Mozilla/5.0 (compatible; zcode-deep-search/2.0)"

# flag -> (json key, takes_value)
FLAGS = {
    "--depth": ("search_depth", True),
    "--max": ("max_results", True),
    "--topic": ("topic", True),
    "--time-range": ("time_range", True),
    "--start-date": ("start_date", True),
    "--end-date": ("end_date", True),
    "--include-domains": ("include_domains", True),
    "--exclude-domains": ("exclude_domains", True),
    "--exact-match": ("exact_match", False),
}


def search(body: dict) -> dict:
    req = urllib.request.Request(
        API,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "X-Tavily-Access-Mode": "keyless",
            "User-Agent": UA,
        },
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def main() -> None:
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        sys.exit(1)
    opts: dict = {"max_results": 8, "search_depth": "basic"}
    queries = []
    i = 0
    while i < len(args):
        a = args[i]
        if a in FLAGS:
            key, takes_value = FLAGS[a]
            if takes_value:
                if i + 1 >= len(args):
                    sys.exit(f"error: {a} requires a value")
                value: object = args[i + 1]
                if key in ("include_domains", "exclude_domains"):
                    value = [d.strip() for d in args[i + 1].split(",") if d.strip()]
                elif key == "max_results":
                    value = int(args[i + 1])
                opts[key] = value
                i += 2
            else:
                opts[key] = True
                i += 1
        elif a.startswith("--"):
            known = " ".join(sorted(FLAGS))
            sys.exit(f"error: unknown flag {a!r} (known: {known}). "
                     f"Pass queries as plain arguments.")
        else:
            queries.append(a)
            i += 1
    if not queries:
        sys.exit("error: no query given")

    for q in queries:
        print(f"=== query: {q} ===")
        body = {"query": q, **opts}
        try:
            data = search(body)
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "ignore")[:300]
            print(f"(HTTP {e.code} — {detail})")
            if e.code == 429:
                print("  rate limited: wait, retry once, then fall back to the MCP tool")
            print()
            continue
        except Exception as e:  # noqa: BLE001 - report, don't crash
            print(f"(fetch failed: {e})")
            print()
            continue
        for n, r in enumerate(data.get("results", []), 1):
            title = (r.get("title") or "").strip()
            url = r.get("url") or ""
            content = " ".join((r.get("content") or "").split())
            print(f"{n}. {title}")
            print(f"   {url}")
            if content:
                print(f"   {content}")
        print(f"   [response_time: {data.get('response_time', '?')}s]")
        print()


if __name__ == "__main__":
    main()
