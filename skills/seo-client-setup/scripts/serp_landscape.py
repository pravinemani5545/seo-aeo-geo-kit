# /// script
# requires-python = ">=3.10"
# dependencies = ["requests"]
# ///
"""Read Google's results for a client's buyer searches: who shows up, AI Overviews, People Also Ask.

Usage:
  uv run --quiet serp_landscape.py "keyword one" "keyword two" ...
      --location "Toronto,Ontario,Canada" [--language en] [--yes] [--out FILE] [--json]

Uses DataForSEO SERP (live, advanced) at about $0.002 per keyword, plus $0.002 when Google
shows an AI Overview that loads late (refunded when none appears; turn off with --no-ai-overview). Before spending it asks
the shared budget tool (seo/scripts/dataforseo_costs.py check); if the estimate needs
approval it stops with exit code 2 unless --yes is given. The real cost is logged after.

Google wraps result links, so many results come back without a real domain. Titles and map
pack names are kept; confirm competitor domains with verify_domains.py.
"""

from __future__ import annotations

import argparse
import collections
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import requests  # noqa: E402

from common import SEO_SCRIPTS, emit, host_of, read_env  # noqa: E402

ENDPOINT = "https://api.dataforseo.com/v3/serp/google/organic/live/advanced"
COST_KEY = "serp_organic_live_advanced"
COSTS = SEO_SCRIPTS / "dataforseo_costs.py"


def budget(command: list[str], env: dict) -> dict:
    if not COSTS.exists():
        return {"status": "approved", "note": "budget tool not found; proceeding"}
    proc = subprocess.run([sys.executable, str(COSTS), *command], capture_output=True, text=True,
                          env={**os.environ, **env}, timeout=60)
    try:
        return json.loads(proc.stdout or "{}")
    except json.JSONDecodeError:
        return {"status": "error", "detail": (proc.stderr or proc.stdout)[:200]}


def real_domain(item: dict) -> str | None:
    """Google wraps result links, so `domain` often reads google.com; the breadcrumb keeps the real site."""
    domain = (item.get("domain") or "").lower()
    if domain and "google." not in domain:
        return domain[4:] if domain.startswith("www.") else domain
    crumb = (item.get("breadcrumb") or "").split(" ")[0]
    host = host_of(crumb) if crumb.startswith("http") else ""
    return host if host and "google." not in host else None


def source_of(ref: dict) -> dict | None:
    """The site behind an AI Overview reference. Google wraps most of these links, and then the site is
    known only from `source`: a domain when it reads like one, otherwise the site's name."""
    host = host_of(ref.get("url") or "") or (ref.get("domain") or "").lower()
    host = host[4:] if host.startswith("www.") else host
    if host and "google." not in host:
        return {"domain": host, "title": ref.get("title") or ref.get("source")}
    source = (ref.get("source") or "").strip()
    bare = re.sub(r"^www\.", "", source.lower())
    if re.fullmatch(r"[a-z0-9-]+(\.[a-z0-9-]+)*\.[a-z]{2,}", bare):
        return {"domain": bare, "title": ref.get("title") or source}
    return {"domain": None, "title": source} if source and source.lower() != "google" else None


def parse(items: list[dict]) -> dict:
    out = {"local_pack": [], "organic": [], "ai_overview": False, "ai_overview_sources": [],
           "people_also_ask": [], "ads": [], "related_searches": []}
    for it in items:
        kind = it.get("type")
        if kind == "local_pack":
            rating = it.get("rating") or {}
            out["local_pack"].append({"name": it.get("title"), "domain": real_domain(it),
                                      "rating": rating.get("value"), "reviews": rating.get("votes_count")})
        elif kind == "organic":
            out["organic"].append({"rank": it.get("rank_absolute"), "title": it.get("title"), "domain": real_domain(it)})
        elif kind == "ai_overview":
            out["ai_overview"] = True
            refs = list(it.get("references") or [])
            for element in it.get("items") or []:
                refs += element.get("references") or []
            for ref in refs:
                src = source_of(ref)
                if src and src not in out["ai_overview_sources"]:
                    out["ai_overview_sources"].append(src)
        elif kind == "people_also_ask":
            out["people_also_ask"] += [q.get("title") for q in it.get("items") or [] if q.get("title")]
        elif kind == "paid":
            out["ads"].append({"title": it.get("title"), "domain": real_domain(it)})
        elif kind == "related_searches":
            out["related_searches"] += [q for q in it.get("items") or [] if isinstance(q, str)]
    return out


