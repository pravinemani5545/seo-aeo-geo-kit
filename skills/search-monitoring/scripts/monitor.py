# /// script
# requires-python = ">=3.10"
# dependencies = ["requests", "google-auth"]
# ///
"""Monitor clients between audits: a free weekly check, the monthly AI panel, and what's due.

Usage (run with: uv run --quiet monitor.py ...):
  monitor.py enable  <folder> [--panel-max 1.50] [--engines LIST] [--no-panel] [--alert-drop 25] [--min-clicks 50]
  monitor.py disable <folder>
  monitor.py list
  monitor.py run     [--folder F | --all] [--weekly] [--panel] [--quiet]
  monitor.py due     [--folder F] [--json]
  monitor.py schedule install|remove|status [--dry-run] [--weekday 1] [--hour 7]

The registry is ~/.config/seo-aeo-geo-kit/monitoring.json. Enabling a client with the panel on is the
standing approval for its monthly panel (about $0.95 for 20 questions), capped by --panel-max per run.
`run` with neither --weekly nor --panel does both (the panel only when it's due). Each run writes
<folder>/monitoring/<date>-weekly.md and state.json, and adds alerts to monitoring/alerts.md.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import plistlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILLS = HERE.parents[1]
sys.path.insert(0, str(SKILLS / "seo-client-setup" / "scripts"))
sys.path.insert(0, str(SKILLS / "action-plan" / "scripts"))

import requests  # noqa: E402

import search_data as sd  # noqa: E402
import tracker  # noqa: E402
from common import CLIENT_ROOTS, GA_SCOPE, GSC_SCOPE, HOME, emit, google_session  # noqa: E402

REGISTRY = HOME / ".config" / "seo-aeo-geo-kit" / "monitoring.json"
JOB = HOME / ".config" / "seo-aeo-geo-kit" / "monitor-job.py"
LABEL = "com.seo-aeo-geo-kit.monitor"
PLIST = HOME / "Library" / "LaunchAgents" / f"{LABEL}.plist"
LOGS = HOME / "Library" / "Logs" / "seo-aeo-geo-kit"
DEFAULTS = {"weekly": True, "panel": True, "panel_every_days": 30, "panel_max_usd": 1.5, "panel_engines": None,
            "alert_drop_pct": 25, "min_clicks": 50, "inspect_top": 20}
BOTS = {
    "Googlebot": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
    "Bingbot": "Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)",
    "GPTBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; GPTBot/1.2; +https://openai.com/gptbot",
    "OAI-SearchBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot",
    "ClaudeBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; ClaudeBot/1.0; +claudebot@anthropic.com)",
    "PerplexityBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)",
}
INDEXED = {"Submitted and indexed", "Indexed, not submitted in sitemap"}
# Files that mark a folder as an SEO engagement (build-only client folders have none of these).
ONBOARDED = ("tracker.csv", "targets.csv", "brand.json", "prompts.csv", ".agents/product-marketing.md")


# ---------------------------------------------------------------- registry

def load_registry() -> dict:
    try:
        return json.loads(REGISTRY.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"clients": []}


def save_registry(reg: dict) -> None:
    REGISTRY.parent.mkdir(parents=True, exist_ok=True)
    REGISTRY.write_text(json.dumps(reg, indent=2) + "\n", encoding="utf-8")
    os.chmod(REGISTRY, 0o600)


def entry_for(reg: dict, folder: Path) -> dict | None:
    return next((c for c in reg["clients"] if Path(c["folder"]).expanduser().resolve() == folder.resolve()), None)


def settings(entry: dict) -> dict:
    return {**DEFAULTS, **entry}


# ---------------------------------------------------------------- state and output

def load_state(folder: Path) -> dict:
    try:
        return json.loads((folder / "monitoring" / "state.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def save_state(folder: Path, state: dict) -> None:
    (folder / "monitoring").mkdir(exist_ok=True)
    (folder / "monitoring" / "state.json").write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")


def add_alerts(folder: Path, name: str, alerts: list[str]) -> None:
    if not alerts:
        return
    path = folder / "monitoring" / "alerts.md"
    path.parent.mkdir(exist_ok=True)
    old = path.read_text(encoding="utf-8") if path.exists() else "# Alerts\n\nNewest first. Delete an entry once it's handled.\n"
    head, _, rest = old.partition("\n## ")
    block = f"## {dt.date.today()}\n\n" + "\n".join(f"- {a}" for a in alerts) + "\n"
    path.write_text(head.rstrip() + "\n\n" + block + ("\n## " + rest if rest else ""), encoding="utf-8")
    if sys.platform == "darwin" and not ARGS_QUIET[0]:
        text = f"{name}: {len(alerts)} alert(s). See monitoring/alerts.md".replace('"', "'")
        subprocess.run(["osascript", "-e", f'display notification "{text}" with title "Search monitor"'], capture_output=True)


ARGS_QUIET = [False]


# ---------------------------------------------------------------- weekly check (free)

def pct(now: float, before: float) -> float | None:
    return (now - before) / before * 100 if before else None


def weekly(folder: Path, cfg: dict, s) -> tuple[list[str], list[str]]:
    """Returns (report lines, alerts)."""
    site = sd.site_properties(folder)
    lines, alerts = [f"# Weekly check, {dt.date.today()}", "", f"Site: {site['domain']}", ""], []
    state = load_state(folder)
    prop = site["gsc_property"]
    end = dt.date.today() - dt.timedelta(days=3)
    cur, prev = (end - dt.timedelta(days=6), end), (end - dt.timedelta(days=13), end - dt.timedelta(days=7))
    top_pages: list[str] = []
    if prop:
        brand = sd.brand_regex(site["brand_names"])
        a, b = sd.gsc_totals(s, prop, *cur, brand), sd.gsc_totals(s, prop, *prev, brand)
        lines += ["## Google search, last 7 final days vs the 7 before", "",
                  f"| | {cur[0]} to {cur[1]} | {prev[0]} to {prev[1]} | Change |", "|---|---|---|---|"]
        for key, label in (("clicks", "Clicks"), ("nonbrand_clicks", "Non-brand clicks"), ("impressions", "Impressions")):
            if a.get(key) is None:
                continue
            ch = pct(a[key], b[key])
            lines.append(f"| {label} | {a[key]:,} | {b[key]:,} | {'n/a' if ch is None else f'{ch:+.0f}%'} |")
            if key in ("clicks", "nonbrand_clicks") and b[key] >= cfg["min_clicks"] and ch is not None and ch <= -cfg["alert_drop_pct"]:
                alerts.append(f"{label} fell {abs(ch):.0f}% week on week ({b[key]:,} to {a[key]:,}). Check the losing pages in this week's report")
        # Google's own count of its AI features (AI Overviews and AI Mode together), for every search
        try:
            ai_now, ai_then = sd.gsc_ai_totals(s, prop, *cur), sd.gsc_ai_totals(s, prop, *prev)
        except requests.HTTPError as exc:     # an extra reading: its failure must not cost the rest of the check
            ai_now = ai_then = None
            lines += ["", f"Google's AI-feature numbers could not be read (HTTP {exc.response.status_code})."]
        if ai_now and ai_then:
            for key, label in (("impressions", "Impressions in Google's AI features"), ("clicks", "Clicks from Google's AI features")):
                ch = pct(ai_now[key], ai_then[key])
                lines.append(f"| {label} | {ai_now[key]:,} | {ai_then[key]:,} | {'n/a' if ch is None else f'{ch:+.0f}%'} |")
            if ai_then["impressions"] >= 100 and ai_now["impressions"] == 0:
                alerts.append(f"Google's AI features stopped showing the site ({ai_then['impressions']:,} impressions last week, none this week). "
                              "Check that the property is still included in Search generative AI features (a Search Console setting) "
                              "and that pages still allow snippets")
        # A drop during a Google update is often the update: say so before anyone rewrites a page
        updates = sd.google_updates(cur[0] - dt.timedelta(days=14), dt.date.today())
        if updates:
            lines += ["", "Google ranking updates that began in the last three weeks: "
                      + "; ".join(f"{u['name']} ({u['date']})" for u in updates) + "."]
            if any(x.startswith(("Clicks fell", "Non-brand clicks fell")) for x in alerts):
                alerts.append(f"That drop overlaps {updates[-1]['name']} (began {updates[-1]['date']}). See whether competitors moved too "
                              "before changing pages: an update's effect can't be fixed page by page")
        mv = sd.gsc_movers(s, prop, cur, prev, "page", n=5)
        if mv["lost"]:
            lines += ["", "Pages losing the most clicks:", ""] + [f"- {x['key']}: {x['clicks_before']} to {x['clicks']}" for x in mv["lost"]]
        now_q = {r["keys"][0]: r for r in sd.gsc_rows(s, prop, *cur, dimensions=["query"], limit=1000)}
        dropped = [r for r in sd.gsc_rows(s, prop, *prev, dimensions=["query"], limit=1000)
                   if r["position"] <= 10 and r["impressions"] >= 20
                   and (r["keys"][0] not in now_q or now_q[r["keys"][0]]["position"] > 10)]
        if dropped:
            lines += ["", "Queries that left the top 10:", ""] + [
                f"- {r['keys'][0]}: position {r['position']:.1f} to "
                f"{now_q[r['keys'][0]]['position']:.1f}" if r["keys"][0] in now_q else f"- {r['keys'][0]}: no longer shown"
                for r in dropped[:10]]
        # Tracked keywords (keywords.csv), on 28-day windows: a week is too little data for one search
        keywords = sd.read_keywords(folder)
        if keywords:
            cur28, prev28 = (end - dt.timedelta(days=27), end), (end - dt.timedelta(days=55), end - dt.timedelta(days=28))
            tracked = sd.tracked_keywords(keywords, sd.gsc_query_table(s, prop, *cur28), sd.gsc_query_table(s, prop, *prev28))
            show = lambda v: f"{v:.1f}" if v is not None else "not shown"  # noqa: E731
            lines += ["", "Tracked keywords, last 28 days vs the 28 before:", "", "| Keyword | Priority | Position | Before |", "|---|---|---|---|"]
            for k in sorted(tracked, key=lambda k: (k["priority"] or "9", k["position"] if k["position"] is not None else 999)):
                now_p, old_p = k["position"], k["position_before"]
                lines.append(f"| {k['keyword']} | {k['priority'] or '-'} | {show(now_p)} | {show(old_p)} |")
                left_top10 = old_p is not None and old_p < 10.5 and (now_p is None or now_p >= 10.5)
                fell = now_p is not None and old_p is not None and now_p - old_p >= 5
                if k["priority"] == "1" and (left_top10 or fell):
                    alerts.append(f"Tracked keyword \"{k['keyword']}\" went from position {show(old_p)} to {show(now_p)} "
                                  "(28 days vs the 28 before)")
        # Index status of the pages that matter most
        top = sd.gsc_rows(s, prop, end - dt.timedelta(days=27), end, dimensions=["page"], limit=cfg["inspect_top"])
        top_pages = [r["keys"][0] for r in top]
        problems = []
        for r in top:
            res = sd.url_inspect(s, prop, r["keys"][0])
            if res.get("error"):
                continue
            if res.get("coverage") not in INDEXED and res.get("verdict") != "PASS" and "redirect" not in (res.get("coverage") or "").lower():
                problems.append(f"{r['keys'][0]} ({r['clicks']} clicks in 28 days): {res.get('coverage')}")
        lines += ["", f"Index status of the top {len(top)} pages: {'all indexed' if not problems else f'{len(problems)} not indexed'}"]
        lines += [f"- {p}" for p in problems]
        alerts += [f"Top page not indexed: {p}" for p in problems]
        try:
            maps = sd.gsc_sitemaps(s, prop)
            bad = [m for m in maps if m["errors"]]
            lines += ["", f"Sitemaps: {len(maps)} submitted, {sum(m['errors'] for m in maps)} errors, {sum(m['warnings'] for m in maps)} warnings"]
            alerts += [f"Sitemap {m['path']} has {m['errors']} error(s) in Search Console" for m in bad]
        except requests.HTTPError:
            lines.append("Sitemaps: could not be read")
    else:
        lines.append("Search Console is not connected: the Google checks were skipped.")

    lines_, alerts_ = conversions_check(site, s, cur, prev, cfg)
    lines += lines_
    alerts += alerts_

    # robots.txt and crawler access (each layer decides on its own)
    home = f"https://{site['domain']}/"
    lines_, alerts_ = snippet_check([home] + top_pages[:5], state)
    lines += lines_
    alerts += alerts_
    try:
        robots = requests.get(f"https://{site['domain']}/robots.txt", timeout=20, headers={"User-Agent": BOTS["Googlebot"]})
        digest = hashlib.sha256(robots.content).hexdigest()[:16]
        lines += ["", f"robots.txt: HTTP {robots.status_code}" + (", changed since the last check" if state.get("robots_sha") not in (None, digest) else "")]
        if state.get("robots_sha") not in (None, digest):
            alerts.append("robots.txt changed since the last check. Make sure it still allows search and AI crawlers")
        if robots.status_code >= 500 or robots.status_code in (401, 403):
            alerts.append(f"robots.txt returns HTTP {robots.status_code}; crawlers may stop crawling the site")
        state["robots_sha"] = digest
    except requests.RequestException as exc:
        alerts.append(f"robots.txt could not be fetched ({type(exc).__name__})")
    statuses = {}
    for bot, ua in BOTS.items():
        try:
            r = requests.get(home, timeout=20, headers={"User-Agent": ua}, allow_redirects=True)
            statuses[bot] = f"{r.status_code} {r.headers.get('server', '')}".strip()
        except requests.RequestException as exc:
            statuses[bot] = type(exc).__name__
    lines += ["", "Homepage as each crawler:", ""] + [f"- {b}: {v}" for b, v in statuses.items()]
    before = state.get("bots")
    for b, v in statuses.items():
        if v.startswith("2"):
            continue
        if before is None:  # the first check has nothing to compare with, and a blocked crawler still matters
            alerts.append(f"{b} gets {v} on the homepage: it may be blocked. Check robots.txt, the CDN and the host")
        elif str(before.get(b, "200")).startswith("2"):
            alerts.append(f"{b} now gets {v} on the homepage (it got {before.get(b, 'a 200')} before)")
    state["bots"] = statuses
    state["last_weekly"] = str(dt.date.today())
    save_state(folder, state)
    return lines, alerts


def conversions_check(site: dict, s, cur: tuple, prev: tuple, cfg: dict) -> tuple[list[str], list[str]]:
    """Visits and key events from GA4 and clicks from Bing, the same two weeks. A week with no key
    events after a week with some usually means a form or a tag broke, and nothing else would say so
    until the monthly report."""
    lines, alerts, rows = [], [], []
    if site.get("ga4_property"):
        try:
            now, then = sd.ga4_channels(s, site["ga4_property"], *cur), sd.ga4_channels(s, site["ga4_property"], *prev)
            total = lambda ch, key: sum(c[key] for c in ch.values())  # noqa: E731
            organic = lambda ch, key: ch.get("Organic Search", {}).get(key, 0)  # noqa: E731
            rows += [("Visits, all channels (GA4)", total(now, "sessions"), total(then, "sessions")),
                     ("Visits from organic search (GA4)", organic(now, "sessions"), organic(then, "sessions")),
                     ("Key events, all channels (GA4)", total(now, "key_events"), total(then, "key_events"))]
            if total(then, "key_events") >= 5 and total(now, "key_events") == 0:   # under five, a week with none is ordinary chance
                alerts.append(f"GA4 recorded no key events this week ({total(then, 'key_events')} the week before). A form, a button or "
                              "its tracking may have broken: test the main enquiry or checkout path today")
            if total(then, "sessions") >= cfg["min_clicks"] and total(now, "sessions") == 0:
                alerts.append(f"GA4 recorded no visits this week ({total(then, 'sessions'):,} the week before). The tag may have been removed from the site")
        except (requests.RequestException, ValueError, KeyError) as exc:      # an extra reading: its failure must not cost the rest
            status = getattr(getattr(exc, "response", None), "status_code", None)
            lines += ["", f"GA4 could not be read ({'HTTP ' + str(status) if status else type(exc).__name__})."]
    try:
        bing_now, bing_then = sd.bing_traffic(site["domain"], *cur), sd.bing_traffic(site["domain"], *prev)
        if bing_now.get("ok") and bing_then.get("ok"):
            rows.append(("Clicks from Bing", bing_now["clicks"], bing_then["clicks"]))
    except (requests.RequestException, ValueError) as exc:
        lines += ["", f"Bing could not be read ({type(exc).__name__})."]
    if rows:
        lines += ["", "## Visits and conversions, the same two weeks", "", f"| | {cur[0]} to {cur[1]} | {prev[0]} to {prev[1]} | Change |", "|---|---|---|---|"]
        for name, a, b in rows:
            ch = pct(a, b)
            lines.append(f"| {name} | {a:,} | {b:,} | {'n/a' if ch is None else f'{ch:+.0f}%'} |")
    return lines, alerts


def page_directives(url: str) -> set[str] | None:
    """The robots directives a page gives Google: its meta tags and its X-Robots-Tag header. None if it can't be fetched."""
    try:
        r = requests.get(url, timeout=20, headers={"User-Agent": BOTS["Googlebot"]})
    except requests.RequestException:
        return None
    if r.status_code != 200:      # a firewall's challenge page carries its own noindex: it says nothing about the real page
        return None
    return sd.directives(r.headers.get("X-Robots-Tag", ""), r.text[:200000])


