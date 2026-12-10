# /// script
# requires-python = ">=3.10"
# dependencies = ["requests", "google-auth"]
# ///
"""Pull the Search Console evidence the baseline inputs are drafted from.

Usage:
  uv run --quiet query_evidence.py DOMAIN
        [--names "Brand,Other name"] [--folder CLIENT_FOLDER] [--days 90] [--limit 30] [--json]

Reads every query the site appeared for in the period and sorts it into:
  questions  non-brand searches typed as a question, or seven words or longer. Search Console gives no
             queries for Google's AI features, so these are the nearest evidence of what people ask an
             AI assistant: the raw material for prompts.csv
  buying     non-brand searches with a buying word (best, vs, cost, reviews, near me): keywords.csv
  other      the rest of the non-brand searches, by impressions
  brand      searches that name the brand (needs --names, or a brand.json in --folder)
Free and read-only. The question and buying-word rules are English; in other languages the length
rule still finds the long, conversational searches.
"""

from __future__ import annotations

import argparse
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import requests  # noqa: E402

import search_data as sd  # noqa: E402
from common import GSC_SCOPE, emit, google_session  # noqa: E402

SECTIONS = (("questions", "Questions people type (evidence for prompts.csv)"),
            ("buying", "Buying searches (evidence for keywords.csv)"),
            ("other", "Other non-brand searches"), ("brand", "Brand searches"))


def render(result: dict) -> str:
    lines = [f"{result['domain']}, {result['period']}: {result['queries']:,} queries, {result['clicks']:,} clicks, "
             f"{result['impressions']:,} impressions on the searches Search Console names. It hides rare searches, so the "
             "site's own totals are higher."]
    if not result["brand_names"]:
        lines.append("No brand names given (--names): brand searches are mixed in with the rest.")
    for key, title in SECTIONS:
        rows = result[key]["top"]
        if not rows:
            continue
        lines += ["", f"## {title}: {result[key]['count']:,} searches, {result[key]['impressions']:,} impressions", "",
                  "| Search | Impressions | Clicks | Position |", "|---|---|---|---|"]
        lines += [f"| {r['query']} | {r['impressions']:,} | {r['clicks']:,} | {r['position']} |" for r in rows]
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("domain")
    ap.add_argument("--names", help="brand names, comma separated, to split brand searches from the rest")
    ap.add_argument("--folder", help="a client folder whose brand.json gives the brand names")
    ap.add_argument("--days", type=int, default=90)
    ap.add_argument("--limit", type=int, default=30, help="rows shown per section (default 30)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    site = sd.site_properties(Path(args.folder).expanduser() if args.folder else None, args.domain)
    if not site["gsc_property"]:
        sys.exit(f"{site['domain']} is not in the site list yet: run connect_site.py {site['domain']} --write first")
    session = google_session([GSC_SCOPE])
    if session is None:
        sys.exit("Google service account not configured: run setup_check.py")
    names = [n.strip() for n in (args.names or "").split(",") if n.strip()] or site["brand_names"]
    end = dt.date.today() - dt.timedelta(days=3)          # Search Console's final data lags about two days
    start = end - dt.timedelta(days=args.days - 1)
    try:
        table = sd.gsc_query_table(session, site["gsc_property"], start, end)
    except requests.HTTPError as exc:
        sys.exit(f"Search Console query failed (HTTP {exc.response.status_code}): check the service account still has access")
    groups = sd.query_evidence(table, sd.brand_regex(names))
    result = {"domain": site["domain"], "period": f"{start} to {end}", "brand_names": names, "queries": len(table),
              "clicks": sum(r["clicks"] for r in table), "impressions": sum(r["impressions"] for r in table)}
    for key, _ in SECTIONS:
        result[key] = {"count": len(groups[key]), "impressions": sum(r["impressions"] for r in groups[key]),
                       "top": groups[key][:args.limit]}
    emit(result, args.json, render)


if __name__ == "__main__":
    main()
