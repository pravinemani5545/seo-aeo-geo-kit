# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Create a client folder from the template and fill in the agency's details.

Usage:
  uv run --quiet new_client.py <slug> [--root PATH]

<slug> is lowercase with hyphens (acme-dental). The folder goes under --root, or the
first entry of client_roots in agency.json. The template's {{ACCESS_EMAIL}},
{{SERVICE_ACCOUNT_EMAIL}}, {{AGENCY_NAME}}, {{SENDER_NAME}} and {{TODAY}} are filled from agency.json
and the service account key file (only its client_email field is read). An empty
.env is created with chmod 600 for client-only tokens. An existing folder is never
touched.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE.parent / "assets" / "client-template"
# Shared helpers live with the seo-client-setup skill, installed next to this one.
sys.path.insert(0, str(HERE.parents[1] / "seo-client-setup" / "scripts"))

from common import ACCESS_EMAIL, AGENCY_PATH, CLIENT_ROOTS, own_value, service_account_email, today  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("slug")
    ap.add_argument("--root", help="parent folder (default: first client_roots entry in agency.json)")
    args = ap.parse_args()

    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", args.slug):
        sys.exit(f"Slug must be lowercase letters, digits and hyphens: {args.slug!r}")
    root = Path(args.root).expanduser() if args.root else (CLIENT_ROOTS[0] if CLIENT_ROOTS else None)
    if root is None:
        sys.exit(f"No --root given and no client_roots in {AGENCY_PATH}")
    folder = root / args.slug
    if folder.exists():
        sys.exit(f"{folder} already exists; nothing changed")

    values = {
        "ACCESS_EMAIL": ACCESS_EMAIL,
        "SERVICE_ACCOUNT_EMAIL": service_account_email() or "",
        "AGENCY_NAME": own_value("agency_name"),           # never the example file's stand-ins:
        "SENDER_NAME": own_value("sender_name"),           # an email to a real client must not be signed "Your Name"
        "TODAY": today(),
    }
    root.mkdir(parents=True, exist_ok=True)
    shutil.copytree(TEMPLATE, folder)
    for path in folder.rglob("*.md"):
        text = path.read_text(encoding="utf-8")
        for name, value in values.items():
            if value:
                text = text.replace("{{" + name + "}}", value)
        # The agency name is optional: without one, its signature line goes.
        text = re.sub(r"(?m)^\{\{AGENCY_NAME\}\}\n", "", text)
        text = text.replace("{{SENDER_NAME}}", "<your name>")       # no sender_name in agency.json yet: left to fill in by hand
        path.write_text(text, encoding="utf-8")
    env = folder / ".env"
    env.touch()
    os.chmod(env, 0o600)

    print(f"Created {folder}")
    unfilled = sorted({m for p in folder.rglob("*.md") for m in re.findall(r"\{\{(\w+)\}\}", p.read_text(encoding="utf-8"))})
    if unfilled:
        print(f"Not filled (set them in {AGENCY_PATH} or the claude-seo config, then edit the files): {', '.join(unfilled)}")


if __name__ == "__main__":
    main()
