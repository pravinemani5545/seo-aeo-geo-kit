# /// script
# requires-python = ">=3.10"
# dependencies = ["requests", "google-auth"]
# ///
"""Pull a client report's numbers and write its skeleton.

Usage (run with: uv run --quiet report_data.py ...):
  report_data.py <folder> --month YYYY-MM     [--domain D] [--links] [--manual name=value ...]
  report_data.py <folder> --quarter YYYY-Qn   [--domain D] [--links] [--manual name=value ...]

Writes <folder>/reports/<period>/data.json (every number the report uses, with its source and range)
and skeleton.md (the report with every table filled, chart placeholders, and <!-- WRITE: --> markers
where Claude writes the narrative). Copy skeleton.md to report.md, write the narrative, then render.py.
Rerunning refreshes data.json and skeleton.md and never touches report.md.

--manual name=value  a number the kit can't pull (leads from a CRM, visits from another analytics
                     tool). Stored in metrics-manual.csv for this period and reported as manual:<name>.
--links              adds referring domains from DataForSEO (about $0.02). Everything else is free.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import requests  # noqa: E402

from metrics_lib import (DEFAULT_KPIS, GA4_METRICS, MANUAL_LABELS, RATES, _num, change, collect, fmt, label, panel_days, panel_for, panel_summary,  # noqa: E402
                         read_targets, sd, session, set_manual, target_status)
from common import emit  # noqa: E402
import tracker  # noqa: E402  (action-plan's tracker, path set up by metrics_lib)

MONTH_NAMES = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
               "October", "November", "December"]
ENGINE_NAMES = {"chatgpt": "ChatGPT", "aimode": "Google AI Mode", "perplexity": "Perplexity", "gemini": "Gemini", "claude": "Claude"}
GOOGLE_AI_METRICS = {"google_ai_impressions", "google_ai_clicks"}   # Search Console has them from 2026-05-18


def month_label(m: str) -> str:
    y, mm = m.split("-")
    return f"{MONTH_NAMES[int(mm) - 1]} {y}"


def short_month(m: str) -> str:
    return month_label(m)[:3] + " " + m[:4]


def strip_scheme(url: str) -> str:
    return re.sub(r"^https?://", "", url)


# ---------------------------------------------------------------- periods

def periods(args) -> dict:
    if args.month:
        m = args.month
        prev, yoy = sd.shift_month(m, -1), sd.shift_month(m, -12)
        return {"kind": "monthly", "id": m, "label": month_label(m), "months": [m],
                "cur": sd.month_range(m), "prev": sd.month_range(prev), "yoy": sd.month_range(yoy),
                "prev_id": prev, "yoy_id": yoy, "prev_months": [prev], "yoy_months": [yoy],
                "prev_label": month_label(prev), "yoy_label": month_label(yoy)}
    q = args.quarter
    months = sd.quarter_months(q)
    prev_months = [sd.shift_month(m, -3) for m in months]
    yoy_months = [sd.shift_month(m, -12) for m in months]
    rng = lambda ms: (sd.month_range(ms[0])[0], sd.month_range(ms[-1])[1])  # noqa: E731
    y, n = q.split("-Q")
    py, pn = (int(y) - 1, 4) if n == "1" else (int(y), int(n) - 1)
    return {"kind": "quarterly", "id": q, "label": f"Q{n} {y}", "months": months, "cur": rng(months),
            "prev": rng(prev_months), "yoy": rng(yoy_months), "prev_id": f"{py}-Q{pn}", "yoy_id": f"{int(y) - 1}-Q{n}",
            "prev_months": prev_months, "yoy_months": yoy_months, "prev_label": f"Q{pn} {py}", "yoy_label": f"Q{n} {int(y) - 1}"}


# ---------------------------------------------------------------- gathering

def client_name(folder: Path, site: dict) -> str:
    """The name on the report: the first name in brand.json, then the client's CLAUDE.md title (unless it is
    a developer's file, whose first heading isn't a business name), then the domain."""
    brand = folder / "brand.json"
    if brand.exists():
        names = json.loads(brand.read_text(encoding="utf-8")).get("any_names") or []
        if names:
            return names[0]
    claude = folder / "CLAUDE.md"
    if claude.exists():
        m = re.search(r"^# (.+)$", claude.read_text(encoding="utf-8"), re.M)
        title = m.group(1).strip() if m else ""
        if title and "<" not in title and not re.search(r"claude\.md|^claude$|^agents?$|readme|^project|instructions", title, re.I):
            return title
    return site["domain"]


def scorecard(cur: dict, prev: dict, yoy: dict, judged: dict, targets: list[dict], period_end: dt.date) -> list[dict]:
    """One row per KPI: the targets' metrics (else the defaults that have a reading), plus numbers entered by hand."""
    metrics = [t["metric"] for t in targets] or [m for m in DEFAULT_KPIS if cur.get(m) is not None]
    if "organic_revenue" not in metrics and (cur.get("organic_revenue") or prev.get("organic_revenue")):
        metrics.insert(0, "organic_revenue")             # a store: money first, with or without a target on it
    # numbers entered by hand join the scorecard; Business Profile ones have their own section unless they are targets
    metrics += [k for k in cur if k.startswith("manual:") and k not in metrics and not k.startswith("manual:gbp_")]
    by_metric = {t["metric"]: t for t in targets}
    return [{"metric": m, "label": label(m), "cur": cur.get(m), "prev": prev.get(m), "yoy": yoy.get(m),
             "target": by_metric.get(m, {}).get("target") or None, "stretch": by_metric.get(m, {}).get("stretch") or None,
             "status": target_status(m, judged.get(m), by_metric[m], period_end) if m in by_metric else "No target"}
            for m in metrics]