def snippet_check(urls: list[str], state: dict) -> tuple[list[str], list[str]]:
    """Whether the homepage and the top pages still let Google index them and show a snippet. A page
    that allows no snippet can't appear in Google's AI features; one stray tag from a plugin or a
    staging setting is enough."""
    lines, alerts, seen = [], [], {}
    before = state.get("page_directives") or {}
    for url in dict.fromkeys(urls):
        found = page_directives(url)
        if found is None:
            continue
        blocking = sorted(d for d in found if d in sd.BLOCKING)
        seen[url] = blocking
        if blocking and blocking != before.get(url):          # new, or changed since the last check
            what = "is set to noindex" if "noindex" in blocking else "allows no snippet (" + ", ".join(blocking) + ")"
            alerts.append(f"{url} {what}. A page like that can't show in Google's results or AI features as it should. "
                          "If it is deliberate, ignore this; it won't be raised again unless it changes")
    flagged = {u: b for u, b in seen.items() if b}
    lines += ["", f"Index and snippet tags on the homepage and top pages ({len(seen)} checked): "
              + ("none block indexing or snippets" if not flagged else "; ".join(f"{u}: {', '.join(b)}" for u, b in flagged.items()))]
    state["page_directives"] = {**before, **seen}     # a page not checked this week keeps what was known about it
    return lines, alerts


