"""Search data for monitoring and reports: Search Console, GA4, Bing, URL Inspection, Google updates.

Every function takes plain dates and returns plain dicts or lists. Nothing here prints;
callers go through common.emit, which redacts secrets. All of these calls are free.
"""

from __future__ import annotations

import calendar
import csv
import datetime as dt
import html
import json
import re
from pathlib import Path
from urllib.parse import quote

import requests

from common import host_of, load_config, normalize_domain, read_env

TIMEOUT = 60
GSC = "https://www.googleapis.com/webmasters/v3/sites"
INSPECT = "https://searchconsole.googleapis.com/v1/urlInspection/index:inspect"
GA4 = "https://analyticsdata.googleapis.com/v1beta"
BING = "https://ssl.bing.com/webmaster/api.svc/json"
GOOGLE_STATUS = "https://status.search.google.com/incidents.json"
CRUX = "https://chromeuxreport.googleapis.com/v1/records:queryHistoryRecord"
# Core Web Vitals: our key, Chrome's metric name, and the "good" and "poor" limits at the 75th percentile.
CWV = {"cwv_lcp_ms": ("largest_contentful_paint", 2500, 4000),
       "cwv_inp_ms": ("interaction_to_next_paint", 200, 500),
       "cwv_cls": ("cumulative_layout_shift", 0.1, 0.25)}

# Referrers that are AI assistants. GA4's "AI Assistant" channel misses some of them
# (Perplexity lands in Referral), so reports add Referral sessions from these hosts.
AI_HOSTS = re.compile(
    r"(^|\.)(chatgpt\.com|chat\.openai\.com|openai\.com|perplexity\.ai|gemini\.google\.com|bard\.google\.com|"
    r"copilot\.microsoft\.com|claude\.ai|deepseek\.com|grok\.com|meta\.ai|you\.com|phind\.com|poe\.com|mistral\.ai)$"
)


# ---------------------------------------------------------------- dates

def month_range(month: str) -> tuple[dt.date, dt.date]:
    """'2026-11' -> (2026-11-01, 2026-11-30)."""
    y, m = (int(x) for x in month.split("-"))
    return dt.date(y, m, 1), dt.date(y, m, calendar.monthrange(y, m)[1])


def shift_month(month: str, delta: int) -> str:
    y, m = (int(x) for x in month.split("-"))
    total = y * 12 + (m - 1) + delta
    return f"{total // 12:04d}-{total % 12 + 1:02d}"


def quarter_months(quarter: str) -> list[str]:
    """'2026-Q4' -> ['2026-10', '2026-11', '2026-12']."""
    y, q = quarter.split("-Q")
    first = (int(q) - 1) * 3 + 1
    return [f"{int(y):04d}-{first + i:02d}" for i in range(3)]


def last_full_month(today: dt.date | None = None) -> str:
    today = today or dt.date.today()
    return shift_month(f"{today.year:04d}-{today.month:02d}", -1)


# ---------------------------------------------------------------- the site

def site_properties(folder: Path | None, domain: str | None = None) -> dict:
    """Domain, Search Console property, GA4 property and brand names for a client folder
    (or for a bare domain, before the folder has a brand.json)."""
    brand = {}
    brand_file = folder / "brand.json" if folder else None
    if brand_file and brand_file.exists():
        brand = json.loads(brand_file.read_text(encoding="utf-8"))
    own = [d for d in brand.get("own_domains") or [] if d]
    if not domain and own:
        domain = normalize_domain(own[0].split("/")[0])
    if not domain:
        raise ValueError(f"No domain: pass --domain or add own_domains to {brand_file or 'brand.json'}")
    domain = normalize_domain(domain)
    entry = next((v for k, v in (load_config().get("sites") or {}).items() if host_of(k) == domain), {})
    names = list(brand.get("any_names") or [])
    for b in (brand.get("brands") or {}).values():
        names += b.get("names") or []
    return {
        "domain": domain,
        "gsc_property": entry.get("gsc_property"),
        "ga4_property": entry.get("ga4_property_id"),
        "brand_names": sorted({n for n in names if n}, key=str.lower),
        "competitors": sorted((brand.get("competitors") or {}).keys()),
    }


