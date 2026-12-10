"""Compute the metric catalog (references/metrics.md) for a client folder and a set of months.

Shared by targets.py and report_data.py so a target and a report always measure the same thing.
"""

from __future__ import annotations

import csv
import datetime as dt
import functools
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILLS = HERE.parents[1]
sys.path.insert(0, str(SKILLS / "seo-client-setup" / "scripts"))
sys.path.insert(0, str(SKILLS / "action-plan" / "scripts"))

import requests  # noqa: E402

import search_data as sd  # noqa: E402
from common import GA_SCOPE, GSC_SCOPE, SEO_SCRIPTS, google_session, read_env  # noqa: E402

LOWER_IS_BETTER = {"avg_position", "cwv_lcp_ms", "cwv_inp_ms", "cwv_cls"}
RATES = {"ctr", "ai_named_rate", "ai_cited_rate", "ai_share_of_voice", "ai_recommended_rate",
         "aio_shown_rate", "aio_named_rate", "aio_cited_rate", "local_pack_shown_rate", "local_pack_listed_rate"}
MONEY = {"organic_revenue", "ai_referral_revenue"}          # in the GA4 property's own currency
GA4_METRICS = {"organic_sessions", "organic_key_events", "organic_revenue", "organic_purchases",
               "ai_referral_sessions", "ai_referral_revenue"}
PANEL_PREFIXES = ("ai_named", "ai_cited", "ai_share", "ai_recommended", "aio_", "local_pack_")
# Hand-entered numbers that are a reading on a day, not a count over a period: a quarter takes its last month's.
SNAPSHOTS = {"gbp_reviews", "gbp_rating", "gsc_linking_sites"}          # a reading on the day, never summed over a quarter
LABELS = {
    "organic_key_events": "Key events from organic search",          # GA4's Organic Search channel: every search engine
    "organic_sessions": "Visits from organic search",
    "organic_revenue": "Revenue from organic search",
    "organic_purchases": "Purchases from organic search",
    "ai_referral_sessions": "Visits from AI assistants",
    "ai_referral_revenue": "Revenue from AI assistant visits",
    "organic_clicks": "Clicks from Google search",
    "nonbrand_clicks": "Non-brand clicks from Google",
    "impressions": "Google search impressions",
    "ctr": "Click-through rate",
    "avg_position": "Average Google position",
    "bing_clicks": "Clicks from Bing",
    "ai_named_rate": "AI answers naming us",
    "ai_cited_rate": "AI answers citing our pages",
    "ai_share_of_voice": "AI share of voice",
    "ai_recommended_rate": "AI answers recommending us",
    "google_ai_impressions": "Impressions in Google's AI features",
    "google_ai_clicks": "Clicks from Google's AI features",
    "aio_shown_rate": "Questions showing a Google AI Overview",
    "aio_named_rate": "AI Overviews naming us",
    "aio_cited_rate": "AI Overviews citing our pages",
    "local_pack_shown_rate": "Questions showing a map pack",
    "local_pack_listed_rate": "Map packs listing us",
    "queries_top3": "Queries in Google's top 3",
    "queries_top10": "Queries in Google's top 10",
    "tracked_top10": "Tracked keywords in the top 10",
    "referring_domains": "Referring domains",
    "cwv_lcp_ms": "Loading speed for real visitors (LCP)",          # Chrome's field data, 75th percentile, 28 days
    "cwv_inp_ms": "Responsiveness for real visitors (INP)",
    "cwv_cls": "Visual stability for real visitors (CLS)",
}
# Numbers that only a dashboard shows, entered by hand under these names so every report labels them the same way.
MANUAL_LABELS = {
    "gbp_calls": "Calls from the Business Profile",
    "gbp_directions": "Direction requests (Business Profile)",
    "gbp_website_clicks": "Website clicks from the Business Profile",
    "gbp_views": "Business Profile views",
    "gbp_bookings": "Bookings from the Business Profile",
    "gbp_messages": "Messages from the Business Profile",
    "gbp_reviews": "Google reviews, total",
    "gbp_rating": "Google review rating",
    "bing_ai_citations": "Citations in Bing's AI answers",
    "chatgpt_mentions": "Mentions in ChatGPT (Business Hub)",
    "chatgpt_clicks": "Website clicks from ChatGPT (Business Hub)",
    "gsc_linking_sites": "Sites linking to the site (Search Console)",
    "leads": "Leads",
    "revenue": "Revenue",
}
MANUAL_FILE = "metrics-manual.csv"
MANUAL_FIELDS = ["period", "metric", "value"]


