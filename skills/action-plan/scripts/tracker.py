# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Track an audit's action plan: which rows are open, done or waiting, and what was done when.

Usage (run with: uv run --quiet tracker.py ...):
  tracker.py import <folder>/audits/<date>-audit/ACTION-PLAN.md [--folder F] [--audit DATE]
  tracker.py list    [--folder F] [--status open,in-progress] [--owner TEXT] [--priority high] [--all] [--json]
  tracker.py next    [--folder F] [--owner TEXT] [--n 5] [--json]
  tracker.py set     <id> <status> [--folder F] [--note TEXT] [--proof TEXT] [--by NAME]
  tracker.py log     <id> "<summary>" --type TYPE [--folder F] [--urls U,U] [--proof TEXT] [--by NAME]
  tracker.py add     "<action>" [--folder F] [--priority medium] [--owner TEXT] [--due DATE] [--evidence TEXT] [--note TEXT]
  tracker.py summary [--folder F] [--month YYYY-MM] [--json]

Files in the client folder (the folder that holds prompts.csv and audits/):
  tracker.csv  one row per action: the live status. The audit's ACTION-PLAN.md stays a snapshot.
  worklog.csv  one row per thing done: what the monthly report lists as work completed.
An <id> is the plan's row number (5, L1) in the current audit, or <audit>:<id> for an older one.
--folder defaults to the current directory.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "seo-client-setup" / "scripts"))

from common import emit, today  # noqa: E402

TRACKER_FIELDS = ["id", "audit", "priority", "action", "owner", "due", "status", "status_date", "evidence", "notes"]
WORKLOG_FIELDS = ["date", "id", "type", "summary", "urls", "by", "proof"]
STATUSES = ["open", "in-progress", "waiting-client", "blocked", "done", "verified", "wont-do", "superseded"]
ACTIVE = {"open", "in-progress", "waiting-client", "blocked"}
TYPES = ["code", "content", "schema", "technical", "outreach", "listing", "tracking", "indexing",
         "account", "decision", "status", "report", "monitoring"]
PRIORITY_RANK = {"critical": 0, "high": 1, "medium": 2, "low": 3, "leave-alone": 9}
DUE_DAYS = {"critical": 7, "high": 14, "medium": 30}


# ---------------------------------------------------------------- files

def read_csv(path: Path, fields: list[str]) -> list[dict]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8-sig") as f:   # -sig: a file saved from Excel starts with a byte-order mark
        return [{k: (row.get(k) or "") for k in fields} for row in csv.DictReader(f)]


def write_csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    """Atomic write, with one dated backup per day of the previous version."""
    if path.exists():
        backup = path.with_name(f"{path.name}.bak-{today()}")
        if not backup.exists():
            shutil.copy2(path, backup)
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(buf.getvalue())
    os.replace(tmp, path)


def append_worklog(folder: Path, entry: dict) -> None:
    path = folder / "worklog.csv"
    rows = read_csv(path, WORKLOG_FIELDS)
    rows.append({k: entry.get(k, "") for k in WORKLOG_FIELDS})
    write_csv(path, WORKLOG_FIELDS, rows)


# ---------------------------------------------------------------- parsing ACTION-PLAN.md

def _priority(heading: str) -> str | None:
    h = heading.lower().strip()
    first = re.match(r"(critical|high|medium|low)(?![\w-])", h)     # the whole first word: not "High-level" or "Lower"
    if first:
        return first.group(1)
    return "leave-alone" if re.match(r"leave alone(?![\w-])", h) else None


def _cells(line: str) -> list[str]:
    inner = line.strip().strip("|")
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", inner)]


def parse_plan(text: str) -> list[dict]:
    """Rows from every priority section: tables read by their headers, bullet lists as rows."""
    rows, priority, header, bullets = [], None, None, 0
    for line in text.splitlines():
        if line.startswith("## "):
            priority, header, bullets = _priority(line[3:].strip()), None, 0
            continue
        if not priority:
            continue
        stripped = line.strip()
        if stripped.startswith("|"):
            cells = _cells(stripped)
            if header is None:
                header = [c.lower() for c in cells]
            elif not all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
                row = dict(zip(header, cells))
                rows.append({"plan_id": row.get("#") or row.get("id") or "", "priority": priority,
                             "action": row.get("action", ""), "owner": row.get("owner", ""),
                             "due": row.get("due", ""), "evidence": row.get("evidence", "")})
        elif stripped.startswith(("- ", "* ")):
            bullets += 1
            prefix = "X" if priority == "leave-alone" else priority[0].upper()
            rows.append({"plan_id": f"{prefix}{bullets}", "priority": priority, "action": stripped[2:].strip(),
                         "owner": "", "due": "", "evidence": ""})
    return rows