def brand_regex(names: list[str]) -> str | None:
    """RE2 pattern for brand queries: each name, also without spaces, case-insensitive."""
    variants = set()
    for n in names:
        low = n.lower().strip()
        if len(low) >= 3:
            variants.update({re.escape(low), re.escape(low.replace(" ", ""))})
    # whole words only: "ion" must not match "solution". \b works in Search Console's RE2 and in Python.
    return r"(?i)\b(" + "|".join(sorted(variants)) + r")\b" if variants else None


# ---------------------------------------------------------------- Search Console

def _gsc_url(prop: str, path: str = "searchAnalytics/query") -> str:
    return f"{GSC}/{quote(prop, safe='')}/{path}"


def gsc_rows(session, prop: str, start: dt.date, end: dt.date, dimensions: list[str] | None = None,
             filters: list[dict] | None = None, limit: int = 1000, data_state: str = "final",
             order_by_clicks: bool = True, scope: str | None = None) -> list[dict]:
    """Search Analytics rows (web search), paginated up to `limit`. `scope="generativeAi"` returns
    Google's generative AI features alone; the default is everything, AI features included."""
    rows, start_row = [], 0
    while True:
        body = {"startDate": str(start), "endDate": str(end), "type": "web", "dataState": data_state,
                "rowLimit": min(25000, limit - len(rows)), "startRow": start_row}
        if scope:
            body["scope"] = scope
        if dimensions:
            body["dimensions"] = dimensions
        if filters:
            body["dimensionFilterGroups"] = [{"filters": filters}]
        r = session.post(_gsc_url(prop), json=body, timeout=TIMEOUT)
        r.raise_for_status()
        batch = r.json().get("rows") or []
        rows += batch
        if not dimensions or len(batch) < body["rowLimit"] or len(rows) >= limit:
            break
        start_row += len(batch)
    if order_by_clicks:
        rows.sort(key=lambda x: (-x.get("clicks", 0), -x.get("impressions", 0)))
    return rows


def _totals(rows: list[dict]) -> dict:
    clicks = sum(r.get("clicks", 0) for r in rows)
    impressions = sum(r.get("impressions", 0) for r in rows)
    weighted = sum(r.get("position", 0) * r.get("impressions", 0) for r in rows)
    return {"clicks": clicks, "impressions": impressions,
            "ctr": round(clicks / impressions, 4) if impressions else None,
            "position": round(weighted / impressions, 1) if impressions else None}


def gsc_totals(session, prop: str, start: dt.date, end: dt.date, brand: str | None = None,
               data_state: str = "final") -> dict:
    """Totals for the period, plus the brand / non-brand split when a brand pattern is given.

    Non-brand is total minus brand: Search Console leaves anonymized queries out of
    query-filtered results, so brand is counted directly and everything else is non-brand.
    """
    total = _totals(gsc_rows(session, prop, start, end, data_state=data_state))
    if brand:
        b = _totals(gsc_rows(session, prop, start, end, data_state=data_state,
                             filters=[{"dimension": "query", "operator": "includingRegex", "expression": brand}]))
        total.update({"brand_clicks": b["clicks"], "brand_impressions": b["impressions"],
                      "nonbrand_clicks": total["clicks"] - b["clicks"],
                      "nonbrand_impressions": total["impressions"] - b["impressions"]})
    return total


def gsc_by_month(session, prop: str, first_month: str, last_month: str, query_regex: str | None = None) -> dict[str, dict]:
    """Clicks, impressions, CTR and position per calendar month (one request, by date).
    With query_regex, only queries matching it (for the brand series)."""
    start, _ = month_range(first_month)
    _, end = month_range(last_month)
    filters = [{"dimension": "query", "operator": "includingRegex", "expression": query_regex}] if query_regex else None
    by = {}
    for r in gsc_rows(session, prop, start, end, dimensions=["date"], filters=filters, limit=1000, order_by_clicks=False):
        by.setdefault(r["keys"][0][:7], []).append(r)
    return {m: _totals(rs) for m, rs in sorted(by.items())}


# ---- Google's generative AI features (AI Overviews and AI Mode), from Search Console itself.
# The API reports them together through scope "generativeAi", grouped by date, page, country or
# device. It gives no queries and no positions for them, and has data from 2026-05-18 on.
# https://developers.google.com/webmaster-tools/v1/searchanalytics/query

