# /// script
# requires-python = ">=3.10"
# dependencies = ["requests", "google-auth"]
# ///
"""Check the shared SEO tool setup live and print what works and what's missing.

Usage:
  uv run --quiet setup_check.py [--json] [--deep] [--init]

--deep also spends one Moz API row to prove the Moz key works.
--init creates the agency file and your private setup notes from the examples when they
don't exist yet (it never overwrites). Without it, nothing here changes any account or file.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import requests  # noqa: E402

from common import (  # noqa: E402
    AGENCY_PATH, CLAUDE_DIR, CONFIG_PATH, FACTS_PATH, GA_SCOPE, GSC_SCOPE, HOME, SEO_SCRIPTS, SKILL_DIR, emit, find_skill,
    google_session, host_of, load_agency, load_config, own_value, read_env, service_account_email, service_account_path, shell_env,
    service_account_project,
)

REQUIRED_KEYS = {
    "DATAFORSEO_USERNAME": "DataForSEO login (rankings, SERPs, backlinks, AI answers)",
    "DATAFORSEO_PASSWORD": "DataForSEO password",
    "BING_WEBMASTER_API_KEY": "Bing Webmaster Tools API key",
}
OPTIONAL_KEYS = {
    "MOZ_API_KEY": "Moz API key (domain authority, a second link source)",
    "PIXABAY_API_KEY": "Pixabay key (blog images)",
    "GEMINI_API_KEY": "Gemini key (blog images, AI features)",
}
SKILLS = [
    "client-onboarding", "seo-client-setup", "product-marketing", "seo", "seo-audit", "seo-google",
    "seo-bing", "seo-dataforseo", "seo-geo", "seo-agentic", "seo-schema", "seo-technical", "ai-seo", "ai-visibility",
    "seo-content", "seo-sxo", "seo-local",
    "competitors", "link-building", "directory-submissions", "community-marketing", "conversion-tracking",
    "referrals", "analytics", "cro",
    "action-plan", "search-monitoring", "search-reporting", "site-migration", "search-research",
]
TIMEOUT = 30


def check_env() -> dict:
    env = read_env()
    return {
        "present": sorted(k for k in list(REQUIRED_KEYS) + list(OPTIONAL_KEYS) if env.get(k)),
        "missing_required": sorted(k for k in REQUIRED_KEYS if not env.get(k)),
        "missing_optional": sorted(k for k in OPTIONAL_KEYS if not env.get(k)),
    }


def check_dataforseo() -> dict:
    env = read_env()
    user, password = env.get("DATAFORSEO_USERNAME"), env.get("DATAFORSEO_PASSWORD")
    if not (user and password):
        return {"ok": False, "detail": "DATAFORSEO_USERNAME or DATAFORSEO_PASSWORD not set (environment or ~/.env)"}
    try:
        data = requests.get("https://api.dataforseo.com/v3/appendix/user_data", auth=(user, password), timeout=TIMEOUT).json()
    except requests.RequestException as exc:
        return {"ok": False, "detail": f"request failed: {type(exc).__name__}"}
    if data.get("status_code") != 20000:
        return {"ok": False, "detail": f"{data.get('status_code')} {data.get('status_message')}"}
    money = ((data.get("tasks") or [{}])[0].get("result") or [{}])[0].get("money") or {}
    balance = money.get("balance")
    mcp = "dataforseo" in (json.loads((HOME / ".claude.json").read_text()).get("mcpServers") or {}) if (HOME / ".claude.json").exists() else False
    return {"ok": True, "balance_usd": round(balance, 2) if isinstance(balance, (int, float)) else None,
            "low_balance": isinstance(balance, (int, float)) and balance < 10, "mcp_connector_registered": mcp}


def check_google() -> dict:
    cfg = load_config()
    sa_path = service_account_path()
    out = {
        "config_file": CONFIG_PATH.exists(),
        "api_key_set": bool(cfg.get("api_key")),
        "service_account_file": bool(sa_path and sa_path.exists()),
        "service_account_email": service_account_email(),
        "sites_map": cfg.get("sites") or {},
    }
    try:
        session = google_session([GSC_SCOPE, GA_SCOPE])
        if session is None:
            out["search_console"] = {"ok": False, "detail": "no service account configured"}
            return out
        r = session.get("https://www.googleapis.com/webmasters/v3/sites", timeout=TIMEOUT)
    except Exception as exc:      # a deleted or malformed key, or no network: say so and let the other checks run
        out["search_console"] = {"ok": False, "detail": f"the service account could not sign in ({type(exc).__name__}: {str(exc)[:140]}). "
                                 "If its key was deleted in Google Cloud, create a new JSON key and replace the key file"}
        return out
    if r.ok:
        out["search_console"] = {"ok": True, "properties": [
            {"property": s["siteUrl"], "permission": s["permissionLevel"]} for s in r.json().get("siteEntry", [])]}
    else:
        out["search_console"] = {"ok": False, "detail": f"HTTP {r.status_code}"}
    # GA4 Data API: a probe on a property we can't see returns 403 "permissions" when the API is on.
    r = session.post("https://analyticsdata.googleapis.com/v1beta/properties/1:runReport",
                     json={"dateRanges": [{"startDate": "yesterday", "endDate": "today"}], "metrics": [{"name": "sessions"}]},
                     timeout=TIMEOUT)
    msg = (r.json().get("error") or {}).get("message", "") if not r.ok else ""
    out["ga4_data_api"] = {"enabled": r.ok or "permission" in msg.lower(), "detail": msg[:160] if msg and "permission" not in msg.lower() else ""}
    r = session.get("https://analyticsadmin.googleapis.com/v1beta/accountSummaries", timeout=TIMEOUT)
    if r.ok:
        props = [{"account": a.get("displayName"), "property": p.get("property"), "name": p.get("displayName")}
                 for a in r.json().get("accountSummaries", []) for p in a.get("propertySummaries", [])]
        out["ga4_admin_api"] = {"enabled": True, "properties_shared_with_service_account": props}
    else:
        msg = (r.json().get("error") or {}).get("message", "")
        disabled = "has not been used" in msg or "disabled" in msg
        out["ga4_admin_api"] = {"enabled": not disabled, "detail": "Analytics Admin API is off in the service account's project" if disabled else msg[:160]}
    return out


def check_bing() -> dict:
    key = read_env().get("BING_WEBMASTER_API_KEY")
    if not key:
        return {"ok": False, "detail": "BING_WEBMASTER_API_KEY not set (environment or ~/.env)"}
    try:
        r = requests.get("https://ssl.bing.com/webmaster/api.svc/json/GetUserSites", params={"apikey": key}, timeout=TIMEOUT)
    except requests.RequestException as exc:
        return {"ok": False, "detail": f"request failed: {type(exc).__name__}"}
    if not r.ok:
        return {"ok": False, "detail": f"HTTP {r.status_code}"}
    sites = [{"site": s.get("Url"), "verified": s.get("IsVerified")} for s in (r.json().get("d") or [])]
    return {"ok": True, "sites": sites}


def check_pixabay() -> dict:
    key = read_env().get("PIXABAY_API_KEY")
    if not key:
        return {"ok": False, "detail": "missing"}
    try:
        r = requests.get("https://pixabay.com/api/", params={"key": key, "q": "network", "per_page": 3}, timeout=TIMEOUT)
        return {"ok": r.ok, "detail": "" if r.ok else f"HTTP {r.status_code}"}
    except requests.RequestException as exc:
        return {"ok": False, "detail": type(exc).__name__}


def check_moz(deep: bool) -> dict:
    key = read_env().get("MOZ_API_KEY")
    if not key:
        return {"ok": False, "detail": "missing"}
    if not deep:
        return {"ok": None, "detail": "key present; run with --deep to test it (uses 1 Moz row)"}
    try:
        r = requests.post("https://lsapi.seomoz.com/v2/url_metrics", json={"targets": ["moz.com"]},
                          headers={"Authorization": f"Basic {key}"}, timeout=TIMEOUT)
        return {"ok": r.ok, "detail": "" if r.ok else f"HTTP {r.status_code}"}
    except requests.RequestException as exc:
        return {"ok": False, "detail": type(exc).__name__}


def check_agency() -> dict:
    if not AGENCY_PATH.exists():
        return {"ok": False, "detail": f"{AGENCY_PATH} not found: run setup_check.py --init to create it, then fill it in"}
    agency = load_agency()  # read now, so a file created by --init a moment ago is seen
    email = (agency.get("access_email") or "").strip()
    roots = [str(Path(p).expanduser()) for p in agency.get("client_roots") or []]
    missing = [k for k, v in (("access_email", email), ("client_roots", roots)) if not v]
    if missing:
        return {"ok": False, "detail": f"{AGENCY_PATH} is missing: {', '.join(missing)}"}
    if email.endswith("@your-agency.com"):
        return {"ok": False, "detail": f"{AGENCY_PATH} still has the example values: fill in your own"}
    unsigned = [k for k in ("sender_name", "agency_name") if not own_value(k, agency)]     # optional: they sign the access email
    return {"ok": True, "access_email": email, "client_roots": roots, "agency_name": own_value("agency_name", agency) or None,
            "unsigned": unsigned}


def check_skills() -> dict:
    """Every skill the workflow routes to, wherever it is installed (skills folder or plugin)."""
    missing = [s for s in SKILLS if not find_skill(s)]
    return {"ok": not missing, "missing": missing}


def init_files() -> list[str]:
    """Create the agency file and the private setup notes from their examples.
    Never overwrites: a file that exists is left exactly as it is."""
    done = []
    # Before 1.0 the setup notes lived inside the skill folder. Real notes found there are carried
    # over instead of starting again from the example.
    old_notes = [folder / "references" / "setup-facts.md"
                 for folder in (SKILL_DIR, CLAUDE_DIR / "skills" / "seo-client-setup")]
    for target, example, earlier in ((AGENCY_PATH, SKILL_DIR / "assets" / "agency.example.json", []),
                                     (FACTS_PATH, SKILL_DIR / "references" / "setup-facts.example.md", old_notes)):
        if target.exists():
            done.append(f"exists, left as is: {target}")
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        source = next((path for path in earlier if path.is_file()), None)
        shutil.copyfile(source or example, target)
        target.chmod(0o600)
        done.append(f"carried over from {source}: {target}" if source else f"created from the example, fill it in: {target}")
    return done


def check_claude_seo_runtime() -> dict:
    launcher = SEO_SCRIPTS / "claude-seo"
    if not launcher.exists():
        return {"ok": False, "detail": "claude-seo launcher not found"}
    try:
        proc = subprocess.run([str(launcher), "doctor", "--json"], capture_output=True, text=True, timeout=120, env=shell_env())
        if proc.returncode == 0:
            return {"ok": True, "detail": ""}
        try:                                   # claude-seo says what is wrong: pass it on instead of a bare "run setup"
            report = json.loads(proc.stdout)
            if not isinstance(report, dict):
                raise ValueError("not an object")
            reasons = "; ".join(str(r) for r in report.get("reasons") or []) or "not ready"
            browser = "" if report.get("browser_ready", True) else " (its browser isn't installed: page rendering and screenshots won't work; audits of plain HTML still do)"
        except ValueError:
            reasons, browser = (proc.stderr or proc.stdout).strip()[-200:] or "doctor failed", ""
        return {"ok": False, "detail": f"{reasons}{browser}. To repair: {launcher} setup"}
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"ok": False, "detail": type(exc).__name__}


def site_matrix(google: dict, bing: dict) -> list[dict]:
    sites_map = google.get("sites_map") or {}
    gsc_props = [p["property"] for p in (google.get("search_console") or {}).get("properties", [])]
    bing_sites = [s["site"] for s in bing.get("sites", [])] if bing.get("ok") else []
    domains = sorted({host_of(d) for d in list(sites_map) + gsc_props + bing_sites} - {""})
    rows = []
    for d in domains:
        entry = next((v for k, v in sites_map.items() if host_of(k) == d), {})
        rows.append({
            "domain": d,
            "search_console": next((p for p in gsc_props if host_of(p) == d), None),
            "ga4_property": entry.get("ga4_property_id"),
            "bing": any(host_of(s) == d for s in bing_sites),
            "site_list_entry": bool(entry),
        })
    return rows


def next_steps(result: dict) -> list[str]:
    steps = []
    if not result["agency"]["ok"]:
        steps.append(f"Agency file: {result['agency']['detail']}")
    elif result["agency"].get("unsigned"):
        steps.append(f"Optional: set {' and '.join(result['agency']['unsigned'])} in {AGENCY_PATH}. They sign the access email each new "
                     "client gets (and the agency name goes on reports). Left empty, the email ends with a blank for you to fill by hand")
    missing_keys = set(result["env"]["missing_required"])
    if missing_keys:
        steps.append("Set these keys in ~/.env or the environment (paste into the file, never into a chat): "
                     f"{', '.join(sorted(missing_keys))}. Where to get each one: docs/setup.md, step 2 "
                     "(https://github.com/pravinemani5545/seo-aeo-geo-kit/blob/main/docs/setup.md#2-keys)")
    if result["env"]["missing_optional"]:
        steps.append("Optional, not needed for audits: " + "; ".join(
            f"{k} ({OPTIONAL_KEYS[k]})" for k in result["env"]["missing_optional"]))
    if not result["dataforseo"].get("ok") and not missing_keys & {"DATAFORSEO_USERNAME", "DATAFORSEO_PASSWORD"}:
        steps.append(f"DataForSEO: {result['dataforseo'].get('detail')}")       # a missing key is already listed above
    elif result["dataforseo"].get("low_balance"):
        steps.append("DataForSEO balance is under $10: top it up before an audit")
    g = result["google"]
    if not g.get("service_account_file"):
        steps.append("Google service account key file missing: create the service account and "
                     f"{CONFIG_PATH} (docs/setup.md, step 3: "
                     "https://github.com/pravinemani5545/seo-aeo-geo-kit/blob/main/docs/setup.md#3-google-cloud-one-api-key-and-one-service-account)")
    elif not (g.get("search_console") or {}).get("ok") and (g.get("search_console") or {}).get("detail"):
        steps.append(f"Google: {g['search_console']['detail']}")
    if g.get("ga4_admin_api", {}).get("enabled") is False:
        project = service_account_project() or "<your-project-id>"
        steps.append("Optional: turn on the Analytics Admin API (https://console.cloud.google.com/apis/library/analyticsadmin.googleapis.com"
                     f"?project={project}, signed in as the project owner) so GA4 property IDs are found automatically")
    if not result["bing"].get("ok") and "BING_WEBMASTER_API_KEY" not in missing_keys:
        steps.append(f"Bing: {result['bing'].get('detail')}")
    if not result["skills"]["ok"]:
        steps.append(f"Missing skills: {', '.join(result['skills']['missing'])}. They come from the third-party packs the kit "
                     "builds on. Install them at the tested versions with: git clone https://github.com/pravinemani5545/seo-aeo-geo-kit.git "
                     "&& cd seo-aeo-geo-kit && ./install.sh --third-party-only")
    if not result["claude_seo_runtime"].get("ok"):
        steps.append(f"claude-seo runtime: {result['claude_seo_runtime'].get('detail')}")
    for row in result["sites"]:
        gaps = [name for name, ok in (("Search Console", row["search_console"]), ("GA4", row["ga4_property"]),
                                      ("Bing", row["bing"]), ("site list", row["site_list_entry"])) if not ok]
        if gaps:
            steps.append(f"{row['domain']}: missing {', '.join(gaps)} (run connect_site.py {row['domain']})")
    return steps


def render(r: dict) -> str:
    yes = lambda v: "yes" if v else ("n/a" if v is None else "NO")  # noqa: E731
    opt = lambda c: "not set" if c.get("detail") == "missing" else yes(c.get("ok"))  # noqa: E731
    g = r["google"]
    lines = [
        "SHARED SETUP",
        f"  Agency file: {r['agency'].get('access_email') or 'NO: ' + r['agency'].get('detail', '')}",
        f"  Keys found: {', '.join(r['env']['present']) or 'none'}",
        f"  DataForSEO: {'ok, $' + str(r['dataforseo'].get('balance_usd')) if r['dataforseo'].get('ok') else 'NO: ' + r['dataforseo'].get('detail', '')}",
        f"  Google service account: {g.get('service_account_email') or 'NOT SET'}",
        f"  Search Console API: {yes((g.get('search_console') or {}).get('ok'))}   GA4 Data API: {yes((g.get('ga4_data_api') or {}).get('enabled'))}   "
        f"GA4 Admin API: {yes((g.get('ga4_admin_api') or {}).get('enabled'))}",
        f"  Bing key: {yes(r['bing'].get('ok'))} ({len(r['bing'].get('sites', []))} sites)   Pixabay: {opt(r['pixabay'])}   Moz: {opt(r['moz'])}",
        f"  Skills: {yes(r['skills']['ok'])}   claude-seo runtime: {yes(r['claude_seo_runtime'].get('ok'))}",
        f"  Kit skills folder: {r['locations']['kit_skills']}",
        f"  claude-seo scripts: {r['locations']['claude_seo_scripts'] or 'not installed'}",
        f"  Your setup notes: {r['locations']['setup_notes'] or 'not created yet (run with --init)'}",
        "",
        "SITES (Search Console | GA4 | Bing | site list)",
    ]
    on = lambda v: "yes" if v else "NO"  # noqa: E731
    for s in r["sites"]:
        lines.append(f"  {s['domain']:28} {on(s['search_console']):4} | {s['ga4_property'] or 'NO':22} | {on(s['bing']):4} | {on(s['site_list_entry'])}")
    lines += ["", "NEXT STEPS"] + [f"  - {s}" for s in r["next_steps"] or ["none"]]
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--deep", action="store_true", help="also test the Moz key (uses 1 row)")
    ap.add_argument("--init", action="store_true",
                    help="first run: create the agency file and your private setup notes from the examples "
                         "(never overwrites), then check")
    args = ap.parse_args()
    if args.init:
        for line in init_files():
            print(line, file=sys.stderr)
    result = {
        "agency": check_agency(),
        "env": check_env(),
        "dataforseo": check_dataforseo(),
        "google": check_google(),
        "bing": check_bing(),
        "pixabay": check_pixabay(),
        "moz": check_moz(args.deep),
        "skills": check_skills(),
        "claude_seo_runtime": check_claude_seo_runtime(),
        "locations": {"kit_skills": str(SKILL_DIR.parent), "claude_seo_scripts": str(SEO_SCRIPTS) if SEO_SCRIPTS.is_dir() else None,
                      "setup_notes": str(FACTS_PATH) if FACTS_PATH.exists() else None},
    }
    result["sites"] = site_matrix(result["google"], result["bing"])
    result["next_steps"] = next_steps(result)
    emit(result, args.json, render)


if __name__ == "__main__":
    main()
