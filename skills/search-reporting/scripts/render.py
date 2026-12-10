# /// script
# requires-python = ">=3.10"
# dependencies = ["markdown"]
# ///
"""Render a client report: report.md + data.json -> report.html (inline SVG charts) -> report.pdf.

Usage:
  uv run --quiet render.py <folder>/reports/<period> [--draft] [--paper Letter|A4] [--no-pdf]

The paper size defaults to `report_paper` in agency.json, else Letter.

Refuses while report.md still has <!-- WRITE --> markers, unless --draft. The PDF is printed by
headless Chrome (system Chrome, Chromium or Edge, or the Chromium claude-seo installs); set
CHROME_PATH to pick one. Also writes email.md, a cover email draft that is never sent.
"""

from __future__ import annotations

import argparse
import base64
import glob
import html
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "seo-client-setup" / "scripts"))

import markdown  # noqa: E402

from common import AGENCY, SEO_SCRIPTS  # noqa: E402

# Chart palette: categorical slots 1 and 2 of the dataviz reference palette (validated light mode).
SURFACE, INK, INK2, MUTED, GRID, AXIS = "#fcfcfb", "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7"
S1, S2 = "#2a78d6", "#eb6834"
FONT = 'system-ui, -apple-system, "Segoe UI", sans-serif'
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


# ---------------------------------------------------------------- chart helpers

def nice_ticks(top: float, count: int = 4) -> list[float]:
    if top <= 0:
        return [0, 1]
    raw = top / count
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)
    return [i * step for i in range(int(math.ceil(top / step)) + 1)]


def tick_label(v: float) -> str:
    if v >= 10000:
        return f"{v / 1000:.0f}K" if v % 1000 == 0 else f"{v / 1000:.1f}K"
    return f"{int(v):,}" if v == int(v) else f"{v:,.1f}"


def month_tick(m: str) -> str:
    return MONTHS[int(m[5:7]) - 1] + (f" {m[2:4]}" if m[5:7] == "01" else "")


def svg_open(w: int, h: int, label: str) -> str:
    return (f'<svg viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="{html.escape(label)}" '
            f'xmlns="http://www.w3.org/2000/svg" style="font-family:{FONT};background:{SURFACE}">')


def col_path(x: float, y: float, w: float, h: float, r: float, round_top: bool) -> str:
    """A column with rounded data-end (top) corners and a square baseline."""
    if h <= 0:
        return ""
    r = min(r, w / 2, h) if round_top else 0
    return (f"M{x:.1f},{y + h:.1f} V{y + r:.1f} Q{x:.1f},{y:.1f} {x + r:.1f},{y:.1f} H{x + w - r:.1f} "
            f"Q{x + w:.1f},{y:.1f} {x + w:.1f},{y + r:.1f} V{y + h:.1f} Z")


def legend(items: list[tuple[str, str]], x: float, y: float) -> str:
    out, cx = [], x
    for color, text in items:
        out.append(f'<rect x="{cx}" y="{y - 9}" width="10" height="10" rx="2" fill="{color}"/>'
                   f'<text x="{cx + 15}" y="{y}" font-size="11" fill="{INK2}">{html.escape(text)}</text>')
        cx += 22 + 6.4 * len(text)
    return "".join(out)


# ---------------------------------------------------------------- charts