GSC_AI_START = dt.date(2026, 5, 18)


def gsc_ai_totals(session, prop: str, start: dt.date, end: dt.date) -> dict | None:
    """Impressions and clicks in Google's AI features for the period, across every search (not only
    tracked questions). None when the period ends before Search Console has this data; `partial`
    when it starts before."""
    if end < GSC_AI_START:
        return None
    t = _totals(gsc_rows(session, prop, max(start, GSC_AI_START), end, scope="generativeAi"))
    return {"impressions": t["impressions"], "clicks": t["clicks"], "ctr": t["ctr"], "partial": start < GSC_AI_START}


def gsc_ai_by_month(session, prop: str, first_month: str, last_month: str) -> dict[str, dict]:
    """AI-feature impressions and clicks per calendar month. Months before the data starts are left
    out; later months with nothing are zero."""
    start, end = month_range(first_month)[0], month_range(last_month)[1]
    if end < GSC_AI_START:
        return {}
    by: dict[str, dict] = {}
    month = max(first_month, str(GSC_AI_START)[:7])
    while month <= last_month:
        by[month] = {"impressions": 0, "clicks": 0}
        month = shift_month(month, 1)
    for r in gsc_rows(session, prop, max(start, GSC_AI_START), end, dimensions=["date"], limit=1000,
                      order_by_clicks=False, scope="generativeAi"):
        m = by.get(r["keys"][0][:7])
        if m is not None:
            m["impressions"] += r.get("impressions", 0)
            m["clicks"] += r.get("clicks", 0)
    return by


def gsc_ai_pages(session, prop: str, start: dt.date, end: dt.date, n: int = 10) -> list[dict]:
    """The pages Google's AI features linked to most, by impressions."""
    if end < GSC_AI_START:
        return []
    rows = gsc_rows(session, prop, max(start, GSC_AI_START), end, dimensions=["page"], limit=1000,
                    order_by_clicks=False, scope="generativeAi")
    rows.sort(key=lambda r: (-r.get("impressions", 0), -r.get("clicks", 0)))
    return [{"page": r["keys"][0], "impressions": r.get("impressions", 0), "clicks": r.get("clicks", 0)} for r in rows[:n]]


def gsc_movers(session, prop: str, cur: tuple[dt.date, dt.date], prev: tuple[dt.date, dt.date],
               dimension: str, n: int = 10, limit: int = 2000) -> dict:
    """Biggest click gains and losses for 'query' or 'page' between two periods."""
    now = {r["keys"][0]: r for r in gsc_rows(session, prop, *cur, dimensions=[dimension], limit=limit)}
    then = {r["keys"][0]: r for r in gsc_rows(session, prop, *prev, dimensions=[dimension], limit=limit)}
    diffs = []
    for key in set(now) | set(then):
        a, b = now.get(key, {}), then.get(key, {})
        diffs.append({"key": key, "clicks": a.get("clicks", 0), "clicks_before": b.get("clicks", 0),
                      "change": a.get("clicks", 0) - b.get("clicks", 0),
                      "position": round(a["position"], 1) if a.get("position") else None,
                      "position_before": round(b["position"], 1) if b.get("position") else None,
                      "impressions": a.get("impressions", 0)})
    diffs.sort(key=lambda d: d["change"])
    return {"gained": [d for d in reversed(diffs) if d["change"] > 0][:n],
            "lost": [d for d in diffs if d["change"] < 0][:n]}


def gsc_query_table(session, prop: str, start: dt.date, end: dt.date, limit: int = 25000) -> list[dict]:
    """Every query the site appeared for in the period (up to `limit`), most clicks first."""
    return [{"query": r["keys"][0], "clicks": r["clicks"], "impressions": r["impressions"], "position": round(r["position"], 1)}
            for r in gsc_rows(session, prop, start, end, dimensions=["query"], limit=limit)]


# Words that mark a search as close to a purchase, and the ways a typed question starts. English only:
# in other languages the length rule still finds the long, conversational searches.
BUYING_WORDS = re.compile(r"\b(best|top|vs|versus|compare|comparison|alternatives?|reviews?|costs?|prices?|pricing|cheap|"
                          r"affordable|near me|worth it|legit)\b", re.I)
