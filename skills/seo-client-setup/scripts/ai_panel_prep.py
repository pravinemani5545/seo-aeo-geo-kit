"""Get a folder ready for the ai-visibility panel: prompts.csv in its format, and brand.json.

Usage:
  uv run --quiet --with requests python -I ai_panel_prep.py <folder> --names "Acme,Acme Training" \
      --domains acme.example --country CA [--group core] [--write] [--json]

Without --write nothing changes: it prints what it would do.

prompts.csv  The ai-visibility header is question,intent,priority,group. Older seo-client-setup files
             use intents buyer, cost, brand, comparison and research and have no group column. Those
             intents are mapped (buyer -> best-of, comparison -> compare, research -> how-to,
             brand -> branded) and the group column is added. Question wording is never changed,
             so the panel stays comparable with earlier runs. A dated backup is kept.
brand.json   Built from --names, --domains, --country and competitors.txt. A competitors.txt line is
             a domain, "domain  # Name" or "Name=domain". A domain without a name gets one from its
             homepage (og:site_name, then the title); check those, because the panel matches names
             in answers as whole words, case-sensitively. An existing brand.json is merged, not replaced.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import shutil
import sys
from html import unescape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import requests  # noqa: E402

from common import emit, normalize_domain, today  # noqa: E402

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36"
INTENT_MAP = {"buyer": "best-of", "comparison": "compare", "research": "how-to", "brand": "branded"}
PANEL_INTENTS = {"best-of", "compare", "cost", "how-to", "rules", "branded"}
# DataForSEO location codes (Google geotarget IDs) for the country-level panel.
LOCATIONS = {"CA": 2124, "US": 2840, "GB": 2826, "UK": 2826, "AU": 2036, "NZ": 2554, "IE": 2372, "IN": 2356}
ENGINES = 4
COST_PER_ANSWER = 0.008  # ai-visibility SKILL.md, measured 2026-12-02


def parse_competitors(path: Path) -> list[tuple[str | None, str]]:
    out = []
    if not path.exists():
        return out
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        name = None
        if "#" in line:
            line, name = (p.strip() for p in line.split("#", 1))
        if "=" in line:
            name, line = (p.strip() for p in line.split("=", 1))
        domain = normalize_domain(line.split()[0]) if line else ""
        if domain:
            out.append((name or None, domain))
    return out


def guess_name(domain: str) -> tuple[str, str]:
    """Return (name, source). Source is og, title or domain."""
    label = domain.split(".")[0]
    try:
        r = requests.get(f"https://{domain}/", headers={"User-Agent": UA}, timeout=10, allow_redirects=True)
        html = r.text[:200_000] if r.status_code < 400 else ""
    except requests.RequestException:
        html = ""
    if re.search(r"<title[^>]*>[^<]*(bad gateway|not found|forbidden|access denied|just a moment|attention required|error \d{3}|site not found)",
                 html, re.I):
        html = ""  # an error or bot-check page, not the business's name
    m = re.search(r'<meta[^>]+property=["\']og:site_name["\'][^>]+content=["\']([^"\']{2,60})["\']', html, re.I) or \
        re.search(r'<meta[^>]+content=["\']([^"\']{2,60})["\'][^>]+property=["\']og:site_name["\']', html, re.I)
    if m:
        return unescape(m.group(1)).strip(), "og"
    t = re.search(r"<title[^>]*>(.*?)</title>", html, re.I | re.S)
    if t:
        title = re.sub(r"\s+", " ", unescape(t.group(1))).strip()
        parts = [p.strip() for p in re.split(r"\s[|\-–—:·]\s", title) if p.strip()]
        squash = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
        for p in parts:
            if squash(p) and (squash(p) in label or label in squash(p)):
                return p, "title"
        if parts and len(parts[-1]) <= 40 and "just a moment" not in title.lower():
            return parts[-1], "title"
    return label.replace("-", " ").title(), "domain"


def convert_prompts(path: Path, group: str) -> tuple[str | None, dict]:
    """Return (new_text or None if unchanged, report)."""
    text = path.read_text()
    rows = list(csv.DictReader(io.StringIO(text)))
    header = next(csv.reader(io.StringIO(text)), [])
    mapped, unknown = {}, set()
    out_rows = []
    for r in rows:
        if not (r.get("question") or "").strip():
            continue
        intent = (r.get("intent") or "").strip()
        new = INTENT_MAP.get(intent, intent)
        if new != intent:
            mapped[intent] = new
        if new not in PANEL_INTENTS:
            unknown.add(new)
        out_rows.append({"question": r["question"], "intent": new, "priority": r.get("priority", ""),
                         "group": (r.get("group") or "").strip() or group})
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=["question", "intent", "priority", "group"], lineterminator="\n")
    w.writeheader()
    w.writerows(out_rows)
    new_text = buf.getvalue()
    changed = new_text.strip() != text.strip()
    return (new_text if changed else None), {
        "questions": len(out_rows), "had_group": "group" in header, "intents_mapped": mapped,
        "unknown_intents": sorted(unknown), "branded": sum(r["intent"] == "branded" for r in out_rows)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    ap.add_argument("--names", required=True, help="our brand names as buyers write them, comma separated")
    ap.add_argument("--domains", required=True, help="our domains, comma separated")
    ap.add_argument("--country", default="US", help="two-letter country for the panel (default US)")
    ap.add_argument("--group", default="core", help="group for questions that have none (default core)")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    folder = Path(a.folder).expanduser().resolve()
    prompts, comps_path, brand_path = folder / "prompts.csv", folder / "competitors.txt", folder / "brand.json"
    if not prompts.exists():
        sys.exit(f"No prompts.csv in {folder}. Draft the buyer questions first (seo-client-setup part 3).")
    cc = a.country.upper()
    if cc not in LOCATIONS:
        sys.exit(f"Unknown country {cc}. Known: {', '.join(sorted(LOCATIONS))}. Add its DataForSEO location code to LOCATIONS.")

    new_prompts, prompt_report = convert_prompts(prompts, a.group)

    brand = json.loads(brand_path.read_text()) if brand_path.exists() else {}
    brand.setdefault("location_code", LOCATIONS[cc])
    brand.setdefault("language_code", "en")
    brand.setdefault("country", cc)
    names = [n.strip() for n in a.names.split(",") if n.strip()]
    brand["any_names"] = list(dict.fromkeys((brand.get("any_names") or []) + names))
    own = [normalize_domain(d) for d in a.domains.split(",") if d.strip()]
    brand["own_domains"] = list(dict.fromkeys((brand.get("own_domains") or []) + own))
    comps = brand.setdefault("competitors", {})
    known_domains = {d for ds in comps.values() for d in ds}
    competitor_rows = []
    for name, domain in parse_competitors(comps_path):
        if domain in own:
            competitor_rows.append({"domain": domain, "name": "(ours)", "source": "own domain, skipped"})
            continue
        if domain in known_domains:
            current = next(k for k, v in comps.items() if domain in v)
            if name and name != current:  # a name written in competitors.txt wins over an earlier guess
                comps[name] = comps.pop(current)
                competitor_rows.append({"domain": domain, "name": name, "source": f"renamed from {current}"})
            else:
                competitor_rows.append({"domain": domain, "name": current, "source": "already in brand.json"})
            continue
        source = "competitors.txt"
        if not name:
            name, source = guess_name(domain)
        while name in comps and domain not in comps[name]:
            name = f"{name} ({domain})"
        comps.setdefault(name, []).append(domain)
        known_domains.add(domain)
        competitor_rows.append({"domain": domain, "name": name, "source": source})

    questions = prompt_report["questions"]
    report = {
        "folder": str(folder),
        "prompts": {**prompt_report, "will_change": bool(new_prompts)},
        "brand_json": {"exists": brand_path.exists(), "country": brand["country"], "location_code": brand["location_code"],
                       "names": brand["any_names"], "own_domains": brand["own_domains"], "competitors": len(comps)},
        "competitors": competitor_rows,
        "needs_review": [r for r in competitor_rows if r["source"] in ("og", "title", "domain")],
        "panel_estimate": {"questions": questions, "answers": questions * ENGINES,
                           "usd": round(questions * ENGINES * COST_PER_ANSWER, 2)},
        "written": [],
    }

    if a.write:
        stamp = today()
        if new_prompts:
            shutil.copy2(prompts, prompts.with_name(f"prompts.csv.bak-{stamp}"))
            prompts.write_text(new_prompts)
            report["written"].append(str(prompts))
        if brand_path.exists():
            shutil.copy2(brand_path, brand_path.with_name(f"brand.json.bak-{stamp}"))
        brand_path.write_text(json.dumps(brand, indent=1, ensure_ascii=False) + "\n")
        report["written"].append(str(brand_path))

    def render(r: dict) -> str:
        p = r["prompts"]
        lines = [f"Folder: {r['folder']}",
                 f"prompts.csv: {p['questions']} questions, {p['branded']} branded. "
                 + ("Will convert: " + ", ".join(f"{k}->{v}" for k, v in p["intents_mapped"].items()) + ("; add group column" if not p["had_group"] else "") if p["will_change"] else "already in panel format"),
                 f"brand.json: {'merge into existing' if r['brand_json']['exists'] else 'new'}; {r['brand_json']['country']} "
                 f"(location {r['brand_json']['location_code']}); names {r['brand_json']['names']}; "
                 f"own {r['brand_json']['own_domains']}; {r['brand_json']['competitors']} competitors"]
        if p["unknown_intents"]:
            lines.append(f"Intents the panel doesn't know: {p['unknown_intents']} (fine, but they get no intent-specific reporting)")
        lines.append("Competitors:")
        lines += [f"  {c['domain']:32} {c['name']:40} [{c['source']}]" for c in r["competitors"]]
        if r["needs_review"]:
            lines.append(f"Check {len(r['needs_review'])} guessed names: they must match how answers write the brand.")
        e = r["panel_estimate"]
        lines.append(f"Panel estimate: {e['questions']} questions x {ENGINES} engines = {e['answers']} answers, about ${e['usd']}")
        lines.append("Written: " + ", ".join(r["written"]) if r["written"] else "Dry run: nothing written. Rerun with --write.")
        return "\n".join(lines)

    emit(report, a.json, render)


if __name__ == "__main__":
    main()
