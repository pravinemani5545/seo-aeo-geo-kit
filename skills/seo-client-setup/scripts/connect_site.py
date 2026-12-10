# /// script
# requires-python = ">=3.10"
# dependencies = ["requests", "google-auth"]
# ///
"""Connect one site: prove Search Console, GA4 and Bing access, and with --write record it.

Usage:
  uv run --quiet connect_site.py DOMAIN
      [--ga4 PROPERTY_ID] [--folder PATH] [--known EMAIL,EMAIL] [--write] [--json]

Without --write nothing is changed. With --write it:
  - adds or updates the site's entry in the claude-seo `sites` map (backup first, 0600)
  - marks the matching Pending rows of the client's access.md with today's date
  - saves a report to <folder>/audits/<date>-setup/connect.md
It never changes any Google, Bing or client account.
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import requests  # noqa: E402

from common import (  # noqa: E402
    ACCESS_EMAIL, BING_LOGIN, GA_SCOPE, GSC_SCOPE, OUR_ACCOUNTS, client_folder_matches, emit, google_session, host_of,
    load_config, normalize_domain, read_env, save_config, service_account_email, today,
)
import search_data as sd  # noqa: E402

# How the steps below name our access login when agency.json doesn't set one.
ACCESS = ACCESS_EMAIL or "your access email (set access_email in agency.json)"
BING_USER = BING_LOGIN or "your Bing login (set bing_login or access_email in agency.json)"
TIMEOUT = 30
ADMIN = "https://analyticsadmin.googleapis.com/v1beta"
DATA = "https://analyticsdata.googleapis.com/v1beta"
BING = "https://ssl.bing.com/webmaster/api.svc/json"


# ---------------------------------------------------------------- Search Console

def search_console(session, domain: str) -> dict:
    r = session.get("https://www.googleapis.com/webmasters/v3/sites", timeout=TIMEOUT)
    if not r.ok:
        return {"ok": False, "detail": f"could not list properties (HTTP {r.status_code})"}
    available = {s["siteUrl"]: s["permissionLevel"] for s in r.json().get("siteEntry", [])}
    order = [f"sc-domain:{domain}", f"https://www.{domain}/", f"https://{domain}/", f"http://www.{domain}/", f"http://{domain}/"]
    found = [p for p in order if p in available]
    if not found:
        return {"ok": False, "detail": "the service account can't see any Search Console property for this domain"}
    prop = found[0]
    end = dt.date.today() - dt.timedelta(days=3)
    start = end - dt.timedelta(days=27)
    url = f"https://www.googleapis.com/webmasters/v3/sites/{requests.utils.quote(prop, safe='')}/searchAnalytics/query"
    totals = session.post(url, json={"startDate": str(start), "endDate": str(end)}, timeout=TIMEOUT)
    top = session.post(url, json={"startDate": str(start), "endDate": str(end), "dimensions": ["query"], "rowLimit": 5,
                                  "orderBy": [{"field": "impressions", "descending": True}]}, timeout=TIMEOUT)
    out = {"ok": totals.ok, "property": prop, "permission": available[prop], "other_properties": found[1:],
           "period": f"{start} to {end}"}
    if totals.ok:
        row = (totals.json().get("rows") or [{}])[0]
        out.update({"clicks": row.get("clicks", 0), "impressions": row.get("impressions", 0),
                    "avg_position": round(row.get("position", 0), 1) if row.get("position") else None})
        out["top_queries"] = [{"query": x["keys"][0], "impressions": x["impressions"], "clicks": x["clicks"]}
                              for x in (top.json().get("rows") or [])] if top.ok else []
        # Google's own count of its AI features (AI Overviews and AI Mode together) over the same days
        ai = session.post(url, json={"startDate": str(start), "endDate": str(end), "scope": "generativeAi"}, timeout=TIMEOUT)
        if ai.ok:
            ai_row = (ai.json().get("rows") or [{}])[0]
            out["google_ai"] = {"impressions": ai_row.get("impressions", 0), "clicks": ai_row.get("clicks", 0)}
    else:
        out["detail"] = f"property listed but query failed (HTTP {totals.status_code})"
    return out


# ---------------------------------------------------------------- GA4

def _norm_property(value: str) -> str:
    value = str(value).strip()
    digits = re.sub(r"\D", "", value)
    return f"properties/{digits}" if digits else value


def ga4_test(session, prop: str) -> dict:
    r = session.post(f"{DATA}/{prop}:runReport", json={
        "dateRanges": [{"startDate": "28daysAgo", "endDate": "yesterday"}],
        "dimensions": [{"name": "sessionDefaultChannelGroup"}], "metrics": [{"name": "sessions"}],
        "orderBys": [{"metric": {"metricName": "sessions"}, "desc": True}], "limit": 8}, timeout=TIMEOUT)
    if not r.ok:
        msg = (r.json().get("error") or {}).get("message", "")
        return {"ok": False, "property": prop, "detail": msg[:200] or f"HTTP {r.status_code}"}
    rows = r.json().get("rows") or []
    channels = {x["dimensionValues"][0]["value"]: int(x["metricValues"][0]["value"]) for x in rows}
    out = {"ok": True, "property": prop, "sessions_28d": sum(channels.values()), "sessions_by_channel": channels}
    try:    # a property set up three weeks ago has "28 days" that are really seven: say so
        end = dt.date.today() - dt.timedelta(days=1)
        cov = sd.ga4_coverage(session, prop, end - dt.timedelta(days=27), end)
        if cov["first"] and not cov["recording_before"] and cov["days"] < cov["period_days"] - 2:
            out["partial"] = {"first_day": cov["first"], "days": cov["days"], "of": cov["period_days"]}
    except (requests.RequestException, KeyError, ValueError):
        pass
    return out


def ga4_discover(session, domain: str) -> dict:
    r = session.get(f"{ADMIN}/accountSummaries", timeout=TIMEOUT)
    if not r.ok:
        msg = (r.json().get("error") or {}).get("message", "")
        if "has not been used" in msg or "disabled" in msg:
            return {"admin_api": "off"}
        return {"admin_api": "error", "detail": msg[:160]}
    matches, shared = [], []
    for account in r.json().get("accountSummaries", []):
        for p in account.get("propertySummaries", []):
            shared.append(p.get("property"))
            streams = session.get(f"{ADMIN}/{p['property']}/dataStreams", timeout=TIMEOUT)
            for s in (streams.json().get("dataStreams") or []) if streams.ok else []:
                uri = (s.get("webStreamData") or {}).get("defaultUri", "")
                if uri and host_of(uri) == domain:
                    matches.append({"property": p["property"], "name": p.get("displayName"), "stream_url": uri})
    return {"admin_api": "on", "matches": matches, "shared_properties": shared}


# ---------------------------------------------------------------- Bing

def _bing_date(value: str) -> str:
    m = re.search(r"-?\d+", value or "")
    if not m or int(m.group()) <= 0:
        return "unknown (very old)"
    return dt.datetime.fromtimestamp(int(m.group()) / 1000, dt.timezone.utc).date().isoformat()


def bing(domain: str, known: set[str]) -> dict:
    key = read_env().get("BING_WEBMASTER_API_KEY")
    if not key:
        return {"ok": False, "detail": "BING_WEBMASTER_API_KEY not set (environment or ~/.env)"}
    try:
        r = requests.get(f"{BING}/GetUserSites", params={"apikey": key}, timeout=TIMEOUT)
    except requests.RequestException as exc:
        return {"ok": False, "detail": f"request failed: {type(exc).__name__}"}
    if not r.ok:
        return {"ok": False, "detail": f"HTTP {r.status_code}"}
    sites = [s for s in (r.json().get("d") or []) if host_of(s.get("Url", "")) == domain]
    if not sites:
        return {"ok": False, "detail": "not in the Bing account that owns the API key"}
    users, seen = [], set()
    for s in sites:
        roles = requests.get(f"{BING}/GetSiteRoles", params={"apikey": key, "siteUrl": s["Url"]}, timeout=TIMEOUT)
        for role in (roles.json().get("d") or []) if roles.ok else []:
            item = (role.get("Email", "").lower(), role.get("Site"))
            if item in seen:
                continue
            seen.add(item)
            users.append({"email": item[0], "site": item[1], "added": _bing_date(role.get("Date", ""))})
    ours = OUR_ACCOUNTS | {(service_account_email() or "").lower()}
    review = [u for u in users if u["email"] not in ours and u["email"] not in known
              and not u["email"].endswith("@" + domain)]
    return {"ok": True, "sites": [{"site": s.get("Url"), "verified": s.get("IsVerified")} for s in sites],
            "users": users, "users_to_review": review}


# ---------------------------------------------------------------- writing

def update_sites_map(domain: str, gsc: dict, ga4: dict) -> dict:
    cfg = load_config()
    sites = cfg.setdefault("sites", {})
    key = next((k for k in sites if host_of(k) == domain), domain)
    entry = dict(sites.get(key) or {})
    before = dict(entry)
    if gsc.get("ok"):
        entry["gsc_property"] = gsc["property"]
    if ga4.get("ok"):
        entry["ga4_property_id"] = ga4["property"]
    if entry == before:
        return {"changed": False, "entry": entry}
    sites[key] = entry
    backup = save_config(cfg)
    return {"changed": True, "entry": entry, "backup": backup}


def update_access_md(folder: Path, sa_email: str, gsc_ok: bool, ga4_ok: bool, bing_ok: bool, entry_ok: bool) -> list[str]:
    path = folder / "access.md"
    if not path.exists():
        return []
    rules = [
        (lambda a: "search console" in a and sa_email.lower() in a, gsc_ok, "Granted"),
        (lambda a: a.startswith("ga4") and sa_email.lower() in a, ga4_ok, "Granted"),
        (lambda a: "bing webmaster" in a, bing_ok, "Done"),
        (lambda a: "claude-seo site entry" in a, entry_ok, "Done"),
    ]
    lines, changed = path.read_text(encoding="utf-8").splitlines(), []
    for i, line in enumerate(lines):
        if not line.startswith("|") or set(line.replace("|", "").strip()) <= {"-", " "}:
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 5 or cells[4].lower() not in ("pending", ""):
            continue
        for match, ok, status in rules:
            if ok and match(cells[0].lower()):
                cells[3], cells[4] = today(), status
                lines[i] = "| " + " | ".join(cells) + " |"
                changed.append(cells[0])
                break
    if changed:
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return changed


def report_md(r: dict) -> str:
    g, a, b = r["search_console"], r["ga4"], r["bing"]
    lines = [f"# Connection check: {r['domain']}", "", f"Checked {today()} with seo-client-setup.", "",
             "| Tool | Status | Detail |", "| --- | --- | --- |"]
    lines.append(f"| Search Console | {'Connected' if g.get('ok') else 'Missing'} | "
                 + (f"{g['property']}: {g.get('clicks', 0):,} clicks, {g.get('impressions', 0):,} impressions ({g['period']})"
                    + (f"; of those, {g['google_ai']['clicks']:,} clicks and {g['google_ai']['impressions']:,} impressions in Google's AI features"
                       if g.get("google_ai") else "") if g.get("ok") else g.get("detail", "")) + " |")
    lines.append(f"| GA4 | {'Connected' if a.get('ok') else 'Missing'} | "
                 + (f"{a['property']}: {a.get('sessions_28d', 0):,} sessions in 28 days"
                    + (" (" + ", ".join(f"{k} {v:,}" for k, v in list(a.get("sessions_by_channel", {}).items())[:5]) + ")"
                       if a.get("sessions_by_channel") else "")
                    + (f". GA4 only has data from {a['partial']['first_day']}: {a['partial']['days']} of {a['partial']['of']} days, "
                       "so these are partial" if a.get("partial") else "")
                    if a.get("ok") else a.get("detail", "")) + " |")
    lines.append(f"| Bing | {'Connected' if b.get('ok') else 'Missing'} | "
                 + (", ".join(s["site"] for s in b.get("sites", [])) if b.get("ok") else b.get("detail", "")) + " |")
    if b.get("users_to_review"):
        lines += ["", "**Bing users to review** (not ours, not at the client's domain):"]
        lines += [f"- {u['email']} on {u['site']} (added {u['added']})" for u in b["users_to_review"]]
    lines += ["", "## Next steps"] + [f"- {s}" for s in r["next_steps"] or ["None. Ready for the baseline audit."]]
    return "\n".join(lines) + "\n"


def next_steps(r: dict, sa_email: str) -> list[str]:
    d, steps = r["domain"], []
    if not r["search_console"].get("ok"):
        steps.append(f"Site owner: in Search Console, Settings, Users and permissions, add {sa_email} as Full user, and {ACCESS} too. "
                     f"Best on a Domain property (sc-domain:{d}); setting one up takes a DNS TXT record.")
    g = r["search_console"]
    if g.get("ok") and g.get("impressions", 0) >= 1000 and g.get("google_ai", {}).get("impressions") == 0:
        steps.append("Site owner: Google's AI features showed no links to this site in 28 days although it has search impressions. "
                     "In Search Console, check that the property is included in Search generative AI features, and that pages allow snippets.")
    ga4 = r["ga4"]
    if not ga4.get("ok"):
        if ga4.get("discovery", {}).get("admin_api") == "off":
            steps.append(f"Site owner: in GA4, Admin, Property access management, add {sa_email} as Viewer, and send the property ID "
                         "(Admin, Property details). Then rerun with --ga4 ID. (Or turn on the Analytics Admin API so the ID is found automatically.)")
        elif ga4.get("candidates"):
            steps.append("Several GA4 properties match; rerun with --ga4 and the right one: "
                         + ", ".join(c["property"] for c in ga4["candidates"]))
        else:
            steps.append(f"Site owner: add {sa_email} as Viewer on the site's GA4 property and send its property ID; then rerun with --ga4 ID.")
    if not r["bing"].get("ok"):
        steps.append(f"Bing: signed in to Bing Webmaster Tools as {BING_USER} (the API key's login), Add site, Import from Google Search Console; "
                     f"or ask whoever owns {d} in Bing to add {BING_USER} under User management.")
    for u in r["bing"].get("users_to_review", []):
        steps.append(f"Review Bing user {u['email']} on {u['site']} (added {u['added']}): if nobody recognizes it, remove it under User management.")
    if not r.get("written") and r.get("entry_would_change"):
        steps.append("Rerun with --write to save the site entry for the other SEO tools and update access.md.")
    return steps


def render(r: dict) -> str:
    return report_md(r) + (f"\nSite entry: {r['site_entry']}\naccess.md rows updated: {r.get('access_rows_updated')}\n"
                           f"Report: {r.get('report_path')}\n" if r.get("written") else "\n(Dry run: rerun with --write to record this.)\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("domain")
    ap.add_argument("--ga4", help="GA4 property ID, e.g. 123456789 or properties/123456789")
    ap.add_argument("--folder", help="client folder (default: found under the client roots)")
    ap.add_argument("--known", default="", help="comma-separated emails that belong to the client")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    domain = normalize_domain(args.domain)
    folder, folder_note = (Path(args.folder).expanduser(), None) if args.folder else (None, None)
    if folder is None:
        sure, similar = client_folder_matches(domain)
        if len(sure) == 1:
            folder = sure[0]
        elif sure or similar:      # never guess between folders, or write into a look-alike
            folder_note = ("No client folder matched for certain. Possible: " + ", ".join(str(p) for p in (sure or similar)[:5])
                           + ". Rerun with --folder <path> to record the connection there.")
    sa_email = service_account_email() or "(service account email)"
    session = google_session([GSC_SCOPE, GA_SCOPE])
    if session is None:
        emit({"error": "Google service account not configured: run setup_check.py for the next steps"}, True)
        sys.exit(1)

    result = {"domain": domain, "folder": str(folder) if folder else None, "service_account": sa_email}
    result["search_console"] = search_console(session, domain)

    entry = next((v for k, v in (load_config().get("sites") or {}).items() if host_of(k) == domain), {})
    ga4_id = _norm_property(args.ga4) if args.ga4 else entry.get("ga4_property_id")
    if ga4_id:
        result["ga4"] = ga4_test(session, _norm_property(ga4_id))
    else:
        found = ga4_discover(session, domain)
        matches = found.get("matches") or []
        if len(matches) == 1:
            result["ga4"] = ga4_test(session, matches[0]["property"])
            result["ga4"]["found_by"] = "Admin API data stream match"
        else:
            detail = {"off": "no property ID given, and the Analytics Admin API is off so it can't be looked up",
                      "on": "no GA4 property shared with the service account matches this domain" if not matches else "more than one property matches"}
            result["ga4"] = {"ok": False, "detail": detail.get(found.get("admin_api"), found.get("detail", "")),
                             "discovery": found, "candidates": matches if len(matches) > 1 else []}

    known = {e.strip().lower() for e in args.known.split(",") if e.strip()}
    # Emails written in the client's own CLAUDE.md (People section) count as theirs.
    if folder and (folder / "CLAUDE.md").exists():
        known |= {e.lower() for e in re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", (folder / "CLAUDE.md").read_text(encoding="utf-8", errors="ignore"))}
    result["bing"] = bing(domain, known)
    wanted = dict(entry)
    if result["search_console"].get("ok"):
        wanted["gsc_property"] = result["search_console"]["property"]
    if result["ga4"].get("ok"):
        wanted["ga4_property_id"] = result["ga4"]["property"]
    result["entry_would_change"] = wanted != entry

    if args.write:
        result["written"] = True
        result["site_entry"] = update_sites_map(domain, result["search_console"], result["ga4"])
        if folder:
            result["access_rows_updated"] = update_access_md(
                folder, sa_email, result["search_console"].get("ok", False), result["ga4"].get("ok", False),
                result["bing"].get("ok", False), bool(result["site_entry"].get("entry")))
    result["next_steps"] = next_steps(result, sa_email)
    if folder_note:
        result["next_steps"].append(folder_note)
    if args.write and folder:
        out_dir = folder / "audits" / f"{today()}-setup"
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "connect.md").write_text(report_md(result), encoding="utf-8")
        result["report_path"] = str(out_dir / "connect.md")
    emit(result, args.json, render)


if __name__ == "__main__":
    main()