QUESTION_START = re.compile(r"^(how|what|why|which|who|where|when|can|could|does|do|is|are|should|will)\b", re.I)


def query_evidence(table: list[dict], brand: str | None = None) -> dict[str, list[dict]]:
    """Sort a query table into the evidence the baseline inputs are drafted from, most impressions first.

    brand      searches that name the brand
    questions  non-brand searches typed as a question, or seven words or longer. Search Console gives
               no queries for Google's AI features, so these are the nearest evidence of what people
               ask an AI assistant
    buying     non-brand searches with a buying word (best, vs, cost, reviews, near me, ...)
    other      the rest of the non-brand searches
    A search can be both a question and a buying search."""
    brand_re = re.compile(brand) if brand else None
    out: dict[str, list[dict]] = {"brand": [], "questions": [], "buying": [], "other": []}
    for row in table:
        q = row["query"]
        if brand_re and brand_re.search(q):
            out["brand"].append(row)
            continue
        question = bool(QUESTION_START.match(q)) or len(q.split()) >= 7
        buying = bool(BUYING_WORDS.search(q))
        if question:
            out["questions"].append(row)
        if buying:
            out["buying"].append(row)
        if not (question or buying):
            out["other"].append(row)
    for rows in out.values():
        rows.sort(key=lambda r: (-r["impressions"], -r["clicks"]))
    return out


def ranking_distribution(table: list[dict]) -> dict:
    """How many queries sit in each band of average position (rounded to the nearest whole position)."""
    bands = {"top3": 0, "p4_10": 0, "p11_20": 0, "p21_plus": 0}
    for r in table:
        p = r["position"]
        bands["top3" if p < 3.5 else "p4_10" if p < 10.5 else "p11_20" if p < 20.5 else "p21_plus"] += 1
    bands["top10"] = bands["top3"] + bands["p4_10"]
    bands["queries"] = len(table)
    return bands


def read_keywords(folder: Path) -> list[dict]:
    """The tracked searches in keywords.csv (keyword,page,priority,notes). Blank and # lines are skipped."""
    path = folder / "keywords.csv"
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8-sig") as f:   # -sig: a file saved from Excel starts with a byte-order mark
        rows = [{k: (v or "").strip() for k, v in row.items() if k} for row in csv.DictReader(f)]
    return [r for r in rows if r.get("keyword") and not r["keyword"].startswith("#")]


def tracked_keywords(keywords: list[dict], now: list[dict], before: list[dict]) -> list[dict]:
    """Each tracked keyword's position and clicks in two query tables (exact match, case-insensitive)."""
    cur = {r["query"].lower(): r for r in now}
    prev = {r["query"].lower(): r for r in before}
    out = []
    for k in keywords:
        a, b = cur.get(k["keyword"].lower()), prev.get(k["keyword"].lower())
        out.append({"keyword": k["keyword"], "priority": k.get("priority") or "", "page": k.get("page") or "",
                    "position": a["position"] if a else None, "position_before": b["position"] if b else None,
                    "clicks": a["clicks"] if a else 0, "impressions": a["impressions"] if a else 0})
    return out


def gsc_sitemaps(session, prop: str) -> list[dict]:
    r = session.get(_gsc_url(prop, "sitemaps"), timeout=TIMEOUT)
    r.raise_for_status()
    return [{"path": s.get("path"), "errors": int(s.get("errors", 0)), "warnings": int(s.get("warnings", 0)),
             "last_downloaded": s.get("lastDownloaded"), "pending": s.get("isPending", False)}
            for s in r.json().get("sitemap") or []]


def url_inspect(session, prop: str, url: str) -> dict:
    """Index status of one URL. Quota: 2,000 a day per property."""
    r = session.post(INSPECT, json={"inspectionUrl": url, "siteUrl": prop}, timeout=TIMEOUT)
    if not r.ok:
        return {"url": url, "error": f"HTTP {r.status_code}"}
    s = (r.json().get("inspectionResult") or {}).get("indexStatusResult") or {}
    return {"url": url, "verdict": s.get("verdict"), "coverage": s.get("coverageState"),
            "last_crawl": s.get("lastCrawlTime"), "robots": s.get("robotsTxtState"),
            "fetch": s.get("pageFetchState"), "indexing": s.get("indexingState")}


