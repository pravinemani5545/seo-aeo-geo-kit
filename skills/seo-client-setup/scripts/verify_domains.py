# /// script
# requires-python = ">=3.10"
# dependencies = ["requests"]
# ///
"""Confirm that competitor domains are real and belong to the business you think they do.

Usage:
  uv run --quiet verify_domains.py "Rival Dental=rival.example" smileco.example ... [--json]

Each argument is DOMAIN or NAME=DOMAIN. The homepage title is fetched; with a NAME, the
domain counts as confirmed when the name's words appear in the title or the domain.
A firewall or bot-check page ("Just a moment...", "Access Denied") means the site exists but hid its title.
"""

from __future__ import annotations

import argparse
import re
import sys
from html import unescape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import requests  # noqa: E402

from common import emit, host_of  # noqa: E402

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36"
# Words too common in business names to prove anything. Deliberately generic: no market's own vocabulary.
STOP = {"the", "inc", "ltd", "llc", "co", "corp", "company", "group", "and", "of", "for"}


def words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 2 and w not in STOP}


def check(arg: str) -> dict:
    name, _, domain = arg.partition("=") if "=" in arg else ("", "", arg)
    domain = host_of(domain.strip()) or domain.strip()
    out = {"name": name.strip() or None, "domain": domain}
    try:
        r = requests.get(f"https://{domain}", headers={"User-Agent": UA}, timeout=15, allow_redirects=True)
    except requests.RequestException as exc:
        out.update({"exists": False, "detail": type(exc).__name__})
        return out
    m = re.search(r"<title[^>]*>(.*?)</title>", r.text[:200000], re.I | re.S)
    title = re.sub(r"\s+", " ", unescape(m.group(1))).strip() if m else ""
    final = host_of(r.url)
    # A firewall's page ("Access Denied", "Just a moment...") says nothing about whose site it is
    bot_check = bool(re.search(r"just a moment|access denied|attention required|request blocked|forbidden|are you (a )?(human|robot)|"
                               r"captcha|verify you are|security check", title, re.I)) or r.status_code in (401, 403, 429) \
        or (r.status_code == 503 and "cloudflare" in r.headers.get("server", "").lower())
    # Any HTTP answer means the domain is live; a 5xx is the site having a bad moment, not "not found".
    out.update({"exists": True, "server_error": r.status_code >= 500 and not bot_check, "status": r.status_code, "title": title[:120],
                "redirects_to": final if final and final != domain else None, "bot_check": bot_check})
    if out["name"]:
        wanted = words(out["name"])
        seen = words(title) | words(domain.replace(".", " ")) | {domain.split(".")[0]}
        compact = re.sub(r"[^a-z0-9]", "", out["name"].lower())
        in_title = bool(wanted and wanted <= words(title)) or (compact and compact in re.sub(r"[^a-z0-9]", "", title.lower()))
        in_domain = bool(wanted and (wanted <= seen or compact in re.sub(r"[^a-z0-9]", "", domain)))
        generic = not title or bool(re.search(r"default page|index of|coming soon|for sale|parked|under construction|it works", title, re.I))
        # A name in the domain alone isn't proof when the page is blank, parked or a placeholder.
        exact = compact == re.sub(r"[^a-z0-9]", "", domain.split(".")[0])
        out["confirmed"] = True if in_title or (in_domain and not generic and not bot_check) or (bot_check and exact) \
            else (None if bot_check or (generic and in_domain) else False)     # a blocked page proves nothing either way
    return out


def render(rows: list[dict]) -> str:
    def status(r):
        if not r.get("exists"):
            return f"NOT FOUND ({r.get('detail', 'no answer')})"
        if r.get("server_error"):
            return f"live, but server error (HTTP {r.get('status')}); retry"
        if r.get("confirmed") is True:
            return "confirmed"
        if r.get("confirmed") is False:
            return "exists, title doesn't match the name"
        if r.get("bot_check"):
            return "exists (the site blocked the check)"
        return "exists, can't confirm (blank or placeholder page)" if r.get("name") else "exists"
    return "\n".join(f"{(r['name'] or '-')[:34]:34} {r['domain']:34} {status(r):38} {r.get('title', '')[:60]}" for r in rows)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("items", nargs="+")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    emit([check(a) for a in args.items], args.json, render)


if __name__ == "__main__":
    main()
