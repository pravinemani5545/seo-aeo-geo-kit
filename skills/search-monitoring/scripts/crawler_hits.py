# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Count AI crawler and AI assistant requests in a site's server logs.

Usage (standard library only):
  uv run --quiet crawler_hits.py <log file> [<log file> ...] --folder <client folder>
                                           [--since YYYY-MM-DD] [--until YYYY-MM-DD] [--json]

Reads access logs in the combined or common format (nginx, Apache, most hosts) and JSON-lines logs
(Vercel log drains, Cloudflare Logpush, most log shippers). Files may be gzipped; "-" reads stdin.

Writes <folder>/monitoring/ai-crawlers.json (daily counts, merged with earlier runs: a day that is
parsed again keeps its larger count per bot, so the same log can be fed twice and a log that covers
only part of a day can't lower an earlier count) and a dated ai-crawlers.md report.
Monthly reports pick the JSON up on their own.

Each bot is grouped by what it does:
  user      fetches a page because a person asked an assistant something (the clearest sign of real use)
  search    builds the index an AI search product answers from
  training  collects pages that may train models
  classic   the search engines' own crawlers (their index also feeds AI Overviews, AI Mode and Copilot)
A user agent can be faked and this does not check IP ranges, so treat small counts with care.
Google-Extended and Applebot-Extended never appear in logs: they are robots.txt tokens, not crawlers.
"""

from __future__ import annotations

import argparse
import collections
import datetime as dt
import gzip
import json
import re
import sys
from pathlib import Path

# (token in the user agent, operator, purpose). Order matters: the first match wins.
# Names come from each operator's own documentation (links in SKILL.md).
BOTS = [
    ("ChatGPT-User", "OpenAI", "user"), ("OAI-SearchBot", "OpenAI", "search"), ("OAI-AdsBot", "OpenAI", "other"),
    ("GPTBot", "OpenAI", "training"),
    ("Claude-SearchBot", "Anthropic", "search"), ("Claude-User", "Anthropic", "user"), ("Claude-Agent", "Anthropic", "user"),
    ("ClaudeBot", "Anthropic", "training"),
    ("Perplexity-User", "Perplexity", "user"), ("PerplexityBot", "Perplexity", "search"),
    ("Google-Agent", "Google", "user"), ("Google-CloudVertexBot", "Google", "other"), ("GoogleOther", "Google", "other"),
    ("Googlebot", "Google", "classic"),
    ("bingbot", "Microsoft", "classic"), ("Applebot", "Apple", "classic"),
    ("meta-externalfetcher", "Meta", "user"), ("meta-externalagent", "Meta", "training"),
    ("MistralAI-User", "Mistral", "user"), ("DuckAssistBot", "DuckDuckGo", "user"), ("CCBot", "Common Crawl", "training"),
]
PURPOSES = ["user", "search", "training", "classic", "other"]
PURPOSE_LABELS = {"user": "Fetched for a user's question", "search": "AI search index", "training": "Model training",
                  "classic": "Search engines", "other": "Other"}
OTHER_BOT = re.compile(r"([A-Za-z][\w.-]*(?:bot|crawler|spider)[\w-]*)", re.I)
COMBINED = re.compile(r'^(\S+) \S+ \S+ \[([^\]]+)\] "(?:(\S+) (\S+)[^"]*|[^"]*)" (\d{3}) \S+(?: "[^"]*" "([^"]*)")?')
UA_KEYS = {"useragent", "httpuseragent", "clientrequestuseragent", "requestuseragent", "ua", "agent"}
PATH_KEYS = {"path", "url", "uri", "requesturi", "clientrequesturi", "requestpath", "requesturl"}
STATUS_KEYS = {"status", "statuscode", "edgeresponsestatus", "responsestatus", "responsecode"}
TIME_KEYS = {"timestamp", "time", "ts", "date", "datetime", "edgestarttimestamp", "starttime"}


def classify(user_agent: str) -> tuple[str, str, str] | None:
    """(bot, operator, purpose) for a known crawler, else None."""
    low = user_agent.lower()
    for token, operator, purpose in BOTS:
        if token.lower() in low:
            return token, operator, purpose
    return None


def parse_time(value) -> dt.date | None:
    """A date from an ISO string, a combined-log timestamp, or an epoch in seconds, ms, µs or ns."""
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)) or (isinstance(value, str) and re.fullmatch(r"\d{9,19}(\.\d+)?", value)):
        number = float(value)
        for scale in (1, 1e3, 1e6, 1e9):
            if number / scale < 4e9:  # before the year 2096 when read as seconds
                return dt.datetime.fromtimestamp(number / scale, dt.timezone.utc).date()
        return None
    text = str(value).strip()
    for fmt in ("%d/%b/%Y:%H:%M:%S %z", "%d/%b/%Y:%H:%M:%S"):
        try:
            return dt.datetime.strptime(text, fmt).date()
        except ValueError:
            pass
    try:
        return dt.datetime.fromisoformat(text.replace("Z", "+00:00")).date()
    except ValueError:
        m = re.match(r"(\d{4})-(\d{2})-(\d{2})", text)
        return dt.date(int(m[1]), int(m[2]), int(m[3])) if m else None


def _lookup(obj: dict, keys: set[str]):
    """The first value whose key matches, looking one level into nested objects (Vercel puts requests under `proxy`)."""
    for scope in [obj] + [v for v in obj.values() if isinstance(v, dict)]:
        for key, value in scope.items():
            if re.sub(r"[^a-z]", "", key.lower()) in keys and value not in (None, "", []):
                return value[0] if isinstance(value, list) else value
    return None


def parse_line(line: str) -> dict | None:
    """{ua, path, status, day} for one log line, or None when it isn't a request we can read."""
    line = line.strip()
    if not line:
        return None
    if line.startswith("{"):
        try:
            obj = json.loads(line)
        except ValueError:
            return None
        ua = _lookup(obj, UA_KEYS)
        if not ua:
            return None
        status = _lookup(obj, STATUS_KEYS)
        return {"ua": str(ua), "path": str(_lookup(obj, PATH_KEYS) or ""), "day": parse_time(_lookup(obj, TIME_KEYS)),
                "status": int(status) if str(status or "").isdigit() else 0}
    m = COMBINED.match(line)
    if not m or not m.group(6):
        return None
    return {"ua": m.group(6), "path": m.group(4) or "", "status": int(m.group(5)), "day": parse_time(m.group(2))}


def clean_path(path: str) -> str:
    path = re.sub(r"^https?://[^/]+", "", path).split("?")[0] or "/"
    return path[:200]


def read_logs(files: list[str], since: dt.date | None, until: dt.date | None) -> dict:
    by_day: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    status: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    pages: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    others, lines, read = collections.Counter(), 0, 0
    for name in files:
        opener = (lambda: sys.stdin) if name == "-" else (
            (lambda: gzip.open(name, "rt", encoding="utf-8", errors="replace")) if name.endswith(".gz")
            else (lambda: open(name, encoding="utf-8", errors="replace")))
        with opener() as handle:
            for line in handle:
                lines += 1
                hit = parse_line(line)
                if not hit:
                    continue
                read += 1
                if hit["day"] and ((since and hit["day"] < since) or (until and hit["day"] > until)):
                    continue
                known = classify(hit["ua"])
                if not known:
                    m = OTHER_BOT.search(hit["ua"])
                    if m:
                        others[m.group(1)] += 1
                    continue
                bot, _, purpose = known
                by_day[str(hit["day"]) if hit["day"] else "unknown"][bot] += 1
                status[bot][f"{hit['status'] // 100}xx" if hit["status"] else "unknown"] += 1
                pages[purpose][clean_path(hit["path"])] += 1
    return {"lines": lines, "requests": read, "by_day": {d: dict(c) for d, c in by_day.items()},
            "status": {b: dict(c) for b, c in status.items()},
            "top_pages": {p: c.most_common(15) for p, c in pages.items()}, "other_bots": others.most_common(15)}


def merge(folder: Path, parsed: dict, files: list[str]) -> dict:
    """Fold the parsed days into monitoring/ai-crawlers.json. A day seen again keeps its larger count per bot."""
    path = folder / "monitoring" / "ai-crawlers.json"
    old = {}
    if path.exists():
        try:
            old = json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            old = {}
    # A day seen again keeps the larger count for each bot: the same log fed twice changes nothing, and a
    # log that covers only part of a day (at a rotation boundary) can't shrink a fuller earlier count.
    by_day = {day: dict(bots) for day, bots in (old.get("by_day") or {}).items()}
    for day, bots in parsed["by_day"].items():
        merged = by_day.setdefault(day, {})
        for bot, hits in bots.items():
            merged[bot] = max(merged.get(bot, 0), hits)
    totals: collections.Counter = collections.Counter()
    for bots in by_day.values():
        totals.update(bots)
    info = {token: (operator, purpose) for token, operator, purpose in BOTS}
    days = sorted(d for d in by_day if d != "unknown")
    data = {
        "generated": str(dt.date.today()), "from": days[0] if days else None, "to": days[-1] if days else None,
        "bots": {b: {"operator": info[b][0], "purpose": info[b][1], "hits": n} for b, n in totals.most_common() if b in info},
        "by_day": dict(sorted(by_day.items())),
        "top_pages": parsed["top_pages"],
        "last_parse": {"files": [Path(f).name for f in files], "lines": parsed["lines"], "requests": parsed["requests"],
                       "status": parsed["status"], "other_bots": parsed["other_bots"],
                       "days": sorted(d for d in parsed["by_day"] if d != "unknown"),
                       "undated": "unknown" in parsed["by_day"]},
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    return data


def render(data: dict) -> str:
    last = data["last_parse"]
    parsed_days = set(last["days"]) | ({"unknown"} if last.get("undated") else set())   # this parse only, never an earlier run's
    hits: collections.Counter = collections.Counter()
    for day in parsed_days:
        hits.update(data["by_day"].get(day, {}))
    by_purpose: collections.Counter = collections.Counter()
    for bot, n in hits.items():
        by_purpose[data["bots"][bot]["purpose"]] += n
    span = f"{last['days'][0]} to {last['days'][-1]}" if last["days"] else "no dated requests"
    out = [f"# AI crawler hits, {data['generated']}", "",
           f"{last['lines']:,} log lines read from {', '.join(last['files'])}; {last['requests']:,} were requests with a user agent ({span}).", "",
           "## By purpose", "", "| Purpose | Requests |", "|---|---|"]
    out += [f"| {PURPOSE_LABELS[p]} | {by_purpose.get(p, 0):,} |" for p in PURPOSES]
    out += ["", "## By bot", "", "| Bot | Operator | Purpose | Requests | Errors (4xx, 5xx) |", "|---|---|---|---|---|"]
    blocked = []
    for bot, n in hits.most_common():
        st = last["status"].get(bot, {})
        errors = st.get("4xx", 0) + st.get("5xx", 0)
        share = errors / n if n else 0
        out.append(f"| {bot} | {data['bots'][bot]['operator']} | {data['bots'][bot]['purpose']} | {n:,} | {errors:,} ({share:.0%}) |")
        if n >= 10 and share >= 0.2:
            blocked.append(f"{bot}: {share:.0%} of its {n:,} requests got an error")
    if not hits:
        out.append("| (no known AI or search crawlers in these logs) | | | | |")
    if blocked:
        out += ["", "## Possibly blocked", ""] + [f"- {b}. Check robots.txt, the CDN or firewall, and the host." for b in blocked]
    for purpose in ("user", "search"):
        top = data["top_pages"].get(purpose) or []
        if top:
            title = {"user": "fetched for a user's question", "search": "AI search index"}[purpose]
            out += ["", f"## Top pages: {title}", ""] + [f"- {page}: {n:,}" for page, n in top[:10]]
    if last["other_bots"]:
        out += ["", "## Other bots seen (not classified)", "", ", ".join(f"{name} {n:,}" for name, n in last["other_bots"])]
    out += ["", "User agents can be faked and IP ranges are not checked here. Counts cover only the log files given."]
    return "\n".join(out) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("logs", nargs="+", help="access log files (plain or .gz), or - for stdin")
    ap.add_argument("--folder", required=True, help="the client folder (results go to its monitoring/ folder)")
    ap.add_argument("--since", type=dt.date.fromisoformat, metavar="YYYY-MM-DD")
    ap.add_argument("--until", type=dt.date.fromisoformat, metavar="YYYY-MM-DD")
    ap.add_argument("--json", action="store_true", help="print the stored JSON instead of the report")
    args = ap.parse_args()
    folder = Path(args.folder).expanduser()
    if not folder.is_dir():
        sys.exit(f"Not a folder: {folder}")
    missing = [f for f in args.logs if f != "-" and not Path(f).exists()]
    if missing:
        sys.exit(f"Log file not found: {', '.join(missing)}")
    parsed = read_logs(args.logs, args.since, args.until)
    if not parsed["requests"]:
        sys.exit(f"None of the {parsed['lines']:,} lines looked like a request with a user agent. "
                 "Supported: combined or common access logs, and JSON lines with a user agent field.")
    data = merge(folder, parsed, args.logs)
    report = render(data)
    (folder / "monitoring" / f"{dt.date.today()}-ai-crawlers.md").write_text(report, encoding="utf-8")
    print(json.dumps(data, indent=1) if args.json else report)


if __name__ == "__main__":
    main()