# ---------------------------------------------------------------- GA4

def ga4_report(session, prop: str, ranges: list[tuple[dt.date, dt.date]], dimensions: list[str],
               metrics: list[str], limit: int = 10000) -> list[dict]:
    """GA4 Data API runReport. With several ranges, each row carries 'dateRange' (date_range_0, ...)."""
    body = {"dateRanges": [{"startDate": str(a), "endDate": str(b)} for a, b in ranges],
            "dimensions": [{"name": d} for d in dimensions], "metrics": [{"name": m} for m in metrics],
            "limit": limit}
    r = session.post(f"{GA4}/{prop}:runReport", json=body, timeout=TIMEOUT)
    r.raise_for_status()
    data = r.json()
    dims = [h["name"] for h in data.get("dimensionHeaders") or []]
    mets = [h["name"] for h in data.get("metricHeaders") or []]
    return [{**dict(zip(dims, (v["value"] for v in row["dimensionValues"]))),
             **{m: float(v["value"]) for m, v in zip(mets, row["metricValues"])}}
            for row in data.get("rows") or []]


def ga4_coverage(session, prop: str, start: dt.date, end: dt.date) -> dict:
    """Which days of the period GA4 has data for, and whether it was already recording in the 30 days before.
    A property set up mid-period has partial numbers; a quiet site with no visits on the 1st does not."""
    rows = ga4_report(session, prop, [(start - dt.timedelta(days=30), end)], ["date"], ["sessions"])
    days = sorted(dt.date(int(r["date"][:4]), int(r["date"][4:6]), int(r["date"][6:])) for r in rows)
    inside = [d for d in days if d >= start]
    return {"first": str(inside[0]) if inside else None, "days": len(inside), "period_days": (end - start).days + 1,
            "recording_before": any(d < start for d in days)}


def ga4_channels(session, prop: str, start: dt.date, end: dt.date) -> dict[str, dict]:
    """Sessions, key events, purchases and purchase revenue by default channel group. Revenue is in the
    property's own currency, and is zero for a site that doesn't send ecommerce events."""
    rows = ga4_report(session, prop, [(start, end)], ["sessionDefaultChannelGroup"],
                      ["sessions", "keyEvents", "ecommercePurchases", "purchaseRevenue"])
    return {r["sessionDefaultChannelGroup"]: {"sessions": int(r["sessions"]), "key_events": int(r["keyEvents"]),
                                              "purchases": int(r["ecommercePurchases"]), "revenue": round(r["purchaseRevenue"], 2)}
            for r in rows}


def ga4_ai_sessions(session, prop: str, start: dt.date, end: dt.date) -> dict:
    """AI assistant visits: GA4's AI Assistant channel plus Referral sessions from known AI hosts."""
    rows = ga4_report(session, prop, [(start, end)], ["sessionDefaultChannelGroup", "sessionSource"],
                      ["sessions", "keyEvents", "purchaseRevenue"])
    by_source, channel, referral, key_events, revenue = {}, 0, 0, 0, 0.0
    for r in rows:
        group, source = r["sessionDefaultChannelGroup"], (r["sessionSource"] or "").lower()
        is_ai_channel = group.lower().startswith("ai")
        is_ai_referral = group == "Referral" and AI_HOSTS.search(source)
        if is_ai_channel or is_ai_referral:
            by_source[source] = by_source.get(source, 0) + int(r["sessions"])
            channel += int(r["sessions"]) if is_ai_channel else 0
            referral += int(r["sessions"]) if is_ai_referral else 0
            key_events += int(r["keyEvents"])
            revenue += r["purchaseRevenue"]
    return {"sessions": channel + referral, "ai_assistant_channel": channel, "ai_referral_other": referral,
            "key_events": key_events, "revenue": round(revenue, 2),
            "by_source": dict(sorted(by_source.items(), key=lambda kv: -kv[1]))}


