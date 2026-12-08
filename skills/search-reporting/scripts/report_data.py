"""Pull a client report's numbers and write its skeleton.

Usage (run with: uv run --quiet --with requests --with google-auth python -I report_data.py ...):
  report_data.py <folder> --month YYYY-MM     [--domain D] [--links]
  report_data.py <folder> --quarter YYYY-Qn   [--domain D] [--links]

Writes <folder>/reports/<period>/data.json (every number the report uses, with its source and range)
and skeleton.md (the report with every table filled, chart placeholders, and <!-- WRITE: --> markers
where Claude writes the narrative). Copy skeleton.md to report.md, write the narrative, then render.py.
Rerunning refreshes data.json and skeleton.md and never touches report.md. Free unless --links (~$0.02).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from metrics_lib import (DEFAULT_KPIS, LABELS, change, collect, fmt, panel_for, panel_summary,  # noqa: E402
                         read_targets, sd, session, target_status)
from common import emit  # noqa: E402
import tracker  # noqa: E402  (action-plan's tracker, path set up by metrics_lib)

MONTH_NAMES = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
               "October", "November", "December"]


def month_label(m: str) -> str:
    y, mm = m.split("-")
    return f"{MONTH_NAMES[int(mm) - 1]} {y}"


def short_month(m: str) -> str:
    return month_label(m)[:3] + " " + m[:4]


# ---------------------------------------------------------------- periods

def periods(args) -> dict:
    if args.month:
        m = args.month
        return {"kind": "monthly", "id": m, "label": month_label(m), "months": [m],
                "cur": sd.month_range(m), "prev": sd.month_range(sd.shift_month(m, -1)),
                "yoy": sd.month_range(sd.shift_month(m, -12)),
                "prev_label": month_label(sd.shift_month(m, -1)), "yoy_label": month_label(sd.shift_month(m, -12))}
    q = args.quarter
    months = sd.quarter_months(q)
    prev_months = [sd.shift_month(m, -3) for m in months]
    yoy_months = [sd.shift_month(m, -12) for m in months]
    rng = lambda ms: (sd.month_range(ms[0])[0], sd.month_range(ms[-1])[1])  # noqa: E731
    y, n = q.split("-Q")
    py, pn = (int(y) - 1, 4) if n == "1" else (int(y), int(n) - 1)
    return {"kind": "quarterly", "id": q, "label": f"Q{n} {y}", "months": months, "cur": rng(months),
            "prev": rng(prev_months), "yoy": rng(yoy_months), "prev_label": f"Q{pn} {py}",
            "yoy_label": f"Q{n} {int(y) - 1}"}


# ---------------------------------------------------------------- gathering

def client_name(folder: Path, site: dict) -> str:
    claude = folder / "CLAUDE.md"
    if claude.exists():
        m = re.search(r"^# (.+)$", claude.read_text(encoding="utf-8"), re.M)
        if m and "<" not in m.group(1):
            return m.group(1).strip()
    brand = folder / "brand.json"
    if brand.exists():
        names = json.loads(brand.read_text(encoding="utf-8")).get("any_names") or []
        if names:
            return names[0]
    return site["domain"]


def gather(folder: Path, p: dict, domain: str | None, links: bool) -> dict:
    site = sd.site_properties(folder, domain)
    s = session()
    cur = collect(folder, site, s, *p["cur"], links=links)
    prev = collect(folder, site, s, *p["prev"])
    yoy = collect(folder, site, s, *p["yoy"])
    last = p["months"][-1]
    first = sd.shift_month(last, -12)
    data = {"client": client_name(folder, site), "site": site, "period": p | {"cur": [str(x) for x in p["cur"]],
            "prev": [str(x) for x in p["prev"]], "yoy": [str(x) for x in p["yoy"]]},
            "generated": str(dt.date.today()), "values": {"cur": cur, "prev": prev, "yoy": yoy}, "notes": []}

    if site["gsc_property"]:
        total = sd.gsc_by_month(s, site["gsc_property"], first, last)
        brand_re = sd.brand_regex(site["brand_names"])
        brand = sd.gsc_by_month(s, site["gsc_property"], first, last, brand_re) if brand_re else {}
        data["series"] = [{"month": m, "clicks": t["clicks"], "impressions": t["impressions"],
                           "brand_clicks": brand.get(m, {}).get("clicks", 0),
                           "nonbrand_clicks": t["clicks"] - brand.get(m, {}).get("clicks", 0)}
                          for m, t in total.items()]
        data["movers"] = {d: sd.gsc_movers(s, site["gsc_property"], p["cur"], p["prev"], d, n=5) for d in ("query", "page")}
        data["top"] = {d: [{"key": r["keys"][0], "clicks": r["clicks"], "impressions": r["impressions"],
                            "ctr": r["ctr"], "position": round(r["position"], 1)}
                           for r in sd.gsc_rows(s, site["gsc_property"], *p["cur"], dimensions=[d], limit=20)]
                       for d in ("query", "page")}
        lag = (dt.date.today() - p["cur"][1]).days
        if lag < 0:
            data["notes"].append(f"This period hasn't ended (it ends {p['cur'][1]}); figures run to about "
                                 f"{dt.date.today() - dt.timedelta(days=3)}, so it reads as partial")
        elif lag < 3:
            data["notes"].append(f"The period ended {lag} day(s) ago; Search Console's final data lags about 2 days, so the last days are incomplete")
    if site["ga4_property"]:
        data["ga4_series"] = sd.ga4_by_month(s, site["ga4_property"], first, last)
    if p["kind"] == "quarterly":
        data["monthly"] = {m: collect(folder, site, s, *sd.month_range(m)) for m in p["months"]}

    # AI panel: the run for this period, the one before, and every run up to the period end
    day, before = panel_for(folder, p["cur"][1])
    if day:
        summary = panel_summary(folder, day, compare=before)
        brand = json.loads((folder / "brand.json").read_text())
        exclude = {d.split("/")[0] for d in brand.get("own_domains", [])}
        exclude |= {d.split("/")[0] for ds in (brand.get("competitors") or {}).values() for d in ds}
        summary["top_sources_independent"] = {h: n for h, n in summary.get("top_sources", {}).items()
                                              if not any(h == o or h.endswith("." + o) for o in exclude)}
        data["panel"] = summary
        data["panel_runs"] = []
        for d in [x for x in sorted({*([before] if before else []), day})]:
            ps = panel_summary(folder, d)
            data["panel_runs"].append({"day": d, "answers": ps["answers"], "named": ps["named"], "cited": ps["cited"],
                                       "sov": (ps.get("share_of_voice") or {}).get("value")})

    # Plan progress and work
    plan = tracker.summarize(folder, p["id"] if p["kind"] == "monthly" else None)
    if p["kind"] == "quarterly":
        within = lambda d: any(d.startswith(m) for m in p["months"])  # noqa: E731
        plan["finished"] = [r for r in plan["finished"] if within(r["status_date"])]
        plan["work"] = [w for w in plan["work"] if within(w["date"])]
    data["plan"] = plan
    worklog = tracker.read_csv(folder / "worklog.csv", tracker.WORKLOG_FIELDS)
    window_start = sd.month_range(first)[0]
    work_by_month: dict[str, int] = {}
    for w in worklog:
        if w["type"] != "status" and first <= w["date"][:7] <= last:
            work_by_month[w["date"][:7]] = work_by_month.get(w["date"][:7], 0) + 1
    updates = [u for u in sd.google_updates(window_start, p["cur"][1]) if re.search(r"core update", u["name"], re.I)]
    data["annotations"] = sorted(
        [{"month": u["date"][:7], "date": u["date"], "text": f"{u['name']} (Google)", "kind": "google", "url": u["url"]} for u in updates]
        + [{"month": m, "date": m, "text": f"{n} site change{'s' if n != 1 else ''} logged", "kind": "work"}
           for m, n in work_by_month.items()], key=lambda a: a["date"])

    # Targets and the scorecard
    targets = read_targets(folder)
    metrics = [t["metric"] for t in targets] or [m for m in DEFAULT_KPIS if cur.get(m) is not None]
    by_metric = {t["metric"]: t for t in targets}
    data["scorecard"] = [{"metric": m, "label": LABELS.get(m, m), "cur": cur.get(m), "prev": prev.get(m), "yoy": yoy.get(m),
                          "target": by_metric.get(m, {}).get("target") or None,
                          "stretch": by_metric.get(m, {}).get("stretch") or None,
                          "status": target_status(m, cur.get(m), by_metric[m], p["cur"][1]) if m in by_metric else "No target"}
                         for m in metrics]
    data["targets"] = targets

    # Audits finished in the period (QBR) or the latest one (monthly)
    audits = []
    for f in sorted((folder / "audits").glob("*-audit/audit-data.json")) if (folder / "audits").exists() else []:
        summary = json.loads(f.read_text(encoding="utf-8")).get("summary", {})
        audits.append({"date": f.parent.name[:10], "score": summary.get("health_score"),
                       "previous": summary.get("previous_score"), "previous_audit": summary.get("previous_audit")})
    data["audits"] = [a for a in audits if a["date"] <= str(p["cur"][1])]

    # Data notes
    notes = data["notes"]
    notes += [f"{n} ({p['label']})" for n in cur["notes"]] + [n for n in prev["notes"] + yoy["notes"] if n not in notes]
    if cur.get("all_key_events") == 0 and site["ga4_property"]:
        notes.append("GA4 recorded no key events at all in this period: conversions can't be measured until key events are set up")
    notes += [
        f"Google numbers are Search Console web search, final data, {p['cur'][0]} to {p['cur'][1]}; brand queries match {', '.join(site['brand_names']) or 'no brand names'}, non-brand is the rest",
        "AI Overviews and AI Mode clicks are included in Google's numbers; the Search Console API has no separate AI filter",
        "Visits from AI assistants are GA4's AI Assistant channel plus Referral visits from known AI sites; AI apps that hide the referrer count as Direct",
    ]
    if day:
        notes.append(f"AI answers come from the panel run of {day} ({data['panel']['answers']} non-branded answers across "
                     f"{len(data['panel']['by_engine'])} engines), asked logged out from one country; one run is noisy")
    return data


# ---------------------------------------------------------------- skeleton

def table(header: list[str], rows: list[list]) -> str:
    out = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    out += ["| " + " | ".join(str(c).replace("|", "/") for c in r) + " |" for r in rows]
    return "\n".join(out)


def scorecard_md(data: dict) -> str:
    p = data["period"]
    rows = []
    for k in data["scorecard"]:
        target = float(k["target"]) if k["target"] else None
        rows.append([k["label"], fmt(k["metric"], k["cur"]), fmt(k["metric"], k["prev"]), change(k["metric"], k["cur"], k["prev"]),
                     fmt(k["metric"], k["yoy"]), change(k["metric"], k["cur"], k["yoy"]),
                     fmt(k["metric"], target) if target is not None else "–", k["status"]])
    return table(["Metric", p["label"], p["prev_label"], "Change", p["yoy_label"], "Year on year", "Target", "Status"], rows)


def movers_md(data: dict, dim: str) -> str:
    mv = data.get("movers", {}).get(dim)
    if not mv:
        return "Search Console is not connected."
    name = "Query" if dim == "query" else "Page"
    strip = (lambda k: re.sub(r"^https?://", "", k)) if dim == "page" else (lambda k: k)  # noqa: E731
    out = []
    for title, items in (("Gaining", mv["gained"]), ("Losing", mv["lost"])):
        rows = [[strip(x["key"]), f"{x['clicks']:,}", f"{x['clicks_before']:,}", f"{x['change']:+,}", x["position"] or "n/a"]
                for x in items]
        if rows:
            out.append(f"**{title}**\n\n" + table([name, "Clicks", "Before", "Change", "Position"], rows))
    return "\n\n".join(out) or "No meaningful changes."


def ai_md(data: dict) -> str:
    v, p = data["values"], data["period"]
    lines = []
    if v["cur"].get("ai_referral_sessions") is not None:
        src = ", ".join(f"{k} {n}" for k, n in list(v["cur"].get("ai_sources", {}).items())[:5]) or "none"
        before = v["prev"].get("ai_referral_sessions")
        vs = f" ({change('ai_referral_sessions', v['cur']['ai_referral_sessions'], before)} vs {p['prev_label']})" if before is not None else ""
        lines.append(f"Visits from AI assistants: {fmt('ai_referral_sessions', v['cur']['ai_referral_sessions'])} in {p['label']}{vs}. "
                     f"By source: {src}.")
    panel = data.get("panel")
    if not panel:
        lines.append("\nNo AI answer panel has run yet for this client.")
        return "\n".join(lines)
    n = panel["answers"]
    lines.append(f"\nAI answer panel, run of {panel['day']}: named in {panel['named']} of {n} answers "
                 f"({panel['named'] / n:.0%}), a brand page cited in {panel['cited']} ({panel['cited'] / n:.0%}), "
                 f"share of voice {fmt('ai_share_of_voice', panel['share_of_voice']['value'])}.")
    if panel.get("compare"):
        c = panel["compare"]
        lines.append(f"Compared with the run of {c['day']} ({c['pairs']} question and engine pairs asked both times): "
                     f"named {c['then']['named']} then, {c['now']['named']} now; cited {c['then']['cited']} then, {c['now']['cited']} now.")
    lines += ["", "{{chart:ai_engines}}", ""]
    comp = list(panel["share_of_voice"]["competitors"].items())[:6]
    if comp:
        lines.append("Named instead of us most often: " + ", ".join(f"{k} ({n} answers)" for k, n in comp) + ".")
    src = list(panel.get("top_sources_independent", {}).items())[:8]
    if src:
        lines.append("Independent sites the engines cite most (the outreach list): " + ", ".join(f"{k} ({n})" for k, n in src) + ".")
    return "\n".join(lines)


def plan_md(data: dict) -> tuple[str, str, str]:
    plan = data["plan"]
    c = plan["counts"]
    progress = (f"Plan from the {plan['audit']} audit: {c['done'] + c['verified']} of {plan['total']} actions done "
                f"({c['verified']} verified live), {c['open'] + c['in-progress']} open, {c['waiting-client']} waiting on you, "
                f"{c['blocked']} blocked.") if plan["audit"] else "No action plan has been imported yet."
    work_rows = [[w["date"], w["summary"], w["urls"].split(",")[0] if w["urls"] else ""] for w in plan["work"]]
    work_rows += [[r["status_date"], f"Done: {r['action'][:120]}", ""] for r in plan["finished"]]
    work = progress + "\n\n" + (table(["Date", "What", "Link"], sorted(work_rows)) if work_rows else "No work was logged in this period.")
    nxt = table(["#", "Action", "Owner", "Due"], [[r["id"], r["action"][:160], r["owner"], r["due"]] for r in plan["next"]]) \
        if plan["next"] else "No open actions."
    asks = [[r["id"], r["action"][:160], r["owner"], f"{r['waiting_days']} days"] for r in plan["waiting_client"]]
    asks += [[r["id"], r["action"][:160], r["owner"], f"overdue since {r['due']}"] for r in plan["overdue"]
             if r["status"] == "waiting-client" or "client" in r["owner"].lower()]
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
        rows = [[re.sub(r"^https?://", "", r["key"]), f"{r['clicks']:,}", f"{r['impressions']:,}",
                 f"{r['ctr'] * 100:.1f}%", r["position"]] for r in top[dim]]
        out += [f"### {name}", "", table(["Query" if dim == "query" else "Page", "Clicks", "Impressions", "CTR", "Position"], rows), ""]
    return "\n".join(out)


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

## What moved this month

### Queries

{movers_md(data, 'query')}

### Pages

{movers_md(data, 'page')}

<!-- WRITE: explain the two or three biggest moves (gains and losses) and what we'll do about them. -->

## AI search

{ai_md(data)}

<!-- WRITE: 2 or 3 sentences: what the AI numbers mean for the business and the next AI search action. Remind that one panel run is noisy. -->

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
    targets = "\n\n".join(filter(None, [qbr_targets_md(data)]))
    audits = "\n".join(f"- Audit {a['date']}: health score {a['score']}" + (f" (was {a['previous']} on {a['previous_audit']})" if a["previous"] else "")
                       for a in data["audits"] if a["date"] >= p["cur"][0]) or "No full audit ran this quarter."
    runs = table(["Panel run", "Answers", "Named", "Cited", "Share of voice"],
                 [[r["day"], r["answers"], f"{r['named']} ({r['named'] / r['answers']:.0%})", f"{r['cited']} ({r['cited'] / r['answers']:.0%})",
                   fmt("ai_share_of_voice", r["sov"])] for r in data.get("panel_runs", [])]) if data.get("panel_runs") else "No panel runs yet."
    return f"""# {data['client']}: quarterly business review, {p['label']}

