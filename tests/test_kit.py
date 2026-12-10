# /// script
# requires-python = ">=3.10"
# dependencies = ["requests"]
# ///
"""Unit tests for the kit's scripts. No accounts, keys or network needed.

  uv run --quiet tests/test_kit.py

Plain asserts, no test framework: each test_ function runs, and the first failure stops with its name.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
FIXTURES = KIT / "tests" / "fixtures"
for skill in ("seo-client-setup", "ai-visibility", "action-plan", "search-monitoring", "search-reporting", "site-migration", "search-research"):
    sys.path.insert(0, str(KIT / "skills" / skill / "scripts"))

import ai_panel_prep  # noqa: E402
import common  # noqa: E402
import crawler_hits  # noqa: E402
import job  # noqa: E402
import monitor  # noqa: E402
import metrics_lib  # noqa: E402
import migration  # noqa: E402
import panel  # noqa: E402
import report  # noqa: E402
import report_data  # noqa: E402
import research  # noqa: E402
import search_data as sd  # noqa: E402
import tracker  # noqa: E402


# ---------------------------------------------------------------- panel: text and sources

def test_names_only_count_in_the_answers_own_words():
    cases = [
        ("Acme Dental is a good choice, along with Rival Dental.", ["Acme"], ["Acme"]),
        ("See acme.example or ACME.de for details", ["Acme", "ACME"], []),                 # bare domains are stripped
        ("Sources: [1](https://acme.example/x) ([Acme](https://acme.example))", ["Acme"], []),  # citation labels too
        ("We like Monday.com and Acme-like tools", ["Monday.com", "Acme"], ["Monday.com"]),  # a protected dotted name
        ("Acmeは東京で人気です", ["Acme"], ["Acme"]),                                          # next to Japanese text
        ("東京ではアクメ歯科が人気", ["アクメ歯科"], ["アクメ歯科"]),                                  # a CJK name
        ("Décathlon et Acmé sont cités", ["Acm"], []),                                      # not inside a longer word
        ("AcmeDental is not Acme's rival", ["Acme"], ["Acme"]),
        ("e.g. the U.S. market, v2.0, and 3.5 stars", ["market"], ["market"]),              # abbreviations survive
        ("** [Highlight start] **Acme** [Highlight end]** is listed", ["Acme"], ["Acme"]),
    ]
    for text, names, want in cases:
        assert panel.names_in(text, names, names) == want, (text, panel.names_in(text, names, names))


def test_ai_overview_references_resolve_wrapped_links():
    wrapped = "https://google.com/goto?url=abc"
    assert panel.reference({"url": "https://site.example/page", "source": "Site"}) == ("https://site.example/page", None)
    assert panel.reference({"url": wrapped, "source": "Coursetakers.com"}) == ("https://coursetakers.com/", None)
    assert panel.reference({"url": wrapped, "source": "www.flane.co.il"}) == ("https://flane.co.il/", None)
    assert panel.reference({"url": wrapped, "source": "Toronto Public Library"}) == (None, "Toronto Public Library")
    assert panel.reference({"url": "https://www.google.com/searchviewer/1", "source": "Google"}) == (None, None)


def test_real_domain_reads_the_breadcrumb():
    assert panel.real_domain({"domain": "www.site.example"}) == "site.example"
    assert panel.real_domain({"domain": "google.com", "breadcrumb": "https://coursetakers.com › Canada"}) == "coursetakers.com"
    assert panel.real_domain({"domain": "google.com", "breadcrumb": ""}) is None


def test_latest_prefers_the_retry_that_worked():
    rows = [{"question": "q", "engine": "aio", "run": 0, "error": "40101"}, {"question": "q", "engine": "aio", "run": 0, "error": None, "text": "ok"},
            {"question": "q2", "engine": "aio", "run": 0, "error": "40101"}]
    kept = panel.latest(rows)
    assert len(kept) == 2 and kept[0]["text"] == "ok" and kept[1]["error"] == "40101"
    # a later failure never replaces an answer we already have
    assert panel.latest([rows[1], rows[0]])[0]["text"] == "ok"


def test_own_domains_match_subdomains_and_ignore_paths():
    assert panel.is_own("blog.acme.example", ["acme.example"]) and panel.is_own("acme.example", ["acme.example/health"])
    assert not panel.is_own("notacme.example", ["acme.example"])


def test_cost_estimate_uses_the_folders_last_run():
    rates, basis = panel.cost_rates(str(FIXTURES / "panel"))
    assert basis == "rates from the 2026-02-10 run" and abs(rates["chatgpt"] - 0.005) < 1e-9
    assert rates["claude"] == panel.COST["claude"]          # no claude rows in the fixture: the default stays
    total, text = panel.estimate(str(FIXTURES / "panel"), [({}, "chatgpt", 0), ({}, "chatgpt", 0), ({}, "claude", 0)])
    assert abs(total - (0.01 + panel.COST["claude"])) < 1e-9 and text.startswith("estimate $")


# ---------------------------------------------------------------- report: statistics

def test_wilson_interval():
    low, high = report.wilson(0, 10)
    assert low == 0 and 0.27 < high < 0.29
    low, high = report.wilson(5, 10)
    assert 0.23 < low < 0.24 and 0.76 < high < 0.77
    assert report.wilson(0, 0) is None


def _answers(named_by_question: dict[str, list[int]], engine="chatgpt"):
    return [{"question": q, "engine": f"{engine}{i}", "mentioned": ["x"] if v else [], "cited": [], "competitors": []}
            for q, vals in named_by_question.items() for i, v in enumerate(vals)]


def test_rate_interval_brackets_the_rate_and_handles_all_or_nothing():
    rows = _answers({f"q{i}": [1, 0, 0, 0] if i % 2 else [1, 1, 0, 0] for i in range(12)})
    r = report.rate(rows, lambda x: x["mentioned"])
    assert r["k"] == 18 and r["n"] == 48 and r["low"] < 18 / 48 < r["high"] and r["high"] - r["low"] < 0.25
    none = report.rate(_answers({f"q{i}": [0, 0] for i in range(10)}), lambda x: x["mentioned"])
    assert none["low"] == 0 and 0.2 < none["high"] < 0.35     # zero hits still leaves room above zero
    assert report.rate([], lambda x: True) == {"k": 0, "n": 0, "low": None, "high": None}


def test_change_verdicts():
    test = lambda x: x["mentioned"]  # noqa: E731
    then = _answers({f"q{i}": [0, 0] for i in range(10)})
    now = _answers({f"q{i}": [1, 1] if i < 6 else [0, 0] for i in range(10)})
    up = report.change(now, then, test)
    assert up["verdict"] == "likely real" and abs(up["diff"] - 0.6) < 1e-9 and up["low"] > 0
    assert report.change(then, then, test)["verdict"] == "no change"
    # one question flipping each way is noise
    a = _answers({f"q{i}": [1] if i == 0 else [0] for i in range(10)})
    b = _answers({f"q{i}": [1] if i == 1 else [0] for i in range(10)})
    assert report.change(a, b, test)["verdict"] == "within noise"
    assert report.change(now[:4], then[:4], test)["verdict"] == "too few questions to tell"
    assert report.change(now, [], test)["verdict"] == "no data"


def test_variance_parts_split_between_and_within_questions():
    same = _answers({f"q{i}": [1, 1, 1, 1] if i < 5 else [0, 0, 0, 0] for i in range(10)})   # all the variance is between questions
    parts = report.variance_parts(same, lambda x: x["mentioned"])
    assert parts["within"] == 0 and parts["between"] > 0.2
    mixed = _answers({f"q{i}": [1, 0, 1, 0] for i in range(10)})                               # all of it is within
    parts = report.variance_parts(mixed, lambda x: x["mentioned"])
    assert parts["between"] == 0 and abs(parts["within"] - 1 / 3) < 0.01
    assert report.variance_parts(same[:8], lambda x: x["mentioned"]) is None                  # under 5 questions


def test_source_types():
    own, comp = ["acme.example"], ["rival.example"]
    kinds = {"acme.example": "Our site", "www.rival.example".replace("www.", ""): "Competitors", "old.reddit.com": "Reddit",
             "youtu.be": "YouTube", "en.wikipedia.org": "Wikipedia", "quora.com": "Q&A and forums", "community.vendor.example": "Q&A and forums",
             "linkedin.com": "Social and professional networks", "trustpilot.com": "Review sites", "capterra.ca": "Review sites",
             "jobbank.gc.ca": "Government and education", "mit.edu": "Government and education", "news.example": "Other sites"}
    for h, want in kinds.items():
        assert report.source_type(h, own, comp) == want, (h, report.source_type(h, own, comp))


def test_panel_fixture_scores():
    folder = str(FIXTURES / "panel")
    cfg = json.loads((FIXTURES / "panel" / "brand.json").read_text())
    text, s = report.build(folder, "2026-02-10", "2026-01-10", cfg, do_review=False)
    assert (s["answers"], s["named"], s["cited"]) == (13, 10, 5), (s["answers"], s["named"], s["cited"])
    assert s["failed"] == 1 and "40101" in text                       # the Google row that failed; the gemini retry replaced its failure
    assert s["position"] == {"answers": 10, "first": 5, "median": 2.0}
    assert s["share_of_voice"]["ours"] == 10 and abs(s["share_of_voice"]["value"] - 10 / 27) < 1e-3
    assert s["by_engine"]["chatgpt"]["named"] == 5 and s["by_engine"]["perplexity"]["named"] == 4 and s["by_engine"]["gemini"]["answers"] == 1
    c = s["compare"]
    assert c["pairs"] == 12 and c["then"]["named"] == 3 and c["now"]["named"] == 9 and c["named"]["verdict"] == "likely real"
    g = s["google"]
    assert (g["shown"]["k"], g["shown"]["n"]) == (3, 4) and g["named"]["k"] == 2 and g["cited"]["k"] == 2
    assert (g["own_top3"], g["own_top10"], g["featured_snippets"], g["own_featured_snippets"]) == (1, 2, 2, 1)
    assert g["not_shown_for"] == ["how much do dental implants cost"] and g["people_also_ask"][0] == "How much is a checkup?"
    assert s["sources"]["by_type"]["Reddit"] >= 1 and any("reddit.com/r/dentistry" in t["url"] for t in s["sources"]["threads"])
    assert s["fanout"] and s["review"] is None and s["precision"]["questions"] == 6
    for section in ("## Headline", "## Change since 2026-01-10", "## Google AI Overviews and results", "## Sources by type",
                    "## What ChatGPT searched for", "## How precise is this", "## Failed answers"):
        assert section in text, section


def test_map_pack_and_local_section():
    folder = str(FIXTURES / "panel")
    cfg = json.loads((FIXTURES / "panel" / "brand.json").read_text())
    _, s = report.build(folder, "2026-02-10", None, cfg, do_review=False)
    pack = s["google"]["local_pack"]
    assert (pack["shown"]["k"], pack["shown"]["n"]) == (2, 4)             # a map pack on two of the four results pages
    assert (pack["ours"]["k"], pack["ours"]["n"]) == (1, 2)               # in one by our site's domain, though the listing's name differs
    assert pack["listed_instead"]["Rival Dental"] == 2 and "A. Dental Group" not in pack["listed_instead"]
    m = metrics_lib.panel_metrics(s)
    assert m["local_pack_shown_rate"] == 0.5 and m["local_pack_listed_rate"] == 0.5
    period = {"label": "February 2026", "prev_label": "January 2026"}
    cur = {"manual:gbp_calls": 31.0, "manual:gbp_directions": 54.0, "manual:gbp_rating": 4.7}
    prev = {"manual:gbp_calls": 24.0, "manual:gbp_directions": 54.0}
    md = report_data.local_md({"period": period, "values": {"cur": cur, "prev": prev}, "panel": {"day": "2026-02-10", "google": s["google"]}})
    assert "| Calls from the Business Profile | 31 | 24 | +29% |" in md and "| Google review rating | 4.7 | n/a | n/a |" in md
    assert "| Direction requests (Business Profile) | 54 | 54 | no change |" in md and md.index("Calls from") < md.index("Google review rating")
    assert metrics_lib.change("manual:gbp_rating", 4.8, 4.6) == "+0.2"
    assert "for 2 of 4, and lists us in 1 of 2" in md and "Rival Dental (2)" in md
    assert report_data.local_md({"period": period, "values": {"cur": {}, "prev": {}}, "panel": None}) == ""   # not a local business
    assert report_data.local_section({"period": period, "values": {"cur": {}, "prev": {}}}) == ""


def test_stores_get_revenue_first():
    cur = {"organic_revenue": 12850.5, "organic_clicks": 900, "nonbrand_clicks": 700, "organic_sessions": 800, "organic_key_events": 40}
    rows = report_data.scorecard(cur, {}, {}, cur, [], dt.date(2026, 11, 30))
    assert rows[0]["metric"] == "organic_revenue" and rows[0]["label"] == "Revenue from organic search"
    with_targets = report_data.scorecard(cur, {}, {}, cur, [{"metric": "nonbrand_clicks", "target": "800", "baseline": "500", "due": "2027-02-28", "baseline_period": "2026-08"}], dt.date(2026, 11, 30))
    assert with_targets[0]["metric"] == "organic_revenue" and with_targets[0]["status"] == "No target"   # shown even when it has no target
    assert metrics_lib.fmt("organic_revenue", 12850.5) == "12,850" and metrics_lib.fmt("organic_revenue", 412.5) == "412.50"
    no_store = report_data.scorecard({**cur, "organic_revenue": 0}, {}, {}, cur, [], dt.date(2026, 11, 30))
    assert all(r["metric"] != "organic_revenue" for r in no_store)       # a site that sells nothing online isn't shown a zero
    assert metrics_lib.label("manual:bing_ai_citations") == "Citations in Bing's AI answers" and metrics_lib.label("manual:store_visits") == "Store visits"


def test_review_file_round_trip():
    tmp = Path(tempfile.mkdtemp())
    try:
        shutil.copytree(FIXTURES / "panel", tmp / "p")
        folder, cfg = str(tmp / "p"), json.loads((tmp / "p" / "brand.json").read_text())
        _, s = report.build(folder, "2026-02-10", None, cfg, do_review=True)
        path = tmp / "p" / "audits" / "2026-02-10" / "panel-review.csv"
        rows = list(report.read_review(str(path)).values())
        assert len(rows) == 14 and all(r["excerpt"] for r in rows) and s["review"] is None     # 10 scored answers + 2 branded + 2 AI Overviews
        assert sum(1 for r in rows if r["question"] == "is acme dental good") == 2             # wrong facts turn up in branded answers: reviewed too
        lines = path.read_text().splitlines()
        edited = [lines[0]] + [ln.replace(",0,,,,", ",0,recommended,,,", 1) for ln in lines[1:]]
        edited[1] = edited[1].replace("recommended,,,", "mentioned,wrong,says we open Sundays,", 1)
        path.write_text("\n".join(edited) + "\n")
        _, s = report.build(folder, "2026-02-10", None, cfg, do_review=True)                   # a second pass keeps the verdicts
        rev = s["review"]
        assert rev["reviewed"] == rev["named"] == 10 and rev["verdicts"]["mentioned"] == 1 and rev["recommended"]["k"] == 9
        assert len(rev["wrong_facts"]) == 1 and rev["wrong_facts"][0]["note"] == "says we open Sundays"
        text, _ = report.build(folder, "2026-02-10", None, cfg, do_review=False)
        assert "Market: " in text and "no account and no history" in text                       # every summary says where and how it was asked
        assert report.top({"b": 2, "a": 2, "c": 5}) == [("c", 5), ("a", 2), ("b", 2)]           # ties always in the same order
    finally:
        shutil.rmtree(tmp)


# ---------------------------------------------------------------- action plan

def test_plan_parser_reads_tables_by_header_and_bullets_as_rows():
    rows = tracker.parse_plan((FIXTURES / "ACTION-PLAN.md").read_text())
    by = {r["plan_id"]: r for r in rows}
    assert [r["plan_id"] for r in rows] == ["1", "2", "3", "4", "L1", "L2", "X1"]
    assert by["2"]["due"] == "2026-01-20" and by["2"]["owner"] == "Sam" and by["1"]["evidence"] == "findings/technical.md"
    assert by["4"]["evidence"] == "" and by["4"]["priority"] == "medium" and by["X1"]["priority"] == "leave-alone"


# ---------------------------------------------------------------- crawler logs

def test_crawler_classification_order():
    assert crawler_hits.classify("... compatible; Claude-SearchBot/1.0")[0] == "Claude-SearchBot"       # not ClaudeBot
    assert crawler_hits.classify("... compatible; OAI-SearchBot/1.0")[2] == "search"
    assert crawler_hits.classify("Mozilla/5.0 (compatible; ChatGPT-User/1.0)")[2] == "user"
    assert crawler_hits.classify("meta-externalfetcher/1.1")[2] == "user" and crawler_hits.classify("meta-externalagent/1.1")[2] == "training"
    assert crawler_hits.classify("Mozilla/5.0 (Macintosh) Safari/605.1.15") is None


def test_log_times():
    day = dt.date(2026, 1, 10)
    assert crawler_hits.parse_time("10/Jan/2026:08:01:12 +0000") == day
    assert crawler_hits.parse_time("2026-01-10T07:00:00Z") == day
    for epoch in (1768032000, 1768032000000, 1768032000000000, 1768032000000000000):       # s, ms, µs, ns
        assert crawler_hits.parse_time(epoch) == day, epoch
    assert crawler_hits.parse_time("") is None and crawler_hits.parse_time("nonsense") is None


def test_log_fixture_counts():
    parsed = crawler_hits.read_logs([str(FIXTURES / "access.log")], None, None)
    assert parsed["lines"] == 14 and parsed["requests"] == 13
    totals: dict[str, int] = {}
    for bots in parsed["by_day"].values():
        for bot, n in bots.items():
            totals[bot] = totals.get(bot, 0) + n
    assert totals == {"ChatGPT-User": 3, "GPTBot": 1, "OAI-SearchBot": 1, "PerplexityBot": 1, "Perplexity-User": 2,
                      "ClaudeBot": 1, "Claude-User": 1, "Googlebot": 1}, totals
    assert parsed["status"]["PerplexityBot"] == {"4xx": 1} and dict(parsed["top_pages"]["user"])["/pricing"] == 3
    assert parsed["other_bots"] == [("Bytespider", 1)]
    only = crawler_hits.read_logs([str(FIXTURES / "access.log")], dt.date(2026, 1, 11), dt.date(2026, 1, 11))
    assert list(only["by_day"]) == ["2026-01-11"]


def test_log_merge_is_idempotent():
    tmp = Path(tempfile.mkdtemp())
    try:
        parsed = crawler_hits.read_logs([str(FIXTURES / "access.log")], None, None)
        first = crawler_hits.merge(tmp, parsed, ["access.log"])
        second = crawler_hits.merge(tmp, parsed, ["access.log"])
        assert first["bots"] == second["bots"] and second["bots"]["ChatGPT-User"]["hits"] == 3
        hits = report_data.crawler_hits(tmp, dt.date(2026, 1, 1), dt.date(2026, 1, 31))
        assert hits["by_purpose"]["user"] == 6 and hits["user_bots"]["ChatGPT-User"] == 3
        assert report_data.crawler_hits(tmp, dt.date(2026, 3, 1), dt.date(2026, 3, 31)) is None
    finally:
        shutil.rmtree(tmp)


# ---------------------------------------------------------------- search data and metrics

def test_periods():
    assert sd.month_range("2024-02") == (dt.date(2024, 2, 1), dt.date(2024, 2, 29))
    assert sd.shift_month("2026-01", -1) == "2025-12" and sd.shift_month("2026-11", 2) == "2027-01"
    assert sd.quarter_months("2026-Q4") == ["2026-10", "2026-11", "2026-12"]
    assert sd.last_full_month(dt.date(2026, 1, 5)) == "2025-12"

    class Args:
        month, quarter = None, "2026-Q1"
    p = report_data.periods(Args)
    assert p["prev_id"] == "2025-Q4" and p["yoy_id"] == "2025-Q1" and p["prev_label"] == "Q4 2025" and p["cur"][1] == dt.date(2026, 3, 31)
    Args.month, Args.quarter = "2026-01", None
    p = report_data.periods(Args)
    assert p["prev_id"] == "2025-12" and p["yoy_id"] == "2025-01" and p["label"] == "January 2026"


def test_rankings():
    table = [{"query": q, "clicks": 1, "impressions": 10, "position": pos}
             for q, pos in (("a", 1.0), ("b", 3.4), ("c", 3.5), ("d", 10.4), ("e", 10.5), ("f", 20.4), ("g", 45.0))]
    assert sd.ranking_distribution(table) == {"top3": 2, "p4_10": 2, "p11_20": 2, "p21_plus": 1, "top10": 4, "queries": 7}
    tracked = sd.tracked_keywords([{"keyword": "A", "priority": "1"}, {"keyword": "zzz"}], table, [{"query": "a", "clicks": 0, "impressions": 5, "position": 6.0}])
    assert tracked[0]["position"] == 1.0 and tracked[0]["position_before"] == 6.0 and tracked[1]["position"] is None


def test_brand_pattern():
    assert sd.brand_regex(["Acme Dental", "AD"]) == r"(?i)\b(acme\ dental|acmedental)\b"     # names under 3 letters are skipped
    assert sd.brand_regex([]) is None
    ion = re.compile(sd.brand_regex(["Ion"]))                                                 # whole words only
    assert ion.search("ion skincare reviews") and not ion.search("best solution for a station")


def test_query_evidence_sorts_searches_for_the_baseline_inputs():
    rows = [("acme dental reviews", 90), ("best dentist springfield", 80), ("how much do dental implants cost", 70),
            ("dental implants", 60), ("a dentist who is open on sunday near the mall", 10), ("is acme dental legit", 5)]
    table = [{"query": q, "clicks": 1, "impressions": n, "position": 5.0} for q, n in rows]
    got = {k: [r["query"] for r in v] for k, v in sd.query_evidence(table, sd.brand_regex(["Acme Dental"])).items()}
    assert got["brand"] == ["acme dental reviews", "is acme dental legit"]                      # brand first, whatever else matches
    assert got["questions"] == ["how much do dental implants cost", "a dentist who is open on sunday near the mall"]
    assert got["buying"] == ["best dentist springfield", "how much do dental implants cost"]    # a search can be in both lists
    assert got["other"] == ["dental implants"]
    assert len(sd.query_evidence(table)["brand"]) == 0 and sd.site_properties(None, "https://www.Acme.example/")["domain"] == "acme.example"


def test_keywords_file():
    tmp = Path(tempfile.mkdtemp())
    try:
        (tmp / "keywords.csv").write_text("keyword,page,priority,notes\ndentist springfield,/,1,\n# a comment,,,\n,,,\n")
        assert sd.read_keywords(tmp) == [{"keyword": "dentist springfield", "page": "/", "priority": "1", "notes": ""}]
        assert sd.read_keywords(tmp / "nowhere") == []
    finally:
        shutil.rmtree(tmp)


def test_target_status_and_formats():
    row = {"baseline": "100", "baseline_period": "2026-01", "target": "200", "due": "2026-05-01"}
    assert metrics_lib.target_status("organic_clicks", 200, row, dt.date(2026, 2, 28)) == "Achieved"
    assert metrics_lib.target_status("organic_clicks", 130, row, dt.date(2026, 2, 28)) == "On track"     # 30% there, 31% of the time gone
    assert metrics_lib.target_status("organic_clicks", 105, row, dt.date(2026, 3, 31)) == "Behind"
    assert metrics_lib.target_status("organic_clicks", None, row, dt.date(2026, 2, 28)) == "Not measured"
    assert metrics_lib.target_status("organic_clicks", 150, {"target": ""}, dt.date(2026, 2, 28)) == "No target"
    assert metrics_lib.target_status("organic_clicks", 150, {"target": "200", "baseline": "", "due": ""}, dt.date(2026, 2, 28)) == "No baseline"
    lower = {"baseline": "20", "baseline_period": "2026-01", "target": "10", "due": "2026-05-01"}
    assert metrics_lib.target_status("avg_position", 9.5, lower, dt.date(2026, 2, 28)) == "Achieved"
    assert metrics_lib.fmt("ai_named_rate", 0.2917) == "29%" and metrics_lib.fmt("ctr", 0.0093) == "0.9%"
    assert metrics_lib.fmt("organic_clicks", 4840) == "4,840" and metrics_lib.fmt("manual:leads", 14.0) == "14" and metrics_lib.fmt("x", None) == "n/a"
    assert metrics_lib.change("organic_clicks", 556, 371) == "+50%" and metrics_lib.change("ai_named_rate", 0.31, 0.25) == "+6.0 pts"
    assert metrics_lib.change("avg_position", 8.0, 10.0) == "-2.0 (better)" and metrics_lib.change("organic_clicks", 5, None) == "n/a"
    assert metrics_lib.label("manual:booked_calls") == "Booked calls" and metrics_lib.label("queries_top10") == "Queries in Google's top 10"


def test_manual_metrics():
    tmp = Path(tempfile.mkdtemp())
    try:
        metrics_lib.set_manual(tmp, "2026-01", {"leads": 14})
        metrics_lib.set_manual(tmp, "2026-02", {"leads": 10, "revenue": 8200.5})
        metrics_lib.set_manual(tmp, "2026-03", {"leads": 6})
        assert metrics_lib.manual_values(tmp, "2026-02", ["2026-02"]) == {"manual:leads": 10, "manual:revenue": 8200.5}
        quarter = metrics_lib.manual_values(tmp, "2026-Q1", ["2026-01", "2026-02", "2026-03"])
        assert quarter == {"manual:leads": 30}                                             # revenue is missing for two months, so it isn't summed
        assert metrics_lib.manual_values(tmp, "2026-04", ["2026-04"]) == {}
    finally:
        shutil.rmtree(tmp)


def test_panel_metrics_from_a_summary():
    cfg = json.loads((FIXTURES / "panel" / "brand.json").read_text())
    _, s = report.build(str(FIXTURES / "panel"), "2026-02-10", None, cfg, do_review=False)
    m = metrics_lib.panel_metrics(s)
    assert abs(m["ai_named_rate"] - 10 / 13) < 1e-3 and m["aio_shown_rate"] == 0.75 and abs(m["aio_cited_rate"] - 2 / 3) < 1e-3
    assert m["ai_recommended_rate"] is None


def test_report_tables_from_data():
    data = {"period": {"label": "January 2026", "prev_label": "December 2025"},
            "rankings": {"cur": {"top3": 5, "p4_10": 7, "p11_20": 3, "p21_plus": 10, "top10": 12, "queries": 25},
                         "prev": {"top3": 2, "p4_10": 8, "p11_20": 3, "p21_plus": 9, "top10": 10, "queries": 22},
                         "tracked": [{"keyword": "dentist springfield", "priority": "1", "page": "/", "position": 4.2, "position_before": 9.0, "clicks": 12, "impressions": 300},
                                     {"keyword": "implants cost", "priority": "2", "page": "", "position": None, "position_before": None, "clicks": 0, "impressions": 0}]}}
    md = report_data.rankings_md(data)
    assert "| Top 3 | 5 | 2 | +3 |" in md and "| dentist springfield | 1 | 4.2 | 9.0 | up 4.8 | 12 |" in md and "not shown" in md
    assert "not measured" in report_data.rankings_md({"period": data["period"], "rankings": None})
    assert "had not run" in report_data.aeo_md({"panel": None}) and "without its `aio` engine" in report_data.aeo_md({"panel": {"google": None}})


def test_country_lookup():
    rows = [{"location_code": 21167, "location_type": "State", "country_iso_code": "DE"},
            {"location_code": 2276, "location_type": "Country", "country_iso_code": "DE"}]
    assert ai_panel_prep.country_location(rows, "DE") == 2276
    assert ai_panel_prep.country_location(rows, "FR") is None and ai_panel_prep.country_location(None, "DE") is None


# ---------------------------------------------------------------- Google's AI features, from Search Console

class FakeSearchConsole:
    """Stands in for the Search Console API: answers from a list of (date, page, impressions, clicks) rows."""

    def __init__(self, rows):
        self.rows, self.bodies = rows, []

    def post(self, url, json=None, timeout=None):
        self.bodies.append(json)
        dims = json.get("dimensions") or []
        grouped: dict = {}
        for day, page, impressions, clicks in self.rows:
            if not json["startDate"] <= day <= json["endDate"]:
                continue
            key = tuple({"date": day, "page": page}[d] for d in dims)
            slot = grouped.setdefault(key, {"keys": list(key), "impressions": 0, "clicks": 0})
            slot["impressions"] += impressions
            slot["clicks"] += clicks
        rows = list(grouped.values())
        for r in rows:
            r["ctr"] = r["clicks"] / r["impressions"] if r["impressions"] else 0
            if not dims:
                r.pop("keys")

        class Response:
            def raise_for_status(self):
                pass

            def json(self):
                return {"rows": rows}
        return Response()


def test_google_ai_features_come_from_search_console_with_their_own_scope():
    api = FakeSearchConsole([("2026-05-10", "https://a.example/x", 99, 9),          # before Search Console has this data
                             ("2026-05-20", "https://a.example/x", 40, 2), ("2026-07-03", "https://a.example/x", 100, 5),
                             ("2026-07-09", "https://a.example/y", 300, 1)])
    assert sd.gsc_ai_totals(api, "sc-domain:a.example", dt.date(2026, 4, 1), dt.date(2026, 4, 30)) is None and not api.bodies
    may = sd.gsc_ai_totals(api, "sc-domain:a.example", dt.date(2026, 5, 1), dt.date(2026, 5, 31))
    assert may == {"impressions": 40, "clicks": 2, "ctr": 0.05, "partial": True}                # counted from the 18th only
    assert api.bodies[-1]["scope"] == "generativeAi" and api.bodies[-1]["startDate"] == "2026-05-18"
    july = sd.gsc_ai_totals(api, "sc-domain:a.example", dt.date(2026, 7, 1), dt.date(2026, 7, 31))
    assert july == {"impressions": 400, "clicks": 6, "ctr": 0.015, "partial": False}
    months = sd.gsc_ai_by_month(api, "sc-domain:a.example", "2026-03", "2026-07")
    assert list(months) == ["2026-05", "2026-06", "2026-07"] and months["2026-06"] == {"impressions": 0, "clicks": 0}
    assert months["2026-07"] == {"impressions": 400, "clicks": 6}
    pages = sd.gsc_ai_pages(api, "sc-domain:a.example", dt.date(2026, 7, 1), dt.date(2026, 7, 31))
    assert [x["page"] for x in pages] == ["https://a.example/y", "https://a.example/x"]          # by impressions, not clicks
    plain = sd.gsc_rows(api, "sc-domain:a.example", dt.date(2026, 7, 1), dt.date(2026, 7, 31))
    assert "scope" not in api.bodies[-1] and plain                                               # the default stays everything


def test_google_ai_section_of_a_report():
    period = {"label": "July 2026", "prev_label": "June 2026", "unfinished": False}
    cur = {"google_ai_impressions": 400, "google_ai_clicks": 6, "impressions": 2000, "organic_clicks": 60}
    prev = {"google_ai_impressions": 200, "google_ai_clicks": 3}
    data = {"period": period, "site": {"gsc_property": "sc-domain:a.example"}, "values": {"cur": cur, "prev": prev},
            "google_ai_pages": [{"page": "https://a.example/y", "impressions": 300, "clicks": 1}]}
    md = report_data.google_ai_md(data)
    assert "| Impressions in AI features | 400 | 200 | +100% | 20% |" in md and "| Clicks from AI features | 6 | 3 | +100% | 10% |" in md
    assert "| a.example/y | 300 | 1 |" in md
    partial = report_data.google_ai_md({**data, "values": {"cur": cur, "prev": {**prev, "google_ai_partial": True}}})
    assert "not comparable" in partial and "| 200 (partial) |" in partial   # a month that starts on the 18th isn't a fair base
    nothing = report_data.google_ai_md({**data, "google_ai_pages": [], "values": {"cur": {**cur, "google_ai_impressions": 0, "google_ai_clicks": 0}, "prev": prev}})
    assert "included in Search generative AI features" in nothing        # zero impressions points at the Search Console setting
    assert "after this period" in report_data.google_ai_md({**data, "values": {"cur": {}, "prev": {}}})
    assert "not connected" in report_data.google_ai_md({**data, "site": {}, "values": {"cur": {}, "prev": {}}})


# ---------------------------------------------------------------- installed anywhere: skills folder or plugin

def test_skills_are_found_next_to_the_kit_in_the_skills_folder_and_in_plugins():
    tmp = Path(tempfile.mkdtemp())
    saved = common.CLAUDE_DIR, common.KIT_SKILLS_DIR
    try:
        claude = tmp / ".claude"
        for where, name in ((claude / "skills", "ai-seo"), (tmp / "old" / "skills", "seo"), (tmp / "new" / "skills", "seo"),
                            (tmp / "kit", "action-plan")):
            (where / name).mkdir(parents=True)
            (where / name / "SKILL.md").write_text("---\nname: x\n---\n")
        (claude / "plugins").mkdir()
        (claude / "plugins" / "installed_plugins.json").write_text(json.dumps({"version": 2, "plugins": {
            "claude-seo@m": [{"installPath": str(tmp / "old"), "lastUpdated": "2026-01-01T00:00:00Z"},
                             {"installPath": str(tmp / "new"), "lastUpdated": "2026-06-01T00:00:00Z"}],
            "broken@m": "not a list"}}))
        common.CLAUDE_DIR, common.KIT_SKILLS_DIR = claude, tmp / "kit"
        assert common.find_skill("action-plan") == tmp / "kit" / "action-plan"          # the kit's own skills sit next to each other
        assert common.find_skill("ai-seo") == claude / "skills" / "ai-seo"
        assert common.find_skill("seo") == tmp / "new" / "skills" / "seo"               # the newest plugin install wins
        assert common.find_skill("nope") is None
        (claude / "plugins" / "installed_plugins.json").write_text("{not json")
        assert common.find_skill("seo") is None and common.find_skill("ai-seo")         # an unreadable registry is not an error
    finally:
        common.CLAUDE_DIR, common.KIT_SKILLS_DIR = saved
        shutil.rmtree(tmp)


def test_other_tools_are_started_with_the_users_own_path():
    saved = dict(os.environ)
    try:
        here = str(Path(sys.executable).parent)
        os.environ["VIRTUAL_ENV"] = "/tmp/some-venv"
        os.environ["PATH"] = os.pathsep.join([here, "/tmp/some-venv/bin", "/usr/local/bin", "/usr/bin"])
        env = common.shell_env()
        assert env["PATH"] == os.pathsep.join(["/usr/local/bin", "/usr/bin"]) and "VIRTUAL_ENV" not in env   # uv's environment is gone
        assert os.environ["VIRTUAL_ENV"] == "/tmp/some-venv"                                                  # and ours is untouched
    finally:
        os.environ.clear()
        os.environ.update(saved)


def test_schedule_launcher_finds_the_kit_wherever_it_lives_now():
    tmp = Path(tempfile.mkdtemp())
    saved = os.environ.get("CLAUDE_CONFIG_DIR")
    try:
        claude = tmp / ".claude"
        os.environ["CLAUDE_CONFIG_DIR"] = str(claude)
        rel = Path("skills") / "search-monitoring" / "scripts" / "monitor.py"
        last_known = tmp / "gone" / rel
        assert job.find_monitor(str(last_known)) is None                                  # nothing installed anywhere
        for root in (tmp / "v1", tmp / "v2"):
            (root / rel).parent.mkdir(parents=True)
            (root / rel).write_text("")
        (claude / "plugins").mkdir(parents=True)
        (claude / "plugins" / "installed_plugins.json").write_text(json.dumps({"plugins": {
            "kit@m": [{"installPath": str(tmp / "v1"), "lastUpdated": "2026-01-01"}, {"installPath": str(tmp / "v2"), "lastUpdated": "2026-02-01"}]}}))
        assert job.find_monitor(str(last_known)) == tmp / "v2" / rel                       # after a plugin update, the new version
        shutil.rmtree(tmp / "v2")
        assert job.find_monitor(str(last_known)) == tmp / "v1" / rel
        (claude / rel).parent.mkdir(parents=True)
        (claude / rel).write_text("")
        assert job.find_monitor(str(last_known)) == claude / rel                           # a personal skill comes first
    finally:
        os.environ.pop("CLAUDE_CONFIG_DIR", None) if saved is None else os.environ.__setitem__("CLAUDE_CONFIG_DIR", saved)
        shutil.rmtree(tmp)


def frontmatter(text: str) -> dict:
    """Top-level keys of a SKILL.md's frontmatter (nested lines stay with their key)."""
    block = text.split("---\n")[1]
    out, key = {}, None
    for line in block.splitlines():
        m = re.match(r"([a-z_-]+):\s?(.*)", line)
        if m:
            key = m.group(1)
            out[key] = m.group(2)
        elif key and line.strip():
            out[key] += "\n" + line
    return out


