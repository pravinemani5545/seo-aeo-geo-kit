# /// script
# requires-python = ">=3.10"
# dependencies = ["requests", "google-auth"]
# ///
"""The site-migration commands that use the network: baseline, check and watch.

Run them through migration.py, which starts this script (`migration.py baseline <folder>` and so on).
Every rule they apply lives in migration.py, which needs no packages; this file only fetches.
"""

from __future__ import annotations

import argparse
import datetime as dt
import gzip
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILLS = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(SKILLS / "seo-client-setup" / "scripts"))

import requests  # noqa: E402

import search_data as sd  # noqa: E402
from common import GSC_SCOPE, emit, google_session  # noqa: E402
from migration import (  # noqa: E402
    BASELINE_FIELDS, CHECK_FIELDS, REDIRECT_FIELDS, RESULTS, STAGING_EXPECTED, UA, carry_over, check_row, decided,
    keep_first_reading, merge_sources, norm, page_facts, read_csv, read_url_list, robots_checker, settled, sitemap_urls,
    verdict, write_csv,
)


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


# ---------------------------------------------------------------- the commands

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