def chart_clicks(data: dict) -> str:
    series = data.get("series") or []
    if not series:
        return ""
    w, h, left, right, top, bottom = 680, 280, 48, 16, 62, 24
    pw, ph = w - left - right, h - top - bottom
    ticks = nice_ticks(max(s["clicks"] for s in series) or 1)
    ymax = ticks[-1]
    band = pw / len(series)
    bw = min(24, band * 0.6)
    y = lambda v: top + ph - v / ymax * ph  # noqa: E731
    marks = {}
    for i, a in enumerate(data.get("annotations", []), 1):
        marks.setdefault(a["month"], []).append(str(i))
    out = [svg_open(w, h, "Clicks from Google search by month, non-brand and brand"),
           f'<text x="{left}" y="16" font-size="13" font-weight="600" fill="{INK}">Clicks from Google search, by month</text>',
           legend([(S1, "Non-brand"), (S2, "Brand")], left, 34)]
    if marks:
        out.append(f'<text x="{w - right}" y="34" font-size="10" fill="{MUTED}" text-anchor="end">Numbered markers: events listed below</text>')
    for t in ticks:
        out.append(f'<line x1="{left}" x2="{w - right}" y1="{y(t):.1f}" y2="{y(t):.1f}" stroke="{GRID if t else AXIS}" stroke-width="1"/>'
                   f'<text x="{left - 6}" y="{y(t) + 3.5:.1f}" font-size="10" fill="{MUTED}" text-anchor="end">{tick_label(t)}</text>')
    for i, s in enumerate(series):
        x = left + i * band + (band - bw) / 2
        nb, br = s["nonbrand_clicks"], s["brand_clicks"]
        h_nb, h_br = nb / ymax * ph, br / ymax * ph
        gap = 2 if h_nb > 0 and h_br > 0 else 0
        out.append(f'<g><title>{s["month"]}: {s["clicks"]:,} clicks ({nb:,} non-brand, {br:,} brand)</title>')
        out.append(f'<path d="{col_path(x, top + ph - h_nb, bw, h_nb, 4, h_br <= 0)}" fill="{S1}"/>')
        if h_br > 0:
            out.append(f'<path d="{col_path(x, top + ph - h_nb - h_br, bw, max(0.0, h_br - gap), 4, True)}" fill="{S2}"/>')
        out.append("</g>")
        out.append(f'<text x="{x + bw / 2:.1f}" y="{h - 6}" font-size="10" fill="{MUTED}" text-anchor="middle">{month_tick(s["month"])}</text>')
        for k, num in enumerate(marks.get(s["month"], [])):  # numbered markers in a lane above the plot
            cx = x + bw / 2 + (k - (len(marks[s["month"]]) - 1) / 2) * 16
            out.append(f'<circle cx="{cx:.1f}" cy="{top - 12}" r="6.5" fill="{SURFACE}" stroke="{MUTED}" stroke-width="1"/>'
                       f'<text x="{cx:.1f}" y="{top - 9}" font-size="8.5" fill="{INK2}" text-anchor="middle">{num}</text>')
    last = series[-1]
    lx = left + (len(series) - 1) * band + band / 2
    out.append(f'<text x="{lx:.1f}" y="{y(last["clicks"]) - 6:.1f}" font-size="11" font-weight="600" fill="{INK}" '
               f'text-anchor="middle">{last["clicks"]:,}</text>')
    out.append("</svg>")
    return "".join(out)