def label(metric: str) -> str:
    if metric.startswith("manual:"):
        return MANUAL_LABELS.get(metric[7:]) or metric[7:].replace("_", " ").replace("-", " ").capitalize()
    return LABELS.get(metric, metric)
DEFAULT_KPIS = ["organic_key_events", "organic_sessions", "nonbrand_clicks", "organic_clicks",
                "google_ai_clicks", "ai_referral_sessions", "ai_named_rate"]
TARGET_FIELDS = ["metric", "baseline", "baseline_period", "target", "stretch", "due", "owner", "notes"]


def session():
    s = google_session([GSC_SCOPE, GA_SCOPE])
    if s is None:
        sys.exit("Google service account not configured: run seo-client-setup's setup_check.py")
    return s


# ---------------------------------------------------------------- panel runs

def panel_days(folder: Path) -> list[str]:
    audits = folder / "audits"
    if not audits.exists():
        return []
    return sorted(d.name for d in audits.iterdir() if (d / "panel-raw.jsonl").exists())


_PANEL_CACHE: dict = {}


def panel_summary(folder: Path, day: str, compare: str | None = None) -> dict:
    """A run's scored summary, from ai-visibility's report.py. Scored once per process, so the numbers
    always come from the current rules, and printed rather than saved, so the summary files a run
    already has (with their own comparison) are left as they are."""
    key = (str(folder), day, compare)
    if key not in _PANEL_CACHE:
        script = SKILLS / "ai-visibility" / "scripts" / "report.py"
        cmd = ["uv", "run", "--quiet", str(script), str(folder), day, "--print-json"]
        if compare:
            cmd += ["--compare", compare]
        done = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        if done.returncode:
            raise RuntimeError(f"Scoring the {day} panel failed: {(done.stderr or done.stdout)[-300:]}")
        _PANEL_CACHE[key] = json.loads(done.stdout)
    return _PANEL_CACHE[key]


def panel_for(folder: Path, end: dt.date) -> tuple[str | None, str | None]:
    """The latest panel run on or before `end`, and the run before it."""
    days = [d for d in panel_days(folder) if d <= str(end)]
    return (days[-1] if days else None, days[-2] if len(days) > 1 else None)


def panel_metrics(summary: dict) -> dict:
    n = summary.get("answers") or 0
    share = lambda r: round(r["k"] / r["n"], 4) if r and r.get("n") else None  # noqa: E731
    google = summary.get("google") or {}
    pack = google.get("local_pack") or {}
    return {"local_pack_shown_rate": share(pack.get("shown")), "local_pack_listed_rate": share(pack.get("ours")),
            "ai_named_rate": round(summary["named"] / n, 4) if n else None,
            "ai_cited_rate": round(summary["cited"] / n, 4) if n else None,
            "ai_share_of_voice": (summary.get("share_of_voice") or {}).get("value"),
            "ai_recommended_rate": share((summary.get("review") or {}).get("recommended")),
            "aio_shown_rate": share(google.get("shown")), "aio_named_rate": share(google.get("named")),
            "aio_cited_rate": share(google.get("cited"))}


# ---------------------------------------------------------------- numbers entered by hand