# ---------------------------------------------------------------- helpers

def current_audit(rows: list[dict]) -> str:
    return max((r["audit"] for r in rows), default="")


def find_row(rows: list[dict], ident: str) -> dict:
    audit, _, plan_id = ident.rpartition(":")
    audit = audit or current_audit(rows)
    for r in rows:
        if r["audit"] == audit and r["id"].lower() == plan_id.lower():
            return r
    sys.exit(f"No row {plan_id!r} in the {audit or '(empty)'} plan")


def folder_arg(value: str | None) -> Path:
    folder = Path(value).expanduser() if value else Path.cwd()
    if not folder.is_dir():
        sys.exit(f"Not a folder: {folder}")
    return folder


def age_days(date_text: str) -> int | None:
    try:
        return (dt.date.today() - dt.date.fromisoformat(date_text[:10])).days
    except ValueError:
        return None


def table(rows: list[dict], cols: list[str]) -> str:
    if not rows:
        return "(none)"
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in rows:
        out.append("| " + " | ".join(str(r.get(c, "")).replace("|", "/")[:140] for c in cols) + " |")
    return "\n".join(out)


# ---------------------------------------------------------------- commands

def cmd_import(args) -> None:
    plan = Path(args.plan).expanduser().resolve()
    if not plan.exists():
        sys.exit(f"Not found: {plan}")
    m = re.search(r"(\d{4}-\d{2}-\d{2})", args.audit or plan.parent.name)
    if not m:
        sys.exit("Can't tell the audit date: pass --audit YYYY-MM-DD")
    audit = m.group(1)
    if not args.folder and plan.parent.parent.name != "audits":
        sys.exit("Pass --folder: the plan isn't under <folder>/audits/<date>-audit/, so the client folder can't be worked out")
    folder = Path(args.folder).expanduser() if args.folder else plan.parents[2]
    path = folder / "tracker.csv"
    rows = read_csv(path, TRACKER_FIELDS)
    parsed = parse_plan(plan.read_text(encoding="utf-8"))
    if not parsed:
        sys.exit("No actions found: expected '## Critical', '## High', '## Medium', '## Low' sections")

    existing = {(r["audit"], r["id"]): r for r in rows}
    added = updated = superseded = 0
    for p in parsed:
        due = p["due"] if re.fullmatch(r"\d{4}-\d{2}-\d{2}", p["due"] or "") else ""   # "14 days" or "Week 2" is not a date
        if not due and p["priority"] in DUE_DAYS:
            due = str(dt.date.fromisoformat(audit) + dt.timedelta(days=DUE_DAYS[p["priority"]]))
        key = (audit, p["plan_id"])
        if key in existing:  # re-import of the same audit: refresh text, keep status
            existing[key].update({"action": p["action"], "owner": p["owner"], "evidence": p["evidence"]})
            updated += 1
            continue
        rows.append({"id": p["plan_id"], "audit": audit, "priority": p["priority"], "action": p["action"],
                     "owner": p["owner"], "due": due,
                     "status": "wont-do" if p["priority"] == "leave-alone" else "open",
                     "status_date": today(), "evidence": p["evidence"], "notes": ""})
        added += 1
    planned = {r["audit"] for r in rows if not re.fullmatch(r"A\d+", r["id"])}        # the audits that came from a plan
    for r in rows:  # a row added by hand before any plan existed belongs to this plan now, whatever date it was stamped with
        if re.fullmatch(r"A\d+", r["id"]) and r["audit"] not in planned:
            r["audit"] = audit
    for r in rows:  # the new plan carries forward whatever is still open from older ones
        if r["audit"] < audit and r["status"] in ACTIVE:
            r.update({"status": "superseded", "status_date": today(),
                      "notes": (r["notes"] + f" Superseded by the {audit} plan.").strip()})
            superseded += 1
    write_csv(path, TRACKER_FIELDS, rows)
    append_worklog(folder, {"date": today(), "id": f"{audit}:*", "type": "status",
                            "summary": f"Imported the {audit} action plan: {added} new rows, {superseded} older rows superseded",
                            "by": args.by})
    emit({"tracker": str(path), "audit": audit, "added": added, "updated": updated, "superseded": superseded,
          "by_priority": {k: sum(p["priority"] == k for p in parsed) for k in PRIORITY_RANK}}, args.json)


