#!/usr/bin/env python3
"""Structured fact lookups that beat web search for their question type.

Zero-config public JSON APIs (verified reachable 2026-09-20):
  npm registry   https://registry.npmjs.org/<pkg>/latest  (+ full packument for
                 the publish date; gzip cuts react-sized docs to ~1.3 MB / ~7 s)
  PyPI           https://pypi.org/pypi/<pkg>/json
  crates.io      https://crates.io/api/v1/crates/<crate>
  Go modules     https://goproxy.cn/<module>/@latest
                 (proxy.golang.org is NOT reachable from this network)
  GitHub search  https://api.github.com/search/repositories
                 (unauthenticated limit: 10 requests/minute)
  GitHub release https://api.github.com/repos/<owner>/<repo>/releases/latest
                 (shared 60 requests/hour limit; falls back to /tags when the
                 repo publishes no releases)

Usage:
  python fact_lookup.py npm   <package>
  python fact_lookup.py pypi  <package>
  python fact_lookup.py crate <crate>
  python fact_lookup.py go    <module path, e.g. github.com/gin-gonic/gin>
  python fact_lookup.py ghrel <owner/repo>
  python fact_lookup.py gh    <query>
"""
import gzip
import json
import sys
import urllib.error
import urllib.parse
import urllib.request

UA = "Mozilla/5.0 (compatible; zcode-deep-search/2.0)"


def get_json(url: str, timeout: int = 20):
    req = urllib.request.Request(
        url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
        if r.headers.get("Content-Encoding") == "gzip":
            raw = gzip.decompress(raw)
        return json.loads(raw.decode("utf-8"))


def npm(pkg: str):
    q = urllib.parse.quote(pkg)
    d = get_json(f"https://registry.npmjs.org/{q}/latest")
    name, version = d.get("name"), d.get("version")
    print(f"{name}@{version}  (npm registry)")
    try:
        full = get_json(f"https://registry.npmjs.org/{q}", timeout=60)
        published = (full.get("time") or {}).get(version)
        if published:
            print(f"published: {published}")
    except Exception as e:  # noqa: BLE001 - version alone is still an answer
        print(f"(publish date unavailable: {e})")


def pypi(pkg: str):
    d = get_json(f"https://pypi.org/pypi/{urllib.parse.quote(pkg)}/json")
    info = d.get("info", {})
    print(f"{info.get('name')} {info.get('version')}  (PyPI)")
    upload = (d.get("urls") or [{}])[0].get("upload_time")
    if upload:
        print(f"latest upload: {upload}")


def crate(name: str):
    d = get_json(f"https://crates.io/api/v1/crates/{urllib.parse.quote(name)}")
    c = d.get("crate", {})
    version = c.get("max_stable_version") or c.get("newest_version")
    print(f"{c.get('id', name)} {version}  (crates.io)")
    if c.get("updated_at"):
        print(f"updated_at: {c['updated_at']}")


def go(module: str):
    # Go module proxy protocol: uppercase letters encode as '!' + lowercase.
    escaped = "".join("!" + c.lower() if c.isupper() else c for c in module)
    d = get_json(f"https://goproxy.cn/{escaped}/@latest")
    print(f"{module} {d.get('Version')}  (goproxy.cn)")
    if d.get("Time"):
        print(f"published: {d['Time']}")


def ghrel(repo: str):
    base = f"https://api.github.com/repos/{repo}"
    try:
        d = get_json(f"{base}/releases/latest")
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
        tags = get_json(f"{base}/tags?per_page=1")
        if tags:
            print(f"{repo} first tag per API order: {tags[0].get('name')}  "
                  f"(no published releases; API tag order is not guaranteed "
                  f"and tag dates are unavailable)")
            return
        raise RuntimeError("no releases and no tags found")
    print(f"{repo} {d.get('tag_name')}  (GitHub release)")
    if d.get("published_at"):
        print(f"published: {d['published_at']}")


def gh(query: str):
    url = ("https://api.github.com/search/repositories?q="
           + urllib.parse.quote(query) + "&per_page=5")
    d = get_json(url)
    for i, r in enumerate(d.get("items", []), 1):
        print(f"{i}. {r['full_name']}  stars={r.get('stargazers_count', 0)}"
              f"  pushed={str(r.get('pushed_at', '?'))[:10]}")
        desc = (r.get("description") or "").strip()
        if desc:
            print(f"   {desc[:120]}")
        print(f"   {r.get('html_url')}")


KINDS = ("npm", "pypi", "crate", "go", "ghrel", "gh")


def main() -> None:
    if len(sys.argv) != 3 or sys.argv[1] not in KINDS:
        print(__doc__)
        sys.exit(1)
    kind, arg = sys.argv[1], sys.argv[2]
    try:
        {"npm": npm, "pypi": pypi, "crate": crate, "go": go,
         "ghrel": ghrel, "gh": gh}[kind](arg)
    except Exception as e:  # noqa: BLE001 - report, don't traceback
        print(f"lookup failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