def ga4_ai_landing_pages(session, prop: str, start: dt.date, end: dt.date, n: int = 10) -> list[dict]:
    """The pages AI assistants send visitors to, most sessions first."""
    rows = ga4_report(session, prop, [(start, end)], ["sessionDefaultChannelGroup", "sessionSource", "landingPage"], ["sessions"])
    pages: dict[str, int] = {}
    for r in rows:
        group, source = r["sessionDefaultChannelGroup"], (r["sessionSource"] or "").lower()
        if group.lower().startswith("ai") or (group == "Referral" and AI_HOSTS.search(source)):
            pages[r["landingPage"] or "(not set)"] = pages.get(r["landingPage"] or "(not set)", 0) + int(r["sessions"])
    return [{"page": k, "sessions": v} for k, v in sorted(pages.items(), key=lambda kv: -kv[1])[:n]]


def ga4_by_month(session, prop: str, first_month: str, last_month: str) -> dict[str, dict]:
    """Organic Search sessions and key events per month."""
    start, _ = month_range(first_month)
    _, end = month_range(last_month)
    rows = ga4_report(session, prop, [(start, end)], ["yearMonth", "sessionDefaultChannelGroup"],
                      ["sessions", "keyEvents"])
    out: dict[str, dict] = {}
    for r in rows:
        m = f"{r['yearMonth'][:4]}-{r['yearMonth'][4:]}"
        slot = out.setdefault(m, {"sessions": 0, "organic_sessions": 0, "organic_key_events": 0, "key_events": 0})
        slot["sessions"] += int(r["sessions"])
        slot["key_events"] += int(r["keyEvents"])
        if r["sessionDefaultChannelGroup"] == "Organic Search":
            slot["organic_sessions"] += int(r["sessions"])
            slot["organic_key_events"] += int(r["keyEvents"])
    return dict(sorted(out.items()))


# ---------------------------------------------------------------- Bing

def _bing_day(value: str) -> dt.date | None:
    m = re.search(r"-?\d+", value or "")
    return dt.datetime.fromtimestamp(int(m.group()) / 1000, dt.timezone.utc).date() if m else None


def bing_traffic(domain: str, start: dt.date, end: dt.date) -> dict:
    """Bing clicks and impressions in the period, summed over the account's sites for this domain."""
    key = read_env().get("BING_WEBMASTER_API_KEY")
    if not key:
        return {"ok": False, "detail": "BING_WEBMASTER_API_KEY not set (environment or ~/.env)"}
    r = requests.get(f"{BING}/GetUserSites", params={"apikey": key}, timeout=TIMEOUT)
    if not r.ok:
        return {"ok": False, "detail": f"HTTP {r.status_code}"}
    sites = [s["Url"] for s in r.json().get("d") or [] if host_of(s.get("Url", "")) == domain]
    if not sites:
        return {"ok": False, "detail": "site not in the Bing account"}
    clicks = impressions = days = 0
    for site in sites:
        stats = requests.get(f"{BING}/GetRankAndTrafficStats", params={"apikey": key, "siteUrl": site}, timeout=TIMEOUT)
        for row in (stats.json().get("d") or []) if stats.ok else []:
            day = _bing_day(row.get("Date", ""))
            if day and start <= day <= end:
                days += 1
                clicks += row.get("Clicks", 0)
                impressions += row.get("Impressions", 0)
    if not days:  # Bing keeps about six months: an older period has no data, which is not zero clicks
        return {"ok": False, "detail": "Bing has no data for this period"}
    return {"ok": True, "sites": sites, "clicks": clicks, "impressions": impressions}


# ---------------------------------------------------------------- what a page tells Google's crawler

ROBOTS_META = re.compile(r"<meta[^>]+name=[\"'](robots|googlebot)[\"'][^>]*>", re.I)
BLOCKING = ("noindex", "none", "nosnippet", "max-snippet:0")
VALUED = ("max-snippet", "max-image-preview", "max-video-preview", "unavailable_after")   # directives that carry a value


def directives(header: str, html: str) -> set[str]:
    """What applies to Google in an X-Robots-Tag header value and a page's robots and googlebot meta tags."""
    found, applies = [], True
    for part in header.split(","):
        named = re.match(r"\s*([a-z0-9_-]+)\s*:\s*(.*)", part, re.I)
        if named and named.group(1).lower() not in VALUED:      # "bingbot: noindex" is a rule for that crawler only
            applies, part = named.group(1).lower().startswith("google"), named.group(2)
        if applies:
            found.append(part)
    for tag in ROBOTS_META.finditer(html):
        content = re.search(r"content=[\"']([^\"']*)[\"']", tag.group(0), re.I)
        if content:
            found += content.group(1).split(",")
    return {d.strip().lower().replace(" ", "") for d in found if d.strip()}