def crawler_hits(folder: Path, start: dt.date, end: dt.date) -> dict | None:
    """AI crawler hits in the period, from the file search-monitoring's crawler_hits.py writes."""
    path = folder / "monitoring" / "ai-crawlers.json"
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    purpose = {bot: info.get("purpose") for bot, info in (data.get("bots") or {}).items()}
    by_purpose, by_bot, days = {}, {}, 0
    for day, bots in (data.get("by_day") or {}).items():
        if str(start) <= day <= str(end):
            days += 1
            for bot, hits in bots.items():
                by_bot[bot] = by_bot.get(bot, 0) + hits
                by_purpose[purpose.get(bot, "other")] = by_purpose.get(purpose.get(bot, "other"), 0) + hits
    if not days:
        return None
    return {"days": days, "by_purpose": by_purpose,
            "user_bots": {b: n for b, n in sorted(by_bot.items(), key=lambda kv: -kv[1]) if purpose.get(b) == "user"},
            "top_user_pages": (data.get("top_pages") or {}).get("user", [])[:5]}


def gather(folder: Path, p: dict, domain: str | None, links: bool) -> dict:
    site = sd.site_properties(folder, domain)
    s = session()
    cur = collect(folder, site, s, *p["cur"], links=links, period=p["id"], months=p["months"], keep_queries=True)
    prev = collect(folder, site, s, *p["prev"], period=p["prev_id"], months=p["prev_months"], keep_queries=True)
    yoy = collect(folder, site, s, *p["yoy"], period=p["yoy_id"], months=p["yoy_months"])
    queries_now, queries_before = cur.pop("query_table", []), prev.pop("query_table", [])
    last = p["months"][-1]
    first = sd.shift_month(last, -12)
    data = {"client": client_name(folder, site), "site": site,
            "period": p | {"cur": [str(x) for x in p["cur"]], "prev": [str(x) for x in p["prev"]], "yoy": [str(x) for x in p["yoy"]],
                           "unfinished": dt.date.today() <= p["cur"][1]},
            "generated": str(dt.date.today()), "values": {"cur": cur, "prev": prev, "yoy": yoy}, "notes": []}

    if site["gsc_property"] and cur.get("organic_clicks") is not None:
        try:
            total = sd.gsc_by_month(s, site["gsc_property"], first, last)
            brand_re = sd.brand_regex(site["brand_names"])
            brand = sd.gsc_by_month(s, site["gsc_property"], first, last, brand_re) if brand_re else {}
            try:      # an extra reading: its failure must not cost the series, the movers or the tables
                ai_months = sd.gsc_ai_by_month(s, site["gsc_property"], first, last)
            except requests.HTTPError as exc:
                ai_months = {}
                data["notes"].append(f"Search Console's AI-feature history could not be read (HTTP {exc.response.status_code})")
            data["series"] = [{"month": m, "clicks": t["clicks"], "impressions": t["impressions"],
                               "brand_clicks": brand.get(m, {}).get("clicks", 0),
                               "nonbrand_clicks": t["clicks"] - brand.get(m, {}).get("clicks", 0),
                               "ai_impressions": ai_months.get(m, {}).get("impressions"),
                               "ai_clicks": ai_months.get(m, {}).get("clicks")}
                              for m, t in total.items()]
            if cur.get("google_ai_impressions") is not None:
                try:
                    data["google_ai_pages"] = sd.gsc_ai_pages(s, site["gsc_property"], *p["cur"], n=8)
                except requests.HTTPError:
                    data["google_ai_pages"] = []
            data["movers"] = {d: sd.gsc_movers(s, site["gsc_property"], p["cur"], p["prev"], d, n=5) for d in ("query", "page")}
            data["top"] = {d: [{"key": r["keys"][0], "clicks": r["clicks"], "impressions": r["impressions"],
                                "ctr": r["ctr"], "position": round(r["position"], 1)}
                               for r in sd.gsc_rows(s, site["gsc_property"], *p["cur"], dimensions=[d], limit=20)]
                           for d in ("query", "page")}
        except requests.HTTPError as exc:
            data["notes"].append(f"Search Console detail queries failed (HTTP {exc.response.status_code})")
        keywords = sd.read_keywords(folder)
        data["rankings"] = {"cur": cur.get("ranking"), "prev": prev.get("ranking"),
                            "tracked": sd.tracked_keywords(keywords, queries_now, queries_before) if keywords else []}
        lag = (dt.date.today() - p["cur"][1]).days
        if lag < 0:
            data["notes"].append(f"This period hasn't ended (it ends {p['cur'][1]}); figures run to about "
                                 f"{dt.date.today() - dt.timedelta(days=3)}, so it reads as partial")
        elif lag < 3:
            data["notes"].append(f"The period ended {lag} day(s) ago; Search Console's final data lags about 2 days, so the last days are incomplete")
    if site["ga4_property"] and cur.get("channels"):
        try:
            data["ga4_series"] = sd.ga4_by_month(s, site["ga4_property"], first, last)
            data["ai_landing_pages"] = sd.ga4_ai_landing_pages(s, site["ga4_property"], *p["cur"], n=5)
        except requests.HTTPError as exc:
            data["notes"].append(f"GA4 detail queries failed (HTTP {exc.response.status_code})")
    if p["kind"] == "quarterly":
        data["monthly"] = {m: collect(folder, site, s, *sd.month_range(m), period=m, months=[m]) for m in p["months"]}
    data["crawlers"] = crawler_hits(folder, *p["cur"])

    # AI panel: the run for this period compared with the one before, and the recent runs as a trend
    day, before = panel_for(folder, p["cur"][1])
    data["panel_first"] = (panel_days(folder) or [None])[0]
    if day:
        summary = dict(panel_summary(folder, day, compare=before))
        brand = json.loads((folder / "brand.json").read_text(encoding="utf-8"))
        exclude = {d.split("/")[0] for d in brand.get("own_domains", [])}
        exclude |= {d.split("/")[0] for ds in (brand.get("competitors") or {}).values() for d in ds}
        summary["top_sources_independent"] = {h: n for h, n in summary.get("top_sources", {}).items()
                                              if not any(h == o or h.endswith("." + o) for o in exclude)}
        data["panel"] = summary
        data["panel_runs"] = []
        for d in [x for x in panel_days(folder) if x <= str(p["cur"][1])][-6:]:
            ps = panel_summary(folder, d)
            data["panel_runs"].append({"day": d, "answers": ps["answers"], "named": ps["named"], "cited": ps["cited"],
                                       "sov": (ps.get("share_of_voice") or {}).get("value")})

    # Plan progress and work
    plan = tracker.summarize(folder, p["id"] if p["kind"] == "monthly" else None)
    if p["kind"] == "quarterly":
        within = lambda d: any(d.startswith(m) for m in p["months"])  # noqa: E731
        plan["finished"] = [r for r in plan["finished"] if within(r.get("finished_date") or r["status_date"])]
        plan["work"] = [w for w in plan["work"] if within(w["date"])]
    data["plan"] = plan
    worklog = tracker.read_csv(folder / "worklog.csv", tracker.WORKLOG_FIELDS)
    work_by_month: dict[str, int] = {}
    for w in worklog:
        if w["type"] not in ("status", "report", "monitoring") and first <= w["date"][:7] <= last:
            work_by_month[w["date"][:7]] = work_by_month.get(w["date"][:7], 0) + 1
    updates = [u for u in sd.google_updates(sd.month_range(first)[0], p["cur"][1]) if re.search(r"core update", u["name"], re.I)]
    data["annotations"] = sorted(
        [{"month": u["date"][:7], "date": u["date"], "text": f"{u['name']} (Google)", "kind": "google", "url": u["url"]} for u in updates]
        + [{"month": m, "date": m, "text": f"{n} site change{'s' if n != 1 else ''} logged", "kind": "work"}
           for m, n in work_by_month.items()], key=lambda a: a["date"])

    # Targets and the scorecard. Targets are monthly figures, so a quarter is judged on its last month,
    # never on its three-month total.
    targets = read_targets(folder)
    judged = cur
    if p["kind"] == "quarterly":
        judged = dict(data["monthly"][p["months"][-1]])
        if judged.get("referring_domains") is None:      # a count as of now, read once for the quarter (--links)
            judged["referring_domains"] = cur.get("referring_domains")
        for t in targets:                                 # a number entered for the quarter can't be judged as a month
            if t["metric"].startswith("manual:") and judged.get(t["metric"]) is None and cur.get(t["metric"]) is not None:
                data["notes"].append(f"{label(t['metric'])} was entered for the quarter as a whole, so it can't be judged against its "
                                     f"monthly target: enter it per month (--month {p['months'][-1]} --manual "
                                     f"{t['metric'][7:]}=N) to get a status")
    data["scorecard"] = scorecard(cur, prev, yoy, judged, targets, p["cur"][1])
    data["targets"] = targets
    metrics = [k["metric"] for k in data["scorecard"]]

    # Full audits up to the period end
    audits = []
    for f in sorted((folder / "audits").glob("*-audit/audit-data.json")) if (folder / "audits").exists() else []:
        summary = json.loads(f.read_text(encoding="utf-8")).get("summary", {})
        audits.append({"date": f.parent.name[:10], "score": summary.get("health_score"),
                       "previous": summary.get("previous_score"), "previous_audit": summary.get("previous_audit")})
    data["audits"] = [a for a in audits if a["date"] <= str(p["cur"][1])]

    # Data notes
    notes = data["notes"]
    notes += [f"{n} ({p[key]})" for values, key in ((cur, "label"), (prev, "prev_label"), (yoy, "yoy_label")) for n in values["notes"]]
    if cur.get("all_key_events") == 0 and site["ga4_property"]:
        notes.append("GA4 recorded no key events at all in this period: conversions can't be measured until key events are set up")
    notes += [
        f"Google numbers are Search Console web search, final data, {p['cur'][0]} to {p['cur'][1]}; brand queries match "
        f"{', '.join(site['brand_names']) or 'no brand names'}, non-brand is the rest",
        "Rankings count the queries the site appeared for, by Search Console's average position rounded to a whole position (up to 25,000 queries)",
        "Google's click and impression totals include its AI features. The AI-feature numbers are Search Console's own count of "
        "AI Overviews and AI Mode together, for every search; Search Console gives no queries or positions for them, and has them "
        f"from {sd.GSC_AI_START} on",
        "Visits from AI assistants are GA4's AI Assistant channel plus Referral visits from known AI sites; AI apps that hide the referrer count as Direct",
    ]
    if cur.get("all_revenue"):
        notes.append("Revenue and purchases are GA4's purchase revenue and ecommerce purchases, in the property's currency, for the "
                     "sessions GA4 assigns to that channel")
    if cur.get("cwv_window_end"):
        notes.append("Site speed is the Chrome UX Report's 75th percentile for the site's origin over 28 days: real visits in Chrome, "
                     "not a lab test. Google uses these three measures in ranking, as one signal among many")
    if any(k.startswith("manual:gbp_") for k in cur):
        notes.append("Business Profile numbers are read off Google's Performance screen and entered by hand: Google gives no open API for them")
    if day:
        notes.append(f"AI answers come from the panel run of {day} ({data['panel']['answers']} non-branded answers across "
                     f"{len(data['panel']['by_engine'])} assistants), asked logged out from one country. Rates carry 95% intervals; "
                     "one run is noisy, and a change counts only when its interval excludes zero and the next run agrees")
    if any(m.startswith("manual:") for m in metrics):
        notes.append("Metrics marked as entered by hand come from metrics-manual.csv, as supplied by the client or the operator")
    return data


