# /// script
# requires-python = ">=3.10"
# dependencies = ["requests", "google-auth"]
# ///
"""Find what to build next: keyword, prompt and source research for one site, as one ranked list.

Usage (run with: uv run --quiet research.py ...):
  research.py run  <folder> [--only keywords|prompts|sources] [--min-impressions 30] [--min-answers 2] [--domain D] [--json]
  research.py pick <folder> [--n 3] [--json]
  research.py add  <folder> <id> [<id> ...] [--owner NAME] [--priority medium]

`run` is free and changes nothing on the site. It reads Search Console (the last 28 days against the 28
before, and 90 days of queries) and the latest AI panel run already in the folder. It writes
<folder>/research/<date>/opportunities.md and .csv, and keeps research/state.json so each run says what
is new, what is still there and what has gone. `pick` gives this week's short list. `add` turns chosen
opportunities into rows of the action plan's tracker, which is where the work is then done.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
SKILLS = HERE.parents[1]
for sibling in ("seo-client-setup", "ai-visibility", "action-plan"):
    sys.path.insert(0, str(SKILLS / sibling / "scripts"))

import requests  # noqa: E402

import report  # noqa: E402  (ai-visibility: loads and scores the stored panel answers)
import search_data as sd  # noqa: E402
import tracker  # noqa: E402
from common import GSC_SCOPE, emit, google_session  # noqa: E402

FIELDS = ["id", "group", "lens", "kind", "key", "page", "weight", "evidence", "build", "skill", "first_seen", "runs", "status"]
# What each kind of finding is, which part of the list it belongs to, and what to do about it when the
# search or question itself doesn't say (see BUILD below for the ones that do).
KINDS = {
    "striking-distance": ("fix", "keywords", "Improve the page that already ranks: answer the search in its opening lines, cover what the "
                          "pages above it cover, and link to it from related pages", "seo-page, seo-content, blog-rewrite"),
    "low-ctr": ("fix", "keywords", "Look at the live results page first: an AI Overview or a snippet may be taking the click. "
                "Then the title and description", "seo-page, seo-google"),
    "decaying-page": ("fix", "keywords", "Refresh the page: check what changed on the results page, update facts and dates, "
                      "restore what a redesign removed", "blog-rewrite, seo-page"),
    "competing-pages": ("fix", "keywords", "Two of the site's pages compete for this search. Decide which should rank, then merge "
                        "the other into it or point it there", "blog-cannibalization, seo-page"),
    "not-named": ("build", "prompts", None, None),
    "ranks-not-cited": ("build", "prompts", "Google shows an AI Overview here and leaves the site out, though it ranks. Rewrite the "
                        "page's opening to answer the question in two plain sentences with the numbers", "seo-geo, blog-rewrite"),
    "thin-or-missing": ("build", "keywords", None, None),
    "competitor-source": ("build", "sources", "A competitor's page is what the engines read for this. Read it, then make the page "
                          "that answers the same question better, with facts only this business has", "seo-content-brief, blog-write"),
    "list-to-join": ("elsewhere", "sources", "Ask for a place on this list: a short pitch with what makes the business fit it",
                     "link-building"),
    "thread-to-answer": ("elsewhere", "sources", "A named person at the business answers in this thread, under their own name, "
                         "saying who they work for", "copywriting drafts; a person posts"),
    "video-to-make": ("elsewhere", "sources", "The engines cite a video here. Record one that answers the same question, with "
                      "chapters and a link to the matching page", "the business records; Claude drafts the outline"),
    "listing-to-claim": ("elsewhere", "sources", "Claim or complete the profile on this site, with the same facts as everywhere else",
                         "directory-submissions, seo-local"),
    "mention-to-earn": ("elsewhere", "sources", "A source for the answers. Open it and decide what it is: a guide or publication "
                        "that could mention the business (pitch it, or give it data worth citing), or a competitor the list missed "
                        "(add it to competitors.txt)", "public-relations, link-building"),
    "question-search": ("track", "prompts", "A question people type. If a buyer would ask an assistant the same thing, add it to "
                        "prompts.csv (at the end). Answer it in the opening lines of the closest page", "seo-client-setup, seo-content-brief"),
    "people-also-ask": ("track", "prompts", "Google shows this question under the tracked searches. Answer it on the page that "
                        "ranks, and consider tracking it", "seo-content-brief, blog-rewrite"),
    "assistant-search": ("track", "prompts", "A search ChatGPT ran by itself to answer a tracked question. Use its wording on the page "
                         "that should answer it, and consider adding it to keywords.csv", "seo-content-brief"),
}
GROUPS = {"fix": "Fix what already ranks", "build": "Build on the site", "elsewhere": "Get named elsewhere",
          "track": "Questions and searches to start tracking"}
# What to build, read off the words of the search or question. First match wins.
BUILD = [
    (re.compile(r"\b(best|top|vs\.?|versus|alternatives?|compare|comparison|reviews?)\b", re.I),
     "A comparison page: what each option is, how they differ and who each suits. For a \"best\" search, also a place on the "
     "lists the engines cite", "competitors, link-building"),
    (re.compile(r"\b(calculator|estimate|how much|costs?|prices?|pricing|fees?|salary|rates?|quote)\b", re.I),
     "State the price or the calculation plainly on a page. If the answer depends on the visitor's own numbers, a calculator",
     "copywriting, free-tools"),
    (re.compile(r"\b(template|checklist|generator|quiz|cheat ?sheet|worksheet|checker|simulator|examples?|"
                r"practice (test|tests|questions|exam|exams))\b", re.I),
     "A free tool or download that does the job, on its own page", "free-tools"),
    (re.compile(r"\b(near me|nearby|closest|open now)\b", re.I),
     "A service or location page with what a local searcher needs (area, hours, prices, proof), and a current Business Profile",
     "seo-local"),
    (sd.QUESTION_START, "A page or section that answers it in the first two sentences, then gives the detail",
     "seo-content-brief, blog-write"),
]
DEFAULT_BUILD = ("A page for this search, or a section on the closest existing page", "seo-content-brief")
# A list or comparison page, by a whole word of its path: "best-dentists", "top-10-crms", "x-vs-y". Never letters
# inside another word ("asbestos", "laptop", "tvs").
LIST_PAGE = re.compile(r"(?:^|[/_.-])(best|top|vs|versus|alternatives?|compar[a-z]*|reviews?|roundup|rankings?)(?=[/_.\d-]|$)", re.I)


# ---------------------------------------------------------------- small helpers

def opp_id(kind: str, key: str) -> str:
    return KINDS[kind][1][0] + hashlib.sha1(f"{kind}|{key.strip().lower()}".encode()).hexdigest()[:5]


def build_for(text: str) -> tuple[str, str]:
    for pattern, build, skill in BUILD:
        if pattern.search(text):
            return build, skill
    return DEFAULT_BUILD


def opp(kind: str, key: str, weight: float, evidence: str, page: str = "", text: str | None = None) -> dict:
    group, lens, build, skill = KINDS[kind]
    if build is None:
        build, skill = build_for(text or key)
    return {"id": opp_id(kind, key), "group": group, "lens": lens, "kind": kind, "key": key, "page": page,
            "weight": round(float(weight), 1), "evidence": evidence, "build": build, "skill": skill}


def page_key(url: str) -> str:
    """One key for a page however Google filed it: http or https, with or without www, with or without an anchor."""
    u = urlsplit(url)
    return (u.hostname or "").lower().removeprefix("www.") + (u.path.rstrip("/") or "/")


def words(text: str) -> frozenset[str]:
    return frozenset(re.findall(r"[a-z0-9]+", text.lower()))


def same_question(a: str, b: str) -> bool:
    """True when two questions are the same but for small words: the test for 'already tracked'."""
    x, y = words(a), words(b)
    return bool(x and y) and len(x & y) / len(x | y) >= 0.8


# ---------------------------------------------------------------- lens 1: keywords (Search Console)

def by_query(rows: list[dict]) -> dict[str, dict]:
    """Query+page rows folded per query: totals, the impression-weighted position, each page's share."""
    out: dict[str, dict] = {}
    for r in rows:
        q = out.setdefault(r["query"], {"query": r["query"], "clicks": 0, "impressions": 0, "weighted": 0.0, "pages": {}, "urls": {}})
        q["clicks"] += r["clicks"]
        q["impressions"] += r["impressions"]
        q["weighted"] += r["position"] * r["impressions"]
        key = page_key(r["page"])
        q["pages"][key] = q["pages"].get(key, 0) + r["impressions"]
        if r["impressions"] >= q["urls"].get(key, ("", -1))[1]:       # show the address Google uses most for that page
            q["urls"][key] = (r["page"].split("#")[0], r["impressions"])
    for q in out.values():
        q["position"] = round(q["weighted"] / q["impressions"], 1) if q["impressions"] else None
        q["pages"] = {q["urls"][k][0]: n for k, n in q["pages"].items()}
        q["page"] = max(q["pages"], key=q["pages"].get) if q["pages"] else ""
        q["ctr"] = q["clicks"] / q["impressions"] if q["impressions"] else 0.0
    return out