# ---------------------------------------------------------------- monthly panel (paid, capped)

def panel_days(folder: Path) -> list[str]:
    a = folder / "audits"
    return sorted(d.name for d in a.iterdir() if (d / "panel-raw.jsonl").exists()) if a.exists() else []


def dataforseo_balance() -> float | None:
    from setup_check import check_dataforseo
    return check_dataforseo().get("balance_usd")


def panel(folder: Path, cfg: dict, force: bool) -> tuple[list[str], list[str]]:
    lines, alerts = ["", "## AI answer panel", ""], []
    if not (folder / "brand.json").exists() or not (folder / "prompts.csv").exists():
        return lines + ["No brand.json or prompts.csv: run seo-client-setup's baseline inputs first."], alerts
    days = panel_days(folder)
    last = days[-1] if days else None
    age = (dt.date.today() - dt.date.fromisoformat(last)).days if last else None
    if not force and age is not None and age < cfg["panel_every_days"]:
        return lines + [f"Last run {last} ({age} days ago); next due in {cfg['panel_every_days'] - age} days."], alerts
    script = SKILLS / "ai-visibility" / "scripts"
    uv = ["uv", "run", "--quiet"]
    engines = ["--engines", cfg["panel_engines"]] if cfg.get("panel_engines") else []
    dry = subprocess.run(uv + [str(script / "panel.py"), ".", "--dry-run"] + engines, cwd=folder, capture_output=True, text=True, timeout=300)
    m = re.search(r"estimate \$([\d.]+)", dry.stdout)
    if not m:
        return lines + ["The panel dry run failed: " + (dry.stderr or dry.stdout)[-200:]], [f"AI panel dry run failed for {folder.name}"]
    estimate = float(m.group(1))
    balance = dataforseo_balance()
    if estimate > cfg["panel_max_usd"]:
        alerts.append(f"AI panel skipped: estimate ${estimate:.2f} is over this client's cap of ${cfg['panel_max_usd']:.2f}")
        return lines + [alerts[-1]], alerts
    if balance is not None and balance < estimate + 5:
        alerts.append(f"AI panel skipped: DataForSEO balance ${balance:.2f} is too low for a ${estimate:.2f} run plus a $5 reserve")
        return lines + [alerts[-1]], alerts
    run = subprocess.run(uv + [str(script / "panel.py"), ".", "--max-usd", str(cfg["panel_max_usd"])] + engines, cwd=folder,
                         capture_output=True, text=True, timeout=3600)
    cost = re.search(r"cost \$([\d.]+)", run.stdout)
    today = str(dt.date.today())
    if not (folder / "audits" / today / "panel-raw.jsonl").exists():
        alerts.append("AI panel run failed: " + (run.stderr or run.stdout)[-200:])
        return lines + [alerts[-1]], alerts
    earlier = last if last and last != today else (days[-2] if len(days) > 1 and days[-1] == today else None)
    cmd = uv + [str(script / "report.py"), str(folder), today, "--json"] + (["--compare", earlier] if earlier else [])
    scored = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    summary_file = folder / "audits" / today / "panel-summary.json"
    state = load_state(folder)
    state["last_panel"] = today                          # the run happened and was paid for, whatever the scoring did
    save_state(folder, state)
    if scored.returncode or not summary_file.exists():
        alerts.append(f"AI panel ran (cost ${cost.group(1) if cost else f'{estimate:.2f}, estimated'}) but scoring it failed: "
                      + (scored.stderr or scored.stdout).strip()[-200:])
        tracker.append_worklog(folder, {"date": today, "id": "-", "type": "monitoring",
                                        "summary": "AI panel run: answers stored, scoring failed", "by": "search-monitoring"})
        return lines + [alerts[-1]], alerts
    summary = json.loads(summary_file.read_text(encoding="utf-8"))
    n = summary["answers"] or 1
    lo, hi = summary.get("named_interval") or (None, None)
    between = f"; 95% interval {lo:.0%} to {hi:.0%}" if lo is not None else ""
    lines.append(f"Run {today}: named in {summary['named']} of {summary['answers']} answers ({summary['named'] / n:.0%}{between}), "
                 f"cited in {summary['cited']} ({summary['cited'] / n:.0%}); cost ${cost.group(1) if cost else f'{estimate:.2f} (estimate)'}.")
    google = summary.get("google")
    if google:
        lines.append(f"Google AI Overviews: shown for {google['shown']['k']} of {google['shown']['n']} questions, "
                     f"naming us in {google['named']['k']}, citing our pages in {google['cited']['k']}.")
    if summary.get("compare"):
        c = summary["compare"]
        lines.append(f"Same questions as {c['day']}: named {c['then']['named']} then, {c['now']['named']} now "
                     f"({c['named']['verdict']}). Confirm any change on the next run.")
    tracker.append_worklog(folder, {"date": today, "id": "-", "type": "monitoring",
                                    "summary": f"AI panel run: named {summary['named']}/{summary['answers']}, cited {summary['cited']}/{summary['answers']}",
                                    "by": "search-monitoring"})
    return lines, alerts