# ---------------------------------------------------------------- skeleton

def table(header: list[str], rows: list[list]) -> str:
    out = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    out += ["| " + " | ".join(str(c).replace("|", "/") for c in r) + " |" for r in rows]
    return "\n".join(out)


def partial(data: dict, metric: str, which: str) -> bool:
    """True when a source started recording partway through the period, so its number covers only part of it."""
    v = data["values"][which]
    return bool((metric in GA4_METRICS and v.get("ga4_partial")) or (metric in GOOGLE_AI_METRICS and v.get("google_ai_partial")))


def comparable(data: dict, metric: str, other: str) -> bool:
    """False when either period is partial for this metric: the two numbers cover different spans."""
    return not (partial(data, metric, "cur") or partial(data, metric, other))


def scorecard_md(data: dict) -> str:
    p = data["period"]
    rows = []
    for k in data["scorecard"]:
        m, target = k["metric"], _num(k["target"])

        def cell(which: str) -> str:
            text = fmt(m, k[which])
            return f"{text} (partial)" if k[which] is not None and partial(data, m, which) else text

        def delta(other: str) -> str:
            if k["cur"] is None or k[other] is None:
                return "n/a"
            if p.get("unfinished") and m not in RATES and m != "avg_position":
                return "period not finished"          # a part of a month against a whole one says nothing
            return change(m, k["cur"], k[other]) if comparable(data, m, other) else "not comparable"
        row = [k["label"], cell("cur"), cell("prev"), delta("prev"), cell("yoy"), delta("yoy")]
        rows.append(row if p["kind"] == "quarterly" else row + [fmt(m, target) if target is not None else "–", k["status"]])
    header = ["Metric", p["label"], p["prev_label"], "Change", p["yoy_label"], "Year on year"]
    # a quarter's totals aren't comparable with monthly targets: those are judged in "Goals vs results"
    return table(header if p["kind"] == "quarterly" else header + ["Target", "Status"], rows)


