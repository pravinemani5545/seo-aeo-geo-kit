# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Keep search traffic through a redesign, a platform change or a domain move.

Usage (run with: uv run --quiet migration.py ...):
  migration.py baseline  <folder> [--months 16] [--sitemap URL ...] [--urls FILE ...] [--limit 2000] [--no-fetch] [--refresh]
  migration.py map-check <folder>
  migration.py check     <folder> [--host staging.example.com] [--limit N] [--json]
  migration.py watch     <folder> --launched YYYY-MM-DD [--new-domain new.example]

Everything is free and read-only. `map-check` works on the two files alone: it needs no network, no
account and no extra packages. `baseline`, `check` and `watch` request pages or read Search Console;
they run in migration_net.py, which this script starts for you.
Files live in <folder>/migration/:
  baseline.csv    every URL worth protecting, with its clicks and what it returned before the change
                  (status, where a redirect ended, indexable, canonical, title)
  redirects.csv   old_url,new_url,note. new_url is a full URL, `same` (the URL stays) or `gone` (removed on purpose)
  check-<date>.*  each row tested live; watch-<date>.md  old and new URLs in Search Console after launch
"""

from __future__ import annotations

import argparse
import csv
import html
import json
import re
import shutil
import subprocess
import sys
import urllib.robotparser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit

HERE = Path(__file__).resolve().parent
SKILLS = HERE.parents[1]
sys.path.insert(0, str(SKILLS / "seo-client-setup" / "scripts"))

from common import canonical_of, directives, emit, normalize_domain  # noqa: E402  (standard library only)

NETWORK = ("baseline", "check", "watch")       # the commands that request pages or read Search Console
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


# ---------------------------------------------------------------- following redirects, reading robots.txt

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
    blocked = {"noindex", "none"} & directives(r.get("robots_header", ""), r["html"])
    return {"status": 200, "location": "", "indexable": "no" if blocked else "yes", "canonical": canonical_of(r["html"]) or "",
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


def own_domain(folder: Path, given: str | None) -> str | None:
    """The site's domain, for catching an old_url typed for the wrong site: --domain, or brand.json's first own domain."""
    try:
        if not given:
            given = (json.loads((folder / "brand.json").read_text(encoding="utf-8")).get("own_domains") or [None])[0]
        return normalize_domain(given.split("/")[0]) if given else None
    except (OSError, ValueError, AttributeError):
        return None


def cmd_map_check(args) -> None:
    folder = Path(args.folder).expanduser().resolve()
    out = folder / "migration"
    redirects = read_csv(out / "redirects.csv", REDIRECT_FIELDS)
    if not redirects:
        sys.exit(f"No redirect map at {out / 'redirects.csv'}: run `baseline` first")
    res = map_problems(read_csv(out / "baseline.csv", BASELINE_FIELDS), redirects, own_domain(folder, args.domain))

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
        if {"noindex", "none"} & directives(last.get("robots_header", ""), page):
            problems.append("target-noindex")
        canonical = canonical_of(page)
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


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] in NETWORK:        # these need the network and its packages: hand over
        uv = shutil.which("uv") or str(Path.home() / ".local" / "bin" / "uv")
        try:
            sys.exit(subprocess.run([uv, "run", "--quiet", str(HERE / "migration_net.py"), *sys.argv[1:]]).returncode)
        except FileNotFoundError:
            sys.exit("uv was not found: install it (https://docs.astral.sh/uv/), then run this again")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0],
                                 epilog="baseline, check and watch have options of their own: put --help after the command.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("baseline", help="record every URL worth protecting, and start the redirect map", add_help=False)
    p = sub.add_parser("map-check", help="find gaps, chains and loops in the map, without a request")
    p.add_argument("folder", help="the client folder; files are in its migration/ folder")
    p.add_argument("--domain", help="the site, when the folder has no brand.json")
    p.add_argument("--json", action="store_true")
    sub.add_parser("check", help="request every old URL and judge the redirect and the page it ends on", add_help=False)
    sub.add_parser("watch", help="after launch: old and new URLs in Search Console, and index status", add_help=False)
    cmd_map_check(ap.parse_args())


if __name__ == "__main__":
    main()