# ---------------------------------------------------------------- run

def run_one(folder: Path, cfg: dict, do_weekly: bool, do_panel: bool, force_panel: bool) -> dict:
    name = folder.parent.name if folder.name == ".agents" else folder.name
    lines, alerts = [], []
    if not folder.is_dir():
        return {"client": name, "folder": str(folder),
                "alerts": [f"Folder not found: {folder}. If the client moved, run `disable` on the old path and `enable` on the new one"]}
    ran_weekly = False
    try:
        s = google_session([GSC_SCOPE, GA_SCOPE])
        if do_weekly:
            if s is None:
                alerts.append("Google service account not configured; weekly Google checks skipped")
            else:
                l, a = weekly(folder, cfg, s)
                lines += l
                alerts += a
                ran_weekly = True
        if do_panel and cfg.get("panel", True):
            l, a = panel(folder, cfg, force_panel)
            lines += l
            alerts += a
    except Exception as exc:  # one client's failure must not stop the others
        alerts.append(f"Monitor error: {type(exc).__name__}: {str(exc)[:200]}")
    try:
        if lines:
            (folder / "monitoring").mkdir(exist_ok=True)
            lines += ["", "## Alerts", ""] + ([f"- {a}" for a in alerts] or ["- None"])
            # a panel-only run gets its own file, so it never replaces that day's weekly check
            kind = "weekly" if ran_weekly or not do_panel else "panel"
            (folder / "monitoring" / f"{dt.date.today()}-{kind}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
        add_alerts(folder, name, alerts)
    except OSError as exc:
        alerts.append(f"Could not write to {folder / 'monitoring'}: {exc}")
    return {"client": name, "folder": str(folder), "alerts": alerts}


def cmd_run(args) -> None:
    ARGS_QUIET[0] = args.quiet
    reg = load_registry()
    if args.all:
        targets = [(Path(c["folder"]).expanduser(), settings(c)) for c in reg["clients"]]
    else:
        folder = Path(args.folder).expanduser() if args.folder else Path.cwd()
        entry = entry_for(reg, folder)
        # Enabling a client is the standing approval for its paid panel. A folder that was never enabled
        # gets the free weekly check only, unless --panel asks for the panel in so many words.
        targets = [(folder, settings(entry) if entry else {**settings({}), "panel": bool(args.panel)})]
    both = not args.weekly and not args.panel
    results = [run_one(f, cfg, both or args.weekly, both or args.panel, args.panel) for f, cfg in targets]
    emit(results, args.json, lambda rs: "\n".join(f"{r['client']}: {len(r['alerts'])} alert(s)" + "".join(f"\n  - {a}" for a in r["alerts"]) for r in rs) or "No clients enabled.")


# ---------------------------------------------------------------- registry commands

def cmd_enable(args) -> None:
    folder = Path(args.folder).expanduser().resolve()
    try:
        sd.site_properties(folder)  # a folder without a domain can't be monitored
    except (ValueError, OSError) as exc:
        sys.exit(f"Can't enable {folder}: {exc}")
    reg = load_registry()
    entry = entry_for(reg, folder)
    if entry is None:
        entry = {"folder": str(folder)}
        reg["clients"].append(entry)
    # Only what was asked for changes: enabling again to set one thing must not turn the paid panel back on
    # or reset a cap. Anything never set falls back to DEFAULTS when the entry is read.
    if args.no_panel:
        entry["panel"] = False
    elif args.panel:
        entry["panel"] = True
    for key, value in (("panel_max_usd", args.panel_max), ("alert_drop_pct", args.alert_drop), ("min_clicks", args.min_clicks),
                       ("panel_engines", args.engines)):
        if value is not None:
            entry[key] = value
    save_registry(reg)
    emit(settings(entry), True)


def cmd_disable(args) -> None:
    folder = Path(args.folder).expanduser().resolve()
    reg = load_registry()
    reg["clients"] = [c for c in reg["clients"] if Path(c["folder"]).expanduser().resolve() != folder]
    save_registry(reg)
    emit({"disabled": str(folder)}, True)


def cmd_list(args) -> None:
    reg = load_registry()
    emit([settings(c) for c in reg["clients"]], args.json,
         lambda cs: "\n".join(f"{c['folder']}  panel={'on, cap $%.2f' % c['panel_max_usd'] if c['panel'] else 'off'}  "
                              f"alert at -{c['alert_drop_pct']}%" for c in cs) or "No clients enabled.")


# ---------------------------------------------------------------- due

def _onboarded(p: Path) -> bool:
    try:
        return p.is_dir() and not p.name.startswith(("_", ".")) and any((p / f).exists() for f in ONBOARDED)
    except OSError:          # a folder we may not read is not one of ours; it must not stop the list
        return False


def client_folders() -> list[Path]:
    found = {Path(c["folder"]).expanduser().resolve() for c in load_registry()["clients"]}
    for root in CLIENT_ROOTS:
        try:
            found |= {p.resolve() for p in root.iterdir() if _onboarded(p)}
        except OSError:      # a client root that is missing or unreadable
            continue
    return sorted(found)


def cmd_due(args) -> None:
    today = dt.date.today()
    reg = load_registry()
    last_month = sd.last_full_month(today)
    rows = []
    only = Path(args.folder).expanduser().resolve() if getattr(args, "folder", None) else None     # one client's list, from inside its folder
    for folder in ([only] if only else client_folders()):
        name = folder.parent.name if folder.name == ".agents" else folder.name
        entry = entry_for(reg, folder)
        cfg = settings(entry or {})
        state = load_state(folder)

        def add(item: str, detail: str) -> None:
            rows.append({"client": name, "item": item, "detail": detail, "folder": str(folder)})

        if entry and (not state.get("last_weekly") or (today - dt.date.fromisoformat(state["last_weekly"])).days > 8):
            add("Weekly check", f"last run {state.get('last_weekly', 'never')}")
        days = panel_days(folder)
        if (folder / "brand.json").exists():
            age = (today - dt.date.fromisoformat(days[-1])).days if days else None
            if age is None or age > cfg["panel_every_days"]:
                add("AI panel", f"last run {days[-1] if days else 'never'}")
        if not (folder / "targets.csv").exists():
            add("Targets", "no targets.csv yet: search-reporting targets init")
        if (folder / "targets.csv").exists() or (folder / "tracker.csv").exists():
            if today.day >= 3 and not (folder / "reports" / last_month / "report.pdf").exists():
                add("Monthly report", f"{last_month} not produced")
            q = (int(last_month[5:7]) - 1) // 3 + 1
            quarter = f"{last_month[:4]}-Q{q}"
            if last_month == sd.quarter_months(quarter)[-1] and not (folder / "reports" / quarter / "report.pdf").exists():
                add("Quarterly review", f"{quarter} not produced")
        audits = sorted(p.name[:10] for p in (folder / "audits").glob("*-audit")
                        if re.fullmatch(r"\d{4}-\d{2}-\d{2}-audit", p.name)) if (folder / "audits").exists() else []
        if not audits:
            add("Full analysis", "never run")
        elif (today - dt.date.fromisoformat(audits[-1])).days > 90:
            add("Re-audit", f"last full analysis {audits[-1]}")
        if (folder / "tracker.csv").exists():
            log = tracker.read_csv(folder / "worklog.csv", tracker.WORKLOG_FIELDS)
            looked = [w["date"][:10] for w in log if w["summary"].lower().startswith("search console by hand")
                      and re.fullmatch(r"\d{4}-\d{2}-\d{2}", w["date"][:10])]
            if not looked or (today - dt.date.fromisoformat(max(looked))).days > 35:
                add("Search Console by hand", f"last logged {max(looked) if looked else 'never'}: manual actions, security issues, "
                    "linking sites, AI query groups (the screens with no API)")
        # Research is optional: it comes due only for a folder that has used it
        researched = sorted(d.name for d in (folder / "research").glob("*") if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d.name)) \
            if (folder / "research").exists() else []
        if researched and (today - dt.date.fromisoformat(researched[-1])).days > 30:
            add("Research", f"last run {researched[-1]}: refresh what to build next (search-research)")
        plan = tracker.summarize(folder) if (folder / "tracker.csv").exists() else None
        if plan:
            if plan["overdue"]:
                add("Overdue actions", ", ".join(r["id"] for r in plan["overdue"][:8]))
            slow = [r for r in plan["waiting_client"] if (r["waiting_days"] or 0) > 14]
            if slow:
                add("Client asks waiting over 14 days", ", ".join(f"{r['id']} ({r['waiting_days']}d)" for r in slow))
        alerts = folder / "monitoring" / "alerts.md"
        if alerts.exists() and "\n## " in alerts.read_text(encoding="utf-8"):
            add("Open alerts", str(alerts))
    emit(rows, args.json, lambda rs: "\n".join(["| Client | Due | Detail |", "|---|---|---|"]
                                                + [f"| {r['client']} | {r['item']} | {r['detail']} |" for r in rs])
         if rs else "Nothing is due.")