def add_row(folder: Path, action: str, priority: str = "medium", owner: str = "", due: str = "", evidence: str = "",
            notes: str = "", by: str = "") -> dict:
    """A row added between audits: from an alert, from research, or because the client asked. It joins the
    current plan with an id of its own (A1, A2, ...), so the next audit's import carries it forward like any other."""
    if priority not in DUE_DAYS and priority != "low":
        sys.exit("--priority must be critical, high, medium or low")
    if due and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", due):
        sys.exit("--due must be a date, YYYY-MM-DD")
    path = folder / "tracker.csv"
    rows = read_csv(path, TRACKER_FIELDS)
    audit = current_audit(rows) or today()
    taken = [int(r["id"][1:]) for r in rows if r["audit"] == audit and re.fullmatch(r"A\d+", r["id"])]
    if not due and priority in DUE_DAYS:
        due = str(dt.date.today() + dt.timedelta(days=DUE_DAYS[priority]))
    row = {"id": f"A{max(taken, default=0) + 1}", "audit": audit, "priority": priority, "action": action.strip(), "owner": owner,
           "due": due, "status": "open", "status_date": today(), "evidence": evidence, "notes": notes}
    rows.append(row)
    write_csv(path, TRACKER_FIELDS, rows)
    append_worklog(folder, {"date": today(), "id": f"{audit}:{row['id']}", "type": "status",
                            "summary": f"Added row {row['id']}: {row['action'][:120]}", "by": by})
    return row


def cmd_add(args) -> None:
    emit(add_row(folder_arg(args.folder), args.action, args.priority, args.owner or "", args.due or "", args.evidence or "",
                 args.note or "", args.by), args.json)


def select(rows: list[dict], args) -> list[dict]:
    audit = current_audit(rows)
    out = [r for r in rows if args.all or r["audit"] == audit]
    if getattr(args, "status", None):
        wanted = set(args.status.split(","))
        out = [r for r in out if r["status"] in wanted]
    elif not args.all:
        out = [r for r in out if r["status"] not in ("superseded",)]
    if getattr(args, "owner", None):
        out = [r for r in out if args.owner.lower() in r["owner"].lower()]
    if getattr(args, "priority", None):
        out = [r for r in out if r["priority"] == args.priority]
    return sorted(out, key=lambda r: (PRIORITY_RANK.get(r["priority"], 5), r["due"] or "9999", r["id"]))


def cmd_list(args) -> None:
    folder = folder_arg(args.folder)
    rows = select(read_csv(folder / "tracker.csv", TRACKER_FIELDS), args)
    emit(rows, args.json, lambda rs: table(rs, ["id", "priority", "status", "due", "owner", "action"]))


def cmd_next(args) -> None:
    folder = folder_arg(args.folder)
    args.status, args.priority, args.all = "open,in-progress", None, False
    rows = [r for r in select(read_csv(folder / "tracker.csv", TRACKER_FIELDS), args) if r["priority"] != "leave-alone"]
    emit(rows[: args.n], args.json, lambda rs: table(rs, ["id", "priority", "status", "due", "owner", "action"]))


def cmd_set(args) -> None:
    folder = folder_arg(args.folder)
    if args.status not in STATUSES:
        sys.exit(f"Status must be one of: {', '.join(STATUSES)}")
    path = folder / "tracker.csv"
    rows = read_csv(path, TRACKER_FIELDS)
    row = find_row(rows, args.id)
    before = row["status"]
    row.update({"status": args.status, "status_date": today()})
    if args.note:
        row["notes"] = (row["notes"] + " " + args.note).strip()
    write_csv(path, TRACKER_FIELDS, rows)
    append_worklog(folder, {"date": today(), "id": f"{row['audit']}:{row['id']}", "type": "status",
                            "summary": f"{before} -> {args.status}" + (f": {args.note}" if args.note else ""),
                            "proof": args.proof or "", "by": args.by})
    emit({"id": row["id"], "audit": row["audit"], "from": before, "to": args.status}, args.json)


def cmd_log(args) -> None:
    folder = folder_arg(args.folder)
    if args.type not in TYPES:
        sys.exit(f"--type must be one of: {', '.join(TYPES)}")
    if args.date and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", args.date):
        sys.exit("--date must be a date, YYYY-MM-DD")
    rows = read_csv(folder / "tracker.csv", TRACKER_FIELDS)
    ident = args.id
    if args.id != "-":
        row = find_row(rows, args.id)
        ident = f"{row['audit']}:{row['id']}"
    append_worklog(folder, {"date": args.date or today(), "id": ident, "type": args.type, "summary": args.summary,
                            "urls": args.urls or "", "proof": args.proof or "", "by": args.by})
    emit({"logged": ident, "type": args.type}, args.json)