def summarize(results: dict) -> dict:
    names, sources, paa = collections.Counter(), collections.Counter(), []
    for res in results.values():
        names.update(p["name"] for p in res.get("local_pack", []) if p.get("name"))
        sources.update(s.get("domain") or s.get("title") for s in res.get("ai_overview_sources", []) if s.get("domain") or s.get("title"))
        paa += [q for q in res.get("people_also_ask", []) if q not in paa]
    return {
        "keywords_with_ai_overview": sum(1 for r in results.values() if r.get("ai_overview")),
        "keywords_checked": len(results),
        "map_pack_names": names.most_common(),
        "ai_overview_sources": sources.most_common(),
        "people_also_ask": paa,
    }


def render(r: dict) -> str:
    s = r["summary"]
    lines = [f"Checked {s['keywords_checked']} searches in {r['location']} (cost ${r['cost_usd']:.4f}). "
             f"AI Overview on {s['keywords_with_ai_overview']}.", ""]
    for kw, res in r["results"].items():
        lines.append(f"## {kw}")
        if res.get("error"):
            lines.append(f"  error: {res['error']}")
            continue
        lines.append(f"  map pack: {', '.join(p['name'] for p in res['local_pack']) or '-'}")
        lines.append(f"  AI Overview: {'yes' if res['ai_overview'] else 'no'}; sources: "
                     f"{', '.join(x['domain'] or x['title'] or '?' for x in res['ai_overview_sources']) or '-'}")
        lines += [f"  {o['rank']:>2}. {o['title']}" + (f" ({o['domain']})" if o["domain"] else "") for o in res["organic"][:8]]
        if res["people_also_ask"]:
            lines.append(f"  people also ask: {' | '.join(res['people_also_ask'][:4])}")
    lines += ["", "Map pack names across searches: " + (", ".join(f"{n} ({c})" for n, c in s["map_pack_names"]) or "-")]
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("keywords", nargs="*")
    ap.add_argument("--keywords-file")
    ap.add_argument("--location", required=True, help='DataForSEO location name, e.g. "Toronto,Ontario,Canada"')
    ap.add_argument("--language", default="en")
    ap.add_argument("--yes", action="store_true", help="spend without asking even above the budget threshold")
    ap.add_argument("--no-ai-overview", action="store_true", help="skip loading late AI Overviews (saves up to $0.002 a search)")
    ap.add_argument("--out", help="also save the full JSON here")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    keywords = list(args.keywords)
    if args.keywords_file:
        keywords += [k.strip() for k in Path(args.keywords_file).read_text().splitlines() if k.strip() and not k.startswith("#")]
    keywords = list(dict.fromkeys(keywords))
    if not keywords:
        sys.exit("give at least one keyword")

    env = read_env()
    creds = {k: env.get(k, "") for k in ("DATAFORSEO_USERNAME", "DATAFORSEO_PASSWORD")}
    if not all(creds.values()):
        sys.exit("DataForSEO login not set (environment or ~/.env)")
    calls = len(keywords) * (1 if args.no_ai_overview else 2)  # worst case: every search loads an AI Overview
    check = budget(["check", COST_KEY, "--count", str(calls)], creds)
    status = check.get("status")
    if status == "blocked":
        emit({"stopped": "blocked by the DataForSEO budget", "budget": check}, True)
        sys.exit(3)
    if status == "needs_approval" and not args.yes:
        emit({"stopped": "needs approval", "keywords": len(keywords), "budget": check,
              "how_to_continue": "ask the user, then rerun with --yes"}, True)
        sys.exit(2)
    if status not in ("approved", "needs_approval"):       # a broken budget tool is not an approval
        emit({"stopped": "the DataForSEO budget check failed, so nothing was spent", "budget": check}, True)
        sys.exit(3)

    auth = (creds["DATAFORSEO_USERNAME"], creds["DATAFORSEO_PASSWORD"])
    results, cost = {}, 0.0
    for kw in keywords:
        try:
            data = requests.post(ENDPOINT, auth=auth, timeout=120, json=[{
                "keyword": kw, "location_name": args.location, "language_code": args.language, "depth": 10,
                "load_async_ai_overview": not args.no_ai_overview}]).json()
        except requests.RequestException as exc:
            results[kw] = {"error": type(exc).__name__}
            continue
        cost += data.get("cost") or 0
        task = (data.get("tasks") or [{}])[0]
        if task.get("status_code") != 20000:
            results[kw] = {"error": f"{task.get('status_code')} {task.get('status_message')}"}
            continue
        items = ((task.get("result") or [{}])[0] or {}).get("items") or []
        results[kw] = parse(items)
    if cost:
        budget(["log", COST_KEY, f"{cost:.4f}", "--note", f"seo-client-setup SERP landscape, {len(keywords)} keywords"], creds)

    out = {"location": args.location, "cost_usd": round(cost, 4), "results": results, "summary": summarize(results)}
    if args.out:
        Path(args.out).expanduser().parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).expanduser().write_text(json.dumps(out, indent=2), encoding="utf-8")
        out["saved_to"] = str(Path(args.out).expanduser())
    emit(out, args.json, render)


if __name__ == "__main__":
    main()