def rankings_md(data: dict) -> str:
    r, p = data.get("rankings"), data["period"]
    if not r or not r.get("cur"):
        return "Search Console is not connected, so rankings were not measured."
    cur, prev = r["cur"], r.get("prev") or {}
    bands = [("Top 3", "top3"), ("Positions 4 to 10", "p4_10"), ("Positions 11 to 20", "p11_20"), ("Position 21 and beyond", "p21_plus"),
             ("All queries the site appeared for", "queries")]
    rows = []
    for name, key in bands:
        before = prev.get(key)
        rows.append([name, f"{cur[key]:,}", f"{before:,}" if before is not None else "n/a",
                     f"{cur[key] - before:+,}" if before is not None else "n/a"])
    out = ["Queries by Google position:", "", table(["Position", p["label"], p["prev_label"], "Change"], rows)]
    if r.get("tracked"):
        pos = lambda v: f"{v:.1f}" if v is not None else "not shown"  # noqa: E731

        def move(k):
            if k["position"] is None or k["position_before"] is None:
                return "n/a"
            d = k["position_before"] - k["position"]
            return "no change" if abs(d) < 0.05 else f"{'up' if d > 0 else 'down'} {abs(d):.1f}"
        order = sorted(r["tracked"], key=lambda k: (k["priority"] or "9", k["position"] if k["position"] is not None else 999))
        out += ["", "Tracked keywords:", "",
                table(["Keyword", "Priority", "Position", "Before", "Move", "Clicks"],
                      [[k["keyword"], k["priority"] or "–", pos(k["position"]), pos(k["position_before"]), move(k), f"{k['clicks']:,}"]
                       for k in order])]
    return "\n".join(out)


def movers_md(data: dict, dim: str) -> str:
    mv = data.get("movers", {}).get(dim)
    if not mv:
        return "Search Console is not connected."
    name = "Query" if dim == "query" else "Page"
    show = strip_scheme if dim == "page" else (lambda k: k)
    out = []
    for title, items in (("Gaining", mv["gained"]), ("Losing", mv["lost"])):
        rows = [[show(x["key"]), f"{x['clicks']:,}", f"{x['clicks_before']:,}", f"{x['change']:+,}", x["position"] or "n/a"]
                for x in items]
        if rows:
            out.append(f"**{title}**\n\n" + table([name, "Clicks", "Before", "Change", "Position"], rows))
    return "\n\n".join(out) or "No meaningful changes."