def chart_impressions(data: dict) -> str:
    series = data.get("series") or []
    if len(series) < 2:
        return ""
    w, h, left, right, top, bottom = 680, 210, 48, 40, 30, 24
    pw, ph = w - left - right, h - top - bottom
    ticks = nice_ticks(max(s["impressions"] for s in series) or 1)
    ymax = ticks[-1]
    step = pw / (len(series) - 1)
    pts = [(left + i * step, top + ph - s["impressions"] / ymax * ph) for i, s in enumerate(series)]
    ai = [(i, s["ai_impressions"]) for i, s in enumerate(series) if s.get("ai_impressions") is not None]
    out = [svg_open(w, h, "Google search impressions by month" + (", all and in Google's AI features" if ai else "")),
           f'<text x="{left}" y="16" font-size="13" font-weight="600" fill="{INK}">Google search impressions, by month</text>']
    if ai:
        out.append(legend([(S1, "All Google search"), (S2, "In Google's AI features (part of the total)")], left + 250, 16))
    for t in ticks:
        yy = top + ph - t / ymax * ph
        out.append(f'<line x1="{left}" x2="{w - right}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="{GRID if t else AXIS}" stroke-width="1"/>'
                   f'<text x="{left - 6}" y="{yy + 3.5:.1f}" font-size="10" fill="{MUTED}" text-anchor="end">{tick_label(t)}</text>')
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = f"{pts[0][0]:.1f},{top + ph:.1f} {line} {pts[-1][0]:.1f},{top + ph:.1f}"
    out.append(f'<polygon points="{area}" fill="{S1}" fill-opacity="0.10"/>')
    out.append(f'<polyline points="{line}" fill="none" stroke="{S1}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>')
    for (x, y), s in zip(pts, series):
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="9" fill="transparent"><title>{s["month"]}: {s["impressions"]:,} impressions</title></circle>')
        out.append(f'<text x="{x:.1f}" y="{h - 6}" font-size="10" fill="{MUTED}" text-anchor="middle">{month_tick(s["month"])}</text>')
    x, y = pts[-1]
    out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{S1}" stroke="{SURFACE}" stroke-width="2"/>'
               f'<text x="{x - 8:.1f}" y="{y - 9:.1f}" font-size="11" font-weight="600" fill="{INK}" text-anchor="end">'
               f'{series[-1]["impressions"]:,}</text>')
    if ai:  # Search Console's AI-feature impressions, a subset of the total, for the months it has them
        ai_pts = [(left + i * step, top + ph - v / ymax * ph, v, series[i]["month"]) for i, v in ai]
        if len(ai_pts) > 1:
            out.append(f'<polyline points="{" ".join(f"{px:.1f},{py:.1f}" for px, py, _, _ in ai_pts)}" fill="none" stroke="{S2}" '
                       f'stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>')
        for px, py, v, month in ai_pts:
            out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="9" fill="transparent"><title>{month}: {v:,} impressions in AI features</title></circle>')
        px, py, v, _ = ai_pts[-1]
        out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4" fill="{S2}" stroke="{SURFACE}" stroke-width="2"/>'
                   f'<text x="{px - 8:.1f}" y="{py - 9:.1f}" font-size="11" font-weight="600" fill="{INK}" text-anchor="end">{v:,}</text>')
    out.append("</svg>")
    return "".join(out)


def chart_ai_engines(data: dict) -> str:
    panel = data.get("panel") or {}
    engines = panel.get("by_engine") or {}
    if not engines:
        return ""
    names = {"chatgpt": "ChatGPT", "aimode": "Google AI Mode", "perplexity": "Perplexity", "gemini": "Gemini"}
    rows = sorted(engines.items(), key=lambda kv: -kv[1]["named"] / max(1, kv[1]["answers"]))
    w, left, right, top, bar, gap, group = 680, 120, 60, 40, 11, 2, 34
    h = top + group * len(rows) + 24
    pw = w - left - right
    out = [svg_open(w, h, "Share of AI answers naming us and citing our pages, by engine"),
           f'<text x="{left - 112}" y="16" font-size="13" font-weight="600" fill="{INK}">AI answers by engine, run of {panel.get("day", "")}</text>',
           legend([(S1, "Names us"), (S2, "Cites our pages")], left - 112, 32)]
    for t in (0, 25, 50, 75, 100):
        x = left + t / 100 * pw
        out.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{top}" y2="{h - 20}" stroke="{GRID if t else AXIS}" stroke-width="1"/>'
                   f'<text x="{x:.1f}" y="{h - 6}" font-size="10" fill="{MUTED}" text-anchor="middle">{t}%</text>')
    for i, (eng, c) in enumerate(rows):
        y0 = top + i * group + 4
        out.append(f'<text x="{left - 8}" y="{y0 + bar + 3}" font-size="11" fill="{INK2}" text-anchor="end">{names.get(eng, eng)}</text>')
        for j, (key, color) in enumerate((("named", S1), ("cited", S2))):
            rate = c[key] / max(1, c["answers"])
            bw = rate * pw
            y = y0 + j * (bar + gap)
            if bw > 0:
                r = min(4, bw)
                out.append(f'<path d="M{left},{y} H{left + bw - r:.1f} Q{left + bw:.1f},{y} {left + bw:.1f},{y + r} '
                           f'V{y + bar - r} Q{left + bw:.1f},{y + bar} {left + bw - r:.1f},{y + bar} H{left} Z" fill="{color}">'
                           f'<title>{names.get(eng, eng)}: {key} in {c[key]} of {c["answers"]} answers</title></path>')
            out.append(f'<text x="{left + bw + 5:.1f}" y="{y + bar - 2}" font-size="10" fill="{INK2}">{rate:.0%}</text>')
    out.append("</svg>")
    return "".join(out)


