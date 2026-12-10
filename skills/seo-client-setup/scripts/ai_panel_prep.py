# /// script
# requires-python = ">=3.10"
# dependencies = ["requests"]
# ///
"""Get a folder ready for the ai-visibility panel: prompts.csv in its format, and brand.json.

Usage:
  uv run --quiet ai_panel_prep.py <folder> --names "Acme,Acme Training" \
      --domains acme.example --country CA [--language en] [--location-code N] [--group core] [--write] [--json]

Without --write nothing changes: it prints what it would do.

prompts.csv  The ai-visibility header is question,intent,priority,group. Older seo-client-setup files
             use intents buyer, cost, brand, comparison and research and have no group column. Those
             intents are mapped (buyer -> best-of, comparison -> compare, research -> how-to,
             brand -> branded) and the group column is added. Question wording is never changed,
             so the panel stays comparable with earlier runs. A dated backup is kept.
brand.json   Built from --names, --domains, --country, --language and competitors.txt. Any country and
             language DataForSEO supports works: the country's location code and the language are
             checked against its free list endpoints (cost 0), and each engine that doesn't support
             the market is named. Once set, the market stays: changing it would break comparisons
             with earlier runs. A competitors.txt line is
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

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "ai-visibility" / "scripts"))

from common import emit, normalize_domain, read_env, today  # noqa: E402
from panel import COST, DEFAULT_ENGINES  # noqa: E402

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36"
INTENT_MAP = {"buyer": "best-of", "comparison": "compare", "research": "how-to", "brand": "branded"}
PANEL_INTENTS = {"best-of", "compare", "cost", "how-to", "rules", "branded"}
API = "https://api.dataforseo.com/v3/"
COUNTRY_ALIASES = {"UK": "GB"}


def dataforseo_list(path: str) -> list[dict] | None:
    """One of DataForSEO's free list endpoints (locations, languages). None without credentials; [] when the
    call fails or finds nothing."""
    env = read_env()
    user, password = env.get("DATAFORSEO_USERNAME"), env.get("DATAFORSEO_PASSWORD")
    if not (user and password):
        return None
    try:
        task = (requests.get(API + path, auth=(user, password), timeout=90).json().get("tasks") or [{}])[0]
    except (requests.RequestException, ValueError):
        return []
    return (task.get("result") or []) if task.get("status_code") == 20000 else []


def country_location(rows: list[dict] | None, cc: str) -> int | None:
    """The country-level location code in a DataForSEO locations list."""
    return next((x["location_code"] for x in rows or []
                 if x.get("location_type") == "Country" and (x.get("country_iso_code") or "").upper() == cc), None)


def market(cc: str, language: str, location_code: int | None) -> tuple[int, list[str]]:
    """(location code, warnings) for a new brand.json, checked against DataForSEO's lists."""
    warnings = []
    if location_code is None:
        rows = dataforseo_list(f"serp/google/locations/{cc.lower()}")
        if rows is None:
            sys.exit("DataForSEO credentials are needed to look up the country's location code "
                     "(set DATAFORSEO_USERNAME and DATAFORSEO_PASSWORD, or pass --location-code).")
        location_code = country_location(rows, cc)
        if location_code is None:
            sys.exit(f"DataForSEO returned no country-level location for {cc!r}. Use a two-letter ISO code "
                     "(US, GB, DE, BR ...), and check your connection.")
    languages = dataforseo_list("serp/google/languages")
    if languages and language not in {x.get("language_code") for x in languages}:
        sys.exit(f"DataForSEO has no language {language!r} for Google. Examples: en, fr, de, es, pt, ja.")
    checks = [("chatgpt", "ai_optimization/chat_gpt/llm_scraper/locations", lambda x: x.get("location_code") == location_code, f"country {cc}"),
              ("chatgpt", "ai_optimization/chat_gpt/llm_scraper/languages", lambda x: x.get("language_code") == language, f"language {language}"),
              ("aimode", "serp/google/ai_mode/languages", lambda x: x.get("language_code") == language, f"language {language}")]
    for engine, path, match, what in checks:
        rows = dataforseo_list(path)
        if rows and not any(match(x) for x in rows):
            warnings.append(f"The {engine} engine doesn't support {what}: run the panel with --engines and leave it out.")
    return location_code, warnings