def interval(pair) -> str:
    return f"{pair[0] * 100:.0f}% to {pair[1] * 100:.0f}%" if pair and pair[0] is not None else "n/a"


def ai_md(data: dict) -> str:
    v, p = data["values"], data["period"]
    lines = []
    if v["cur"].get("ai_referral_sessions") is not None:
        src = ", ".join(f"{k} {n}" for k, n in list(v["cur"].get("ai_sources", {}).items())[:5]) or "none"
        before = v["prev"].get("ai_referral_sessions")
        vs = (f" ({change('ai_referral_sessions', v['cur']['ai_referral_sessions'], before)} vs {p['prev_label']})"
              if before is not None and comparable(data, "ai_referral_sessions", "prev") else "")
        lines.append(f"Visits from AI assistants: {fmt('ai_referral_sessions', v['cur']['ai_referral_sessions'])} in {p['label']}{vs}. "
                     f"By source: {src}.")
        if v["cur"].get("ai_referral_revenue"):
            lines.append(f"Those visits brought {fmt('ai_referral_revenue', v['cur']['ai_referral_revenue'])} in purchase revenue "
                         "(GA4, in the property's currency).")
        if data.get("ai_landing_pages"):
            lines += ["", "Pages they land on:", "",
                      table(["Page", "Visits from AI assistants"], [[x["page"], f"{x['sessions']:,}"] for x in data["ai_landing_pages"]])]
    crawl = data.get("crawlers")
    if crawl:
        users = ", ".join(f"{b} {n:,}" for b, n in list(crawl["user_bots"].items())[:4]) or "none"
        lines += ["", f"Server logs ({crawl['days']} days in the period): AI assistants fetched pages for a user's question "
                      f"{crawl['by_purpose'].get('user', 0):,} times ({users}); AI search crawlers made "
                      f"{crawl['by_purpose'].get('search', 0):,} requests and training crawlers {crawl['by_purpose'].get('training', 0):,}."]
    panel = data.get("panel")
    if not panel:
        later = data.get("panel_first")
        lines += ["", f"No AI answer panel had run by the end of this period; the first run, on {later}, appears in the next report."
                  if later else "No AI answer panel has run yet for this client."]
        return "\n".join(lines)
    n = panel["answers"]
    lines += ["", f"**AI answer panel, run of {panel['day']}**", ""]
    if n:
        sov = panel["share_of_voice"]
        lines += [f"- Named in {panel['named']} of {n} answers ({panel['named'] / n:.0%}; 95% interval {interval(panel.get('named_interval'))}).",
                  f"- A brand page cited in {panel['cited']} of {n} ({panel['cited'] / n:.0%}; 95% interval {interval(panel.get('cited_interval'))}).",
                  f"- Share of voice: {fmt('ai_share_of_voice', sov['value'])}."]
    review = panel.get("review") or {}
    if review.get("recommended"):
        rec = review["recommended"]
        lines.append(f"- After reading every answer that names the brand: a real recommendation in {rec['k']} of {rec['n']} ({rec['k'] / rec['n']:.0%}).")
    if review.get("wrong_facts"):
        lines.append(f"- {len(review['wrong_facts'])} answer(s) state wrong facts about the brand; they are listed in the panel summary.")
    if panel.get("compare"):
        c = panel["compare"]
        for key in ("named", "cited"):
            x = c[key]
            if x.get("diff") is None:
                continue
            rng = f", 95% interval {x['low'] * 100:+.0f} to {x['high'] * 100:+.0f} pts" if x.get("low") is not None else ""
            lines.append(f"- {key.capitalize()}, on the same {x['pairs']} question and engine pairs as the run of {c['day']}: "
                         f"{x['then']['k']} then, {x['now']['k']} now ({x['diff'] * 100:+.0f} pts{rng}): {x['verdict']}.")
    lines += ["", "{{chart:ai_engines}}", ""]
    comp = list(panel["share_of_voice"]["competitors"].items())[:6]
    if comp:
        lines.append("- Named instead of us most often: " + ", ".join(f"{k} ({n} answers)" for k, n in comp) + ".")
    src = list(panel.get("top_sources_independent", {}).items())[:8]
    if src:
        lines.append("- Independent sites the engines cite most (the outreach list): " + ", ".join(f"{k} ({n})" for k, n in src) + ".")
    threads = [t for t in (panel.get("sources") or {}).get("threads") or [] if t["answers"]][:5]
    if threads:
        lines.append("- Community threads and videos behind the answers: " + "; ".join(t["url"] for t in threads) + ".")
    return "\n".join(lines)