def read_manual(folder: Path) -> dict[str, dict[str, float]]:
    """metrics-manual.csv as {period: {name: value}}: numbers the kit can't pull (CRM leads, another analytics tool)."""
    path = folder / MANUAL_FILE
    out: dict[str, dict[str, float]] = {}
    if path.exists():
        with path.open(newline="", encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                try:
                    value = float(row["value"])
                    out.setdefault(row["period"].strip(), {})[row["metric"].strip()] = value
                except (KeyError, ValueError, AttributeError, TypeError):   # a short or hand-mangled row is skipped
                    continue
    return out


def set_manual(folder: Path, period: str, values: dict[str, float]) -> None:
    data = read_manual(folder)
    data.setdefault(period, {}).update(values)
    with (folder / MANUAL_FILE).open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(MANUAL_FIELDS)
        for per in sorted(data):
            for name in sorted(data[per]):
                w.writerow([per, name, plain_number(data[per][name])])


def plain_number(value: float) -> str:
    """A number as text with nothing lost: whole numbers without a decimal point, the rest in full."""
    value = float(value)
    return str(int(value)) if value.is_integer() else repr(value)


def is_snapshot(name: str) -> bool:
    return name in SNAPSHOTS or name.endswith("_rating")


def manual_values(folder: Path, period: str | None, months: list[str] | None) -> dict[str, float]:
    """manual:<name> values for a period: its own row; else, over its months, the sum when every month
    has one (calls, leads), or the latest month's reading for a snapshot (a rating, a review total)."""
    data = read_manual(folder)
    out = {f"manual:{k}": v for k, v in data.get(period or "", {}).items()}
    for name in {n for m in months or [] for n in data.get(m, {})}:
        if f"manual:{name}" in out:
            continue
        have = [m for m in months or [] if name in data.get(m, {})]
        if is_snapshot(name):
            out[f"manual:{name}"] = data[have[-1]][name]
        elif len(have) == len(months or []):
            out[f"manual:{name}"] = sum(data[m][name] for m in months)
    return out


# ---------------------------------------------------------------- links (paid, optional)

def referring_domains(domain: str) -> dict:
    """DataForSEO backlinks summary: about $0.02, through the shared budget check."""
    env = read_env()
    creds = {k: env.get(k, "") for k in ("DATAFORSEO_USERNAME", "DATAFORSEO_PASSWORD")}
    if not all(creds.values()):
        return {"ok": False, "detail": "DataForSEO credentials missing"}
    costs = SEO_SCRIPTS / "dataforseo_costs.py"

    def budget(args):
        if not costs.exists():
            return {"status": "approved"}
        p = subprocess.run([sys.executable, str(costs), *args], capture_output=True, text=True,
                           env={**os.environ, **creds}, timeout=60)
        try:
            return json.loads(p.stdout or "{}")
        except json.JSONDecodeError:
            return {"status": "error"}

    if budget(["check", "backlinks_summary", "--count", "1"]).get("status") != "approved":
        return {"ok": False, "detail": "the DataForSEO budget check did not approve the call"}
    r = requests.post("https://api.dataforseo.com/v3/backlinks/summary/live",
                      auth=(creds["DATAFORSEO_USERNAME"], creds["DATAFORSEO_PASSWORD"]),
                      json=[{"target": domain, "include_subdomains": True, "internal_list_limit": 1}], timeout=120)
    task = (r.json().get("tasks") or [{}])[0] if r.ok else {}
    result = (task.get("result") or [{}])[0]
    if task.get("cost"):                               # a failed request costs nothing, so it is not logged
        budget(["log", "backlinks_summary", f"{task['cost']:.4f}", "--note", f"search-reporting links, {domain}"])
    if not result:
        return {"ok": False, "detail": task.get("status_message") or f"HTTP {r.status_code}"}
    return {"ok": True, "referring_domains": result.get("referring_domains"), "backlinks": result.get("backlinks")}


# ---------------------------------------------------------------- one period

def collect(folder: Path, site: dict, s, start: dt.date, end: dt.date, links: bool = False,
            period: str | None = None, months: list[str] | None = None, keep_queries: bool = False) -> dict:
    """Every catalog metric for one period (a month or a quarter). `period` and `months` name the period
    for numbers entered by hand; `keep_queries` returns the query table too, under "query_table"."""
    out: dict = {"period": f"{start} to {end}", "notes": []}
    out.update(manual_values(folder, period, months))
    brand = sd.brand_regex(site["brand_names"])
    if site["gsc_property"]:
        try:
            g = sd.gsc_totals(s, site["gsc_property"], start, end, brand)
            out.update({"organic_clicks": g["clicks"], "impressions": g["impressions"], "ctr": g["ctr"],
                        "avg_position": g["position"], "nonbrand_clicks": g.get("nonbrand_clicks"),
                        "brand_clicks": g.get("brand_clicks")})
            table = sd.gsc_query_table(s, site["gsc_property"], start, end)
            if table:  # no rows means Search Console has nothing for the period, which is not zero rankings
                ranking = sd.ranking_distribution(table)
                out.update({"queries_top3": ranking["top3"], "queries_top10": ranking["top10"], "ranking": ranking})
                keywords = sd.read_keywords(folder)
                if keywords:
                    tracked = sd.tracked_keywords(keywords, table, [])
                    out["tracked_top10"] = sum(1 for k in tracked if k["position"] is not None and k["position"] < 10.5)
            if keep_queries:
                out["query_table"] = table
        except requests.HTTPError as exc:
            out["notes"].append(f"Search Console query failed (HTTP {exc.response.status_code}): check the service account still has access")
        try:  # Google's own count of its AI features (AI Overviews and AI Mode), for every search
            ai = sd.gsc_ai_totals(s, site["gsc_property"], start, end)
            if ai:
                out.update({"google_ai_impressions": ai["impressions"], "google_ai_clicks": ai["clicks"],
                            "google_ai_partial": ai["partial"]})
                if ai["partial"]:
                    out["notes"].append(f"Search Console's AI-feature numbers start on {sd.GSC_AI_START}, so this period's are partial")
        except requests.HTTPError as exc:
            out["notes"].append(f"Search Console's AI-feature query failed (HTTP {exc.response.status_code})")
    else:
        out["notes"].append("Search Console is not connected for this site")
    if site["ga4_property"]:
        try:
            ch = sd.ga4_channels(s, site["ga4_property"], start, end)
            ai = sd.ga4_ai_sessions(s, site["ga4_property"], start, end)
            organic = ch.get("Organic Search", {})
            out.update({"organic_sessions": organic.get("sessions", 0), "organic_key_events": organic.get("key_events", 0),
                        "organic_revenue": organic.get("revenue", 0), "organic_purchases": organic.get("purchases", 0),
                        "ai_referral_sessions": ai["sessions"], "ai_referral_revenue": ai.get("revenue", 0),
                        "ai_sources": ai["by_source"], "channels": ch,
                        "all_key_events": sum(c["key_events"] for c in ch.values()),
                        "all_revenue": round(sum(c.get("revenue", 0) for c in ch.values()), 2)})
            if not ch:  # the property didn't exist yet, or recorded nothing: not measured, not zero
                for k in ("organic_sessions", "organic_key_events", "organic_revenue", "organic_purchases",
                          "ai_referral_sessions", "ai_referral_revenue", "all_key_events", "all_revenue"):
                    out[k] = None
                out["notes"].append("GA4 has no data for this period")
            else:
                cov = sd.ga4_coverage(s, site["ga4_property"], start, end)
                out["ga4_coverage"] = cov
                out["ga4_partial"] = bool(cov["first"] and cov["first"] > str(start) and not cov.get("recording_before"))
                if out["ga4_partial"]:
                    out["notes"].append(f"GA4 data starts on {cov['first']}: its numbers cover {cov['days']} of "
                                        f"{cov['period_days']} days, so they are partial")
        except requests.HTTPError as exc:
            out["notes"].append(f"GA4 query failed ({exc.response.status_code})")
    else:
        out["notes"].append("GA4 is not connected for this site")
    bing = sd.bing_traffic(site["domain"], start, end)
    if bing.get("ok"):
        out["bing_clicks"] = bing["clicks"]
    day, _ = panel_for(folder, end)
    if day:
        summary = panel_summary(folder, day)
        out.update(panel_metrics(summary))
        out["panel_day"] = day
    if links:
        rd = referring_domains(site["domain"])
        out["referring_domains"] = rd.get("referring_domains") if rd.get("ok") else None
    try:    # real-user speed is an extra reading: Chrome having none, or the API being off, costs nothing else
        out.update(sd.cwv_at(crux(site["domain"]), end))
    except requests.RequestException:
        pass
    return out


@functools.lru_cache(maxsize=8)
def crux(domain: str) -> dict:
    """One call per site per run: a report reads three periods from the same history."""
    return sd.crux_history(domain)


# ---------------------------------------------------------------- targets

def read_targets(folder: Path) -> list[dict]:
    path = folder / "targets.csv"
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8-sig") as f:
        return [{k: (r.get(k) or "").strip() for k in TARGET_FIELDS} for r in csv.DictReader(f)]


def _num(value) -> float | None:
    try:
        return float(str(value).replace(",", "").rstrip("%")) / (100 if str(value).strip().endswith("%") else 1)
    except (TypeError, ValueError):
        return None


def target_status(metric: str, actual, row: dict, period_end: dt.date) -> str:
    """The rule in references/metrics.md."""
    target, baseline = _num(row.get("target")), _num(row.get("baseline"))
    if actual is None:
        return "Not measured"
    if target is None:
        return "No target"
    lower = metric in LOWER_IS_BETTER
    if (actual <= target) if lower else (actual >= target):
        return "Achieved"
    if baseline is None or target == baseline or not row.get("due"):
        return "No baseline"          # progress can't be judged without a starting point and a date
    progress = (actual - baseline) / (target - baseline)
    try:
        first = sd.month_range(row["baseline_period"][:7])[1]
        due = dt.date.fromisoformat(row["due"])
        elapsed = min(1.0, max(0.0, (period_end - first).days / max(1, (due - first).days)))
    except (KeyError, ValueError):
        elapsed = 1.0
    if progress >= elapsed - 0.10:
        return "On track"
    return "At risk" if progress >= elapsed - 0.30 else "Behind"


def fmt(metric: str, value) -> str:
    if value is None:
        return "n/a"
    if metric.endswith("_rating"):
        return f"{value:.1f}"
    if metric.startswith("manual:"):
        return f"{value:,.0f}" if float(value).is_integer() else f"{value:,.2f}"
    if metric in RATES:
        return f"{value * 100:.1f}%" if value < 0.1 else f"{value * 100:.0f}%"
    if metric in MONEY:
        return f"{value:,.0f}" if abs(value) >= 1000 else f"{value:,.2f}"
    if metric == "avg_position":
        return f"{value:.1f}"
    if metric == "cwv_lcp_ms":
        return f"{value / 1000:.1f} s"
    if metric == "cwv_inp_ms":
        return f"{value:.0f} ms"
    if metric == "cwv_cls":
        return f"{value:.2f}"
    return f"{int(round(value)):,}"


def change(metric: str, now, before) -> str:
    if now is None or before is None:
        return "n/a"
    if metric in RATES:
        return f"{(now - before) * 100:+.1f} pts"
    if metric == "avg_position":
        d = now - before
        return "no change" if abs(d) < 0.05 else f"{d:+.1f} ({'better' if d < 0 else 'worse'})"
    if metric.endswith("_rating"):                      # a star rating moves in tenths, not in per cent
        return "no change" if abs(now - before) < 0.05 else f"{now - before:+.1f}"
    if metric in sd.CWV:                                # in the metric's own unit: a percentage of 0.02 says nothing
        d = now - before
        size = {"cwv_lcp_ms": (50, f"{d / 1000:+.1f} s"), "cwv_inp_ms": (5, f"{d:+.0f} ms"), "cwv_cls": (0.005, f"{d:+.2f}")}[metric]
        return "no change" if abs(d) < size[0] else f"{size[1]} ({'better' if d < 0 else 'worse'})"
    if now == before:
        return "no change"
    if before == 0:
        return "new" if now else "no change"
    return f"{(now - before) / before * 100:+.0f}%"