def summarize(folder: Path, month: str | None = None) -> dict:
    """Plan progress for reports: counts, what moved this month, what waits on the client, what's overdue."""
    rows = read_csv(folder / "tracker.csv", TRACKER_FIELDS)
    log = read_csv(folder / "worklog.csv", WORKLOG_FIELDS)
    audit = current_audit(rows)
    cur = [r for r in rows if r["audit"] == audit and r["priority"] != "leave-alone"]
    in_month = (lambda d: d.startswith(month)) if month else (lambda d: True)
    # When a row was finished: the first time the work log shows it set to done or verified. status_date
    # alone moves when a done row is verified later, which would put it in two months' reports.
    first_done: dict[str, str] = {}
    for w in sorted(log, key=lambda w: w["date"]):
        if w["type"] == "status" and re.search(r"-> (done|verified)\b", w["summary"]):
            first_done.setdefault(w["id"], w["date"])
    finished = []
    for r in rows:
        if r["status"] in ("done", "verified"):
            when = first_done.get(f"{r['audit']}:{r['id']}") or r["status_date"]
            if in_month(when):
                finished.append(dict(r, finished_date=when))
    work = [w for w in log if w["type"] != "status" and in_month(w["date"])]
    waiting = [dict(r, waiting_days=age_days(r["status_date"])) for r in cur if r["status"] == "waiting-client"]
    overdue = [r for r in cur if r["status"] in ACTIVE and r["due"] and r["due"] < today()]
    return {
        "audit": audit,
        "month": month,
        "counts": {s: sum(r["status"] == s for r in cur) for s in STATUSES if s != "superseded"},
        "total": len(cur),
        "finished": finished,
        "work": work,
        "waiting_client": waiting,
        "overdue": overdue,
        "next": [r for r in sorted(cur, key=lambda r: (PRIORITY_RANK.get(r["priority"], 5), r["due"] or "9999"))
                 if r["status"] in ("open", "in-progress")][:5],
    }


def cmd_summary(args) -> None:
    s = summarize(folder_arg(args.folder), args.month)

    def render(x: dict) -> str:
        done = x["counts"]["done"] + x["counts"]["verified"]
        lines = [f"Plan {x['audit']}: {done} of {x['total']} done ({x['counts']['verified']} verified live), "
                 f"{x['counts']['open'] + x['counts']['in-progress']} open, {x['counts']['waiting-client']} waiting on the client, "
                 f"{x['counts']['blocked']} blocked, {len(x['overdue'])} overdue."]
        lines += ["", f"Finished{' in ' + x['month'] if x['month'] else ''}:", table(x["finished"], ["id", "priority", "finished_date", "action"])]
        lines += ["", "Work logged:", table(x["work"], ["date", "id", "type", "summary"])]
        lines += ["", "Waiting on the client:", table(x["waiting_client"], ["id", "waiting_days", "owner", "action"])]
        lines += ["", "Overdue:", table(x["overdue"], ["id", "due", "owner", "action"])]
        return "\n".join(lines)

    emit(s, args.json, render)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common_args(p):
        p.add_argument("--folder")
        p.add_argument("--json", action="store_true")
        p.add_argument("--by", default=os.environ.get("USER", ""))

    p = sub.add_parser("import"); p.add_argument("plan"); p.add_argument("--audit"); common_args(p)
    p = sub.add_parser("list"); p.add_argument("--status"); p.add_argument("--owner"); p.add_argument("--priority")
    p.add_argument("--all", action="store_true"); common_args(p)
    p = sub.add_parser("next"); p.add_argument("--owner"); p.add_argument("--n", type=int, default=5); common_args(p)
    p = sub.add_parser("set"); p.add_argument("id"); p.add_argument("status"); p.add_argument("--note")
    p.add_argument("--proof"); common_args(p)
    p = sub.add_parser("log"); p.add_argument("id", help="row id, or - for work not tied to a row")
    p.add_argument("summary"); p.add_argument("--type", required=True); p.add_argument("--urls")
    p.add_argument("--proof"); p.add_argument("--date"); common_args(p)
    p = sub.add_parser("add", help="a new row between audits"); p.add_argument("action"); p.add_argument("--priority", default="medium")
    p.add_argument("--owner"); p.add_argument("--due"); p.add_argument("--evidence"); p.add_argument("--note"); common_args(p)
    p = sub.add_parser("summary"); p.add_argument("--month"); common_args(p)

    args = ap.parse_args()
    {"import": cmd_import, "list": cmd_list, "next": cmd_next, "set": cmd_set, "log": cmd_log, "add": cmd_add,
     "summary": cmd_summary}[args.cmd](args)


if __name__ == "__main__":
    main()