def google_ai_md(data: dict) -> str:
    """Google's own count of its AI features (AI Overviews and AI Mode), from Search Console: every search, real users."""
    v, p = data["values"], data["period"]
    cur, prev = v["cur"], v["prev"]
    if cur.get("google_ai_impressions") is None:
        return ("Search Console is not connected, so Google's AI-feature numbers were not measured." if not data["site"].get("gsc_property")
                else f"Search Console has AI-feature numbers only from {sd.GSC_AI_START}, after this period.")
    share = lambda part, whole: f"{part / whole:.0%}" if whole else "n/a"  # noqa: E731
    rows = []
    for name, key, total in (("Impressions in AI features", "google_ai_impressions", "impressions"),
                             ("Clicks from AI features", "google_ai_clicks", "organic_clicks")):
        before = prev.get(key)
        delta = ("n/a" if before is None else "period not finished" if p.get("unfinished")
                 else change(key, cur[key], before) if comparable(data, key, "prev") else "not comparable")
        rows.append([name, fmt(key, cur[key]) + (" (partial)" if cur.get("google_ai_partial") else ""),
                     fmt(key, before) + (" (partial)" if before is not None and prev.get("google_ai_partial") else ""),
                     delta, share(cur[key], cur.get(total))])
    lines = ["From Search Console, across every search (not only the tracked questions). AI Overviews and AI Mode are counted together:", "",
             table(["Measure", p["label"], p["prev_label"], "Change", "Share of the site's Google total"], rows)]
    pages = data.get("google_ai_pages") or []
    if pages:
        lines += ["", "Pages Google's AI features link to most:", "",
                  table(["Page", "Impressions in AI features", "Clicks"],
                        [[strip_scheme(x["page"]), f"{x['impressions']:,}", f"{x['clicks']:,}"] for x in pages])]
    elif cur["google_ai_impressions"] == 0:
        lines += ["", "Google's AI features showed no links to this site in the period. If the site ranks well otherwise, check in Search Console "
                      "that the property is included in Search generative AI features, and that its pages allow snippets."]
    return "\n".join(lines)


def local_md(data: dict) -> str:
    """Local search: Business Profile numbers entered by hand, and the map pack on the tracked questions.
    Empty when the client has neither, so the section only appears for local businesses."""
    v, p = data["values"], data["period"]
    cur, prev = v["cur"], v["prev"]
    lines = []
    known = [f"manual:{name}" for name in MANUAL_LABELS]                       # calls first, rating last
    profile = sorted((k for k in set(cur) | set(prev) if k.startswith("manual:gbp_")),
                     key=lambda k: (known.index(k) if k in known else len(known), k))
    if profile:
        rows = [[label(k), fmt(k, cur.get(k)), fmt(k, prev.get(k)), change(k, cur.get(k), prev.get(k))] for k in profile]
        lines += ["Google Business Profile, read from its Performance screen and entered by hand:", "",
                  table(["Measure", p["label"], p["prev_label"], "Change"], rows)]
    pack = ((data.get("panel") or {}).get("google") or {}).get("local_pack")
    if pack:
        shown, ours = pack["shown"], pack["ours"]
        lines += ["" if lines else None, f"Map pack, on the tracked questions (panel run of {data['panel']['day']}): Google shows a box of local "
                  f"businesses for {shown['k']} of {shown['n']}, and lists us in {ours['k']} of {ours['n']}."]
        if pack.get("listed_instead"):
            lines += ["", "Listed there most often: " + ", ".join(f"{k} ({n})" for k, n in list(pack["listed_instead"].items())[:6]) + "."]
    return "\n".join(x for x in lines if x is not None)


def aeo_md(data: dict) -> str:
    g = (data.get("panel") or {}).get("google")
    if not data.get("panel"):
        return "Google's AI Overviews are checked by the AI answer panel, which had not run by the end of this period."
    if not g:
        return "Google's AI Overviews were not checked on this run (the panel ran without its `aio` engine)."
    shown, named, cited = g["shown"], g["named"], g["cited"]
    lines = [f"On the {g['questions']} tracked questions, checked on the panel run of {data['panel']['day']}:", "",
             table(["Measure", "Result"],
                   [["An AI Overview shows", f"{shown['k']} of {shown['n']} questions"],
                    ["It names us", f"{named['k']} of {named['n']}"],
                    ["It cites our pages", f"{cited['k']} of {cited['n']}"],
                    ["Our pages rank in Google's top 3", f"{g['own_top3']} of {g['rows']}"],
                    ["Our pages rank in Google's top 10", f"{g['own_top10']} of {g['rows']}"],
                    ["Featured snippets shown / ours", f"{g['featured_snippets']} / {g['own_featured_snippets']}"]])]
    if g.get("cited_instead"):
        lines += ["", "Cited in AI Overviews most often: " + ", ".join(f"{k} ({n})" for k, n in list(g["cited_instead"].items())[:8]) + "."]
    if g.get("people_also_ask"):
        lines += ["", "Questions Google shows under these searches (content ideas): " + "; ".join(g["people_also_ask"][:6]) + "."]
    return "\n".join(lines)


def local_section(data: dict, level: str = "##") -> str:
    body = local_md(data)
    return f"\n{level} Local search\n\n{body}\n" if body else ""