CHARTS = {"clicks": chart_clicks, "impressions": chart_impressions, "ai_engines": chart_ai_engines}


# ---------------------------------------------------------------- page

STATUS = {"Achieved": ("good", "&#10003;"), "On track": ("good", "&#9679;"), "At risk": ("warning", "&#9650;"),
          "Behind": ("critical", "&#9660;"), "No target": ("muted", "&#8211;"), "Not measured": ("muted", "&#8211;"),
          "No baseline": ("muted", "&#8211;")}


def css(brand: str, paper: str) -> str:
    return f"""
:root {{ color-scheme: light; --brand: {brand}; --ink: {INK}; --ink2: {INK2}; --muted: {MUTED}; --grid: {GRID};
  --good: #006300; --warning: #8a5a00; --critical: #b02a2a; }}
@page {{ size: {paper}; margin: 14mm 14mm 16mm; }}
* {{ box-sizing: border-box; }}
body {{ font-family: {FONT}; color: var(--ink); background: #ffffff; font-size: 10.5pt; line-height: 1.45; margin: 0; }}
main {{ max-width: 820px; margin: 0 auto; padding: 24px; }}
header.top {{ display: flex; justify-content: space-between; align-items: center; border-bottom: 3px solid var(--brand);
  padding-bottom: 10px; margin-bottom: 18px; }}
header.top img {{ max-height: 40px; max-width: 180px; }}
header.top .who {{ text-align: right; color: var(--ink2); font-size: 9pt; }}
h1 {{ font-size: 19pt; margin: 0 0 4px; }}
h2 {{ font-size: 13pt; margin: 22px 0 8px; padding-bottom: 4px; border-bottom: 1px solid var(--grid); break-after: avoid; }}
h3 {{ font-size: 11pt; margin: 14px 0 6px; break-after: avoid; }}
p {{ margin: 6px 0; }}
table {{ width: 100%; border-collapse: collapse; font-size: 9pt; margin: 8px 0 10px; font-variant-numeric: tabular-nums; }}
th {{ text-align: left; color: var(--ink2); font-weight: 600; border-bottom: 2px solid var(--brand); padding: 5px 6px; }}
td {{ border-bottom: 1px solid var(--grid); padding: 5px 6px; vertical-align: top; }}
tr {{ break-inside: avoid; }}
figure {{ margin: 10px 0 4px; break-inside: avoid; }}
ol, ul {{ margin: 6px 0; padding-left: 20px; }}
.st {{ white-space: nowrap; font-weight: 600; }}
.st-good {{ color: var(--good); }} .st-warning {{ color: var(--warning); }} .st-critical {{ color: var(--critical); }}
.st-muted {{ color: var(--muted); font-weight: 400; }}
footer {{ margin-top: 24px; color: var(--muted); font-size: 8.5pt; border-top: 1px solid var(--grid); padding-top: 6px; }}
"""


