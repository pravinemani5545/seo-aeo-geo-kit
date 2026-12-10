# /// script
# requires-python = ">=3.10"
# dependencies = ["requests", "google-auth"]
# ///
"""Set and check a client's targets (targets.csv) against the metric catalog.

Usage (run with: uv run --quiet targets.py ...):
  targets.py init   <folder> [--month YYYY-MM] [--metrics a,b,c] [--due YYYY-MM-DD] [--links] [--force] [--json]
  targets.py set    <folder> <metric> [--target N] [--stretch N] [--due YYYY-MM-DD] [--owner TEXT] [--notes TEXT]
  targets.py status <folder> [--month YYYY-MM] [--json]

init measures each metric for the baseline month (default: the last full month) and writes targets.csv
with the baselines filled and target/stretch empty, for Claude to propose and the client to confirm.
Rates are fractions (0.25 = 25%). Nothing here spends money unless --links is given (about $0.02).
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import requests  # noqa: E402

from metrics_lib import (DEFAULT_KPIS, GA4_METRICS, LABELS, PANEL_PREFIXES, RATES, TARGET_FIELDS, _num, collect, fmt,  # noqa: E402
                         label, manual_values, panel_days, panel_metrics, panel_summary, plain_number, read_targets, sd,
                         session, target_status)
from common import GA_SCOPE, GSC_SCOPE, emit, google_session  # noqa: E402  (path set up by metrics_lib)


def write(folder: Path, rows: list[dict]) -> Path:
    path = folder / "targets.csv"
    if path.exists():
        backup = path.with_name(f"targets.csv.bak-{dt.date.today()}")
        if not backup.exists():
            backup.write_bytes(path.read_bytes())
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=TARGET_FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return path


def cmd_init(args) -> None:
    folder = Path(args.folder).expanduser()
    if (folder / "targets.csv").exists() and not args.force:
        sys.exit(f"{folder / 'targets.csv'} exists; use `set` to change it, or --force to start over (a backup is kept)")
    month = args.month or sd.last_full_month()
    metrics = args.metrics.split(",") if args.metrics else DEFAULT_KPIS
    unknown = [m for m in metrics if m not in LABELS and not m.startswith("manual:")]
    if unknown:
        sys.exit(f"Unknown metrics: {', '.join(unknown)} (see references/metrics.md)")
    site = sd.site_properties(folder, args.domain)
    values = collect(folder, site, session(), *sd.month_range(month), links=args.links, period=month, months=[month])
    panel_note = f"panel run {values['panel_day']}" if values.get("panel_day") else ""
    if not values.get("panel_day") and panel_days(folder):
        # The first panel usually runs after the baseline month ends: it is the AI baseline.
        day = panel_days(folder)[-1]
        values.update(panel_metrics(panel_summary(folder, day)))
        panel_note = f"panel run {day} (first run after the baseline month)"
    due = args.due or str(sd.month_range(month)[1] + dt.timedelta(days=90))
    if not args.metrics and (values.get("organic_revenue") or 0) > 0:
        metrics = ["organic_revenue"] + metrics            # a store: money is the first KPI
    cov = values.get("ga4_coverage") or {}
    ga4_note = (f"partial baseline: GA4 data from {cov['first']} ({cov['days']} of {cov['period_days']} days); "
                f"reset once a full month exists") if values.get("ga4_partial") else ""
    rows = []
    for m in metrics:
        v = values.get(m)
        note = panel_note if m.startswith(PANEL_PREFIXES) else (ga4_note if m in GA4_METRICS else "")
        rows.append({"metric": m, "baseline": baseline_text(m, v),
                     "baseline_period": month, "target": "", "stretch": "", "due": due, "owner": "", "notes": note})
    path = write(folder, rows)
    emit({"targets": str(path), "baseline_month": month, "due": due,
          "baselines": {r["metric"]: fmt(r["metric"], values.get(r["metric"])) for r in rows},
          "notes": values["notes"], "next": "propose target and stretch per metric, confirm with the client, then `set`"},
         args.json)


def baseline_text(metric: str, value) -> str:
    """A measured value as it is stored in targets.csv: rates to four places, everything else in full."""
    if value is None:
        return ""
    return f"{value:.4f}" if metric in RATES else plain_number(value)


def measured_baseline(folder: Path, metric: str, month: str) -> tuple[float | None, str]:
    """A metric's value for the baseline month, or None with the reason it couldn't be measured.
    A number entered by hand is read from its file; nothing here may stop the target being saved."""
    if metric.startswith("manual:"):
        return manual_values(folder, month, [month]).get(metric), f"no {metric[7:]} entered for {month} in metrics-manual.csv"
    try:
        site = sd.site_properties(folder, None)
        s = google_session([GSC_SCOPE, GA_SCOPE])
        if s is None:
            return None, "the Google service account isn't configured"
        return collect(folder, site, s, *sd.month_range(month), period=month, months=[month]).get(metric), f"no reading for {month}"
    except (ValueError, RuntimeError, requests.RequestException) as exc:
        return None, f"{type(exc).__name__}: {exc}"


def cmd_set(args) -> None:
    folder = Path(args.folder).expanduser()
    rows = read_targets(folder)
    row = next((r for r in rows if r["metric"] == args.metric), None)
    note = None
    if row is None:
        if args.metric not in LABELS and not args.metric.startswith("manual:"):
            sys.exit(f"Unknown metric {args.metric!r} (see references/metrics.md)")
        # a metric added later gets the same baseline month and due date as the rest, measured now
        month = args.baseline_period or (rows[0]["baseline_period"] if rows else sd.last_full_month())
        row = {k: "" for k in TARGET_FIELDS}
        row.update({"metric": args.metric, "baseline_period": month, "due": rows[0]["due"] if rows else ""})
        if args.baseline is None:
            value, why = measured_baseline(folder, args.metric, month)
            if value is not None:
                row["baseline"] = baseline_text(args.metric, value)
            else:
                note = f"No baseline measured ({why}). Set one with --baseline N, or the status will read \"No baseline\"."
        rows.append(row)
    for key in ("target", "stretch", "due", "owner", "notes", "baseline", "baseline_period"):
        value = getattr(args, key, None)
        if value is None:
            continue
        if key in ("target", "stretch", "baseline") and str(value).strip():
            number = _num(value)                           # accepts 1,200 and 5%; a rate is stored as a fraction
            if number is None:
                sys.exit(f"--{key} must be a number (for a rate, 0.35 or 35%): got {value!r}")
            value = plain_number(number)
        if key == "due" and str(value).strip():
            try:
                dt.date.fromisoformat(str(value))
            except ValueError:
                sys.exit(f"--due must be a date as YYYY-MM-DD: got {value!r}")
        row[key] = value
    write(folder, rows)
    emit({**row, "note": note} if note else row, True)


def cmd_status(args) -> None:
    folder = Path(args.folder).expanduser()
    rows = read_targets(folder)
    if not rows:
        sys.exit("No targets.csv: run `init` first")
    month = args.month or sd.last_full_month()
    start, end = sd.month_range(month)
    values = collect(folder, sd.site_properties(folder, args.domain), session(), start, end, period=month, months=[month])
    out = []
    for r in rows:
        actual = values.get(r["metric"])
        out.append({"metric": r["metric"], "label": label(r["metric"]),
                    "baseline": r["baseline"], "actual": actual, "target": r["target"], "due": r["due"],
                    "status": target_status(r["metric"], actual, r, end)})

    def render(items):
        lines = [f"Targets, {month}", "", "| Metric | Baseline | Actual | Target | Due | Status |", "|---|---|---|---|---|---|"]
        for i in items:
            b, t = _num(i["baseline"]), _num(i["target"])
            lines.append(f"| {i['label']} | {fmt(i['metric'], b)} | {fmt(i['metric'], i['actual'])} | "
                         f"{fmt(i['metric'], t) if t is not None else 'not set'} | {i['due']} | {i['status']} |")
        return "\n".join(lines)

    emit(out, args.json, render)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init"); p.add_argument("folder"); p.add_argument("--month"); p.add_argument("--metrics")
    p.add_argument("--due"); p.add_argument("--links", action="store_true"); p.add_argument("--force", action="store_true")
    p.add_argument("--domain"); p.add_argument("--json", action="store_true")
    p = sub.add_parser("set"); p.add_argument("folder"); p.add_argument("metric")
    for k in ("target", "stretch", "due", "owner", "notes", "baseline", "baseline_period"):
        p.add_argument(f"--{k.replace('_', '-')}", dest=k)
    p = sub.add_parser("status"); p.add_argument("folder"); p.add_argument("--month"); p.add_argument("--domain")
    p.add_argument("--json", action="store_true")
    args = ap.parse_args()
    {"init": cmd_init, "set": cmd_set, "status": cmd_status}[args.cmd](args)


if __name__ == "__main__":
    main()