def speed_md(data: dict) -> str:
    """Core Web Vitals for real visitors, from Chrome's public data. Empty when Chrome has no reading for
    the period (a small site, or a period more than about nine months back)."""
    cur, prev, p = data["values"]["cur"], data["values"]["prev"], data["period"]
    if all(cur.get(k) is None for k in sd.CWV):
        return ""
    names = {"cwv_lcp_ms": ("Loading: the main content appears (LCP)", "2.5 s or less"),
             "cwv_inp_ms": ("Responsiveness: the page reacts to a tap (INP)", "200 ms or less"),
             "cwv_cls": ("Visual stability: nothing jumps around (CLS)", "0.1 or less")}
    rows = [[name, fmt(k, cur.get(k)), fmt(k, prev.get(k)), change(k, cur.get(k), prev.get(k)), good, sd.cwv_status(k, cur.get(k))]
            for k, (name, good) in names.items()]
    measured = [sd.cwv_status(k, cur.get(k)) for k in sd.CWV if cur.get(k) is not None]
    verdict = ("The site passes Google's Core Web Vitals." if all(x == "Good" for x in measured)
               else "The site does not pass Google's Core Web Vitals yet: " + ", ".join(
                   names[k][0].split(":")[0].lower() for k in sd.CWV if sd.cwv_status(k, cur.get(k)) not in ("Good", "n/a")) + ".")
    return "\n".join([table(["Core Web Vital", p["label"], p["prev_label"], "Change", "Good is", "Status"], rows), "",
                      f"{verdict} These are Chrome's measurements of real visits on {cur.get('cwv_devices', 'phones')}, across the whole site: "
                      f"three quarters of visits were at least this fast in the 28 days to {cur['cwv_window_end']}."])


def speed_section(data: dict, level: str = "##") -> str:
    body = speed_md(data)
    return f"\n{level} Site speed for real visitors\n\n{body}\n" if body else ""


def plan_md(data: dict) -> tuple[str, str, str]:
    plan = data["plan"]
    c = plan["counts"]
    progress = (f"Plan from the {plan['audit']} audit: {c['done'] + c['verified']} of {plan['total']} actions done "
                f"({c['verified']} verified live), {c['open'] + c['in-progress']} open, {c['waiting-client']} waiting on you, "
                f"{c['blocked']} blocked.") if plan["audit"] else "No action plan has been imported yet."
    work_rows = [[w["date"], w["summary"], w["urls"].split(",")[0] if w["urls"] else ""] for w in plan["work"]
                 if w["type"] not in ("report", "monitoring")]
    work_rows += [[r.get("finished_date") or r["status_date"], f"Done: {r['action'][:120]}", ""] for r in plan["finished"]]
    work = progress + "\n\n" + (table(["Date", "What", "Link"], sorted(work_rows)) if work_rows else "No work was logged in this period.")
    nxt = table(["#", "Action", "Owner", "Due"], [[r["id"], r["action"][:160], r["owner"], r["due"]] for r in plan["next"]]) \
        if plan["next"] else "No open actions."
    asks = [[r["id"], r["action"][:160], r["owner"], f"{r['waiting_days']} days"] for r in plan["waiting_client"]]
    waiting_ids = {r["id"] for r in plan["waiting_client"]}
    asks += [[r["id"], r["action"][:160], r["owner"], f"overdue since {r['due']}"] for r in plan["overdue"]
             if r["id"] not in waiting_ids and "client" in r["owner"].lower()]
    needs = table(["#", "What we need", "Owner", "Waiting"], asks) if asks else "Nothing is waiting on you right now."
    return work, nxt, needs


def annotations_md(data: dict) -> str:
    if not data["annotations"]:
        return ""
    return "\n".join(f"{i}. {short_month(a['month'])}: {a['text']}" for i, a in enumerate(data["annotations"], 1))


def appendix_md(data: dict) -> str:
    top = data.get("top")
    if not top:
        return ""
    out = []
    for dim, name in (("query", "Top queries"), ("page", "Top pages")):
        rows = [[strip_scheme(r["key"]), f"{r['clicks']:,}", f"{r['impressions']:,}", f"{r['ctr'] * 100:.1f}%", r["position"]]
                for r in top[dim]]
        out += [f"### {name}", "", table(["Query" if dim == "query" else "Page", "Clicks", "Impressions", "CTR", "Position"], rows), ""]
    return "\n".join(out)


def qbr_targets_md(data: dict) -> str:
    monthly = data.get("monthly", {})
    months = list(monthly)
    rows = []
    for k in data["scorecard"]:
        t = next((x for x in data["targets"] if x["metric"] == k["metric"]), {})
        base, target = _num(t.get("baseline")), _num(t.get("target"))
        rows.append([k["label"], fmt(k["metric"], base)] + [fmt(k["metric"], monthly[m].get(k["metric"])) for m in months]
                    + [fmt(k["metric"], target) if target is not None else "–", k["status"]])
    return (table(["Metric", "Baseline"] + [short_month(m) for m in months] + ["Target", "Status"], rows)
            + f"\n\nTargets are monthly figures: the status compares {short_month(months[-1])}, the quarter's last month, with the target.")