def keyword_opportunities(now: list[dict], before: list[dict], brand: str | None, tracked: set[str], floor: int = 30) -> list[dict]:
    brand_re = re.compile(brand) if brand else None
    cur = {k: v for k, v in by_query(now).items() if not (brand_re and brand_re.search(k))}
    old = by_query(before)
    found = []
    near_top = sorted(q["ctr"] for q in cur.values() if q["position"] and q["position"] <= 5 and q["impressions"] >= floor)
    usual_ctr = near_top[len(near_top) // 2] if len(near_top) >= 8 else None       # the site's own median, never a borrowed curve
    for q in cur.values():
        if q["impressions"] < floor or q["position"] is None:
            continue
        was = old.get(q["query"], {}).get("impressions", 0)
        note = (" Tracked keyword." if q["query"] in tracked else "") + (
            f" Rising: {was:,} impressions in the 28 days before." if q["impressions"] >= 2 * max(was, 1) and q["impressions"] >= 2 * floor else "")
        base = f"position {q['position']}, {q['impressions']:,} impressions, {q['clicks']:,} clicks in 28 days"
        weight = q["impressions"] * (2 if q["query"] in tracked else 1)
        if 3 < q["position"] <= 20:
            found.append(opp("striking-distance", q["query"], weight, base + "." + note, q["page"]))
        elif q["position"] > 20:
            found.append(opp("thin-or-missing", q["query"], weight, base + ": Google tries the site for this and has no strong page to show." + note,
                             q["page"]))
        elif usual_ctr and q["impressions"] >= 2 * floor and q["ctr"] < usual_ctr / 2:
            found.append(opp("low-ctr", q["query"], weight, f"{base}: {q['ctr']:.1%} click through, against {usual_ctr:.1%} for the "
                             f"site's other searches in the top five." + note, q["page"]))
        shares = sorted(((n / q["impressions"], p) for p, n in q["pages"].items()), reverse=True)
        if len(shares) >= 2 and shares[1][0] >= 0.25:
            found.append(opp("competing-pages", q["query"], q["impressions"], f"{q['impressions']:,} impressions split between "
                             f"{shares[0][1]} ({shares[0][0]:.0%}) and {shares[1][1]} ({shares[1][0]:.0%}).", shares[0][1]))
    pages_now, pages_before, address = {}, {}, {}
    for table, rows in ((pages_now, now), (pages_before, before)):
        for r in rows:
            table[page_key(r["page"])] = table.get(page_key(r["page"]), 0) + r["clicks"]
            address.setdefault(page_key(r["page"]), r["page"].split("#")[0])
    for key, was in pages_before.items():
        got = pages_now.get(key, 0)
        if was >= 20 and got <= 0.7 * was:
            found.append(opp("decaying-page", address[key], was - got, f"{got:,} clicks in the last 28 days, {was:,} in the 28 before.", address[key]))
    return found


# ---------------------------------------------------------------- lens 2: prompts (questions people ask)

def prompt_opportunities(queries: list[dict] | None, prompts: list[str], vis: list[dict], google: list[dict], brand: str | None,
                         floor: int = 30) -> list[dict]:
    """`queries` is None when Search Console was not read: the findings that need it are then left out,
    never guessed. The panel may have asked each question several times (--runs): a question counts once."""
    found = []
    tracked = list(prompts)

    def new(question: str) -> bool:
        return not any(same_question(question, p) for p in tracked)
    if queries is not None:
        for row in sd.query_evidence(queries, brand)["questions"][:60]:
            if row["impressions"] >= floor and new(row["query"]):
                found.append(opp("question-search", row["query"], row["impressions"],
                                 f"{row['impressions']:,} impressions at position {row['position']} in 90 days."))
    asked: dict[str, int] = {}
    for _, q in {(r["question"], q) for r in google for q in (r.get("serp") or {}).get("paa") or []}:
        asked[q] = asked.get(q, 0) + 1
    for q, n in sorted(asked.items()):
        if new(q):
            found.append(opp("people-also-ask", q, n, f"Shown by Google under {n} of the tracked questions."))
    # The searches ChatGPT itself ran to answer the tracked questions: the keywords that feed its answers
    if queries is not None:
        position = {r["query"].lower(): r for r in queries}
        ran: dict[str, int] = {}
        for r in vis:
            for q in r.get("fanout") or []:
                ran[q.lower().strip()] = ran.get(q.lower().strip(), 0) + 1
        for q, n in ran.items():
            mine = position.get(q)
            if mine and mine["position"] <= 10:
                continue
            where = f"the site's Google position for it is {mine['position']}" if mine else "the site doesn't show in Google for it"
            found.append(opp("assistant-search", q, n, f"ChatGPT ran this search {n} time(s) while answering the tracked questions; {where} "
                             "(Google is the stand-in: nobody outside OpenAI can see ChatGPT's own index)."))
    # Tracked questions where nobody names the brand and somebody else is named
    per: dict[str, list[dict]] = {}
    for r in vis:
        per.setdefault(r["question"], []).append(r)
    for question, answers in per.items():
        others: dict[str, int] = {}
        for r in answers:
            for c in r.get("competitors") or []:
                others[c] = others.get(c, 0) + 1
        if len(answers) >= 2 and not any(r.get("mentioned") for r in answers) and others:
            names = ", ".join(f"{k} ({v})" for k, v in sorted(others.items(), key=lambda kv: -kv[1])[:4])
            first = min(int(p) if (p := str(r.get("priority") or "3")).isdigit() else 3 for r in answers)
            found.append(opp("not-named", question, len(answers) * (4 - min(first, 3)),
                             f"Named in 0 of {len(answers)} answers. Named instead: {names}."))
    results: dict[str, list[dict]] = {}
    for r in google:
        results.setdefault(r["question"], []).append(r)
    for question, rows in results.items():
        ranks = [(r.get("serp") or {}).get("own_rank") for r in rows if (r.get("serp") or {}).get("own_rank")]
        shown = any((r.get("serp") or {}).get("aio") for r in rows)
        if shown and ranks and min(ranks) <= 10 and not any(r.get("cited") or r.get("mentioned") for r in rows):
            found.append(opp("ranks-not-cited", question, 11 - min(ranks),
                             f"An AI Overview shows; the site ranks {min(ranks)} and isn't named or cited in it."))
    return found


# ---------------------------------------------------------------- lens 3: sources (what the engines read)

def source_opportunities(vis: list[dict], google: list[dict], cfg: dict, least: int = 2) -> tuple[list[dict], list[dict]]:
    """(opportunities, pages of ours the engines already use)."""
    own = cfg.get("own_domains") or []
    rivals = [d.split("/")[0] for ds in (cfg.get("competitors") or {}).values() for d in ds]
    seen: dict[str, dict] = {}
    for r in list(vis) + [g for g in google if (g.get("serp") or {}).get("aio")]:
        for url in {report.clean_url(u) for u in r.get("sources") or []}:
            s = seen.setdefault(url, {"url": url, "answers": 0, "engines": set(), "questions": set(), "named": 0})
            s["answers"] += 1
            s["engines"].add("google ai overview" if r["engine"] == "aio" else r["engine"])
            s["questions"].add(r["question"])
            s["named"] += 1 if r.get("mentioned") else 0
    found, ours = [], []
    for s in seen.values():
        domain = s["url"].split("/")[0]
        kind_of_site = report.source_type(domain, own, rivals)
        if kind_of_site == "Our site":
            ours.append({"url": s["url"], "answers": s["answers"], "engines": sorted(s["engines"])})
            continue
        if s["answers"] < least or kind_of_site == "Wikipedia":         # never edit Wikipedia about the business
            continue
        has_path = "/" in s["url"]
        kind = {"Competitors": "competitor-source", "Reddit": "thread-to-answer", "Q&A and forums": "thread-to-answer",
                "YouTube": "video-to-make", "Review sites": "listing-to-claim"}.get(kind_of_site)
        if kind in ("thread-to-answer", "video-to-make") and not has_path:   # a bare domain names no thread or video
            kind = "mention-to-earn"
        if kind is None:
            kind = "list-to-join" if has_path and LIST_PAGE.search(s["url"].split("/", 1)[1]) else "mention-to-earn"
        questions = sorted(s["questions"])
        evidence = (f"Cited in {s['answers']} answers ({', '.join(sorted(s['engines']))}) on: {'; '.join(questions[:3])}"
                    + (f" and {len(questions) - 3} more" if len(questions) > 3 else "") + f". The brand is named in {s['named']} of them.")
        found.append(opp(kind, s["url"], s["answers"], evidence))
    return found, sorted(ours, key=lambda o: -o["answers"])


# ---------------------------------------------------------------- memory between runs, and the tracker

def read_state(folder: Path) -> dict:
    try:
        return json.loads((folder / "research" / "state.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def in_tracker(folder: Path) -> dict[str, dict]:
    """Opportunity id -> its tracker row, found by the `research:<id>` tag that `add` writes in the notes."""
    rows = tracker.read_csv(folder / "tracker.csv", tracker.TRACKER_FIELDS)
    return {m: r for r in rows for m in re.findall(r"research:([a-z][0-9a-f]{5})", r["notes"]) if r["status"] != "superseded"}


def covered_kinds(only: str | None, searches_read: bool, panel_read: bool) -> set[str]:
    """The kinds of finding this run was able to produce, given which research was asked for and what could be read."""
    out = set()
    for kind, (_, lens, _, _) in KINDS.items():
        needs_searches = lens == "keywords" or kind in ("question-search", "assistant-search")
        needs_panel = lens == "sources" or kind in ("people-also-ask", "not-named", "ranks-not-cited", "assistant-search")
        if only in (None, lens) and (searches_read or not needs_searches) and (panel_read or not needs_panel):
            out.add(kind)
    return out


def with_history(found: list[dict], state: dict, rows: dict[str, dict], today: str,
                 covered: set[str] | None = None) -> tuple[list[dict], dict, list[dict]]:
    """Stamp each opportunity with when it was first seen, how many runs it has lasted and where it stands.
    Returns (opportunities, the new state, the ones that have gone since the last run). `covered` is the kinds
    this run could have found: what it did not look at keeps its history and is never reported as gone."""
    ids = {o["id"] for o in found}
    new_state = {k: v for k, v in state.items() if covered is not None and v.get("kind") not in covered and k not in ids}
    for o in found:
        past = state.get(o["id"], {})
        counted_today = past.get("last_seen") == today
        o["first_seen"] = past.get("first_seen", today)
        o["runs"] = past.get("runs", 0) + (0 if counted_today else 1)
        row = rows.get(o["id"])
        o["status"] = f"in the plan: row {row['id']}, {row['status']}" if row else ("new" if o["runs"] == 1 else "open")
        new_state[o["id"]] = {"first_seen": o["first_seen"], "last_seen": today, "runs": o["runs"], "kind": o["kind"], "key": o["key"]}
    gone = [{"id": k, **v} for k, v in state.items() if k not in ids and k not in new_state and v.get("last_seen") != today]
    # Within each part of the list, the best of every kind comes first, then the second best of every kind:
    # impressions and answer counts are different units, so they are never ranked against each other.
    place: dict[str, int] = {}
    for o in sorted(found, key=lambda o: (-o["weight"], o["key"])):
        place[o["kind"]] = place.get(o["kind"], 0) + 1
        o["rank"] = place[o["kind"]]
    order, kinds = {g: i for i, g in enumerate(GROUPS)}, {k: i for i, k in enumerate(KINDS)}
    found.sort(key=lambda o: (order[o["group"]], o["rank"], kinds[o["kind"]]))
    return found, new_state, gone


def pick(found: list[dict], n: int = 3) -> list[dict]:
    """This week's short list: the strongest opportunity not yet in the plan from each part of the list in turn."""
    free = [o for o in found if not o["status"].startswith("in the plan")]
    lanes = [[o for o in free if o["group"] == g] for g in ("build", "fix", "elsewhere", "track")]
    out: list[dict] = []
    while len(out) < n and any(lanes):
        for lane in lanes:
            if lane and len(out) < n:
                out.append(lane.pop(0))
    return out


# ---------------------------------------------------------------- output

def table(rows: list[dict], columns: list[tuple[str, str]]) -> str:
    head = "| " + " | ".join(name for name, _ in columns) + " |\n|" + "---|" * len(columns)
    return head + "".join("\n| " + " | ".join(str(r.get(key, "")).replace("|", "/") for _, key in columns) + " |" for r in rows)


def render(result: dict) -> str:
    found, d = result["opportunities"], result
    lines = [f"# Research, {d['date']}: what to build next", "", f"Site: {d['domain']}", ""]
    lines += [f"- {s}" for s in d["read"]] + [f"- Note: {n}" for n in d["notes"]]
    new = sum(1 for o in found if o["status"] == "new")
    planned = sum(1 for o in found if o["status"].startswith("in the plan"))
    lines += ["", f"{len(found)} opportunities: {new} new since the last run, {planned} already in the plan, {len(d['gone'])} gone "
              "(fixed, or no longer in the data).", "", "## This week's pick", ""]
    lines.append(table(d["pick"], [("Id", "id"), ("What", "key"), ("Why", "evidence"), ("Build", "build"), ("With", "skill")])
                 if d["pick"] else "Nothing new to pick: everything found is already in the plan.")
    cols = {"fix": [("Id", "id"), ("Search or page", "key"), ("Evidence", "evidence"), ("Page", "page"), ("Do", "build"), ("With", "skill"), ("Status", "status")],
            "build": [("Id", "id"), ("Search, question or source", "key"), ("Evidence", "evidence"), ("Build", "build"), ("With", "skill"), ("Status", "status")],
            "elsewhere": [("Id", "id"), ("Page", "key"), ("Evidence", "evidence"), ("Do", "build"), ("Who", "skill"), ("Status", "status")],
            "track": [("Id", "id"), ("Question", "key"), ("Evidence", "evidence"), ("Do", "build"), ("Status", "status")]}
    for group, title in GROUPS.items():
        rows = [o for o in found if o["group"] == group]
        if rows:
            lines += ["", f"## {title}", "", table(rows[:15], cols[group])]
            if len(rows) > 15:
                lines += ["", f"{len(rows) - 15} more in opportunities.csv."]
    if d["ours"]:
        lines += ["", "## What the engines already use from the site", "",
                  "Keep these pages accurate and dated: they are the site's share of the answers today.", ""]
        lines += [f"- {o['url']}: {o['answers']} answers ({', '.join(o['engines'])})" for o in d["ours"][:10]]
    lines += ["", "## How to read this", "",
              "- Every number is measured: Search Console for searches, the stored AI panel answers for questions and sources. Nothing here is a forecast.",
              "- An opportunity that has lasted several runs is steadier than a new one. One run of the panel is a small sample.",
              "- To work on one, put it in the plan: `research.py add <folder> <id>`. The action-plan skill does the rest, with approval."]
    return "\n".join(lines)


# ---------------------------------------------------------------- commands

def qp_rows(s, prop: str, start: dt.date, end: dt.date) -> list[dict]:
    return [{"query": r["keys"][0], "page": r["keys"][1], "clicks": int(r["clicks"]), "impressions": int(r["impressions"]),
             "position": r["position"]} for r in sd.gsc_rows(s, prop, start, end, dimensions=["query", "page"], limit=25000)]


def gather(folder: Path, domain: str | None, only: str | None, floor: int, least: int, s=None) -> dict:
    site = sd.site_properties(folder, domain)
    read, notes, found, ours = [], [], [], []
    end = dt.date.today() - dt.timedelta(days=3)
    cur, prev = (end - dt.timedelta(days=27), end), (end - dt.timedelta(days=55), end - dt.timedelta(days=28))
    brand = sd.brand_regex(site["brand_names"])
    queries: list[dict] | None = None          # None until Search Console has been read in full
    if site["gsc_property"] and only in (None, "keywords", "prompts"):
        s = s or google_session([GSC_SCOPE])
        try:
            if s is None:
                raise ValueError("the Google service account is not set up")
            table = sd.gsc_query_table(s, site["gsc_property"], end - dt.timedelta(days=89), end)
            now = qp_rows(s, site["gsc_property"], *cur) if only in (None, "keywords") else []
            before = qp_rows(s, site["gsc_property"], *prev) if only in (None, "keywords") else []
            queries = table
            if only in (None, "keywords"):
                tracked = {k["keyword"].lower() for k in sd.read_keywords(folder)}
                found += keyword_opportunities(now, before, brand, tracked, floor)
            read.append(f"Search Console: {cur[0]} to {cur[1]} against {prev[0]} to {prev[1]}, and 90 days of searches")
        except (requests.RequestException, ValueError) as exc:
            status = getattr(getattr(exc, "response", None), "status_code", None)
            notes.append(f"Search Console could not be read ({'HTTP ' + str(status) if status else exc or type(exc).__name__}): "
                         "the findings that need it are left as they were")
    elif only in (None, "keywords", "prompts"):
        notes.append("Search Console is not connected, so there is no keyword research: connect the site first (seo-client-setup)")
    vis: list[dict] = []
    google: list[dict] = []
    days = report.panel_days(str(folder))
    brand_file = folder / "brand.json"
    panel_read = bool(days and brand_file.exists())
    if panel_read and only in (None, "prompts", "sources"):
        cfg = json.loads(brand_file.read_text(encoding="utf-8"))
        vis, _, google, _ = report.split(report.score(report.load(str(folder), days[-1]), cfg))
        read.append(f"AI panel run of {days[-1]}: {len(vis)} assistant answers"
                    + (f", and Google's results for {len({r['question'] for r in google})} questions" if google else ""))
        if (dt.date.today() - dt.date.fromisoformat(days[-1][:10])).days > 45:
            notes.append(f"The latest AI panel run is from {days[-1]}: run the panel again before trusting the source and question findings")
        if only in (None, "sources"):
            more, ours = source_opportunities(vis, google, cfg, least)
            found += more
    elif only in (None, "prompts", "sources"):
        notes.append("No AI panel run in this folder yet, so nothing on sources or on who is named: run the panel first (ai-visibility)")
    if only in (None, "prompts"):
        prompts: list[str] = []
        if (folder / "prompts.csv").exists():
            with (folder / "prompts.csv").open(newline="", encoding="utf-8-sig") as f:
                prompts = [r.get("question") or "" for r in csv.DictReader(f)]
        found += prompt_opportunities(queries, prompts, vis, google, brand, floor)
    today = str(dt.date.today())
    found, state, gone = with_history(found, read_state(folder), in_tracker(folder), today,
                                      covered_kinds(only, queries is not None, panel_read))
    return {"date": today, "domain": site["domain"], "read": read, "notes": notes, "opportunities": found, "ours": ours,
            "gone": gone, "pick": pick(found), "state": state}


def save(folder: Path, result: dict) -> Path:
    out = folder / "research" / result["date"]
    out.mkdir(parents=True, exist_ok=True)
    with (out / "opportunities.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(result["opportunities"])
    (out / "opportunities.md").write_text(render(result) + "\n", encoding="utf-8")
    (folder / "research" / "state.json").write_text(json.dumps(result["state"], indent=1) + "\n", encoding="utf-8")
    return out


def latest(folder: Path) -> tuple[str, list[dict]] | None:
    """The newest saved run: (its date, its opportunities with today's tracker status)."""
    runs = sorted(p.parent.name for p in (folder / "research").glob("*/opportunities.csv")) if (folder / "research").exists() else []
    if not runs:
        return None
    with (folder / "research" / runs[-1] / "opportunities.csv").open(newline="", encoding="utf-8") as f:
        rows = [dict(r, weight=float(r["weight"] or 0)) for r in csv.DictReader(f)]
    planned = in_tracker(folder)
    for r in rows:
        if r["id"] in planned:
            r["status"] = f"in the plan: row {planned[r['id']]['id']}, {planned[r['id']]['status']}"
    return runs[-1], rows


def cmd_run(args) -> None:
    folder = Path(args.folder).expanduser().resolve()
    result = gather(folder, args.domain, args.only, args.min_impressions, args.min_answers)
    out = save(folder, result)
    summary = {"report": str(out / "opportunities.md"), "csv": str(out / "opportunities.csv"), "opportunities": len(result["opportunities"]),
               "by_group": {g: sum(1 for o in result["opportunities"] if o["group"] == g) for g in GROUPS},
               "new": sum(1 for o in result["opportunities"] if o["status"] == "new"), "gone": len(result["gone"]),
               "pick": result["pick"], "notes": result["notes"]}
    emit(summary, args.json, lambda _: render(result))


def cmd_pick(args) -> None:
    folder = Path(args.folder).expanduser().resolve()
    saved = latest(folder)
    if not saved:
        sys.exit(f"No research in {folder / 'research'} yet: run `research.py run {folder}` first")
    day, rows = saved
    chosen = pick(rows, args.n)
    emit({"research": day, "pick": chosen}, args.json, lambda _: f"From the research of {day}:\n\n" + (
        table(chosen, [("Id", "id"), ("What", "key"), ("Why", "evidence"), ("Build", "build"), ("With", "skill")])
        if chosen else "Everything found is already in the plan."))


def cmd_add(args) -> None:
    folder = Path(args.folder).expanduser().resolve()
    saved = latest(folder)
    if not saved:
        sys.exit(f"No research in {folder / 'research'} yet: run `research.py run {folder}` first")
    day, rows = saved
    known = {r["id"]: r for r in rows}
    added = []
    for ident in args.ids:
        o = known.get(ident)
        if not o:
            sys.exit(f"No opportunity {ident!r} in the research of {day}")
        if o["status"].startswith("in the plan"):
            added.append({"id": ident, "skipped": o["status"]})
            continue
        row = tracker.add_row(folder, f"{o['build'].split('.')[0].split(':')[0]}: {o['key']}", args.priority, args.owner or "",
                              evidence=f"research/{day}/opportunities.csv {ident}: {o['evidence']}", notes=f"research:{ident} ({o['skill']})",
                              by=args.by)
        added.append({"id": ident, "row": row["id"], "action": row["action"], "due": row["due"]})
    emit(added, args.json, lambda rs: "\n".join(f"{r['id']}: " + (r.get("skipped") or f"row {r['row']} added, due {r['due'] or 'not set'}: {r['action']}")
                                               for r in rs))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("run", help="read Search Console and the latest AI panel, and write the list")
    p.add_argument("folder")
    p.add_argument("--only", choices=["keywords", "prompts", "sources"], help="one kind of research instead of all three")
    p.add_argument("--min-impressions", type=int, default=30, help="ignore searches with fewer impressions in 28 days (lower it for a small site)")
    p.add_argument("--min-answers", type=int, default=2, help="ignore sources cited in fewer answers")
    p.add_argument("--domain", help="the site, when the folder has no brand.json")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_run)
    p = sub.add_parser("pick", help="this week's short list from the latest research")
    p.add_argument("folder")
    p.add_argument("--n", type=int, default=3)
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_pick)
    p = sub.add_parser("add", help="put opportunities into the action plan's tracker")
    p.add_argument("folder")
    p.add_argument("ids", nargs="+")
    p.add_argument("--owner")
    p.add_argument("--priority", default="medium")
    p.add_argument("--by", default="")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_add)
    args = ap.parse_args()
    try:
        args.fn(args)
    except ValueError as exc:
        sys.exit(str(exc))


if __name__ == "__main__":
    main()
