# /// script
# requires-python = ">=3.10"
# dependencies = ["requests", "google-auth"]
# ///
"""Keep search traffic through a redesign, a platform change or a domain move.

Usage (run with: uv run --quiet migration.py ...):
  migration.py baseline  <folder> [--months 16] [--sitemap URL ...] [--urls FILE ...] [--limit 2000] [--no-fetch] [--refresh]
  migration.py map-check <folder>
  migration.py check     <folder> [--host staging.example.com] [--limit N] [--json]
  migration.py watch     <folder> --launched YYYY-MM-DD [--new-domain new.example]

Everything is free and read-only: it requests pages the way a browser would and reads Search Console.
Files live in <folder>/migration/:
  baseline.csv    every URL worth protecting, with its clicks and what it returned before the change
                  (status, where a redirect ended, indexable, canonical, title)
  redirects.csv   old_url,new_url,note. new_url is a full URL, `same` (the URL stays) or `gone` (removed on purpose)
  check-<date>.*  each row tested live; watch-<date>.md  old and new URLs in Search Console after launch
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import gzip
import html
import re
import sys
import urllib.robotparser
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit

HERE = Path(__file__).resolve().parent
SKILLS = HERE.parents[1]
sys.path.insert(0, str(SKILLS / "seo-client-setup" / "scripts"))

import requests  # noqa: E402

import search_data as sd  # noqa: E402
from common import GSC_SCOPE, emit, google_session  # noqa: E402

UA = "Mozilla/5.0 (compatible; seo-aeo-geo-kit site-migration check)"
REDIRECTS = (301, 302, 303, 307, 308)
BASELINE_FIELDS = ["url", "clicks", "impressions", "sources", "status", "location", "indexable", "canonical", "title"]
REDIRECT_FIELDS = ["old_url", "new_url", "note"]
CHECK_FIELDS = ["old_url", "decision", "result", "detail", "hops", "final_url", "final_status", "clicks"]
# What each result means, and whether it fails the check or is only worth knowing.
RESULTS = {
    "ok": ("", False),
    "not-redirected": ("the old URL still answers itself; the redirect is missing", True),
    "broken": ("the old URL returns an error instead of redirecting", True),
    "temporary": ("the redirect is temporary (302, 303 or 307); use 301 or 308 so Google moves the page's signals", True),
    "wrong-target": ("the redirect ends somewhere other than the mapped URL", True),
    "chain": ("more than one hop; point the redirect straight at the final URL", False),
    "client-side-redirect": ("the page redirects with a meta refresh; use a server-side 301", True),
    "target-broken": ("the page it ends on does not return 200", True),
    "target-noindex": ("the page it ends on is set to noindex", True),
    "target-canonical": ("the page it ends on names a different canonical URL", True),
    "target-blocked": ("robots.txt blocks the page it ends on", True),
    "moved": ("marked `same`, but the URL redirects", True),
    "still-there": ("marked `gone`, but the URL still returns a page", True),
    "redirects": ("marked `gone`, but the URL redirects; if that is intended, put the target in the map", False),
    "error": ("could not be requested", True),
}
STAGING_EXPECTED = {"target-noindex", "target-blocked"}     # normal on a staging site; they must be gone at launch


# ---------------------------------------------------------------- URLs and files

def norm(url: str) -> str:
    """A URL in the form used for comparing: lowercase scheme and host, no default port, no fragment, "/" for an empty path."""
    u = urlsplit(url.strip())
    port = f":{u.port}" if u.port and (u.scheme.lower(), u.port) not in (("http", 80), ("https", 443)) else ""
    return urlunsplit((u.scheme.lower(), (u.hostname or "").lower() + port, u.path or "/", u.query, ""))


def on_host(url: str, host: str | None) -> str:
    """The same path on the staging host. `host` may carry its own scheme (http://localhost:3000)."""
    if not host:
        return url
    u, h = urlsplit(url), urlsplit(host if "://" in host else f"//{host}")
    return urlunsplit((h.scheme or u.scheme, h.netloc, u.path, u.query, ""))


def decision_of(value: str) -> str:
    v = value.strip()
    return {"keep": "same", "404": "gone", "410": "gone", "drop": "gone"}.get(v.lower(), v.lower() if v.lower() in ("same", "gone") else v)


def decided(old_url: str, new_url: str) -> str:
    """The decision for one row: `same`, `gone`, the new URL, or "" when there is none yet. A new URL that is
    the old URL written out again means the page stays."""
    d = decision_of(new_url)
    if d and d not in ("same", "gone") and re.match(r"https?://[^/]+", d, re.I) and norm(d) == norm(old_url):
        return "same"
    return d


def read_csv(path: Path, fields: list[str]) -> list[dict]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8-sig") as f:
        return [{k: (row.get(k) or "").strip() for k in fields} for row in csv.DictReader(f)]


def write_csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def read_url_list(path: Path) -> list[str]:
    """URLs from a text file (one a line) or the first column of a CSV export."""
    out = []
    with path.open(newline="", encoding="utf-8-sig") as f:
        for row in csv.reader(f):
            if row and re.match(r"https?://", row[0].strip(), re.I):
                out.append(row[0].strip())
    return out


# ---------------------------------------------------------------- requests

def fetch(url: str) -> dict:
    """One request, redirects not followed."""
    try:
        r = requests.get(url, headers={"User-Agent": UA}, allow_redirects=False, timeout=25)
    except requests.RequestException as exc:
        return {"status": 0, "error": type(exc).__name__}
    is_html = "html" in r.headers.get("Content-Type", "").lower()
    return {"status": r.status_code, "location": r.headers.get("Location"), "robots_header": r.headers.get("X-Robots-Tag", ""),
            "html": r.text[:300000] if is_html and r.status_code == 200 else ""}


def fetch_text(url: str) -> str | None:
    try:
        r = requests.get(url, headers={"User-Agent": UA}, timeout=40)
    except requests.RequestException:
        return None
    if not r.ok:
        return None
    body = r.content
    if body[:2] == b"\x1f\x8b":                 # a .gz sitemap served as a file
        try:
            body = gzip.decompress(body)
        except OSError:
            return None
    return body.decode("utf-8", "replace")


def trace(url: str, get, max_hops: int = 8) -> tuple[list[dict], dict]:
    """Follow redirects one request at a time: the hops, and the response the chain ends on."""
    hops = []
    for _ in range(max_hops):
        r = get(url)
        hops.append({"url": url, "status": r["status"]})
        if r["status"] in REDIRECTS and r.get("location"):
            url = urljoin(url, r["location"])
            continue
        return hops, r
    return hops, {"status": 0, "error": "too many redirects"}


def robots_checker(get_text):
    """allowed(url) for Googlebot, reading each host's robots.txt once. A robots.txt that can't be read allows.
    Python's parser matches path prefixes only, so wildcard rules are not interpreted."""
    parsers: dict[str, urllib.robotparser.RobotFileParser | None] = {}

    def allowed(url: str) -> bool:
        u = urlsplit(url)
        root = f"{u.scheme}://{u.netloc}"
        if root not in parsers:
            text = get_text(root + "/robots.txt")
            rp = None
            if text is not None:
                rp = urllib.robotparser.RobotFileParser()
                rp.parse(text.splitlines())
            parsers[root] = rp
        return parsers[root] is None or parsers[root].can_fetch("Googlebot", url)
    return allowed


# ---------------------------------------------------------------- baseline

def sitemap_urls(starts: list[str], get_text, cap: int = 50000) -> list[str]:
    """Every page URL in the sitemaps, following sitemap index files."""
    seen, pages, queue = set(), [], list(starts)
    while queue and len(pages) < cap and len(seen) < 500:
        url = queue.pop(0)
        if url in seen:
            continue
        seen.add(url)
        text = get_text(url)
        if not text:
            continue
        locs = [html.unescape(re.sub(r"^<!\[CDATA\[\s*|\s*\]\]>$", "", x.strip())) for x in re.findall(r"<loc>\s*(.*?)\s*</loc>", text, re.S)]
        if re.search(r"<sitemapindex\b", text, re.I):
            queue += locs
        else:
            pages += locs
    return list(dict.fromkeys(pages))[:cap]


def page_facts(url: str, get) -> dict:
    r = get(url)
    if r["status"] != 200:      # for a URL that already redirects, where it ends today is the obvious row for the map
        ends = trace(urljoin(url, r["location"]), get)[0][-1]["url"] if r["status"] in REDIRECTS and r.get("location") else ""
        return {"status": r["status"] or r.get("error", "error"), "indexable": "", "canonical": "", "title": "", "location": ends}
    title = re.search(r"<title[^>]*>(.*?)</title>", r["html"], re.S | re.I)
    blocked = {"noindex", "none"} & sd.directives(r.get("robots_header", ""), r["html"])
    return {"status": 200, "location": "", "indexable": "no" if blocked else "yes", "canonical": sd.canonical_of(r["html"]) or "",
            "title": re.sub(r"\s+", " ", html.unescape(title.group(1))).strip()[:150] if title else ""}


def merge_sources(gsc: list[dict], sitemap: list[str], listed: list[str]) -> list[dict]:
    """One row per URL (fragments folded in), most clicks first."""
    rows: dict[str, dict] = {}

    def row(url: str) -> dict:
        return rows.setdefault(norm(url), {"url": norm(url), "clicks": 0, "impressions": 0, "sources": []})
    for r in gsc:
        x = row(r["keys"][0])
        x["clicks"] += int(r.get("clicks", 0))
        x["impressions"] += int(r.get("impressions", 0))
        x["sources"].append("search-console")
    for source, urls in (("sitemap", sitemap), ("list", listed)):
        for url in urls:
            row(url)["sources"].append(source)
    for x in rows.values():
        x["sources"] = "+".join(dict.fromkeys(x["sources"]))
    return sorted(rows.values(), key=lambda x: (-x["clicks"], -x["impressions"], x["url"]))


FACTS = ("status", "location", "indexable", "canonical", "title")


def settled(status) -> bool:
    """True when a stored status is the page's real answer. A timeout, a 429 or a 5xx is the host having a bad
    moment: that row is asked again on the next run instead of being kept as the page's reading."""
    return str(status) in ("200", "301", "302", "303", "307", "308", "404", "410")


def keep_first_reading(rows: list[dict], before: list[dict], retake: bool = False) -> list[dict]:
    """A second baseline run adds URLs and refreshes clicks. What a page returned the first time is kept,
    because once the new site is live that reading can never be taken again. `retake` forgets the readings
    (never the URLs), for a refresh while the old site is still live."""
    seen = {r["url"]: r for r in before if r.get("url")}
    for r in rows:
        old = seen.pop(r["url"], None)
        if old and settled(old.get("status")) and not retake:
            r.update({k: old.get(k, "") for k in FACTS})
    for old in seen.values():           # gone from Search Console's window or the sitemap since: still worth protecting
        kept = {**old, "clicks": int(float(old.get("clicks") or 0)), "impressions": int(float(old.get("impressions") or 0))}
        if retake or not settled(old.get("status")):
            kept.update({k: "" for k in FACTS})
        rows.append(kept)
    return sorted(rows, key=lambda x: (-x["clicks"], -x["impressions"], x["url"]))


def cmd_baseline(args) -> None:
    folder = Path(args.folder).expanduser().resolve()
    site = sd.site_properties(folder, args.domain)
    out = folder / "migration"
    gsc, notes = [], []
    if site["gsc_property"]:
        s = google_session([GSC_SCOPE])
        end = dt.date.today() - dt.timedelta(days=3)
        start = end - dt.timedelta(days=int(args.months * 30.4))
        if s is None:
            notes.append("The Google service account is not set up (setup_check.py says how), so the baseline has no clicks")
        else:
            try:
                gsc = sd.gsc_rows(s, site["gsc_property"], start, end, dimensions=["page"], limit=25000)
            except requests.HTTPError as exc:
                notes.append(f"Search Console could not be read (HTTP {exc.response.status_code}): the baseline has no clicks")
    else:
        notes.append("Search Console is not connected for this site, so the baseline has no clicks: connect it first if you can")
    robots = fetch_text(f"https://{site['domain']}/robots.txt") or ""
    starts = list(dict.fromkeys((args.sitemap or []) + re.findall(r"(?im)^\s*sitemap:\s*(\S+)", robots)
                                + [f"https://{site['domain']}/sitemap.xml"]))
    in_sitemap = sitemap_urls(starts, fetch_text)
    if not in_sitemap:
        notes.append("No sitemap was found: add the site's page list with --urls (a crawl or CMS export)")
    listed = [u for f in args.urls or [] for u in read_url_list(Path(f).expanduser())]
    rows = keep_first_reading(merge_sources(gsc, in_sitemap, listed), read_csv(out / "baseline.csv", BASELINE_FIELDS), retake=args.refresh)
    kept = sum(1 for r in rows if settled(r.get("status")))
    if not args.no_fetch:
        todo = [r for r in rows if not settled(r.get("status"))][:args.limit]
        with ThreadPoolExecutor(max_workers=6) as pool:
            for r, facts in zip(todo, pool.map(lambda r: page_facts(r["url"], fetch), todo)):
                r.update(facts)
    if kept:
        notes.append(f"{kept:,} URLs keep the reading taken on an earlier run. If the new site is not live yet and you want them "
                     "taken again, add --refresh")
    write_csv(out / "baseline.csv", BASELINE_FIELDS, rows)
    old = read_csv(out / "redirects.csv", REDIRECT_FIELDS)
    known = {norm(r["old_url"]) for r in old if r["old_url"]}
    added = [{"old_url": r["url"], "new_url": "", "note": ""} for r in rows if r["url"] not in known]
    write_csv(out / "redirects.csv", REDIRECT_FIELDS, old + added)
    not_ok = [r for r in rows if str(r.get("status", "")) not in ("", "200")]
    result = {"baseline": str(out / "baseline.csv"), "redirects": str(out / "redirects.csv"), "urls": len(rows),
              "with_clicks": sum(1 for r in rows if r["clicks"]), "clicks": sum(r["clicks"] for r in rows),
              "from_sitemap": len(in_sitemap), "from_lists": len(listed), "rows_added_to_map": len(added),
              "not_200_now": [{"url": r["url"], "status": r["status"], "clicks": r["clicks"]} for r in not_ok[:20]], "notes": notes}
    emit(result, args.json, lambda x: "\n".join(
        [f"{x['urls']:,} URLs recorded in {x['baseline']}", f"  {x['with_clicks']:,} had clicks in Search Console ({x['clicks']:,} clicks in the period)",
         f"  {x['from_sitemap']:,} are in the sitemap, {x['from_lists']:,} came from your lists",
         f"{x['rows_added_to_map']:,} rows added to {x['redirects']}: fill in new_url (a full URL, `same` or `gone`) for each"]
        + ([f"{len(not_ok)} URLs don't return 200 today (worth fixing or dropping before the move):"]
           + [f"  {r['status']}  {r['url']}  ({r['clicks']} clicks)" for r in x["not_200_now"]] if not_ok else [])
        + [f"Note: {n}" for n in x["notes"]]))


# ---------------------------------------------------------------- the map, checked on paper

def map_problems(baseline: list[dict], redirects: list[dict], domain: str | None = None) -> dict:
    """Gaps and mistakes in the redirect map, found without a single request."""
    decisions: dict[str, str] = {}
    problems: list[dict] = []
    clicks = {norm(b["url"]): int(float(b.get("clicks") or 0)) for b in baseline if b.get("url")}

    def add(kind: str, url: str, detail: str) -> None:
        problems.append({"kind": kind, "url": url, "detail": detail, "clicks": clicks.get(url, 0)})
    for r in redirects:
        if not r["old_url"]:
            continue
        old, d = norm(r["old_url"]), decision_of(r["new_url"])
        if not re.match(r"https?://[^/]+", r["old_url"], re.I):
            add("bad-url", r["old_url"], "old_url must be a full URL")
            continue
        host = urlsplit(old).hostname or ""
        if domain and host != domain and not host.endswith("." + domain):
            add("other-site", old, f"old_url is not on {domain}")
        if not d:
            continue
        if d not in ("same", "gone"):
            if not re.match(r"https?://[^/]+", d, re.I):
                add("bad-url", old, f"new_url {r['new_url']!r} is not a full URL, `same` or `gone`")
                continue
            d = norm(d)
            if d == old:
                d = "same"
        if old in decisions and decisions[old] != d:
            add("duplicate", old, f"mapped twice: {decisions[old]} and {d}")
        decisions[old] = d
    for old, d in decisions.items():
        if d in ("same", "gone"):
            continue
        onward = decisions.get(d)
        if onward == old:
            add("loop", old, f"{old} and {d} redirect to each other")
        elif onward and onward != "same":
            add("chain", old, f"its target {d} is itself mapped to {onward}: map {old} straight to the end")
    undecided = [u for u in clicks if u not in decisions]
    for u in sorted(undecided, key=lambda u: -clicks[u]):
        add("undecided", u, "no decision yet: a full URL, `same` or `gone`")
    targets: dict[str, int] = {}
    for d in decisions.values():
        if d not in ("same", "gone"):
            targets[d] = targets.get(d, 0) + 1
    for target, n in targets.items():
        if n >= 10 and urlsplit(target).path in ("", "/") and not urlsplit(target).query:
            add("many-to-homepage", target, f"{n} old URLs redirect to the homepage: Google may treat an irrelevant redirect as a soft 404. "
                "Map each to its nearest equivalent, or mark it `gone`")
    total = sum(clicks.values())
    decided = sum(c for u, c in clicks.items() if u in decisions)
    blocking = [p for p in problems if p["kind"] in ("bad-url", "duplicate", "loop", "chain") or (p["kind"] == "undecided" and p["clicks"] > 0)]
    return {"rows": len(decisions), "baseline_urls": len(clicks), "undecided": len(undecided),
            "clicks_total": total, "clicks_decided": decided, "problems": problems, "blocking": len(blocking)}


def cmd_map_check(args) -> None:
    folder = Path(args.folder).expanduser().resolve()
    out = folder / "migration"
    redirects = read_csv(out / "redirects.csv", REDIRECT_FIELDS)
    if not redirects:
        sys.exit(f"No redirect map at {out / 'redirects.csv'}: run `baseline` first")
    try:
        domain = sd.site_properties(folder, args.domain)["domain"]
    except ValueError:
        domain = None
    res = map_problems(read_csv(out / "baseline.csv", BASELINE_FIELDS), redirects, domain)

    def render(x: dict) -> str:
        share = f"{x['clicks_decided'] / x['clicks_total']:.0%}" if x["clicks_total"] else "n/a"
        lines = [f"{x['rows']:,} URLs decided of {x['baseline_urls']:,} in the baseline; {share} of the baseline's clicks are covered.",
                 f"{x['undecided']:,} still undecided."]
        kinds: dict[str, list] = {}
        for p in x["problems"]:
            kinds.setdefault(p["kind"], []).append(p)
        for kind, items in kinds.items():
            lines += ["", f"{kind} ({len(items)}):"] + [f"  {p['url']}  ({p['clicks']} clicks)  {p['detail']}" for p in items[:15]]
            if len(items) > 15:
                lines.append(f"  ... and {len(items) - 15} more")
        lines += ["", "The map is ready to test." if not x["blocking"] else f"{x['blocking']} problem(s) to fix before launch."]
        return "\n".join(lines)
    emit(res, args.json, render)
    if res["blocking"]:
        sys.exit(1)


# ---------------------------------------------------------------- the map, tested live

def check_row(old_url: str, decision: str, get, staging: str | None = None, allowed=lambda url: True) -> dict:
    """Request one old URL and judge what happens against the map."""
    start = on_host(old_url, staging)
    hops, last = trace(start, get)
    final = hops[-1]["url"]
    out = {"old_url": old_url, "decision": decision, "hops": len(hops) - 1, "final_url": final, "final_status": last["status"]}
    problems: list[str] = []
    detail = ""
    if last["status"] == 0 and len(hops) == 1:
        return {**out, "result": "error", "detail": last.get("error", "")}
    if decision == "gone":
        if len(hops) > 1:
            problems.append("redirects")
            detail = f"redirects to {final}"
        elif last["status"] not in (404, 410):
            problems.append("still-there")
            detail = f"returns {last['status']}"
        return {**out, "result": ";".join(problems) or "ok", "detail": detail}
    target = old_url if decision == "same" else decision
    first = hops[0]["status"]
    if decision == "same":
        if len(hops) > 1:
            problems.append("moved")
            detail = f"redirects to {final}"
    elif first not in REDIRECTS:
        if 200 <= first < 300 and re.search(r"<meta[^>]+http-equiv=[\"']?refresh", last.get("html", ""), re.I):
            problems.append("client-side-redirect")
        else:
            problems.append("not-redirected" if 200 <= first < 300 else "broken")
        return {**out, "result": ";".join(problems), "detail": f"returns {first}"}
    else:
        if norm(final) != norm(on_host(target, staging)):
            problems.append("wrong-target")
            detail = f"ends at {final}, expected {on_host(target, staging)}"
        if any(h["status"] in (302, 303, 307) for h in hops[:-1]):
            problems.append("temporary")
        if len(hops) > 2:
            problems.append("chain")
    if last["status"] != 200:
        problems.append("target-broken")
        detail = detail or f"{final} returns {last['status'] or last.get('error', 'an error')}"
    else:
        page = last.get("html", "")
        if {"noindex", "none"} & sd.directives(last.get("robots_header", ""), page):
            problems.append("target-noindex")
        canonical = sd.canonical_of(page)
        accepted = {norm(final), norm(target)}          # on staging, a canonical that already names the live URL is right
        if canonical and norm(urljoin(final, canonical)) not in accepted:
            problems.append("target-canonical")
            detail = detail or f"canonical is {canonical}"
        if not allowed(final):
            problems.append("target-blocked")
    return {**out, "result": ";".join(problems) or "ok", "detail": detail}


def verdict(rows: list[dict], staging: bool) -> dict:
    """Counts by result, and which rows fail. On staging, noindex and a robots.txt block are expected."""
    counts: dict[str, int] = {}
    failed, warned = [], []
    for r in rows:
        codes = r["result"].split(";")
        for c in codes:
            counts[c] = counts.get(c, 0) + 1
        hard = [c for c in codes if RESULTS.get(c, ("", True))[1] and not (staging and c in STAGING_EXPECTED)]
        if hard:
            failed.append(r)
        elif codes != ["ok"]:
            warned.append(r)
    return {"tested": len(rows), "ok": sum(1 for r in rows if r["result"] == "ok"), "counts": counts,
            "failed": failed, "warned": warned}


def cmd_check(args) -> None:
    folder = Path(args.folder).expanduser().resolve()
    out = folder / "migration"
    clicks = {norm(b["url"]): int(float(b["clicks"] or 0)) for b in read_csv(out / "baseline.csv", BASELINE_FIELDS) if b["url"]}
    todo = [(r["old_url"], decided(r["old_url"], r["new_url"])) for r in read_csv(out / "redirects.csv", REDIRECT_FIELDS)
            if r["old_url"] and r["new_url"]]
    if not todo:
        sys.exit(f"No decided rows in {out / 'redirects.csv'}: fill in new_url, then run `map-check`")
    todo.sort(key=lambda t: -clicks.get(norm(t[0]), 0))
    todo = todo[:args.limit] if args.limit else todo
    allowed = robots_checker(fetch_text)
    with ThreadPoolExecutor(max_workers=6) as pool:
        rows = list(pool.map(lambda t: check_row(t[0], t[1], fetch, args.host, allowed), todo))
    for r in rows:
        r["clicks"] = clicks.get(norm(r["old_url"]), 0)
    v = verdict(rows, bool(args.host))
    stamp = dt.date.today().isoformat()
    write_csv(out / f"check-{stamp}.csv", CHECK_FIELDS, rows)

    def render(x: dict) -> str:
        lines = [f"# Redirect check, {stamp}" + (f" (on {args.host})" if args.host else ""), "",
                 f"{x['tested']:,} rows tested: {x['ok']:,} fine, {len(x['failed']):,} failing, {len(x['warned']):,} worth a look.", ""]
        for code, n in sorted(x["counts"].items(), key=lambda kv: -kv[1]):
            if code != "ok":
                expected = " Expected on staging: make sure it is gone at launch." if args.host and code in STAGING_EXPECTED else ""
                lines.append(f"- {code} ({n}): {RESULTS.get(code, ('',))[0]}.{expected}")
        for title, items in (("Failing, most clicks first", x["failed"]), ("Worth a look", x["warned"])):
            if items:
                lines += ["", f"## {title}", "", "| Old URL | Decision | Result | Detail | Clicks |", "|---|---|---|---|---|"]
                lines += [f"| {r['old_url']} | {r['decision']} | {r['result']} | {r['detail']} | {r['clicks']} |" for r in items[:40]]
                if len(items) > 40:
                    lines.append(f"\n{len(items) - 40} more in check-{stamp}.csv.")
        return "\n".join(lines)
    text = render(v)
    (out / f"check-{stamp}.md").write_text(text + "\n", encoding="utf-8")
    emit({"tested": v["tested"], "ok": v["ok"], "counts": v["counts"], "failed": v["failed"][:50], "warned": v["warned"][:50],
          "csv": str(out / f"check-{stamp}.csv")}, args.json, lambda _: text)
    if v["failed"]:
        sys.exit(1)


# ---------------------------------------------------------------- after launch

def carry_over(pairs: list[tuple[str, str]], before: dict[str, int], after: dict[str, int], floor: int = 10) -> dict:
    """Clicks before against clicks now, one row per new URL. Pages merged into one new URL are judged together:
    what they all had before, against what the new URL gets now plus whatever still lands on the old ones.
    Each URL's clicks are counted once."""
    groups: dict[str, dict] = {}
    for old, new in pairs:
        g = groups.setdefault(norm(new), {"new_url": new, "old_urls": []})
        if norm(old) not in {norm(o) for o in g["old_urls"]}:
            g["old_urls"].append(old)
    rows = []
    for key, g in groups.items():
        olds = {norm(o) for o in g["old_urls"]}
        was = sum(before.get(u, 0) for u in olds | {key})
        now = sum(after.get(u, 0) for u in olds | {key})
        rows.append({"old_url": g["old_urls"][0] + (f" and {len(g['old_urls']) - 1} more" if len(g["old_urls"]) > 1 else ""),
                     "old_urls": g["old_urls"], "new_url": g["new_url"], "before": was, "after": now,
                     "kept": round(now / was, 2) if was else None})
    lost = sorted((r for r in rows if r["before"] >= floor and r["after"] < 0.5 * r["before"]), key=lambda r: r["after"] - r["before"])
    return {"rows": rows, "lost": lost, "before": sum(r["before"] for r in rows), "after": sum(r["after"] for r in rows)}


def cmd_watch(args) -> None:
    folder = Path(args.folder).expanduser().resolve()
    out = folder / "migration"
    site = sd.site_properties(folder, args.domain)
    if not site["gsc_property"]:
        sys.exit("Search Console is not connected for this site: the watch reads it")
    launched = dt.date.fromisoformat(args.launched)
    end = dt.date.today() - dt.timedelta(days=3)
    days = min(28, ((end - launched).days + 1) // 7 * 7)
    if days < 7:
        sys.exit(f"Search Console's final data runs to {end}: a full week after {launched} is needed before the first comparison")
    after_range = (end - dt.timedelta(days=days - 1), end)
    before_range = (launched - dt.timedelta(days=days), launched - dt.timedelta(days=1))
    s = google_session([GSC_SCOPE])
    if s is None:
        sys.exit("The Google service account is not set up: run setup_check.py for the steps. The watch reads Search Console")
    props = [site["gsc_property"]]
    if args.new_domain:
        new_site = sd.site_properties(None, args.new_domain)
        if not new_site["gsc_property"]:
            sys.exit(f"{args.new_domain} is not connected: run connect_site.py for it first, so its Search Console can be read")
        props.append(new_site["gsc_property"])

    def pages(period: tuple) -> dict[str, int]:
        table: dict[str, int] = {}
        for prop in props:
            for r in sd.gsc_rows(s, prop, *period, dimensions=["page"], limit=25000):
                table[norm(r["keys"][0])] = table.get(norm(r["keys"][0]), 0) + int(r.get("clicks", 0))
        return table
    before, after = pages(before_range), pages(after_range)
    redirects = read_csv(out / "redirects.csv", REDIRECT_FIELDS)
    pairs = [(r["old_url"], r["old_url"] if decided(r["old_url"], r["new_url"]) == "same" else r["new_url"])
             for r in redirects if r["old_url"] and decided(r["old_url"], r["new_url"]) not in ("", "gone")]
    res = carry_over(pairs, before, after)
    old_only = {norm(o) for o, n in pairs if norm(o) != norm(n)}
    lingering = sum(1 for u in old_only if after.get(u, 0) > 0)
    top_new = [n for _, n in sorted(pairs, key=lambda p: -before.get(norm(p[0]), 0))[:15]]
    index = [sd.url_inspect(s, props[-1], u) for u in dict.fromkeys(top_new)]
    not_indexed = [i for i in index if not i.get("error") and i.get("verdict") != "PASS"]
    total_before, total_after = sum(before.values()), sum(after.values())
    change = (total_after - total_before) / total_before if total_before else None
    lines = [f"# After the move: {after_range[0]} to {after_range[1]} against {before_range[0]} to {before_range[1]}", "",
             f"Launched {launched}. Both periods are {days} days, the same days of the week.", "",
             "| | Before | After | Change |", "|---|---|---|---|",
             f"| Clicks, whole site | {total_before:,} | {total_after:,} | {'n/a' if change is None else f'{change:+.0%}'} |",
             f"| Clicks, the mapped URLs | {res['before']:,} | {res['after']:,} | "
             f"{'n/a' if not res['before'] else format((res['after'] - res['before']) / res['before'], '+.0%')} |", "",
             f"{lingering} old URLs still got clicks in the later period. That is normal for some weeks: Google replaces them as it recrawls."]
    if res["lost"]:
        lines += ["", "## Pages that kept under half their clicks", "", "| Old URL | New URL | Before | After |", "|---|---|---|---|"]
        lines += [f"| {r['old_url']} | {r['new_url']} | {r['before']} | {r['after']} |" for r in res["lost"][:25]]
    lines += ["", f"## Index status of the top {len(index)} new URLs", ""]
    lines += [f"- {i['url']}: {i.get('coverage') or i.get('error')}" for i in index]
    problems = []
    if change is not None and total_before >= 50 and change <= -0.25:
        problems.append(f"Site clicks are down {abs(change):.0%} against the same days before launch. Run `check` again, then look at the pages below")
    if not_indexed and (end - launched).days >= 14:
        problems.append(f"Not indexed {(end - launched).days} days after launch: {len(not_indexed)} of the top {len(index)} new URLs (listed above)")
    lines += ["", "## Problems", ""] + ([f"- {p}" for p in problems] or ["None found."])
    stamp = dt.date.today().isoformat()
    (out / f"watch-{stamp}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    emit({"report": str(out / f"watch-{stamp}.md"), "days": days, "clicks_before": total_before, "clicks_after": total_after,
          "mapped_before": res["before"], "mapped_after": res["after"], "lost": res["lost"][:25], "old_urls_still_clicked": lingering,
          "not_indexed": not_indexed, "problems": problems}, args.json, lambda _: "\n".join(lines))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common_args(p) -> None:
        p.add_argument("folder", help="the client folder; files go in its migration/ folder")
        p.add_argument("--domain", help="the site, when the folder has no brand.json")
        p.add_argument("--json", action="store_true")
    p = sub.add_parser("baseline", help="record every URL worth protecting, and start the redirect map")
    common_args(p)
    p.add_argument("--months", type=float, default=16, help="how far back to read Search Console (16 is its limit)")
    p.add_argument("--sitemap", action="append", metavar="URL", help="a sitemap to read as well (repeatable)")
    p.add_argument("--urls", action="append", metavar="FILE", help="a file of URLs: a crawl or CMS export (repeatable)")
    p.add_argument("--limit", type=int, default=2000, help="request this many URLs for their status and title, most clicks first")
    p.add_argument("--no-fetch", action="store_true", help="don't request the pages")
    p.add_argument("--refresh", action="store_true", help="take every page's reading again (only while the old site is still live)")
    p.set_defaults(fn=cmd_baseline)
    p = sub.add_parser("map-check", help="find gaps, chains and loops in the map, without a request")
    common_args(p)
    p.set_defaults(fn=cmd_map_check)
    p = sub.add_parser("check", help="request every old URL and judge the redirect and the page it ends on")
    common_args(p)
    p.add_argument("--host", help="test on a staging host: every URL in the map is requested there instead")
    p.add_argument("--limit", type=int, help="only the top N rows by clicks")
    p.set_defaults(fn=cmd_check)
    p = sub.add_parser("watch", help="after launch: old and new URLs in Search Console, and index status")
    common_args(p)
    p.add_argument("--launched", required=True, metavar="YYYY-MM-DD")
    p.add_argument("--new-domain", help="the new domain, when the move changed it (it must be connected too)")
    p.set_defaults(fn=cmd_watch)
    args = ap.parse_args()
    try:
        args.fn(args)
    except ValueError as exc:
        sys.exit(str(exc))


if __name__ == "__main__":
    main()