def skeleton(data: dict) -> str:
    p = data["period"]
    work, nxt, needs = plan_md(data)
    notes = "\n".join(f"- {n}" for n in data["notes"])
    if p["kind"] == "monthly":
        return f"""# {data['client']}: search performance, {p['label']}

## Executive summary

<!-- WRITE: 3 to 5 sentences for the business owner. The headline result against its target, the main reason, what happens next month, and the one decision or action needed from the client. Use only numbers from the scorecard below. -->

## Scorecard

{scorecard_md(data)}

<!-- WRITE (if needed): one line of context for any At risk or Behind status, or delete this marker. -->

## Google search over 13 months

{{{{chart:clicks}}}}

{{{{chart:impressions}}}}

{annotations_md(data)}

<!-- WRITE: 2 or 3 sentences on the trend: what changed and why, pointing to the numbered annotations. Say "coincides with" unless the cause is proven. -->

## Rankings

{rankings_md(data)}

## What moved this month

### Queries

{movers_md(data, 'query')}

### Pages

{movers_md(data, 'page')}

<!-- WRITE: explain the two or three biggest moves (gains and losses) and what we'll do about them. -->

## AI assistants

{ai_md(data)}

## Google's AI features

{google_ai_md(data)}

### AI Overviews on the tracked questions

{aeo_md(data)}

<!-- WRITE: 2 or 3 sentences on AI search as a whole: what the assistant numbers and Google's AI-feature numbers mean for the business, and the next AI search action. Search Console's AI-feature numbers are real users across every search; the panel covers only the tracked questions. A change in the panel counts only when its verdict is "likely real". Growth in AI visits "coincides with" our work unless proven: assistant usage is growing everywhere. -->
{local_section(data)}{speed_section(data)}
## Work completed

{work}

## Next month

{nxt}

<!-- WRITE: confirm or reorder these as the 3 to 5 priorities for next month, with one line on why. -->

## Needs from you

{needs}

<!-- WRITE: the single most important decision or action for the client (the same one as in the summary). -->

## Data notes

{notes}

## Appendix

{appendix_md(data)}
"""
    audits = "\n".join(f"- Audit {a['date']}: checklist score {a['score']} of 100" + (f" (was {a['previous']} on {a['previous_audit']})" if a["previous"] else "")
                       for a in data["audits"] if a["date"] >= p["cur"][0]) or "No full audit ran this quarter."
    runs = table(["Panel run", "Answers", "Named", "Cited", "Share of voice"],
                 [[r["day"], r["answers"], f"{r['named']} ({r['named'] / r['answers']:.0%})" if r["answers"] else "n/a",
                   f"{r['cited']} ({r['cited'] / r['answers']:.0%})" if r["answers"] else "n/a",
                   fmt("ai_share_of_voice", r["sov"])] for r in data.get("panel_runs", [])]) if data.get("panel_runs") else "No panel runs yet."
    return f"""# {data['client']}: quarterly business review, {p['label']}

## Executive summary

<!-- WRITE: one paragraph: goals vs results, the biggest lesson of the quarter, next quarter's focus, and the decisions needed. -->

## Goals vs results

{qbr_targets_md(data)}

## The quarter in numbers

{scorecard_md(data)}

{{{{chart:clicks}}}}

{annotations_md(data)}

{rankings_md(data)}

## Initiatives and outcomes

{work}

<!-- WRITE: group the work above into 3 to 5 initiatives, each with its outcome where it can be measured. -->

## What worked and what didn't

<!-- WRITE: two short lists, each item tied to a number or a finished action above. -->

## Audit change

{audits}

<!-- WRITE (if a re-audit ran): what it found fixed, still open and new, from the tracker. The checklist score is the share of the audit's checks that pass: a rough index of this site against its own last audit, not a result in itself. Delete this marker if no audit ran. -->

## AI visibility

{runs}

{ai_md(data)}

### Google's AI features

{google_ai_md(data)}

{aeo_md(data)}
{local_section(data, "###")}{speed_section(data)}

## Risks

<!-- WRITE: what could stall next quarter (access, approvals, tracking, competitors, Google updates) and the mitigation for each. -->

## Next quarter

<!-- WRITE: proposed targets per metric (baseline = this quarter's last month, using the 90-day bands in references/metrics.md), then the roadmap. -->

{nxt}

## Decisions and asks

{needs}

<!-- WRITE: a numbered list of what the client must decide or provide, with dates. -->

## Data notes

{notes}
"""


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--month", metavar="YYYY-MM")
    g.add_argument("--quarter", metavar="YYYY-Qn")
    ap.add_argument("--domain", help="the site, when the folder has no brand.json")
    ap.add_argument("--links", action="store_true", help="add referring domains from DataForSEO (about $0.02)")
    ap.add_argument("--manual", action="append", default=[], metavar="NAME=VALUE",
                    help="a number entered by hand for this period (repeatable), reported as manual:NAME")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if args.month and not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", args.month):
        sys.exit("--month takes YYYY-MM, for example 2026-11")
    if args.quarter and not re.fullmatch(r"\d{4}-Q[1-4]", args.quarter):
        sys.exit("--quarter takes YYYY-Qn, for example 2026-Q4")
    folder = Path(args.folder).expanduser().resolve()
    p = periods(args)
    manual = {}
    for item in args.manual:
        name, _, value = item.partition("=")
        try:
            manual[name.strip()] = float(value.replace(",", ""))
        except ValueError:
            sys.exit(f"--manual takes NAME=VALUE with a number, got {item!r}")
    if manual:
        set_manual(folder, p["id"], manual)
    try:
        data = gather(folder, p, args.domain, args.links)
    except ValueError as exc:  # no domain for the folder
        sys.exit(str(exc))
    out = folder / "reports" / p["id"]
    out.mkdir(parents=True, exist_ok=True)
    (out / "data.json").write_text(json.dumps(data, indent=1, default=str), encoding="utf-8")
    (out / "skeleton.md").write_text(skeleton(data), encoding="utf-8")
    emit({"folder": str(out), "data": str(out / "data.json"), "skeleton": str(out / "skeleton.md"),
          "report_exists": (out / "report.md").exists(), "notes": data["notes"],
          "next": "copy skeleton.md to report.md (or merge into an existing one), write every <!-- WRITE --> part, then render.py"},
         args.json)


if __name__ == "__main__":
    main()
