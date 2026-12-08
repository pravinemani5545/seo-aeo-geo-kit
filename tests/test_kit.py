"""Unit tests for the kit's scripts. No accounts, keys or network needed.

  uv run --quiet --with requests python tests/test_kit.py

Plain asserts, no test framework: each test_ function runs, and the first failure stops with its name.
"""

from __future__ import annotations

import datetime as dt
import json
import shutil
import sys
import tempfile
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
FIXTURES = KIT / "tests" / "fixtures"
for skill in ("seo-client-setup", "ai-visibility", "action-plan", "search-monitoring", "search-reporting"):
    sys.path.insert(0, str(KIT / "skills" / skill / "scripts"))

import ai_panel_prep  # noqa: E402
import crawler_hits  # noqa: E402
import metrics_lib  # noqa: E402
import panel  # noqa: E402
import report  # noqa: E402
import report_data  # noqa: E402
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


def test_review_file_round_trip():
    tmp = Path(tempfile.mkdtemp())
    try:
        shutil.copytree(FIXTURES / "panel", tmp / "p")
        folder, cfg = str(tmp / "p"), json.loads((tmp / "p" / "brand.json").read_text())
        _, s = report.build(folder, "2026-02-10", None, cfg, do_review=True)
        path = tmp / "p" / "audits" / "2026-02-10" / "panel-review.csv"
        rows = list(report.read_review(str(path)).values())
        assert len(rows) == 12 and all(r["excerpt"] for r in rows) and s["review"] is None     # 10 assistant answers + 2 AI Overviews
        lines = path.read_text().splitlines()
        edited = [lines[0]] + [ln.replace(",0,,,,", ",0,recommended,,,", 1) for ln in lines[1:]]
        edited[1] = edited[1].replace("recommended,,,", "mentioned,wrong,says we open Sundays,", 1)
        path.write_text("\n".join(edited) + "\n")
        _, s = report.build(folder, "2026-02-10", None, cfg, do_review=True)                   # a second pass keeps the verdicts
        rev = s["review"]
        assert rev["reviewed"] == rev["named"] == 10 and rev["verdicts"]["mentioned"] == 1 and rev["recommended"]["k"] == 9
        assert len(rev["wrong_facts"]) == 1 and rev["wrong_facts"][0]["note"] == "says we open Sundays"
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
    assert sd.brand_regex(["Acme Dental", "AD"]) == r"(?i)(acme\ dental|acmedental)"          # names under 3 letters are skipped
    assert sd.brand_regex([]) is None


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


if __name__ == "__main__":
    tests = [(name, fn) for name, fn in sorted(globals().items()) if name.startswith("test_") and callable(fn)]
    for name, fn in tests:
        try:
            fn()
        except Exception:
            print(f"FAILED {name}")
            raise
    print(f"OK: {len(tests)} unit tests passed")