def parse_competitors(path: Path) -> list[tuple[str | None, str]]:
    out = []
    if not path.exists():
        return out
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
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
    text = path.read_text(encoding="utf-8-sig")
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
    ap.add_argument("--country", help="two-letter ISO country the answers are asked from (default US)")
    ap.add_argument("--language", help="language code of the questions (default en)")
    ap.add_argument("--location-code", type=int, help="DataForSEO location code, to skip the country lookup")
    ap.add_argument("--group", default="core", help="group for questions that have none (default core)")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    folder = Path(a.folder).expanduser().resolve()
    prompts, comps_path, brand_path = folder / "prompts.csv", folder / "competitors.txt", folder / "brand.json"
    if not prompts.exists():
        sys.exit(f"No prompts.csv in {folder}. Draft the buyer questions first (seo-client-setup part 3).")
    cc = (a.country or "US").upper()
    cc = COUNTRY_ALIASES.get(cc, cc)
    language = a.language or "en"

    new_prompts, prompt_report = convert_prompts(prompts, a.group)

    brand = json.loads(brand_path.read_text()) if brand_path.exists() else {}
    market_notes = []
    if brand.get("location_code"):
        # The market is fixed once brand.json names one: a panel compares its runs question by question,
        # so nothing here replaces the location, the language or the country. Only gaps are filled.
        asked = [("country", a.country and cc, brand.get("country")), ("language", a.language, brand.get("language_code", "en"))]
        market_notes = [f"brand.json keeps {what} {current} (you asked for {wanted}). Changing the market breaks comparisons "
                        "with earlier runs; edit brand.json by hand if you mean it."
                        for what, wanted, current in asked if wanted and current and wanted != current]
        brand.setdefault("language_code", "en")
        brand.setdefault("country", cc)                 # panel.py treats a missing country as this default too
    else:
        brand["location_code"], market_notes = market(cc, language, a.location_code)
        brand["language_code"], brand["country"] = language, cc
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
                       "language": brand["language_code"], "names": brand["any_names"], "own_domains": brand["own_domains"],
                       "competitors": len(comps)},
        "market_notes": market_notes,
        "competitors": competitor_rows,
        "needs_review": [r for r in competitor_rows if r["source"] in ("og", "title", "domain")],
        "panel_estimate": {"questions": questions, "engines": DEFAULT_ENGINES.split(","),
                           "answers": questions * len(DEFAULT_ENGINES.split(",")),
                           "usd": round(questions * sum(COST[e] for e in DEFAULT_ENGINES.split(",")), 2)},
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
                 f"(location {r['brand_json']['location_code']}, language {r['brand_json']['language']}); names {r['brand_json']['names']}; "
                 f"own {r['brand_json']['own_domains']}; {r['brand_json']['competitors']} competitors"]
        if p["unknown_intents"]:
            lines.append(f"Intents the panel doesn't know: {p['unknown_intents']} (fine, but they get no intent-specific reporting)")
        lines.append("Competitors:")
        lines += [f"  {c['domain']:32} {c['name']:40} [{c['source']}]" for c in r["competitors"]]
        if r["needs_review"]:
            lines.append(f"Check {len(r['needs_review'])} guessed names: they must match how answers write the brand.")
        e = r["panel_estimate"]
        lines += r["market_notes"]
        lines.append(f"Panel estimate: {e['questions']} questions x {len(e['engines'])} engines ({', '.join(e['engines'])}) = "
                     f"{e['answers']} answers, about ${e['usd']} a run")
        lines.append("Written: " + ", ".join(r["written"]) if r["written"] else "Dry run: nothing written. Rerun with --write.")
        return "\n".join(lines)

    emit(report, a.json, render)


if __name__ == "__main__":
    main()