def canonical_of(page: str) -> str | None:
    """The page's rel=canonical URL."""
    for tag in re.finditer(r"<link\b[^>]*>", page, re.I):
        if re.search(r"rel=[\"']?canonical[\"']?", tag.group(0), re.I):
            href = re.search(r"href=[\"']([^\"']+)[\"']", tag.group(0), re.I)
            return html.unescape(href.group(1)).strip() if href else None      # &amp; in the HTML is & in the URL
    return None


# ---------------------------------------------------------------- real-user speed (Chrome UX Report)

def _number(value) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return None if number != number else number          # Chrome writes a missing week as null or "NaN"


def crux_history(domain: str) -> dict:
    """Core Web Vitals as Chrome's real users saw them: the 75th percentile of LCP, INP and CLS for the
    whole site, one reading per 28-day window, oldest first (about nine months back). Phones when Chrome
    has enough phone visits, else every device. Free, and needs only the Google API key."""
    key = load_config().get("api_key")
    if not key:
        return {"ok": False, "detail": "no Google API key in google-api.json"}
    for devices in ("PHONE", None):
        for origin in (f"https://{domain}", f"https://www.{domain}"):
            body = {"origin": origin, "metrics": [name for name, _, _ in CWV.values()], "collectionPeriodCount": 40}
            if devices:
                body["formFactor"] = devices
            r = requests.post(CRUX, headers={"X-Goog-Api-Key": key}, json=body, timeout=TIMEOUT)
            if r.status_code == 404:        # Chrome has too few visits from this origin to publish anything
                continue
            if not r.ok:
                return {"ok": False, "detail": f"HTTP {r.status_code}"}
            record = r.json().get("record") or {}
            ends = [dt.date(d["lastDate"]["year"], d["lastDate"]["month"], d["lastDate"]["day"])
                    for d in record.get("collectionPeriods") or []]
            series = {ours: ((record.get("metrics") or {}).get(name) or {}).get("percentilesTimeseries", {}).get("p75s") or []
                      for ours, (name, _, _) in CWV.items()}
            periods = [{"end": str(end), **{ours: _number(values[i]) if i < len(values) else None for ours, values in series.items()}}
                       for i, end in enumerate(ends)]
            return {"ok": True, "origin": origin, "devices": "phones" if devices else "all devices", "periods": periods}
    return {"ok": False, "detail": "Chrome has too few visits from this site to report real-user speed"}


def cwv_at(history: dict, end: dt.date) -> dict:
    """The reading for the 28 days that ended on or just before `end`: {} when Chrome has none that early."""
    if not history.get("ok"):
        return {}
    upto = [p for p in history["periods"] if p["end"] <= str(end) and any(p[k] is not None for k in CWV)]
    if not upto or (end - dt.date.fromisoformat(upto[-1]["end"])).days > 14:
        return {}
    return {**{k: upto[-1][k] for k in CWV}, "cwv_window_end": upto[-1]["end"], "cwv_devices": history["devices"]}


def cwv_status(metric: str, value: float | None) -> str:
    if value is None:
        return "n/a"
    _, good, poor = CWV[metric]
    return "Good" if value <= good else ("Needs improvement" if value <= poor else "Poor")


# ---------------------------------------------------------------- Google updates

def google_updates(start: dt.date, end: dt.date) -> list[dict]:
    """Ranking updates from Google's Search Status Dashboard that began in the period."""
    try:
        r = requests.get(GOOGLE_STATUS, timeout=TIMEOUT)
        r.raise_for_status()
        incidents = r.json()
    except (requests.RequestException, ValueError):
        return []
    out = []
    for i in incidents:
        if i.get("service_name") != "Ranking":
            continue
        day = dt.date.fromisoformat(i["begin"][:10])
        if start <= day <= end:
            out.append({"date": str(day), "name": i.get("external_desc", ""),
                        "url": "https://status.search.google.com/" + i.get("uri", "")})
    return sorted(out, key=lambda x: x["date"])