# ---------------------------------------------------------------- schedule

def cmd_schedule(args) -> None:
    uv = shutil.which("uv") or str(HOME / ".local" / "bin" / "uv")
    # The schedule runs a small launcher kept with the kit's config, not this file: the launcher
    # finds the kit's current monitor.py on every run, so a plugin update or a reinstall (both
    # can move this file) never leaves the schedule pointing at a folder that no longer exists.
    argv = [uv, "run", "--quiet", str(JOB), str(Path(__file__).resolve()), "run", "--all"]
    writes = args.action == "install" and not args.dry_run
    if writes:
        JOB.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(HERE / "job.py", JOB)
    if sys.platform != "darwin":
        if args.action != "install":
            emit({"platform": sys.platform, "how": "the schedule is a crontab line: `crontab -l` shows it, `crontab -e` removes it"}, True)
            return
        line = f"0 {args.hour} * * {args.weekday} {' '.join(argv)} >> ~/.local/state/seo-aeo-geo-kit-monitor.log 2>&1"
        emit({"platform": sys.platform, "crontab_line": line, "how": "mkdir -p ~/.local/state, then crontab -e and paste the line",
              "launcher": str(JOB) if writes else f"{JOB} (written without --dry-run)"}, True)
        return
    plist = {"Label": LABEL, "ProgramArguments": argv,
             "StartCalendarInterval": {"Weekday": args.weekday, "Hour": args.hour, "Minute": 0},
             "StandardOutPath": str(LOGS / "monitor.log"), "StandardErrorPath": str(LOGS / "monitor.log"),
             "EnvironmentVariables": {"PATH": f"{Path(uv).parent}:/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin"},
             "RunAtLoad": False}
    domain = f"gui/{os.getuid()}"
    if args.action == "status":
        loaded = subprocess.run(["launchctl", "print", f"{domain}/{LABEL}"], capture_output=True).returncode == 0
        emit({"plist": str(PLIST), "installed": PLIST.exists(), "loaded": loaded, "log": str(LOGS / "monitor.log")}, True)
    elif args.action == "remove":
        if args.dry_run:                                   # say what would go, and touch nothing
            emit({"would_remove": [str(PLIST), str(JOB)], "installed": PLIST.exists()}, True)
            return
        subprocess.run(["launchctl", "bootout", f"{domain}/{LABEL}"], capture_output=True)
        PLIST.unlink(missing_ok=True)
        JOB.unlink(missing_ok=True)
        emit({"removed": str(PLIST)}, True)
    elif args.dry_run:
        print(plistlib.dumps(plist).decode())
    else:
        LOGS.mkdir(parents=True, exist_ok=True)
        PLIST.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["launchctl", "bootout", f"{domain}/{LABEL}"], capture_output=True)
        PLIST.write_bytes(plistlib.dumps(plist))
        r = subprocess.run(["launchctl", "bootstrap", domain, str(PLIST)], capture_output=True, text=True)
        emit({"installed": str(PLIST), "loaded": r.returncode == 0, "detail": r.stderr.strip() or None,
              "runs": f"weekday {args.weekday} at {args.hour:02d}:00", "log": str(LOGS / "monitor.log")}, True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("enable"); p.add_argument("folder")
    p.add_argument("--panel-max", type=float, help="most one panel run may cost, in dollars (default 1.50)")
    p.add_argument("--engines", help="panel engines for this client, comma separated (default: the panel's own default)")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--no-panel", action="store_true", help="weekly checks only")
    g.add_argument("--panel", action="store_true", help="turn the monthly panel back on for a client enabled with --no-panel")
    p.add_argument("--alert-drop", type=float, help="alert when clicks fall by this many per cent (default 25)")
    p.add_argument("--min-clicks", type=int, help="ignore drops from fewer clicks than this (default 50)")
    p = sub.add_parser("disable"); p.add_argument("folder")
    p = sub.add_parser("list"); p.add_argument("--json", action="store_true")
    p = sub.add_parser("run"); g = p.add_mutually_exclusive_group(); g.add_argument("--folder"); g.add_argument("--all", action="store_true")
    p.add_argument("--weekly", action="store_true"); p.add_argument("--panel", action="store_true", help="run the panel now, even if not due")
    p.add_argument("--quiet", action="store_true", help="no desktop notification"); p.add_argument("--json", action="store_true")
    p = sub.add_parser("due"); p.add_argument("--json", action="store_true")
    p.add_argument("--folder", help="only this client's list (for the start of a session in its folder)")
    p = sub.add_parser("schedule"); p.add_argument("action", choices=["install", "remove", "status"])
    p.add_argument("--dry-run", action="store_true"); p.add_argument("--weekday", type=int, default=1); p.add_argument("--hour", type=int, default=7)
    args = ap.parse_args()
    {"enable": cmd_enable, "disable": cmd_disable, "list": cmd_list, "run": cmd_run, "due": cmd_due,
     "schedule": cmd_schedule}[args.cmd](args)


if __name__ == "__main__":
    main()
