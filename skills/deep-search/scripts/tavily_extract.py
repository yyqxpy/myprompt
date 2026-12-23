#!/usr/bin/env python3
"""Extract page content via Tavily's keyless REST API — no API key required.

Verified 2026-09-20 in this environment:
    POST https://api.tavily.com/extract
    header: X-Tavily-Access-Mode: keyless
(Same keyless switch as tavily_search.py; without it the API answers 401.)

Quota: keyless mode has its own hourly request cap, independent of the
API key's credit pool (measured for /search on 2026-11-19; this /extract
endpoint was not probed separately but shares the same keyless access
mode, so expect the same cap). On HTTP 429 honor `Retry-After`, then
fall back to the Tavily extract MCP tool if available.

Usage:
    python tavily_extract.py [--depth basic|advanced] [--full] [--query <text>] <url> [more urls ...]

    --depth advanced   handles harder pages (slower); default basic
    --full             print the whole page text instead of the first 3000 chars
    --query <text>     rerank page content chunks by relevance to this query
                       (same param as the MCP extract tool)

Output per URL:
    === <url> ===
    <title>
    <extracted text>
    [truncated, total N chars — rerun with --full]
"""
import json
import sys
import urllib.error
import urllib.request

API = "https://api.tavily.com/extract"
UA = "Mozilla/5.0 (compatible; zcode-deep-search/2.0)"
SNIPPET = 3000


def extract(urls, depth, query=""):
    payload = {"urls": urls, "extract_depth": depth}
    if query:
        payload["query"] = query
    req = urllib.request.Request(
        API,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "X-Tavily-Access-Mode": "keyless",
            "User-Agent": UA,
        },
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode("utf-8"))


def main() -> None:
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        sys.exit(1)
    depth, full, query, urls = "basic", False, "", []
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--depth" and i + 1 < len(args):
            depth = args[i + 1]
            i += 2
        elif a == "--query" and i + 1 < len(args):
            query = args[i + 1]
            i += 2
        elif a == "--full":
            full = True
            i += 1
        elif a.startswith("--"):
            sys.exit(f"error: unknown flag {a!r} (known: --depth --full --query)")
        else:
            urls.append(a)
            i += 1
    if not urls:
        sys.exit("error: no URL given")

    try:
        data = extract(urls, depth, query)
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "ignore")[:300]
        sys.exit(f"HTTP {e.code} — {detail}")
    except Exception as e:  # noqa: BLE001 - report, don't traceback
        sys.exit(f"fetch failed: {e}")

    for item in data.get("results", []):
        print(f"=== {item.get('url', '?')} ===")
        text = item.get("raw_content") or ""
        if not full and len(text) > SNIPPET:
            print(text[:SNIPPET])
            print(f"[truncated, total {len(text)} chars — rerun with --full]")
        else:
            print(text)
        print()
    for fail in data.get("failed_results", []):
        print(f"(failed: {fail.get('url', '?')} — {fail.get('error', '?')})")
    print(f"[response_time: {data.get('response_time', '?')}s]")


if __name__ == "__main__":
    main()