def logo_tag() -> str:
    path = AGENCY.get("logo_path")
    if not path:
        return ""
    p = Path(os.path.expanduser(path))
    if not p.exists():
        return ""
    mime = {".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}.get(p.suffix.lower())
    if not mime:
        return ""
    return f'<img src="data:{mime};base64,{base64.b64encode(p.read_bytes()).decode()}" alt="">'


def build_html(md_text: str, data: dict, paper: str) -> str:
    body = markdown.markdown(md_text, extensions=["tables", "sane_lists"])
    for name, fn in CHARTS.items():
        svg = fn(data)
        body = body.replace(f"<p>{{{{chart:{name}}}}}</p>", f"<figure>{svg}</figure>" if svg else "")
    for label, (cls, icon) in STATUS.items():
        body = body.replace(f"<td>{label}</td>", f'<td><span class="st st-{cls}">{icon} {label}</span></td>')
    agency = html.escape(AGENCY.get("agency_name") or "")
    p = data["period"]
    title = html.escape(f"{data['client']}: {p['label']}")
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title><style>{css(AGENCY.get('brand_color') or '#1f4e79', paper)}</style></head>
<body><main>
<header class="top"><div>{logo_tag() or f'<strong>{agency}</strong>'}</div>
<div class="who">Prepared {html.escape(data['generated'])}{f' by {agency}' if agency else ''}<br>{html.escape(data['site']['domain'])}</div></header>
{body}
<footer>Data: Google Search Console, Google Analytics 4, Bing Webmaster Tools and an AI answer panel. See Data notes.</footer>
</main></body></html>"""


# ---------------------------------------------------------------- PDF

def find_chrome() -> str | None:
    if os.environ.get("CHROME_PATH"):
        return os.environ["CHROME_PATH"]
    candidates = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    ] + [shutil.which(n) or "" for n in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge")]
    bundled = str(SEO_SCRIPTS.parent / "ms-playwright" / "chromium-*")  # the Chromium claude-seo installs
    candidates += sorted(glob.glob(bundled + "/chrome-*/*.app/Contents/MacOS/*"), reverse=True)
    candidates += sorted(glob.glob(bundled + "/chrome-linux*/chrome"), reverse=True)
    return next((c for c in candidates if c and os.path.exists(c)), None)


def print_pdf(html_path: Path, pdf_path: Path) -> str:
    chrome = find_chrome()
    if not chrome:
        return "no Chrome or Chromium found (set CHROME_PATH); open report.html and print to PDF"
    pdf_path.unlink(missing_ok=True)                # an old PDF must not pass for this render if Chrome fails
    with tempfile.TemporaryDirectory() as profile:  # never touch the user's own Chrome profile
        proc = subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={profile}",
                               "--no-pdf-header-footer", "--print-to-pdf-no-header", f"--print-to-pdf={pdf_path}",
                               html_path.as_uri()], capture_output=True, text=True, timeout=180)
    if not pdf_path.exists():
        return f"Chrome failed: {(proc.stderr or proc.stdout)[-300:]}"
    return ""


def email_draft(md_text: str, data: dict) -> str:
    m = re.search(r"## Executive summary\s+(.+?)\n## ", md_text, re.S)
    summary = m.group(1).strip() if m else ""
    p = data["period"]
    kind = "quarterly business review" if p["kind"] == "quarterly" else "search performance report"
    return (f"Subject: {data['client']}: {kind}, {p['label']}\n\nHi <name>,\n\nAttached is your {kind} for {p['label']}.\n\n"
            f"{summary}\n\nThe full report, with the numbers behind each point, is attached as a PDF.\n\n"
            f"Thanks,\n<your name>\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("report_dir")
    ap.add_argument("--draft", action="store_true", help="render even with unwritten sections")
    ap.add_argument("--paper", choices=["Letter", "A4"], help="default: report_paper in agency.json, else Letter")
    ap.add_argument("--no-pdf", action="store_true")
    args = ap.parse_args()
    folder = Path(args.report_dir).expanduser().resolve()
    md_path, data_path = folder / "report.md", folder / "data.json"
    if not md_path.exists():
        sys.exit(f"{md_path} not found: copy skeleton.md to report.md and write the narrative first")
    md_text = md_path.read_text(encoding="utf-8")
    left = re.findall(r"<!-- WRITE", md_text)
    if left and not args.draft:
        sys.exit(f"{len(left)} <!-- WRITE --> marker(s) left in report.md: write those parts (or pass --draft)")
    md_text = re.sub(r"<!--.*?-->\s*", "", md_text, flags=re.S)
    data = json.loads(data_path.read_text(encoding="utf-8"))
    html_path = folder / "report.html"
    paper = args.paper or (AGENCY.get("report_paper") if AGENCY.get("report_paper") in ("Letter", "A4") else "Letter")
    html_path.write_text(build_html(md_text, data, paper), encoding="utf-8")
    (folder / "email.md").write_text(email_draft(md_text, data), encoding="utf-8")
    problem = "" if args.no_pdf else print_pdf(html_path, folder / "report.pdf")
    print(json.dumps({"html": str(html_path), "pdf": None if args.no_pdf or problem else str(folder / "report.pdf"),
                      "email_draft": str(folder / "email.md"), "pdf_problem": problem or None,
                      "draft": bool(left)}, indent=2))


if __name__ == "__main__":
    main()
