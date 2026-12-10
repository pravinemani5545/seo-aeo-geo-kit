# /// script
# requires-python = ">=3.10"
# dependencies = ["requests"]
# ///
"""Build the sample monthly report from made-up data. No accounts, keys or network needed.

  uv run --quiet tests/make_sample.py [--out DIR] [--no-pdf]

"Acme Dental" does not exist: every number here is invented. The report is built with the same code
a real one uses (the panel scorer, the tracker, the skeleton writer and the renderer), so this also
checks that a full report assembles end to end. By default it writes docs/sample/.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
FIXTURES = KIT / "tests" / "fixtures"
for skill in ("seo-client-setup", "ai-visibility", "action-plan", "search-reporting"):
    sys.path.insert(0, str(KIT / "skills" / skill / "scripts"))

import metrics_lib  # noqa: E402
import report  # noqa: E402
import report_data  # noqa: E402
import tracker  # noqa: E402

MONTH, PREV, YOY = "2026-11", "2026-10", "2025-11"
AI_IMPRESSIONS = [None, None, None, None, None, None, 1310, 4480, 5630, 6410, 7240, 8020, 9480]   # May 2026 (from the 18th) on
AI_CLICKS = [None, None, None, None, None, None, 14, 52, 69, 83, 92, 104, 131]
CLICKS = [310, 335, 320, 360, 372, 401, 455, 498, 540, 610, 655, 742, 838]           # November 2025 to November 2026
BRAND = [88, 90, 85, 92, 95, 96, 101, 104, 108, 110, 112, 118, 121]
IMPRESSIONS = [14200, 15100, 14800, 16900, 17400, 19800, 23100, 25600, 28900, 33400, 36800, 41200, 46900]

NARRATIVE = [
    "Google sent 838 clicks in November, up 13% on October, and 717 of them came from searches that don't name Acme. That is on "
    "track for the target of 800 non-brand clicks by the end of February. Enquiries from organic search rose from 31 to 38. The gain came "
    "mostly from the new implant cost page and the rewritten emergency page. Next month we publish the two remaining service pages. "
    "The one decision we need from you: which of the two Business Profiles is the real one (action 2).",
    "AI answers naming us shows as achieved, but the panel is only six questions: read the AI section before relying on it.",
    "Clicks have grown every month since April. November's rise follows the service pages published in October and November "
    "(markers 4 and 5). It also coincides with Google's November core update (marker 6), so part of it may not be our doing.",
    "The implant cost page went from 12 to 61 clicks after it was rewritten to answer the price question in its first lines. "
    "\"dentist springfield\" moved from position 9.0 to 4.2. The whitening page lost 9 clicks; it now ranks below a new competitor "
    "page, and we will compare the two before changing it.",
    "AI assistants sent 212 visits in November, most of them to the cost and emergency pages. Google's own count shows links to Acme "
    "in its AI features 9,480 times, a fifth of all the site's Google impressions, and 131 clicks from them, both up on October. "
    "In the panel, the share of answers naming Acme rose and the change is likely real, but it rests on six questions, so we will "
    "confirm it on the December run before calling it a trend. Next: ask the two local directories the engines cite to add Acme "
    "to their lists.",
    "1. Publish the crowns and whitening service pages (actions 4 and 5).\n2. Ask the two directories the AI engines cite to list "
    "Acme (action 6).\n3. Fix the opening hours shown on the old Business Profile (action 2), once you confirm which profile is real.",
    "Please confirm which Business Profile is the real one (action 2). It has waited 18 days, and two other actions depend on it.",
]


def build_client(folder: Path) -> None:
    """A client folder: the panel fixture, a tracker and a work log with October and November dates."""
    shutil.copytree(FIXTURES / "panel", folder, dirs_exist_ok=True)
    for old, new in (("2026-01-10", "2026-10-10"), ("2026-02-10", "2026-11-10")):   # the fixture's two runs, moved to these months
        run = folder / "audits" / new
        (folder / "audits" / old).rename(run)
        raw = run / "panel-raw.jsonl"
        raw.write_text(raw.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")
        for stale in run.glob("panel-summary.*"):
            stale.unlink()
    rows = [
        ("1", "critical", "Remove the noindex tag from /services", "Claude", "2026-10-22", "verified", "2026-10-20"),
        ("2", "critical", "Decide which of the two Business Profiles is real", "Sam (client)", "2026-10-20", "waiting-client", "2026-11-10"),
        ("3", "high", "Add Organization and Service schema", "Claude", "2026-10-29", "done", "2026-11-06"),
        ("4", "medium", "Publish the crowns service page", "Claude", "2026-12-15", "open", "2026-10-15"),
        ("5", "medium", "Publish the whitening service page", "Claude", "2026-12-15", "open", "2026-10-15"),
        ("6", "medium", "Ask the two local directories the engines cite to list Acme", "Operator", "2026-12-20", "open", "2026-10-15"),
        ("7", "high", "Rewrite the implant cost page to answer the price in its first lines", "Claude", "2026-11-12", "verified", "2026-11-11"),
    ]
    tracker.write_csv(folder / "tracker.csv", tracker.TRACKER_FIELDS, [
        dict(zip(["id", "priority", "action", "owner", "due", "status", "status_date"], r), audit="2026-10-15", evidence="", notes="")
        for r in rows])
    work = [("2026-11-06", "2026-10-15:3", "schema", "Added Organization and Service schema to 6 pages", "https://acme.example/services"),
            ("2026-11-11", "2026-10-15:7", "content", "Rewrote the implant cost page", "https://acme.example/implants/cost"),
            ("2026-11-19", "-", "content", "Published the emergency dentist page", "https://acme.example/emergency"),
            ("2026-10-20", "2026-10-15:1", "code", "Removed the noindex tag from /services", "https://acme.example/services")]
    tracker.write_csv(folder / "worklog.csv", tracker.WORKLOG_FIELDS, [
        dict(zip(["date", "id", "type", "summary", "urls"], w), by="operator", proof="") for w in work])


def period_values(i: int, sessions: int, key_events: int, ai: int, leads: int, ranking: dict | None) -> dict:
    clicks, brand, impressions = CLICKS[i], BRAND[i], IMPRESSIONS[i]
    out = {"organic_clicks": clicks, "nonbrand_clicks": clicks - brand, "brand_clicks": brand, "impressions": impressions,
           "ctr": round(clicks / impressions, 4), "avg_position": round(19.5 - i * 0.55, 1), "organic_sessions": sessions,
           "organic_key_events": key_events, "all_key_events": key_events + 9, "ai_referral_sessions": ai,
           "ai_sources": {"chatgpt.com": int(ai * 0.82), "perplexity.ai": int(ai * 0.11), "gemini.google.com": ai - int(ai * 0.82) - int(ai * 0.11)},
           "channels": {"Organic Search": {"sessions": sessions, "key_events": key_events}}, "bing_clicks": int(clicks * 0.09),
           "manual:leads": leads, "notes": []}
    if AI_IMPRESSIONS[i] is not None:
        out.update({"google_ai_impressions": AI_IMPRESSIONS[i], "google_ai_clicks": AI_CLICKS[i], "google_ai_partial": False})
    if ranking:
        out.update({"ranking": ranking, "queries_top3": ranking["top3"], "queries_top10": ranking["top10"]})
    return out


def sample_data(folder: Path) -> dict:
    cfg = json.loads((folder / "brand.json").read_text(encoding="utf-8"))
    _, panel = report.build(str(folder), "2026-11-10", "2026-10-10", cfg, do_review=False)
    hide = {"acme.example", "rival.example", "smileco.example"}
    panel["top_sources_independent"] = {h: n for h, n in panel["top_sources"].items() if h not in hide}

    cur = period_values(12, 934, 38, 212, 41, {"top3": 96, "p4_10": 214, "p11_20": 188, "p21_plus": 402, "top10": 310, "queries": 900})
    prev = period_values(11, 842, 31, 171, 33, {"top3": 81, "p4_10": 190, "p11_20": 176, "p21_plus": 371, "top10": 271, "queries": 818})
    yoy = period_values(0, 371, 12, 22, 15, {"top3": 30, "p4_10": 71, "p11_20": 90, "p21_plus": 221, "top10": 101, "queries": 412})
    cur.update(metrics_lib.panel_metrics(panel))
    _, earlier = report.build(str(folder), "2026-10-10", None, cfg, do_review=False)
    prev.update(metrics_lib.panel_metrics(earlier))
    cur["tracked_top10"], prev["tracked_top10"] = 3, 2
    # Business Profile numbers, as the owner reads them off Google's Performance screen
    cur.update({"manual:gbp_calls": 46, "manual:gbp_directions": 88, "manual:gbp_website_clicks": 131, "manual:gbp_reviews": 214, "manual:gbp_rating": 4.8})
    prev.update({"manual:gbp_calls": 39, "manual:gbp_directions": 81, "manual:gbp_website_clicks": 117, "manual:gbp_reviews": 203, "manual:gbp_rating": 4.8})
    # Real-visitor speed, as Chrome's public data gives it for the 28 days ending inside each month
    cur.update({"cwv_lcp_ms": 2300.0, "cwv_inp_ms": 180.0, "cwv_cls": 0.04, "cwv_window_end": "2026-11-28", "cwv_devices": "phones"})
    prev.update({"cwv_lcp_ms": 2900.0, "cwv_inp_ms": 240.0, "cwv_cls": 0.12, "cwv_window_end": "2026-10-31", "cwv_devices": "phones"})

    targets = [dict(zip(metrics_lib.TARGET_FIELDS, row)) for row in [
        ("manual:leads", "29", "2026-08", "50", "60", "2027-02-28", "Sam", "enquiries logged at the front desk"),
        ("organic_key_events", "24", "2026-08", "45", "60", "2027-02-28", "Claude", "form sends and call clicks"),
        ("nonbrand_clicks", "512", "2026-08", "800", "1000", "2027-02-28", "Claude", ""),
        ("queries_top10", "228", "2026-08", "350", "", "2027-02-28", "Claude", ""),
        ("ai_referral_sessions", "118", "2026-08", "", "", "2027-02-28", "", "context, no target: assistant usage is growing everywhere"),
        ("google_ai_clicks", "69", "2026-08", "150", "", "2027-02-28", "Claude", "Search Console's own count, every search"),
        ("ai_named_rate", "0.25", "2026-08", "0.5", "", "2027-02-28", "Operator", "panel of 6 questions; grow it before trusting small moves"),
        ("aio_cited_rate", "0.33", "2026-08", "0.6", "", "2027-02-28", "Claude", ""),
    ]]
    months = [metrics_lib.sd.shift_month(YOY, i) for i in range(13)]                      # 2025-11 ... 2026-11
    plan = tracker.summarize(folder, MONTH)
    for row in plan["waiting_client"]:
        row["waiting_days"] = 18                                                          # as it stood when the report was written
    plan["overdue"] = []
    start, end = dt.date(2026, 11, 1), dt.date(2026, 11, 30)
    data = {
        "client": "Acme Dental", "generated": "2026-12-03",
        "site": {"domain": "acme.example", "brand_names": ["Acme", "Acme Dental"], "gsc_property": "sc-domain:acme.example"},
        "period": {"kind": "monthly", "id": MONTH, "label": "November 2026", "months": [MONTH], "prev_label": "October 2026",
                   "yoy_label": "November 2025", "cur": [str(start), str(end)], "unfinished": False},
        "values": {"cur": cur, "prev": prev, "yoy": yoy},
        "series": [{"month": m, "clicks": c, "impressions": i, "brand_clicks": b, "nonbrand_clicks": c - b,
                    "ai_impressions": ai, "ai_clicks": aic}
                   for m, c, b, i, ai, aic in zip(months, CLICKS, BRAND, IMPRESSIONS, AI_IMPRESSIONS, AI_CLICKS)],
        "google_ai_pages": [{"page": "https://acme.example/implants/cost", "impressions": 3120, "clicks": 49},
                            {"page": "https://acme.example/emergency", "impressions": 2260, "clicks": 31},
                            {"page": "https://acme.example/", "impressions": 1790, "clicks": 22},
                            {"page": "https://acme.example/services", "impressions": 1240, "clicks": 18}],
        "rankings": {"cur": cur["ranking"], "prev": prev["ranking"], "tracked": [
            {"keyword": "dentist springfield", "priority": "1", "page": "/", "position": 4.2, "position_before": 9.0, "clicks": 64, "impressions": 2100},
            {"keyword": "emergency dentist springfield", "priority": "1", "page": "/emergency", "position": 6.8, "position_before": 14.1, "clicks": 31, "impressions": 880},
            {"keyword": "dental implants cost", "priority": "1", "page": "/implants/cost", "position": 8.9, "position_before": 17.4, "clicks": 22, "impressions": 1340},
            {"keyword": "teeth whitening springfield", "priority": "2", "page": "/whitening", "position": 12.6, "position_before": 9.8, "clicks": 7, "impressions": 610},
            {"keyword": "invisalign springfield", "priority": "3", "page": "", "position": None, "position_before": None, "clicks": 0, "impressions": 0}]},
        "movers": {
            "query": {"gained": [{"key": "dental implants cost", "clicks": 22, "clicks_before": 6, "change": 16, "position": 8.9},
                                 {"key": "emergency dentist springfield", "clicks": 31, "clicks_before": 17, "change": 14, "position": 6.8},
                                 {"key": "dentist springfield", "clicks": 64, "clicks_before": 52, "change": 12, "position": 4.2}],
                      "lost": [{"key": "teeth whitening springfield", "clicks": 7, "clicks_before": 16, "change": -9, "position": 12.6},
                               {"key": "acme dental", "clicks": 71, "clicks_before": 75, "change": -4, "position": 1.1}]},
            "page": {"gained": [{"key": "https://acme.example/implants/cost", "clicks": 61, "clicks_before": 12, "change": 49, "position": 8.1},
                                {"key": "https://acme.example/emergency", "clicks": 58, "clicks_before": 0, "change": 58, "position": 7.4}],
                     "lost": [{"key": "https://acme.example/whitening", "clicks": 19, "clicks_before": 28, "change": -9, "position": 12.2}]}},
        "top": {"query": [{"key": "acme dental", "clicks": 71, "impressions": 410, "ctr": 0.173, "position": 1.1},
                          {"key": "dentist springfield", "clicks": 64, "impressions": 2100, "ctr": 0.030, "position": 4.2},
                          {"key": "emergency dentist springfield", "clicks": 31, "impressions": 880, "ctr": 0.035, "position": 6.8}],
                "page": [{"key": "https://acme.example/", "clicks": 244, "impressions": 9800, "ctr": 0.025, "position": 6.3},
                         {"key": "https://acme.example/implants/cost", "clicks": 61, "impressions": 3900, "ctr": 0.016, "position": 8.1},
                         {"key": "https://acme.example/emergency", "clicks": 58, "impressions": 2700, "ctr": 0.021, "position": 7.4}]},
        "ai_landing_pages": [{"page": "/implants/cost", "sessions": 84}, {"page": "/emergency", "sessions": 51}, {"page": "/", "sessions": 33}],
        "crawlers": {"days": 30, "by_purpose": {"user": 412, "search": 1260, "training": 2890},
                     "user_bots": {"ChatGPT-User": 331, "Perplexity-User": 58, "Claude-User": 23}, "top_user_pages": []},
        "panel": panel, "panel_first": "2026-10-10",
        "panel_runs": [{"day": d["day"], "answers": d["answers"], "named": d["named"], "cited": d["cited"], "sov": d["share_of_voice"]["value"]}
                       for d in (earlier, panel)],
        "plan": plan,
        # Google's real core updates in these 13 months (from its Search Status Dashboard), plus the logged work
        "annotations": [{"month": "2025-12", "date": "2025-12-11", "text": "December 2025 core update (Google)", "kind": "google"},
                        {"month": "2026-03", "date": "2026-03-27", "text": "March 2026 core update (Google)", "kind": "google"},
                        {"month": "2026-05", "date": "2026-05-21", "text": "May 2026 core update (Google)", "kind": "google"},
                        {"month": "2026-10", "date": "2026-10", "text": "1 site change logged", "kind": "work"},
                        {"month": "2026-11", "date": "2026-11", "text": "3 site changes logged", "kind": "work"},
                        {"month": "2026-11", "date": "2026-11-10", "text": "November 2026 core update (Google)", "kind": "google"}],
        "audits": [{"date": "2026-10-15", "score": 68, "previous": None, "previous_audit": None}],
        "targets": targets,
        "notes": ["Every number in this sample is invented: Acme Dental does not exist",
                  "Google numbers are Search Console web search, final data, 2026-11-01 to 2026-11-28; brand queries match Acme, Acme Dental, non-brand is the rest",
                  "Rankings count the queries the site appeared for, by Search Console's average position rounded to a whole position",
                  "Google's AI-feature numbers are Search Console's own count of AI Overviews and AI Mode together, for every search; "
                  "it gives no queries or positions for them, and has them from 2026-05-18 on",
                  "Visits from AI assistants are GA4's AI Assistant channel plus Referral visits from known AI sites",
                  "AI answers come from the panel run of 2026-11-10 (13 non-branded answers across 3 assistants), asked logged out from one "
                  "country. Rates carry 95% intervals; a change counts only when its interval excludes zero and the next run agrees",
                  "Leads are entered by hand from the client's own count",
                  "Business Profile numbers are read off Google's Performance screen and entered by hand: Google gives no open API for them",
                  "Site speed is the Chrome UX Report's 75th percentile for the site's origin over 28 days: real visits in Chrome, "
                  "not a lab test. Google uses these three measures in ranking, as one signal among many"],
    }
    data["scorecard"] = report_data.scorecard(cur, prev, yoy, cur, targets, end)
    return data


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=str(KIT / "docs" / "sample"))
    ap.add_argument("--no-pdf", action="store_true")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp())
    try:
        build_client(tmp / "acme")
        data = sample_data(tmp / "acme")
    finally:
        shutil.rmtree(tmp)
    text = report_data.skeleton(data)
    marks = re.findall(r"<!-- WRITE.*?-->", text, re.S)
    assert len(marks) == len(NARRATIVE), f"{len(marks)} sections to write, {len(NARRATIVE)} written"
    for mark, words in zip(marks, NARRATIVE):
        text = text.replace(mark, words, 1)
    (out / "data.json").write_text(json.dumps(data, indent=1, default=str), encoding="utf-8")
    (out / "report.md").write_text(text, encoding="utf-8")
    cmd = ["uv", "run", "--quiet", str(KIT / "skills" / "search-reporting" / "scripts" / "render.py"), str(out)] + (["--no-pdf"] if args.no_pdf else [])
    # the sample carries the example agency's name, never the name of whoever builds it
    env = {**os.environ, "SEO_KIT_AGENCY": str(KIT / "skills" / "seo-client-setup" / "assets" / "agency.example.json")}
    done = subprocess.run(cmd, capture_output=True, text=True, env=env)
    if done.returncode:
        sys.exit(done.stderr or done.stdout)
    print(done.stdout.strip())


if __name__ == "__main__":
    main()