def test_the_repo_installs_as_a_plugin_and_follows_the_agent_skills_spec():
    plugin = json.loads((KIT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    market = json.loads((KIT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    version = plugin["version"]
    assert re.fullmatch(r"\d+\.\d+\.\d+", version) and re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", plugin["name"])
    assert not plugin["name"].startswith(("claude-", "anthropic-"))                       # reserved by Claude Code
    entry = market["plugins"][0]
    assert market["owner"]["name"] and market["description"] and entry["name"] == plugin["name"] and entry["source"] == "./"
    assert "version" not in entry and "version" not in market                             # one place only: plugin.json
    changelog = (KIT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert re.search(r"^## \[?" + re.escape(version) + r"\b", changelog, re.M), "CHANGELOG.md has no entry for the plugin version"
    allowed = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}      # the Agent Skills spec
    skills = sorted(d for d in (KIT / "skills").iterdir() if d.is_dir())
    assert len(skills) == 8
    for folder in skills:
        text = (folder / "SKILL.md").read_text(encoding="utf-8")
        fm = frontmatter(text)
        assert set(fm) <= allowed, (folder.name, set(fm) - allowed)
        assert fm["name"] == folder.name and re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", fm["name"]) and len(fm["name"]) <= 64
        assert 1 <= len(fm["description"]) <= 1024, (folder.name, len(fm["description"]))
        assert ": " not in fm["description"] and "<" not in fm["description"]            # stays valid YAML, and valid for uploads
        assert len(fm["compatibility"]) <= 500 and fm["license"] == "MIT"
        assert f'version: "{version}"' in fm["metadata"], f"{folder.name}: metadata.version must match plugin.json"
        assert len(text.splitlines()) < 500, f"{folder.name}: keep SKILL.md under 500 lines and move detail to references/"
        # nothing in a skill may assume where it was installed
        for path in folder.rglob("*"):
            if path.suffix in (".md", ".py") and "__pycache__" not in path.parts and path.name != "setup-facts.md":
                body = path.read_text(encoding="utf-8")
                for own in (d.name for d in skills):
                    assert f".claude/skills/{own}/" not in body, f"{path.relative_to(KIT)} hard-codes where {own} is installed"
    for doc in list(KIT.glob("*.md")) + list((KIT / "docs").glob("*.md")) + list((KIT / "skills").rglob("*.md")) + list((KIT / "evals").rglob("*.md")):
        if doc.name != "setup-facts.md":
            assert "\u2014" not in doc.read_text(encoding="utf-8"), f"{doc.relative_to(KIT)} has an em dash"


def test_every_script_declares_what_it_needs():
    """Each script that is run directly carries a PEP 723 block, so `uv run <script>` works from any folder."""
    needs_requests = {"search_data", "metrics_lib", "monitor", "setup_check"}          # kit modules that import requests
    for path in sorted(list((KIT / "skills").rglob("scripts/*.py")) + list((KIT / "tests").glob("*.py"))):
        text = path.read_text(encoding="utf-8")
        if "__main__" not in text:
            assert not text.startswith("# /// script"), f"{path.name} is a library, not an entry point"
            continue
        m = re.match(r'# /// script\n# requires-python = ">=3\.10"\n# dependencies = \[(.*)\]\n# ///\n', text)
        assert m, f"{path.relative_to(KIT)} needs the inline metadata block at its top"
        deps = {d.strip().strip('"') for d in m.group(1).split(",") if d.strip()}
        if path.parent.name == "tests":            # the tests name these modules in their own text
            continue
        imports = set(re.findall(r"^\s*(?:import|from) (\w+)", text, re.M))
        want = set()
        if "requests" in imports or imports & needs_requests or path.name == "job.py":   # job.py runs monitor.py in its own process
            want.add("requests")
        if "google_session" in text or "session()" in text or path.name == "job.py":
            want.add("google-auth")
        if "markdown" in imports:
            want.add("markdown")
        assert want <= deps, f"{path.relative_to(KIT)} declares {sorted(deps)} but needs {sorted(want)}"


def test_first_run_creates_the_config_files_once():
    import setup_check
    tmp = Path(tempfile.mkdtemp())
    saved = setup_check.AGENCY_PATH, setup_check.FACTS_PATH, setup_check.SKILL_DIR, setup_check.CLAUDE_DIR
    try:
        # a stand-in skill folder and Claude folder, so the test never sees this machine's real notes
        skill = tmp / "skill"
        shutil.copytree(KIT / "skills" / "seo-client-setup" / "assets", skill / "assets")
        (skill / "references").mkdir()
        shutil.copy(KIT / "skills" / "seo-client-setup" / "references" / "setup-facts.example.md", skill / "references")
        setup_check.SKILL_DIR, setup_check.CLAUDE_DIR = skill, tmp / "claude"
        setup_check.AGENCY_PATH, setup_check.FACTS_PATH = tmp / "cfg" / "agency.json", tmp / "cfg" / "setup-facts.md"
        first = setup_check.init_files()
        assert all("created from the example" in line for line in first), first
        assert json.loads(setup_check.AGENCY_PATH.read_text())["access_email"] == "you@your-agency.com"
        assert oct(setup_check.AGENCY_PATH.stat().st_mode)[-3:] == "600"
        setup_check.AGENCY_PATH.write_text('{"access_email": "me@mine.example"}')
        assert all("left as is" in line for line in setup_check.init_files())             # never overwrites
        assert "me@mine.example" in setup_check.AGENCY_PATH.read_text()
        # notes written before 1.0, inside the old skill folder, are carried over instead of the example
        setup_check.FACTS_PATH.unlink()
        old = tmp / "claude" / "skills" / "seo-client-setup" / "references" / "setup-facts.md"
        old.parent.mkdir(parents=True)
        old.write_text("my real notes")
        assert any("carried over" in line for line in setup_check.init_files())
        assert setup_check.FACTS_PATH.read_text() == "my real notes"
    finally:
        setup_check.AGENCY_PATH, setup_check.FACTS_PATH, setup_check.SKILL_DIR, setup_check.CLAUDE_DIR = saved
        shutil.rmtree(tmp)


def test_a_new_user_is_told_about_the_signature_and_never_signs_with_the_examples_names():
    import setup_check
    example = json.loads((KIT / "skills" / "seo-client-setup" / "assets" / "agency.example.json").read_text(encoding="utf-8"))
    assert example["agency_name"] in common.EXAMPLE_VALUES and example["sender_name"] in common.EXAMPLE_VALUES     # the stand-ins are known
    assert common.own_value("agency_name", example) == "" and common.own_value("sender_name", {"sender_name": " Sam Lee "}) == "Sam Lee"
    assert common.own_value("sender_name", {}) == ""
    tmp = Path(tempfile.mkdtemp())
    saved = setup_check.AGENCY_PATH, setup_check.load_agency
    try:
        setup_check.AGENCY_PATH = tmp / "agency.json"
        setup_check.AGENCY_PATH.write_text("{}")
        filled = {"access_email": "me@agency.example", "client_roots": ["~/clients"]}
        for agency, unsigned in (({**filled, "agency_name": "Acme SEO", "sender_name": "Your Name"}, ["sender_name", "agency_name"]),   # left as the example
                                 ({**filled}, ["sender_name", "agency_name"]),                                                        # a file from before the field existed
                                 ({**filled, "agency_name": "North Search", "sender_name": "Sam Lee"}, [])):
            setup_check.load_agency = lambda agency=agency: agency
            got = setup_check.check_agency()
            assert got["ok"] and got["unsigned"] == unsigned, got                      # optional: it never blocks the setup
        setup_check.load_agency = lambda: filled
        result = {"agency": setup_check.check_agency(), "env": {"missing_required": [], "missing_optional": []}, "dataforseo": {"ok": True, "balance_usd": 50},
                  "google": {"service_account_file": True, "search_console": {"ok": True}}, "bing": {"ok": True},
                  "skills": {"ok": True, "missing": []}, "claude_seo_runtime": {"ok": True}, "sites": []}
        steps = setup_check.next_steps(result)
        assert len(steps) == 1 and steps[0].startswith("Optional: set sender_name and agency_name") and "access email" in steps[0]
    finally:
        setup_check.AGENCY_PATH, setup_check.load_agency = saved
        shutil.rmtree(tmp)
    text = (KIT / "skills" / "client-onboarding" / "scripts" / "new_client.py").read_text(encoding="utf-8")
    assert 'own_value("sender_name")' in text and 'own_value("agency_name")' in text       # the email is filled from the user's own values only


def test_setup_check_names_each_missing_thing_once():
    import setup_check
    result = {"agency": {"ok": True},
              "env": {"missing_required": ["BING_WEBMASTER_API_KEY", "DATAFORSEO_PASSWORD", "DATAFORSEO_USERNAME"], "missing_optional": []},
              "dataforseo": {"ok": False, "detail": "DATAFORSEO_USERNAME or DATAFORSEO_PASSWORD not set"},
              "google": {"service_account_file": True}, "bing": {"ok": False, "detail": "BING_WEBMASTER_API_KEY not set"},
              "skills": {"ok": False, "missing": ["seo", "ai-seo"]}, "claude_seo_runtime": {"ok": True}, "sites": []}
    steps = setup_check.next_steps(result)
    assert sum("DATAFORSEO" in s for s in steps) == 1 and sum("BING_WEBMASTER" in s for s in steps) == 1   # not once per service too
    assert any("step 2" in s for s in steps) and any("./install.sh --third-party-only" in s for s in steps)
    result["env"]["missing_required"] = []          # the keys are set and the service still fails: now its detail is the news
    result["dataforseo"]["detail"] = "HTTP 401"
    assert "DataForSEO: HTTP 401" in setup_check.next_steps(result)


def test_review_findings_stay_fixed():
    # a brand at the end of a sentence with no space after the full stop is still the brand, not a domain
    assert panel.names_in("We recommend Acme.They offer audits.", ["Acme"], ["Acme"]) == ["Acme"]
    assert panel.names_in("Try the Agency.Acme is another.", ["Acme"], ["Acme"]) == ["Acme"]
    assert panel.names_in("See acme.example for prices", ["Acme"], ["Acme"]) == []                 # a real domain still isn't a mention
    tmp = Path(tempfile.mkdtemp())
    try:
        # a short row in the hand-entered file is skipped, and a file saved from Excel (byte-order mark) still reads
        (tmp / "metrics-manual.csv").write_bytes("\ufeffperiod,metric,value\n2026-11,leads\n2026-11,calls,7\n".encode("utf-8"))
        assert metrics_lib.read_manual(tmp) == {"2026-11": {"calls": 7.0}}
        (tmp / "keywords.csv").write_bytes("\ufeffkeyword,page,priority,notes\ndentist springfield,/,1,\n".encode("utf-8"))
        assert [k["keyword"] for k in sd.read_keywords(tmp)] == ["dentist springfield"]
        # a target for a hand-entered number needs no Google access, and is saved even with no baseline
        import targets

        class Args:
            folder, metric, baseline, baseline_period, target, stretch, due, owner, notes = str(tmp), "manual:calls", None, "2026-11", "20", None, None, None, None
        targets.emit = lambda *a, **k: None
        targets.cmd_set(Args)
        row = metrics_lib.read_targets(tmp)[0]
        assert (row["metric"], row["baseline"], row["target"]) == ("manual:calls", "7", "20")
        Args.metric = "manual:visits"
        targets.cmd_set(Args)
        assert metrics_lib.read_targets(tmp)[1]["baseline"] == ""
        # the crawler report covers the logs just parsed, not an earlier run's undated hits
        undated = {"by_day": {"unknown": {"GPTBot": 500}}, "top_pages": {}, "lines": 500, "requests": 500, "status": {}, "other_bots": {}}
        crawler_hits.merge(tmp, undated, ["old.log"])
        dated = {"by_day": {"2026-11-02": {"ClaudeBot": 2}}, "top_pages": {}, "lines": 2, "requests": 2, "status": {}, "other_bots": {}}
        text = crawler_hits.render(crawler_hits.merge(tmp, dated, ["new.log"]))
        assert "ClaudeBot" in text and "500" not in text
    finally:
        shutil.rmtree(tmp)


def test_second_review_findings_stay_fixed():
    tmp = Path(tempfile.mkdtemp())
    try:
        # a rating or a review total is a reading on a day: a quarter shows the last month's, never the sum
        for month, rating, reviews, calls in (("2026-10", 4.8, 120, 30), ("2026-11", 4.8, 125, 41), ("2026-12", 4.9, 131, 46)):
            metrics_lib.set_manual(tmp, month, {"gbp_rating": rating, "gbp_reviews": reviews, "gbp_calls": calls})
        q = metrics_lib.manual_values(tmp, "2026-Q4", ["2026-10", "2026-11", "2026-12"])
        assert q == {"manual:gbp_rating": 4.9, "manual:gbp_reviews": 131, "manual:gbp_calls": 117}
        # hand-entered numbers are stored exactly, however large
        metrics_lib.set_manual(tmp, "2026-12", {"revenue": 1234567, "leads": 123456.78})
        assert metrics_lib.read_manual(tmp)["2026-12"]["revenue"] == 1234567 and metrics_lib.read_manual(tmp)["2026-12"]["leads"] == 123456.78
        # a map-pack listing with a site of its own is not ours just because its name contains ours
        own, names = ["acme.example"], ["Acme Dental", "Acme"]
        assert not report.listing_is_ours({"title": "Acme Roofing Supplies", "domain": "rival.example"}, names, own)
        assert not report.listing_is_ours({"title": "Acme Roofing Supplies", "domain": None}, names, own)
        assert report.listing_is_ours({"title": "Acme Dental - Springfield", "domain": None}, names, own)
        assert report.listing_is_ours({"title": "A. Dental Group", "domain": "www.acme.example"}, names, own)
        # targets: 5% and 1,200 are understood and stored as numbers; nonsense is refused before anything is written
        import targets
        targets.emit = lambda *a, **k: None

        class Args:
            folder, metric, baseline, baseline_period, target, stretch, due, owner, notes = str(tmp), "manual:gbp_calls", "30", "2026-10", "1,200", None, "2027-03-31", None, None
        targets.cmd_set(Args)
        Args.metric, Args.target, Args.baseline = "ctr", "5%", "0.031"
        targets.cmd_set(Args)
        saved = {r["metric"]: r for r in metrics_lib.read_targets(tmp)}
        assert saved["manual:gbp_calls"]["target"] == "1200" and saved["ctr"]["target"] == "0.05"
        Args.target = "lots"
        try:
            targets.cmd_set(Args)
            raise AssertionError("a target that is not a number was accepted")
        except SystemExit:
            pass
        # the tracker: only a real priority word starts a section; a Due cell that isn't a date gets the default
        assert tracker._priority("High") == "high" and tracker._priority("High-level summary") is None
        assert tracker._priority("Leave alone") == "leave-alone" and tracker._priority("Lower priority ideas") is None
        # a row done in November and verified in December is November's work, once
        client = tmp / "client"
        client.mkdir()
        tracker.write_csv(client / "tracker.csv", tracker.TRACKER_FIELDS, [
            {"id": "5", "audit": "2026-10-15", "priority": "high", "action": "Fix the titles", "owner": "Claude", "due": "2026-11-30",
             "status": "verified", "status_date": "2026-12-02", "evidence": "", "notes": ""}])
        tracker.write_csv(client / "worklog.csv", tracker.WORKLOG_FIELDS, [
            {"date": "2026-11-28", "id": "2026-10-15:5", "type": "status", "summary": "open -> done", "urls": "", "by": "", "proof": "commit 1"},
            {"date": "2026-12-02", "id": "2026-10-15:5", "type": "status", "summary": "done -> verified", "urls": "", "by": "", "proof": ""}])
        assert [r["id"] for r in tracker.summarize(client, "2026-11")["finished"]] == ["5"]
        assert tracker.summarize(client, "2026-12")["finished"] == []
        # the report's client name comes from brand.json, not from a developer's CLAUDE.md heading
        (client / "CLAUDE.md").write_text("# CLAUDE.md\n\nBuild notes for the site.\n")
        (client / "brand.json").write_text(json.dumps({"any_names": ["Acme Dental"], "own_domains": ["acme.example"]}))
        assert report_data.client_name(client, {"domain": "acme.example"}) == "Acme Dental"
        (client / "brand.json").unlink()
        assert report_data.client_name(client, {"domain": "acme.example"}) == "acme.example"
        # a crawler log that covers part of a day can't lower that day's earlier, fuller count
        full = {"by_day": {"2026-12-07": {"GPTBot": 40}}, "top_pages": {}, "lines": 40, "requests": 40, "status": {}, "other_bots": {}}
        half = {"by_day": {"2026-12-07": {"GPTBot": 15, "ClaudeBot": 3}}, "top_pages": {}, "lines": 18, "requests": 18, "status": {}, "other_bots": {}}
        crawler_hits.merge(client, full, ["week1.log"])
        assert crawler_hits.merge(client, half, ["week2.log"])["by_day"]["2026-12-07"] == {"GPTBot": 40, "ClaudeBot": 3}
        # a panel whose prompts.csv had no group or intent column still scores
        run = client / "audits" / "2026-12-01"
        run.mkdir(parents=True)
        (run / "panel-raw.jsonl").write_text(json.dumps({"question": "best dentist", "engine": "chatgpt", "run": 0, "day": "2026-12-01",
                                                         "text": "Acme Dental is a good choice.", "sources": [], "brands": [], "cost": 0.002, "error": None}) + "\n")
        _, summary = report.build(str(client), "2026-12-01", None, {"any_names": ["Acme Dental"], "own_domains": ["acme.example"], "competitors": {}}, do_review=False)
        assert summary["named"] == 1
    finally:
        shutil.rmtree(tmp)


def test_monitoring_never_spends_or_stops_by_surprise():
    tmp = Path(tempfile.mkdtemp())
    saved = monitor.REGISTRY, monitor.google_session, monitor.panel, monitor.weekly, monitor.emit, monitor.add_alerts
    try:
        monitor.REGISTRY = tmp / "monitoring.json"
        client = tmp / "acme"
        client.mkdir()
        (client / "brand.json").write_text(json.dumps({"any_names": ["Acme"], "own_domains": ["acme.example"]}))
        (client / "prompts.csv").write_text("question,intent,priority,group\nbest dentist,best-of,1,core\n")
        calls = []
        monitor.google_session = lambda scopes: object()
        monitor.weekly = lambda folder, cfg, s: (["# Weekly check"], [])
        monitor.panel = lambda folder, cfg, force: (calls.append("panel") or (["## AI answer panel"], []))
        monitor.emit = lambda *a, **k: None
        monitor.add_alerts = lambda *a, **k: None

        class Run:
            folder, all, weekly, panel, quiet, json = str(client), False, False, False, True, False
        monitor.cmd_run(Run)
        assert calls == []                                  # never enabled: the free check only, no paid panel
        Run.panel = True
        monitor.cmd_run(Run)
        assert calls == ["panel"]                           # unless the panel is asked for in so many words
        assert (client / "monitoring" / f"{dt.date.today()}-weekly.md").exists()
        assert (client / "monitoring" / f"{dt.date.today()}-panel.md").exists()     # a panel-only run keeps the weekly report

        class Enable:
            folder, panel_max, engines, no_panel, panel, alert_drop, min_clicks = str(client), 0.5, None, True, False, None, None
        monitor.cmd_enable(Enable)
        Enable.panel_max, Enable.no_panel, Enable.engines = None, False, "chatgpt,aio"
        monitor.cmd_enable(Enable)                          # enabling again to change one thing...
        entry = monitor.settings(monitor.load_registry()["clients"][0])
        assert entry["panel"] is False and entry["panel_max_usd"] == 0.5 and entry["panel_engines"] == "chatgpt,aio"   # ...keeps the rest
        gone = monitor.run_one(tmp / "moved-away", monitor.settings({}), True, True, False)
        assert "Folder not found" in gone["alerts"][0]      # one missing folder is reported, and the run goes on
    finally:
        monitor.REGISTRY, monitor.google_session, monitor.panel, monitor.weekly, monitor.emit, monitor.add_alerts = saved
        shutil.rmtree(tmp)


def test_weekly_check_reads_the_tags_that_hide_a_page_from_google():
    d = sd.directives
    assert d("", '<meta name="robots" content="index, follow">') == {"index", "follow"}
    assert d("", '<META content="NoIndex, nofollow" name="ROBOTS">') == {"noindex", "nofollow"}      # any order, any case
    assert d("", "<meta name='googlebot' content='nosnippet'>") == {"nosnippet"}
    assert d("", '<meta name="bingbot" content="noindex">') == set()                                  # a rule for another engine
    assert d("noindex", "") == {"noindex"}
    assert d("max-snippet: 0, max-image-preview:large", "") == {"max-snippet:0", "max-image-preview:large"}
    assert d("googlebot: nosnippet", "") == {"nosnippet"}
    assert d("bingbot: noindex, nofollow", "") == set()                                               # the header names its crawler
    assert d("noarchive, bingbot: noindex, googlebot: nosnippet", "") == {"noarchive", "nosnippet"}
    assert d("unavailable_after: 25 Jun 2030 15:00:00 PST", "") & set(sd.BLOCKING) == set()

    saved = monitor.page_directives
    pages = {"https://acme.example/": {"index"}, "https://acme.example/pricing": {"nosnippet"}, "https://acme.example/gone": None}
    try:
        monitor.page_directives = lambda url: pages[url]
        state = {}
        lines, alerts = monitor.snippet_check(list(pages) + ["https://acme.example/"], state)
        assert len(alerts) == 1 and "pricing allows no snippet (nosnippet)" in alerts[0]
        assert "(2 checked)" in lines[-1] and "pricing: nosnippet" in lines[-1]                       # the page that didn't load isn't counted
        assert monitor.snippet_check(list(pages), state)[1] == []                                     # known and unchanged: said once
        pages["https://acme.example/pricing"] = {"noindex", "nosnippet"}
        assert "is set to noindex" in monitor.snippet_check(list(pages), state)[1][0]                 # it changed, so it is said again
        pages["https://acme.example/pricing"] = {"index"}
        lines, alerts = monitor.snippet_check(list(pages), state)
        assert alerts == [] and "none block indexing or snippets" in lines[-1]
    finally:
        monitor.page_directives = saved


def test_weekly_check_notices_when_conversions_stop():
    saved = sd.ga4_channels, sd.bing_traffic
    weeks = {}
    cur, prev = (dt.date(2026, 11, 8), dt.date(2026, 11, 14)), (dt.date(2026, 11, 1), dt.date(2026, 11, 7))
    channel = lambda sessions, events: {"sessions": sessions, "key_events": events, "purchases": 0, "revenue": 0.0}  # noqa: E731
    try:
        sd.ga4_channels = lambda s, prop, start, end: weeks[start]
        sd.bing_traffic = lambda domain, start, end: {"ok": True, "clicks": 12 if start == cur[0] else 8}
        site, cfg = {"domain": "acme.example", "ga4_property": "1"}, monitor.DEFAULTS
        weeks[cur[0]] = {"Organic Search": channel(300, 0), "Direct": channel(100, 0)}
        weeks[prev[0]] = {"Organic Search": channel(280, 4), "Direct": channel(90, 2)}
        lines, alerts = monitor.conversions_check(site, None, cur, prev, cfg)
        assert len(alerts) == 1 and "no key events this week (6 the week before)" in alerts[0]
        text = "\n".join(lines)
        assert "| Visits from organic search (GA4) | 300 | 280 | +7% |" in text and "| Clicks from Bing | 12 | 8 | +50% |" in text
        weeks[prev[0]] = {"Organic Search": channel(280, 2), "Direct": channel(90, 1)}
        assert monitor.conversions_check(site, None, cur, prev, cfg)[1] == []      # three one week and none the next is ordinary chance
        weeks[cur[0]] = {}
        assert "no visits this week" in monitor.conversions_check(site, None, cur, prev, cfg)[1][0]    # the tag itself is gone
        sd.bing_traffic = lambda domain, start, end: {"ok": False, "detail": "site not in the Bing account"}
        assert monitor.conversions_check({"domain": "acme.example", "ga4_property": None}, None, cur, prev, cfg) == ([], [])
    finally:
        sd.ga4_channels, sd.bing_traffic = saved


def test_the_search_console_screens_with_no_api_come_due_each_month():
    tmp = Path(tempfile.mkdtemp())
    saved = monitor.REGISTRY, monitor.CLIENT_ROOTS, monitor.emit
    try:
        client = tmp / "clients" / "acme"
        client.mkdir(parents=True)
        tracker.write_csv(client / "tracker.csv", tracker.TRACKER_FIELDS, [])
        monitor.REGISTRY, monitor.CLIENT_ROOTS = tmp / "monitoring.json", [tmp / "clients"]
        out = []
        monitor.emit = lambda rows, as_json, text: out.append(rows)

        class Due:
            json = False
        by_hand = lambda: [r for r in out[-1] if r["item"] == "Search Console by hand"]  # noqa: E731
        monitor.cmd_due(Due)
        assert "last logged never" in by_hand()[0]["detail"]
        entry = {"id": "-", "type": "monitoring", "summary": "Search Console by hand: no manual actions, 14 linking sites", "by": "me"}
        tracker.append_worklog(client, {**entry, "date": str(dt.date.today() - dt.timedelta(days=40))})
        monitor.cmd_due(Due)
        assert by_hand()                                    # 40 days ago is over a month: due again
        tracker.append_worklog(client, {**entry, "date": str(dt.date.today() - dt.timedelta(days=3))})
        monitor.cmd_due(Due)
        assert by_hand() == []
    finally:
        monitor.REGISTRY, monitor.CLIENT_ROOTS, monitor.emit = saved
        shutil.rmtree(tmp)


def test_real_visitor_speed_comes_from_chromes_history_and_reads_per_period():
    saved = sd.requests.post, sd.load_config
    calls = []

    class Reply:
        def __init__(self, status, body=None):
            self.status_code, self.ok, self._body = status, status == 200, body

        def json(self):
            return self._body

    def day(d):
        return {"year": d.year, "month": d.month, "day": d.day}
    ends = [dt.date(2026, 10, 3), dt.date(2026, 10, 31), dt.date(2026, 11, 28)]
    record = {"record": {"collectionPeriods": [{"firstDate": day(e - dt.timedelta(days=27)), "lastDate": day(e)} for e in ends],
                         "metrics": {"largest_contentful_paint": {"percentilesTimeseries": {"p75s": [3100, 2900, 2300]}},
                                     "interaction_to_next_paint": {"percentilesTimeseries": {"p75s": [None, 240, 180]}},
                                     "cumulative_layout_shift": {"percentilesTimeseries": {"p75s": ["0.21", "0.12", "0.04"]}}}}}

    def post(url, headers=None, json=None, timeout=None):
        calls.append((json["origin"], json.get("formFactor")))
        assert "key=" not in url and headers["X-Goog-Api-Key"] == "test-key"          # the key never goes in a URL
        return Reply(200, record) if json["origin"] == "https://www.acme.example" else Reply(404)
    try:
        sd.requests.post, sd.load_config = post, lambda: {"api_key": "test-key"}
        history = sd.crux_history("acme.example")
        assert calls == [("https://acme.example", "PHONE"), ("https://www.acme.example", "PHONE")]      # Chrome files a site under one origin
        assert history["origin"] == "https://www.acme.example" and history["devices"] == "phones" and len(history["periods"]) == 3
        november = sd.cwv_at(history, dt.date(2026, 11, 30))
        assert november == {"cwv_lcp_ms": 2300.0, "cwv_inp_ms": 180.0, "cwv_cls": 0.04, "cwv_window_end": "2026-11-28", "cwv_devices": "phones"}
        october = sd.cwv_at(history, dt.date(2026, 10, 31))
        assert october["cwv_lcp_ms"] == 2900.0 and october["cwv_cls"] == 0.12
        assert sd.cwv_at(history, dt.date(2026, 9, 30)) == {}              # before Chrome's first window: not measured, never guessed
        assert sd.cwv_at(history, dt.date(2027, 3, 31)) == {}              # and a reading months old is not this period's
        assert [sd.cwv_status(k, v) for k, v in (("cwv_lcp_ms", 2300), ("cwv_lcp_ms", 2900), ("cwv_inp_ms", 600), ("cwv_cls", None))] \
            == ["Good", "Needs improvement", "Poor", "n/a"]
        assert (metrics_lib.fmt("cwv_lcp_ms", 2300.0), metrics_lib.fmt("cwv_inp_ms", 180.0), metrics_lib.fmt("cwv_cls", 0.04)) == ("2.3 s", "180 ms", "0.04")
        assert metrics_lib.change("cwv_lcp_ms", 2300.0, 2900.0) == "-0.6 s (better)" and metrics_lib.change("cwv_cls", 0.12, 0.04) == "+0.08 (worse)"
        assert metrics_lib.change("cwv_inp_ms", 181.0, 180.0) == "no change"
        row = {"target": "2500", "baseline": "3100", "baseline_period": "2026-09", "due": "2027-03-31"}
        assert metrics_lib.target_status("cwv_lcp_ms", 2300.0, row, dt.date(2026, 11, 30)) == "Achieved"   # lower is better
        data = {"values": {"cur": november, "prev": october}, "period": {"label": "Nov 2026", "prev_label": "Oct 2026"}}
        text = report_data.speed_md(data)
        assert "| Loading: the main content appears (LCP) | 2.3 s | 2.9 s | -0.6 s (better) | 2.5 s or less | Good |" in text
        assert "passes Google's Core Web Vitals" in text and "28 days to 2026-11-28" in text
        data["values"]["cur"] = october
        assert "does not pass Google's Core Web Vitals yet: loading, responsiveness, visual stability." in report_data.speed_md(data)
        assert report_data.speed_section({"values": {"cur": {}, "prev": {}}, "period": data["period"]}) == ""   # no reading, no section
        sd.requests.post = lambda *a, **k: Reply(404)
        assert sd.crux_history("tiny.example")["ok"] is False             # too few Chrome visits: said, not guessed
        sd.load_config = lambda: {}
        assert "no Google API key" in sd.crux_history("acme.example")["detail"]
    finally:
        sd.requests.post, sd.load_config = saved
        metrics_lib.crux.cache_clear()


def _site(pages: dict):
    """A stand-in for the web: url -> (status, location or html, optional X-Robots-Tag)."""
    def get(url: str) -> dict:
        if url not in pages:
            return {"status": 404, "html": ""}
        status, body, *rest = pages[url]
        return {"status": status, "location": body if status in migration.REDIRECTS else None,
                "html": body if status == 200 else "", "robots_header": rest[0] if rest else ""}
    return get


def test_a_redirect_map_is_checked_on_paper_before_anything_is_requested():
    m = migration
    assert m.norm("HTTPS://WWW.Acme.Example:443/Pricing?x=1#top") == "https://www.acme.example/Pricing?x=1"     # path case is kept
    assert m.norm("https://acme.example") == "https://acme.example/"
    assert m.on_host("https://acme.example/a?b=1", "staging.acme.example") == "https://staging.acme.example/a?b=1"
    assert m.on_host("https://acme.example/a", "http://localhost:3000") == "http://localhost:3000/a"
    assert [m.decision_of(v) for v in ("SAME", " gone ", "410", "keep", "https://acme.example/X", "")] == \
        ["same", "gone", "gone", "same", "https://acme.example/X", ""]
    xml = {"https://acme.example/sitemap.xml": "<sitemapindex><sitemap><loc>https://acme.example/pages.xml</loc></sitemap>"
                                                 "<sitemap><loc>https://acme.example/posts.xml</loc></sitemap></sitemapindex>",
           "https://acme.example/pages.xml": "<urlset><url><loc> https://acme.example/ </loc></url><url><loc>https://acme.example/a?x=1&amp;y=2</loc></url></urlset>",
           "https://acme.example/posts.xml": "<urlset><url><loc>https://acme.example/</loc></url><url><loc>https://acme.example/blog/one</loc></url></urlset>"}
    assert m.sitemap_urls(["https://acme.example/sitemap.xml"], xml.get) == \
        ["https://acme.example/", "https://acme.example/a?x=1&y=2", "https://acme.example/blog/one"]
    rows = m.merge_sources([{"keys": ["https://acme.example/a"], "clicks": 5, "impressions": 50},
                            {"keys": ["https://acme.example/a#faq"], "clicks": 2, "impressions": 9},       # an anchor is the same page
                            {"keys": ["https://acme.example/b"], "clicks": 9, "impressions": 20}],
                           ["https://acme.example/a", "https://acme.example/c"], ["https://acme.example/c"])
    assert [(r["url"][-1], r["clicks"], r["sources"]) for r in rows] == [("b", 9, "search-console"), ("a", 7, "search-console+sitemap"), ("c", 0, "sitemap+list")]

    # run again after launch, the baseline keeps what each page returned before, and never forgets a URL
    first = [{"url": "https://acme.example/a", "clicks": "7", "impressions": "59", "status": "200", "title": "A", "location": "", "indexable": "yes", "canonical": ""},
             {"url": "https://acme.example/old-only", "clicks": "3", "impressions": "30", "status": "200", "title": "Old", "location": "", "indexable": "yes", "canonical": ""}]
    again = m.keep_first_reading([{"url": "https://acme.example/a", "clicks": 9, "impressions": 70, "sources": "search-console"},
                                  {"url": "https://acme.example/new", "clicks": 1, "impressions": 5, "sources": "sitemap"}], first)
    assert [(r["url"][-1], r["clicks"], r.get("status", "")) for r in again] == [("a", 9, "200"), ("y", 3, "200"), ("w", 1, "")]

    base = [{"url": f"https://acme.example/{p}", "clicks": c} for p, c in (("a", 40), ("b", 30), ("c", 0), ("d", 5), ("e", 3), ("f", 2))]
    plan = [{"old_url": "https://acme.example/a", "new_url": "https://acme.example/b", "note": ""},          # a chain: b moves on
            {"old_url": "https://acme.example/b", "new_url": "https://acme.example/new-b", "note": ""},
            {"old_url": "https://acme.example/d", "new_url": "https://acme.example/e", "note": ""},          # a loop
            {"old_url": "https://acme.example/e", "new_url": "https://acme.example/d", "note": ""},
            {"old_url": "https://acme.example/f", "new_url": "/relative", "note": ""},
            {"old_url": "https://acme.example/c", "new_url": "", "note": "not decided"}]
    res = m.map_problems(base, plan, "acme.example")
    kinds = {(p["kind"], p["url"][-1]) for p in res["problems"]}
    assert {("chain", "a"), ("loop", "d"), ("loop", "e"), ("bad-url", "f"), ("undecided", "c"), ("undecided", "f")} <= kinds
    assert res["blocking"] == 5 and res["clicks_total"] == 80           # c has no clicks: listed, and it doesn't hold up the launch
    good = [{"old_url": b["url"], "new_url": "same" if b["url"][-1] in "ab" else "gone", "note": ""} for b in base]
    assert m.map_problems(base, good, "acme.example")["blocking"] == 0
    crowd = [{"old_url": f"https://acme.example/old-{i}", "new_url": "https://acme.example/", "note": ""} for i in range(10)]
    assert any(p["kind"] == "many-to-homepage" for p in m.map_problems([], crowd)["problems"])
    twice = [{"old_url": "https://acme.example/a", "new_url": "same", "note": ""}, {"old_url": "https://acme.example/a", "new_url": "gone", "note": ""}]
    assert [p["kind"] for p in m.map_problems([], twice)["problems"]] == ["duplicate"]
    assert m.map_problems([], [{"old_url": "https://other.example/a", "new_url": "same", "note": ""}], "acme.example")["problems"][0]["kind"] == "other-site"


def test_each_redirect_is_judged_by_what_the_server_really_does():
    m = migration
    page = '<html><head><title>T</title><link rel="canonical" href="{}"></head></html>'
    new = "https://acme.example/new"
    web = {"https://acme.example/old": (301, "/new"), new: (200, page.format(new)),
           "https://acme.example/temp": (302, new),
           "https://acme.example/hop": (301, "https://acme.example/hop2"), "https://acme.example/hop2": (301, new),
           "https://acme.example/astray": (301, "https://acme.example/"), "https://acme.example/": (200, page.format("https://acme.example/")),
           "https://acme.example/stays": (200, page.format("https://acme.example/stays")),
           "https://acme.example/refresh": (200, '<meta http-equiv="refresh" content="0;url=/new">'),
           "https://acme.example/to-hidden": (301, "https://acme.example/hidden"), "https://acme.example/hidden": (200, '<meta name="robots" content="noindex">'),
           "https://acme.example/to-header": (308, "https://acme.example/header"), "https://acme.example/header": (200, "<html></html>", "noindex"),
           "https://acme.example/to-other": (301, "https://acme.example/other"), "https://acme.example/other": (200, page.format(new)),
           "https://acme.example/to-missing": (301, "https://acme.example/missing"),
           "https://acme.example/error": (500, "")}
    get = _site(web)
    check = lambda old, decision, **kw: m.check_row(old, decision, get, **kw)["result"]  # noqa: E731
    assert check("https://acme.example/old", new) == "ok"
    assert check("https://acme.example/temp", new) == "temporary"
    assert check("https://acme.example/hop", new) == "chain"
    assert check("https://acme.example/astray", new) == "wrong-target"
    assert check("https://acme.example/stays", new) == "not-redirected"
    assert check("https://acme.example/error", new) == "broken" and check("https://acme.example/nowhere", new) == "broken"
    assert check("https://acme.example/refresh", new) == "client-side-redirect"
    assert check("https://acme.example/to-hidden", "https://acme.example/hidden") == "target-noindex"
    assert check("https://acme.example/to-header", "https://acme.example/header") == "target-noindex"       # the header counts as much as the tag
    assert check("https://acme.example/to-other", "https://acme.example/other") == "target-canonical"
    assert check("https://acme.example/to-missing", "https://acme.example/missing") == "target-broken"
    assert check("https://acme.example/old", new, allowed=lambda url: False) == "target-blocked"
    assert check("https://acme.example/stays", "same") == "ok" and check("https://acme.example/old", "same") == "moved"
    assert check("https://acme.example/nowhere", "gone") == "ok" and check("https://acme.example/stays", "gone") == "still-there"
    assert check("https://acme.example/old", "gone") == "redirects"
    row = m.check_row("https://acme.example/hop", new, get)
    assert row["hops"] == 2 and row["final_url"] == new and row["final_status"] == 200

    # on staging, the same map is requested on the staging host; a canonical that already names the live URL is right
    staging = {"https://staging.acme.example/old": (301, "/new"),
               "https://staging.acme.example/new": (200, '<meta name="robots" content="noindex">' + page.format(new))}
    row = m.check_row("https://acme.example/old", new, _site(staging), staging="staging.acme.example")
    assert row["result"] == "target-noindex" and row["final_url"] == "https://staging.acme.example/new"
    v = m.verdict([row, {"result": "chain"}, {"result": "ok"}, {"result": "temporary;chain"}], staging=True)
    assert (v["tested"], v["ok"], len(v["failed"]), len(v["warned"])) == (4, 1, 1, 2)      # hidden on staging is expected; a 302 never is
    assert len(m.verdict([row], staging=False)["failed"]) == 1                                # live, a noindex page fails
    assert set(m.RESULTS) >= {c for r in ("ok", "moved", "redirects", "still-there", "error") for c in [r]}

    robots = {"https://acme.example/robots.txt": "User-agent: *\nDisallow: /private/\n"}
    allowed = m.robots_checker(robots.get)
    assert allowed("https://acme.example/new") and not allowed("https://acme.example/private/x")
    assert m.robots_checker(lambda url: None)("https://acme.example/private/x")              # an unreadable robots.txt allows

    moved = m.carry_over([("https://acme.example/old", new), ("https://acme.example/stays", "https://acme.example/stays"),
                          ("https://acme.example/lost", "https://acme.example/found")],
                         before={"https://acme.example/old": 100, "https://acme.example/stays": 40, "https://acme.example/lost": 60},
                         after={new: 70, "https://acme.example/old": 20, "https://acme.example/stays": 44, "https://acme.example/found": 12})
    assert (moved["before"], moved["after"]) == (200, 146)                # clicks still landing on the old URL count as kept
    assert [r["old_url"][-4:] for r in moved["lost"]] == ["lost"]


def _slug(heading: str) -> str:
    """The anchor GitHub gives a heading."""
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading.replace("`", "")).strip().lower()
    return re.sub(r"[^\w\- ]", "", text).replace(" ", "-")


def test_every_link_between_the_docs_lands_on_a_real_page_and_heading():
    docs = [p for p in list(KIT.glob("*.md")) + list((KIT / "docs").glob("*.md")) + list((KIT / "skills").rglob("*.md"))
            + list((KIT / "evals").glob("*.md")) if "sample" not in p.parts]
    anchors = {}
    for doc in docs:
        text = re.sub(r"```.*?```", "", doc.read_text(encoding="utf-8"), flags=re.S)
        seen: dict[str, int] = {}
        found = set()
        for heading in re.findall(r"^#{1,6} +(.+?)\s*$", text, re.M):
            base = _slug(heading)
            found.add(base if base not in seen else f"{base}-{seen[base]}")
            seen[base] = seen.get(base, 0) + 1
        anchors[doc.resolve()] = found
    broken = []
    for doc in docs:
        text = re.sub(r"```.*?```", "", doc.read_text(encoding="utf-8"), flags=re.S)
        for target in re.findall(r"\]\(([^)\s]+)\)", text):
            if re.match(r"[a-z][a-z0-9+.-]*:", target) or "{{" in target:       # a web link, a mailto, a template placeholder
                continue
            path, _, anchor = target.partition("#")
            where = (doc.parent / path).resolve() if path else doc.resolve()
            if not where.exists():
                broken.append(f"{doc.relative_to(KIT)}: {target} (no such file)")
            elif anchor and where.suffix == ".md" and anchor not in anchors.get(where, {anchor}):
                broken.append(f"{doc.relative_to(KIT)}: {target} (no such heading)")
    assert not broken, "\n" + "\n".join(broken)


def test_findings_from_the_end_to_end_run_stay_fixed():
    import serp_landscape
    import verify_domains
    # Google wraps most AI Overview links: the site is then known from `source`, a domain or a name
    wrapped = {"url": "https://www.google.com/goto?url=abc", "domain": "www.google.com"}
    parsed = serp_landscape.parse([{"type": "ai_overview", "references": [
        {**wrapped, "source": "Coursetakers.com", "title": "Best courses"}, {**wrapped, "source": "Toronto Public Library"},
        {"url": "https://www.site.example/page", "domain": "www.site.example", "title": "A page"}, {**wrapped, "source": "Google"}]}])
    assert parsed["ai_overview"] and parsed["ai_overview_sources"] == [
        {"domain": "coursetakers.com", "title": "Best courses"}, {"domain": None, "title": "Toronto Public Library"},
        {"domain": "site.example", "title": "A page"}]
    assert serp_landscape.summarize({"q": parsed})["ai_overview_sources"][0][1] == 1       # named sources are counted, never dropped

    class Page:
        def __init__(self, status, title, server=""):
            self.status_code, self.text, self.url, self.headers = status, f"<title>{title}</title>", "https://rival.example/", {"server": server}
    saved = verify_domains.requests.get
    try:
        verify_domains.requests.get = lambda *a, **k: Page(403, "Access Denied")
        blocked = verify_domains.check("Bright Smile Clinic=rival.example")
        assert blocked["bot_check"] and blocked["confirmed"] is None and "blocked the check" in verify_domains.render([blocked])   # proves nothing either way
        verify_domains.requests.get = lambda *a, **k: Page(200, "Rival Dental | Springfield")
        assert verify_domains.check("Rival Dental=rival.example")["confirmed"] is True
        assert verify_domains.check("Bright Smile Clinic=rival.example")["confirmed"] is False
    finally:
        verify_domains.requests.get = saved

    tmp = Path(tempfile.mkdtemp())
    saved_reg, saved_emit = monitor.REGISTRY, monitor.emit
    out = []
    try:
        monitor.REGISTRY = tmp / "monitoring.json"
        monitor.emit = lambda rows, as_json, text: out.append(rows)
        (tmp / "acme").mkdir()
        (tmp / "acme" / "brand.json").write_text(json.dumps({"any_names": ["Acme"], "own_domains": ["acme.example"]}))

        class Due:
            json, folder = False, str(tmp / "acme")
        monitor.cmd_due(Due)                                 # one client's list, from inside its folder, wherever the folder is
        assert out[-1] and {r["client"] for r in out[-1]} == {"acme"}
        row = tracker.add_row(tmp / "acme", "Fix the booking form", "high", "Claude", evidence="monitoring/2026-12-07-weekly.md")
        assert row["id"] == "A1" and row["status"] == "open" and row["due"]
        assert tracker.add_row(tmp / "acme", "Second thing", "low")["id"] == "A2"
    finally:
        monitor.REGISTRY, monitor.emit = saved_reg, saved_emit
        shutil.rmtree(tmp)


def test_final_review_findings_stay_fixed():
    m = migration
    # pages merged into one new URL are judged together, and the new URL's clicks are counted once
    merged = m.carry_over([(f"https://acme.example/old-{i}", "https://acme.example/new") for i in range(5)],
                          before={f"https://acme.example/old-{i}": 100 for i in range(5)}, after={"https://acme.example/new": 100})
    assert (merged["before"], merged["after"], len(merged["rows"]), len(merged["lost"])) == (500, 100, 1, 1)
    assert merged["lost"][0]["old_url"] == "https://acme.example/old-0 and 4 more"
    # a new URL that is the old URL written out again means "stays", in the paper check and the live one alike
    assert m.decided("https://acme.example/p", "https://ACME.example/p") == "same" and m.decided("https://acme.example/p", "") == ""
    assert m.decided("https://acme.example/p", "https://acme.example/q") == "https://acme.example/q"
    # &amp; in the HTML is & in the URL
    page = '<link rel="canonical" href="https://acme.example/n?a=1&amp;b=2">'
    assert sd.canonical_of(page) == "https://acme.example/n?a=1&b=2"
    assert m.check_row("https://acme.example/n?a=1&b=2", "same", _site({"https://acme.example/n?a=1&b=2": (200, page)}))["result"] == "ok"
    # a timeout or a 429 is not a page's first reading; a refresh retakes readings and forgets no URL
    earlier = [{"url": "https://acme.example/a", "clicks": "5", "impressions": "50", "status": "200", "title": "A"},
               {"url": "https://acme.example/b", "clicks": "4", "impressions": "40", "status": "429", "title": ""},
               {"url": "https://acme.example/c", "clicks": "3", "impressions": "30", "status": "ReadTimeout", "title": ""},
               {"url": "https://acme.example/only-in-crawl", "clicks": "0", "impressions": "0", "status": "404", "title": ""}]
    fresh = lambda: [{"url": f"https://acme.example/{p}", "clicks": 1, "impressions": 9, "sources": "sitemap"} for p in "abc"]  # noqa: E731
    kept = {r["url"][-1]: r.get("status", "") for r in m.keep_first_reading(fresh(), earlier)}
    assert kept == {"a": "200", "b": "", "c": "", "l": "404"} and [m.settled(v) for v in ("200", "301", "429", "503", "ReadTimeout", "")] == [True, True, False, False, False, False]
    retaken = m.keep_first_reading(fresh(), earlier, retake=True)
    assert len(retaken) == 4 and all(not r.get("status") for r in retaken)
    assert m.sitemap_urls(["s"], {"s": "<urlset><url><loc><![CDATA[ https://acme.example/x?a=1&b=2 ]]></loc></url></urlset>"}.get) == ["https://acme.example/x?a=1&b=2"]

    # a list is a whole word in the address, never letters inside another word
    hits = [bool(research.LIST_PAGE.search(p)) for p in ("blog/asbestos-removal-cost", "laptop-repair", "services/specialist-care", "tvs/samsung",
                                                         "best-dentists", "blog/top-10-crms", "ccna-vs-ccnp", "product-reviews", "top10-tools")]
    assert hits == [False, False, False, False, True, True, True, True, True]
    # a run that looked at sources only keeps what it knew about searches and questions
    state = {"k00001": {"first_seen": "2026-08-01", "last_seen": "2026-11-01", "runs": 5, "kind": "striking-distance", "key": "implants cost"},
             "p00002": {"first_seen": "2026-08-01", "last_seen": "2026-11-01", "runs": 5, "kind": "not-named", "key": "best dentist"},
             "s00003": {"first_seen": "2026-08-01", "last_seen": "2026-11-01", "runs": 5, "kind": "list-to-join", "key": "healthlist.example/best"}}
    covered = research.covered_kinds("sources", searches_read=False, panel_read=True)
    assert "list-to-join" in covered and "striking-distance" not in covered and "not-named" not in covered
    _, new_state, gone = research.with_history([], state, {}, "2026-12-01", covered)
    assert set(new_state) == {"k00001", "p00002"} and [g["id"] for g in gone] == ["s00003"] and new_state["k00001"]["runs"] == 5
    assert "assistant-search" not in research.covered_kinds(None, searches_read=False, panel_read=True)      # it needs both readings
    # the panel asked each question twice: still one finding a question, and no finding that needs Search Console when it wasn't read
    twice = [{"question": "best dentist", "engine": "aio", "run": n, "mentioned": [], "cited": [], "sources": [],
              "serp": {"aio": True, "own_rank": 4, "paa": ["Is it worth it?"]}} for n in (0, 1)]
    answers = [{"question": "best dentist", "engine": "chatgpt", "run": 0, "mentioned": [], "competitors": [], "fanout": ["best dentist reviews 2026"]}]
    found = research.prompt_opportunities(None, [], answers, twice, None)
    assert sorted(o["kind"] for o in found) == ["people-also-ask", "ranks-not-cited"] and "under 1 of" in found[0]["evidence"]

    # the weekly check: a firewall's challenge page is not the page; a failed extra reading costs nothing else; remembered tags are kept
    class Reply:
        status_code, text, headers = 403, '<meta name="robots" content="noindex,nofollow">', {}
    saved = monitor.requests.get, sd.bing_traffic, sd.ga4_channels, monitor.page_directives
    try:
        monitor.requests.get = lambda *a, **k: Reply
        assert monitor.page_directives("https://acme.example/") is None

        def down(*a, **k):
            raise monitor.requests.ConnectionError("no route")
        sd.bing_traffic = sd.ga4_channels = down
        week = (dt.date(2026, 11, 8), dt.date(2026, 11, 14))
        lines, alerts = monitor.conversions_check({"domain": "acme.example", "ga4_property": "1"}, None, week, week, monitor.DEFAULTS)
        assert alerts == [] and any("GA4 could not be read" in ln for ln in lines) and any("Bing could not be read" in ln for ln in lines)
        tags = {"https://acme.example/a": {"nosnippet"}}
        monitor.page_directives = lambda url: tags.get(url)
        state = {}
        assert len(monitor.snippet_check(["https://acme.example/a"], state)[1]) == 1
        assert monitor.snippet_check(["https://acme.example/other"], state)[1] == []          # the page wasn't checked this week...
        assert monitor.snippet_check(["https://acme.example/a"], state)[1] == []              # ...and is not announced again when it is
    finally:
        monitor.requests.get, sd.bing_traffic, sd.ga4_channels, monitor.page_directives = saved

    # the tracker: a row added before any plan joins the first plan imported, and a bad date can't stop the due list
    tmp = Path(tempfile.mkdtemp())
    saved_due = monitor.REGISTRY, monitor.emit, tracker.emit
    try:
        early = tracker.add_row(tmp, "Fix the booking form", "high")
        plan = tmp / "audits" / "2026-01-15-audit"
        plan.mkdir(parents=True)
        shutil.copy(FIXTURES / "ACTION-PLAN.md", plan / "ACTION-PLAN.md")
        tracker.emit = lambda *a, **k: None

        class Import:
            plan, audit, folder, by, json = str(tmp / "audits" / "2026-01-15-audit" / "ACTION-PLAN.md"), None, None, "test", True
        tracker.cmd_import(Import)
        rows = tracker.read_csv(tmp / "tracker.csv", tracker.TRACKER_FIELDS)
        mine = next(r for r in rows if r["id"] == early["id"])
        assert mine["audit"] == "2026-01-15" and mine["status"] == "open" and tracker.current_audit(rows) == "2026-01-15"   # the plan is not hidden behind it
        tracker.append_worklog(tmp, {"date": "last tuesday", "id": "-", "type": "monitoring", "summary": "Search Console by hand: fine"})
        monitor.REGISTRY, out = tmp / "monitoring.json", []
        monitor.emit = lambda rows, as_json, text: out.append(rows)

        class Due:
            json, folder = False, str(tmp)
        monitor.cmd_due(Due)
        assert any(r["item"] == "Search Console by hand" and "never" in r["detail"] for r in out[-1])
    finally:
        monitor.REGISTRY, monitor.emit, tracker.emit = saved_due
        shutil.rmtree(tmp)


def test_the_redirect_map_check_needs_no_packages():
    """`migration.py map-check` must run with nothing installed and no network: the day before a launch is no
    time to find out a package index is unreachable. The commands that do need the network live in migration_net.py."""
    text = (KIT / "skills" / "site-migration" / "scripts" / "migration.py").read_text(encoding="utf-8")
    assert "# dependencies = []\n" in text
    imported = set(re.findall(r"^\s*(?:import|from) ([\w.]+)", text, re.M))
    assert imported <= {"__future__", "argparse", "csv", "html", "json", "re", "shutil", "subprocess", "sys", "urllib.robotparser",
                        "pathlib", "urllib.parse", "common"}, imported
    common_text = (KIT / "skills" / "seo-client-setup" / "scripts" / "common.py").read_text(encoding="utf-8")
    top_level = set(re.findall(r"^(?:import|from) ([\w.]+)", common_text, re.M))       # what common needs just to be imported
    assert not top_level & {"requests", "google", "markdown"}, top_level
    net = (KIT / "skills" / "site-migration" / "scripts" / "migration_net.py").read_text(encoding="utf-8")
    assert '# dependencies = ["requests", "google-auth"]' in net and "def cmd_baseline" in net and "def cmd_check" in net and "def cmd_watch" in net
    assert set(migration.NETWORK) == {"baseline", "check", "watch"}


def _qp(query, page, impressions, clicks, position):
    return {"query": query, "page": page, "impressions": impressions, "clicks": clicks, "position": position}


def test_keyword_research_reads_search_console_by_rule_not_by_guess():
    site = "https://www.acme.example"
    top = [_qp(f"easy win {i}", f"{site}/p{i}", 200, 20, 2.0) for i in range(8)]                 # the site's own usual click-through: 10%
    now = top + [
        _qp("dental implants cost", f"{site}/implants", 900, 9, 8.4),                               # within reach of page one
        _qp("emergency dentist open now", f"{site}/", 400, 0, 34.0),                                # shown, with no strong page
        _qp("teeth whitening", f"{site}/whitening", 500, 5, 1.5),                                   # top three, a tenth of the usual clicks
        _qp("acme dental reviews", f"{site}/", 5000, 900, 1.0),                                     # a brand search: left out
        _qp("root canal", f"{site}/root-canal", 100, 1, 9.0), _qp("root canal", f"http://acme.example/treatments", 60, 0, 12.0),
        _qp("crowns", f"https://www.acme.example/crowns", 50, 2, 6.0), _qp("crowns", "http://acme.example/crowns/#faq", 40, 1, 6.0),
        _qp("tiny", f"{site}/tiny", 4, 0, 9.0),
        _qp("invisalign", f"{site}/invisalign", 300, 10, 3.5)]
    before = [_qp("invisalign", f"{site}/invisalign", 290, 40, 3.4), _qp("dental implants cost", f"{site}/implants", 300, 5, 9.0)]
    found = {(o["kind"], o["key"]): o for o in research.keyword_opportunities(now, before, r"(?i)\bacme\b", {"dental implants cost"}, floor=30)}
    kinds = {k for k in found}
    assert ("striking-distance", "dental implants cost") in kinds and ("thin-or-missing", "emergency dentist open now") in kinds
    assert ("low-ctr", "teeth whitening") in kinds and ("competing-pages", "root canal") in kinds
    assert ("decaying-page", f"{site}/invisalign") in kinds                          # 40 clicks before, 10 now
    assert not any("acme dental reviews" in k or k[1] == "tiny" for k in kinds)        # brand searches and noise never appear
    assert ("competing-pages", "crowns") not in kinds                                 # http, www and #anchor are one page, not two
    implants = found[("striking-distance", "dental implants cost")]
    assert "Tracked keyword" in implants["evidence"] and "Rising: 300 impressions" in implants["evidence"]
    assert implants["weight"] == 1800 and implants["page"] == f"{site}/implants"       # tracked searches rank first
    assert "10.0%" in found[("low-ctr", "teeth whitening")]["evidence"]                # judged against the site's own median, never a borrowed curve
    assert found[("thin-or-missing", "emergency dentist open now")]["skill"] == "seo-local"
    builds = {q: research.build_for(q)[1] for q in ("best dentist springfield", "how much do implants cost", "whitening checklist", "what is a crown", "invisalign")}
    assert builds == {"best dentist springfield": "competitors, link-building", "how much do implants cost": "copywriting, free-tools",
                      "whitening checklist": "free-tools", "what is a crown": "seo-content-brief, blog-write", "invisalign": "seo-content-brief"}


def test_prompt_and_source_research_read_the_stored_answers():
    cfg = {"any_names": ["Acme Dental"], "own_domains": ["acme.example"], "competitors": {"Rival Dental": ["rival.example"]}}

    def answer(question, engine, text, sources, fanout=None, priority="1"):
        return {"question": question, "intent": "best-of", "priority": priority, "group": "core", "engine": engine, "run": 0, "text": text,
                "sources": sources, "fanout": fanout or [], "error": None}
    rows = [answer("best dentist in springfield", "chatgpt", "Rival Dental is the usual pick.",
                   ["https://healthlist.example/best-dentists", "https://rival.example/implants", "https://www.reddit.com/r/springfield/comments/abc/dentist"],
                   ["best dentist springfield reviews 2026", "dental implants cost"]),
            answer("best dentist in springfield", "perplexity", "Rival Dental and Smile Co.",
                   ["https://healthlist.example/best-dentists/", "https://rival.example/implants", "https://www.reddit.com/r/springfield/comments/abc/dentist",
                    "https://en.wikipedia.org/wiki/Dentistry", "https://www.youtube.com/watch?v=xyz"]),
            answer("how much do implants cost", "chatgpt", "Acme Dental lists its prices.", ["https://acme.example/pricing", "https://www.youtube.com/watch?v=xyz"]),
            answer("how much do implants cost", "perplexity", "Acme Dental publishes a price list.", ["https://acme.example/pricing", "https://yelp.com/biz/acme"]),
            {"question": "best dentist in springfield", "intent": "best-of", "priority": "1", "group": "core", "engine": "aio", "run": 0, "text": "Rival Dental.",
             "sources": ["https://yelp.com/biz/acme"], "error": None,
             "serp": {"aio": True, "own_rank": 4, "paa": ["Is Acme Dental good?", "How do I choose a dentist?"], "forums": [], "top": []}}]
    vis, _, google, _ = report.split(report.score(rows, cfg))
    queries = [{"query": "how do i choose a dentist in springfield", "clicks": 3, "impressions": 80, "position": 7.2},
               {"query": "how much do implants cost", "clicks": 9, "impressions": 400, "position": 5.0},
               {"query": "dental implants cost", "clicks": 30, "impressions": 900, "position": 4.0}]
    found = {(o["kind"], o["key"]): o for o in research.prompt_opportunities(queries, ["How much do implants cost?", "best dentist in springfield"],
                                                                             vis, google, r"(?i)\bacme\b", floor=30)}
    assert ("question-search", "how do i choose a dentist in springfield") in found
    assert ("question-search", "how much do implants cost") not in found                # already tracked, whatever the punctuation
    assert ("people-also-ask", "How do I choose a dentist?") in found
    assert ("assistant-search", "best dentist springfield reviews 2026") in found and ("assistant-search", "dental implants cost") not in found   # we rank 4 for it
    named = found[("not-named", "best dentist in springfield")]
    assert "Named in 0 of 2 answers" in named["evidence"] and "Rival Dental (2)" in named["evidence"]
    assert ("not-named", "how much do implants cost") not in found
    assert "ranks 4" in found[("ranks-not-cited", "best dentist in springfield")]["evidence"]

    sources, ours = research.source_opportunities(vis, google, cfg, least=2)
    kinds = {o["key"]: o["kind"] for o in sources}
    assert kinds == {"healthlist.example/best-dentists": "list-to-join", "rival.example/implants": "competitor-source",
                     "reddit.com/r/springfield/comments/abc/dentist": "thread-to-answer", "youtube.com/watch?v=xyz": "video-to-make",
                     "yelp.com/biz/acme": "listing-to-claim"}                              # Wikipedia is never a target
    assert ours == [{"url": "acme.example/pricing", "answers": 2, "engines": ["chatgpt", "perplexity"]}]
    assert research.source_opportunities(vis, google, cfg, least=3)[0] == []               # one or two answers is not a pattern


def test_research_remembers_between_runs_and_hands_work_to_the_tracker():
    tmp = Path(tempfile.mkdtemp())
    try:
        a = research.opp("striking-distance", "dental implants cost", 900, "position 8.4")
        b = research.opp("not-named", "best dentist in springfield", 6, "Named in 0 of 2 answers")
        c = research.opp("list-to-join", "healthlist.example/best-dentists", 2, "Cited in 2 answers")
        d = research.opp("thin-or-missing", "emergency dentist", 400, "position 34")
        first, state, gone = research.with_history([a, b, c, d], {}, {}, "2026-11-01")
        assert [o["status"] for o in first] == ["new"] * 4 and gone == [] and all(o["runs"] == 1 for o in first)
        assert [o["kind"] for o in first] == ["striking-distance", "not-named", "thin-or-missing", "list-to-join"]   # by part of the list, best of each kind first
        assert [o["kind"] for o in research.pick(first, 3)] == ["not-named", "striking-distance", "list-to-join"]   # one to build, one to fix, one off the site
        research.save(tmp, {"date": "2026-11-01", "domain": "acme.example", "read": [], "notes": [], "opportunities": first, "ours": [],
                            "gone": [], "pick": research.pick(first), "state": state})
        text = (tmp / "research" / "2026-11-01" / "opportunities.md").read_text()
        assert "## This week's pick" in text and "## Fix what already ranks" in text and "## Get named elsewhere" in text

        class Add:
            folder, ids, owner, priority, by, json = str(tmp), [a["id"]], "Claude", "high", "test", True
        saved = research.emit
        research.emit = lambda *args, **kw: None
        try:
            research.cmd_add(Add)
        finally:
            research.emit = saved
        row = tracker.read_csv(tmp / "tracker.csv", tracker.TRACKER_FIELDS)[0]
        assert row["id"] == "A1" and row["priority"] == "high" and f"research:{a['id']}" in row["notes"] and "dental implants cost" in row["action"]
        day, rows = research.latest(tmp)
        assert day == "2026-11-01" and [o["key"] for o in research.pick(rows, 3)] == [b["key"], c["key"], d["key"]]    # what is in the plan is never picked again
        again, state2, gone = research.with_history([research.opp("striking-distance", "dental implants cost", 950, "position 7.9")],
                                                    state, research.in_tracker(tmp), "2026-12-01")
        assert again[0]["status"] == "in the plan: row A1, open" and again[0]["runs"] == 2 and again[0]["first_seen"] == "2026-11-01"
        assert {g["key"] for g in gone} == {b["key"], c["key"], d["key"]}                 # no longer in the data: said once
        assert research.with_history(again, state2, {}, "2026-12-01")[0][0]["runs"] == 2   # a second run on the same day is not a second sighting

        saved_due = monitor.REGISTRY, monitor.CLIENT_ROOTS, monitor.emit
        out = []
        try:
            locked = tmp / "roots" / "not-ours"
            locked.mkdir(parents=True)
            os.chmod(locked, 0o000)                          # a folder in a client root that can't be read
            monitor.REGISTRY, monitor.CLIENT_ROOTS = tmp / "monitoring.json", [tmp / "roots", tmp / "no-such-root"]
            monitor.emit = lambda rows, as_json, text: out.append(rows)

            class Due:
                json, folder = False, None
            monitor.cmd_due(Due)                             # ... never stops the list
            assert out[-1] == []
            Due.folder = str(tmp)
            monitor.cmd_due(Due)
            assert any(r["item"] == "Research" and "2026-11-01" in r["detail"] for r in out[-1])   # due again a month after the last run
        finally:
            os.chmod(tmp / "roots" / "not-ours", 0o700)
            monitor.REGISTRY, monitor.CLIENT_ROOTS, monitor.emit = saved_due
    finally:
        shutil.rmtree(tmp)


def test_only_a_sure_folder_match_is_written_to_and_only_secrets_are_hidden():
    tmp = Path(tempfile.mkdtemp())
    saved = common.CLIENT_ROOTS, common.ENV_PATH
    real_env = dict(os.environ)
    try:
        for name in common.KEY_NAMES:                      # this machine's own keys must not stand in for the test's
            os.environ.pop(name, None)
        root = tmp / "clients"
        for name in ("arthur-law", "acme"):
            (root / name).mkdir(parents=True)
        (root / "acme" / "CLAUDE.md").write_text("# Acme\n\nSite: https://www.acme-dental.example\n")
        common.CLIENT_ROOTS = [root]
        assert common.find_client_folder("art.co") is None                                   # "arthur-law" only looks alike
        assert common.client_folder_matches("art.co")[1] == [root / "arthur-law"]            # offered, never written to
        assert common.find_client_folder("acme") == root / "acme"
        assert common.find_client_folder("acme-dental.example") == root / "acme"             # its CLAUDE.md names the site
        env = tmp / ".env"
        env.write_text("export PROJECTS_DIR=/Users/someone/clients\nexport DATAFORSEO_USERNAME=someone@agency.example\n"
                       "export MOZ_API_KEY=mozscape-abc123def456\nexport OTHER=tok_9f8e7d6c5b4a3f2e1d0c9b8a\n")
        common.ENV_PATH = env
        out = common.redact("saved to /Users/someone/clients/acme for someone@agency.example with mozscape-abc123def456 and tok_9f8e7d6c5b4a3f2e1d0c9b8a")
        assert "/Users/someone/clients/acme" in out and "someone@agency.example" in out       # a folder and a login stay readable
        assert "mozscape-abc123def456" not in out and "tok_9f8e7d6c5b4a3f2e1d0c9b8a" not in out   # a key, and anything token-shaped, do not
    finally:
        common.CLIENT_ROOTS, common.ENV_PATH = saved
        os.environ.clear()
        os.environ.update(real_env)
        shutil.rmtree(tmp)


if __name__ == "__main__":
    tests = [(name, fn) for name, fn in sorted(globals().items()) if name.startswith("test_") and callable(fn)]
    for name, fn in tests:
        try:
            fn()
        except Exception:
            print(f"FAILED {name}")
            raise
    print(f"OK: {len(tests)} unit tests passed")
