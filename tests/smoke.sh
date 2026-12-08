#!/usr/bin/env bash
# Smoke test: everything that runs without accounts or keys, in a throwaway home folder.
# Run locally with `bash tests/smoke.sh`; CI runs it on every push.
set -euo pipefail
KIT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
export HOME="$TMP/home"
mkdir -p "$HOME"
PY="uv run --quiet --with requests --with google-auth python -I"
SK="$HOME/.claude/skills"

echo "== compile every script"
uv run --quiet --python 3.12 python -m py_compile $(find "$KIT/skills" -name '*.py')

echo "== installer: syntax, then the kit skills into an empty home"
bash -n "$KIT/install.sh"
"$KIT/install.sh" --skip-third-party > "$TMP/install.log"
for s in seo-client-setup client-onboarding ai-visibility action-plan search-monitoring search-reporting; do
  test -f "$SK/$s/SKILL.md" || { echo "missing skill $s"; exit 1; }
done
test -f "$HOME/.config/seo-aeo-geo-kit/agency.json"

echo "== setup check with nothing configured reports next steps"
$PY "$SK/seo-client-setup/scripts/setup_check.py" > "$TMP/check.txt"
grep -q "NEXT STEPS" "$TMP/check.txt"
grep -q "still has the example values" "$TMP/check.txt"

echo "== new client from the template"
uv run --quiet python -I "$SK/client-onboarding/scripts/new_client.py" acme > /dev/null
C="$HOME/clients/acme"
grep -q "you@your-agency.com" "$C/access.md"
test "$(stat -c %a "$C/.env" 2>/dev/null || stat -f %Lp "$C/.env")" = "600"

echo "== tracker: import, update, summarize"
T="uv run --quiet python -I $SK/action-plan/scripts/tracker.py"
mkdir -p "$C/audits/2026-01-15-audit"
cp "$KIT/tests/fixtures/ACTION-PLAN.md" "$C/audits/2026-01-15-audit/"
$T import "$C/audits/2026-01-15-audit/ACTION-PLAN.md" --json > "$TMP/import.json"
grep -q '"added": 7' "$TMP/import.json"
$T set 1 done --folder "$C" --proof "commit abc" > /dev/null
$T set 2 waiting-client --folder "$C" > /dev/null
$T log 1 "Removed the noindex tag" --type code --folder "$C" > /dev/null
$T summary --folder "$C" --json > "$TMP/summary.json"
grep -q '"done": 1' "$TMP/summary.json"
grep -q '"waiting-client": 1' "$TMP/summary.json"
grep -q "2026-01-22" "$C/tracker.csv"   # Critical row 1 defaults to 7 days after the audit

echo "== report renders to HTML with charts"
R="$TMP/report"
cp -R "$KIT/tests/fixtures/report" "$R"
uv run --quiet --with markdown python -I "$SK/search-reporting/scripts/render.py" "$R" --no-pdf > /dev/null
grep -q "<svg" "$R/report.html"
grep -q "On track" "$R/report.html"
test -f "$R/email.md"

echo "== monitoring: due list and schedule preview"
M="$PY $SK/search-monitoring/scripts/monitor.py"
$M due > "$TMP/due.txt"
grep -q "acme" "$TMP/due.txt"
$M schedule install --dry-run > "$TMP/schedule.txt"
grep -qE "com.seo-aeo-geo-kit.monitor|crontab_line" "$TMP/schedule.txt"

echo "OK: all smoke checks passed"