## Executive summary

<!-- WRITE: one paragraph: goals vs results, the biggest lesson of the quarter, next quarter's focus, and the decisions needed. -->

## Goals vs results

{targets}

## The quarter in numbers

{scorecard_md(data)}

{{{{chart:clicks}}}}

{annotations_md(data)}

## Initiatives and outcomes

{work}

<!-- WRITE: group the work above into 3 to 5 initiatives, each with its outcome where it can be measured. -->

## What worked and what didn't

<!-- WRITE: two short lists, each item tied to a number or a finished action above. -->

## Audit change

{audits}

## AI visibility

{runs}

{ai_md(data)}

## Risks

<!-- WRITE: what could stall next quarter (access, approvals, tracking, competitors, Google updates) and the mitigation for each. -->

## Next quarter

<!-- WRITE: proposed targets per metric (baseline = this quarter's last month, using the playbook's 90-day bands), then the roadmap. -->

{nxt}

## Decisions and asks

{needs}

<!-- WRITE: a numbered list of what the client must decide or provide, with dates. -->

## Data notes

{notes}
"""


def qbr_targets_md(data: dict) -> str:
    monthly = data.get("monthly", {})
    months = list(monthly)
    rows = []
    for k in data["scorecard"]:
        t = next((x for x in data["targets"] if x["metric"] == k["metric"]), {})
        base = float(t["baseline"]) if t.get("baseline") else None
        target = float(t["target"]) if t.get("target") else None
        rows.append([k["label"], fmt(k["metric"], base)] + [fmt(k["metric"], monthly[m].get(k["metric"])) for m in months]
                    + [fmt(k["metric"], target) if target is not None else "–", k["status"]])
    return table(["Metric", "Baseline"] + [short_month(m) for m in months] + ["Target", "Status"], rows)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--month")
    g.add_argument("--quarter")
    ap.add_argument("--domain")
    ap.add_argument("--links", action="store_true", help="add referring domains from DataForSEO (about $0.02)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    folder = Path(args.folder).expanduser().resolve()
    p = periods(args)
    data = gather(folder, p, args.domain, args.links)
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
