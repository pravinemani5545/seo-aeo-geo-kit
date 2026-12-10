#!/usr/bin/env bash
# Smoke test: everything that runs without accounts or keys, in a throwaway home folder.
# Run locally with `bash tests/smoke.sh`; CI runs it on every push.
set -euo pipefail
KIT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
export HOME="$TMP/home"
mkdir -p "$HOME"
# No real keys may leak in from the shell that runs the test.
unset DATAFORSEO_USERNAME DATAFORSEO_PASSWORD BING_WEBMASTER_API_KEY MOZ_API_KEY PIXABAY_API_KEY GEMINI_API_KEY SEO_KIT_AGENCY CLAUDE_SEO_PROFILE_DIR
# Every script declares its own Python version and dependencies (PEP 723), so one short command runs any of them.
PY="uv run --quiet"
PLAIN="uv run --quiet"
SK="$HOME/.claude/skills"

echo "== compile every script"
# on the oldest Python the scripts declare support for
uv run --quiet --no-project --python 3.10 python -m py_compile $(find "$KIT/skills" "$KIT/tests" -name '*.py')

echo "== unit tests"
uv run --quiet "$KIT/tests/test_kit.py"

echo "== installer: syntax, then the kit skills into an empty home"
bash -n "$KIT/install.sh"
"$KIT/install.sh" --skip-third-party > "$TMP/install.log"
for s in seo-client-setup client-onboarding ai-visibility action-plan search-monitoring search-reporting site-migration search-research; do
  test -f "$SK/$s/SKILL.md" || { echo "missing skill $s"; exit 1; }
done
test -f "$HOME/.config/seo-aeo-geo-kit/agency.json"
test -f "$HOME/.config/seo-aeo-geo-kit/setup-facts.md"      # private notes live with the config, not in a skill folder
test ! -e "$SK/seo-client-setup/references/setup-facts.md"   # an operator's own facts file is never shipped

echo "== every script answers --help"
for script in seo-client-setup/scripts/{setup_check,connect_site,query_evidence,serp_landscape,verify_domains,ai_panel_prep}.py \
              action-plan/scripts/tracker.py search-monitoring/scripts/{monitor,crawler_hits}.py \
              search-reporting/scripts/{targets,report_data}.py client-onboarding/scripts/new_client.py site-migration/scripts/migration.py site-migration/scripts/migration_net.py \
              search-research/scripts/research.py; do
  $PY "$SK/$script" --help > /dev/null || { echo "--help failed: $script"; exit 1; }
done
uv run --quiet "$SK/search-reporting/scripts/render.py" --help > /dev/null
$PLAIN "$SK/ai-visibility/scripts/panel.py" --help > /dev/null
$PLAIN "$SK/ai-visibility/scripts/report.py" --help > /dev/null

echo "== scripts run from inside a client's own Python project without touching it"
mkdir -p "$TMP/client-repo" && printf '[project]\nname = "client-site"\nversion = "0.1.0"\ndependencies = ["no-such-package-kit-smoke==9.9.9"]\n' > "$TMP/client-repo/pyproject.toml"
(cd "$TMP/client-repo" && $PY "$SK/action-plan/scripts/tracker.py" --help > /dev/null && $PY "$SK/search-monitoring/scripts/monitor.py" list > /dev/null)
if [ -e "$TMP/client-repo/.venv" ] || [ -e "$TMP/client-repo/uv.lock" ]; then echo "a kit script changed the client's project folder"; exit 1; fi

echo "== setup check with nothing configured reports next steps"
$PY "$SK/seo-client-setup/scripts/setup_check.py" > "$TMP/check.txt"
grep -q "NEXT STEPS" "$TMP/check.txt"
grep -q "still has the example values" "$TMP/check.txt"
grep -q "Skills: NO" "$TMP/check.txt"                         # the third-party packs aren't installed here

echo "== keys are read from the environment, and never printed"
DATAFORSEO_USERNAME=someone@example.com DATAFORSEO_PASSWORD=not-a-real-password-123 \
  $PY "$SK/seo-client-setup/scripts/setup_check.py" > "$TMP/check-env.txt"
grep -q "DATAFORSEO_PASSWORD" "$TMP/check-env.txt"            # the name is reported as found
if grep -q "not-a-real-password-123" "$TMP/check-env.txt"; then echo "a key value was printed"; exit 1; fi   # the value never is

echo "== new client from the template"
uv run --quiet "$SK/client-onboarding/scripts/new_client.py" acme > /dev/null
C="$HOME/clients/acme"
grep -q "you@your-agency.com" "$C/access.md"
test -f "$C/keywords.csv"
test "$(stat -c %a "$C/.env" 2>/dev/null || stat -f %Lp "$C/.env")" = "600"

echo "== tracker: import, update, summarize"
T="uv run --quiet $SK/action-plan/scripts/tracker.py"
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

echo "== AI panel: dry run, scoring with a comparison, review file"
cp -R "$KIT/tests/fixtures/panel/." "$C/"
(cd "$C" && $PLAIN "$SK/ai-visibility/scripts/panel.py" . --dry-run > "$TMP/dry.txt")
# a real run stops before spending (and before it needs a key) when the estimate is over the cap
if (cd "$C" && $PLAIN "$SK/ai-visibility/scripts/panel.py" . --max-usd 0.01 > "$TMP/cap.txt" 2>&1); then echo "the panel ran past its cap"; exit 1; fi
grep -q "Stopped before spending" "$TMP/cap.txt"
# ...and a rerun on the same day is capped on what is still missing, so a retry of a few answers is never blocked
uv run --quiet --no-project python - "$C" <<'PYEOF'
import csv, datetime, json, os, sys
folder = sys.argv[1]
out = os.path.join(folder, "audits", datetime.date.today().isoformat())
os.makedirs(out, exist_ok=True)
with open(os.path.join(folder, "prompts.csv"), encoding="utf-8-sig") as f, open(os.path.join(out, "panel-raw.jsonl"), "w") as raw:
    for row in csv.DictReader(f):
        for engine in ("chatgpt", "aimode", "perplexity", "gemini", "aio"):
            raw.write(json.dumps({"question": row["question"], "engine": engine, "run": 0, "text": "stored", "sources": [], "error": None}) + "\n")
PYEOF
(cd "$C" && $PLAIN "$SK/ai-visibility/scripts/panel.py" . --max-usd 0.01 > "$TMP/cap2.txt" 2>&1) || true
if grep -q "Stopped before spending" "$TMP/cap2.txt"; then echo "a rerun with nothing left to ask was stopped by the cap"; exit 1; fi
rm -rf "$C/audits/$(date +%Y-%m-%d)"
grep -q "7 questions, 35 calls" "$TMP/dry.txt"
grep -qF 'estimate $' "$TMP/dry.txt"
$PLAIN "$SK/ai-visibility/scripts/report.py" "$C" 2026-02-10 --compare 2026-01-10 --json --review > "$TMP/panel.txt"
grep -q "Named in 10 of 13" "$TMP/panel.txt"
grep -q "likely real" "$TMP/panel.txt"
test -f "$C/audits/2026-02-10/panel-summary.json"
test "$(wc -l < "$C/audits/2026-02-10/panel-review.csv" | tr -d ' ')" = "15"   # header + 14 answers naming the brand (10 scored, 2 branded, 2 AI Overviews)

echo "== AI crawler hits from a server log"
uv run --quiet "$SK/search-monitoring/scripts/crawler_hits.py" "$KIT/tests/fixtures/access.log" --folder "$C" > "$TMP/crawl.txt"
grep -q "| ChatGPT-User | OpenAI | user | 3 |" "$TMP/crawl.txt"
test -f "$C/monitoring/ai-crawlers.json"

echo "== report renders to HTML with charts"
R="$TMP/report"
cp -R "$KIT/tests/fixtures/report" "$R"
uv run --quiet "$SK/search-reporting/scripts/render.py" "$R" --no-pdf > /dev/null
grep -q "<svg" "$R/report.html"
grep -q "On track" "$R/report.html"
test -f "$R/email.md"

echo "== a full sample report assembles from made-up data"
uv run --quiet "$KIT/tests/make_sample.py" --out "$TMP/sample" --no-pdf > /dev/null
grep -q "On track" "$TMP/sample/report.html"
grep -q "AI features" "$TMP/sample/report.html"
grep -q "In Google&#x27;s AI features\|In Google's AI features" "$TMP/sample/report.html"   # the chart's second line
grep -q "Tracked keywords" "$TMP/sample/report.html"
test "$(grep -c '<svg' "$TMP/sample/report.html")" -ge 1

echo "== a site move: the redirect map is checked on paper, and a gap stops it"
MIG="$PY $SK/site-migration/scripts/migration.py"
grep -q '^# dependencies = \[\]$' "$SK/site-migration/scripts/migration.py"      # the paper check runs with no packages and no network
mkdir -p "$C/migration"
printf 'url,clicks,impressions,sources,status,location,indexable,canonical,title\nhttps://acme.example/old,40,900,search-console,200,,yes,,Old\nhttps://acme.example/about,12,300,sitemap,200,,yes,,About\n' > "$C/migration/baseline.csv"
printf 'old_url,new_url,note\nhttps://acme.example/old,https://acme.example/new,\nhttps://acme.example/about,,\n' > "$C/migration/redirects.csv"
if $MIG map-check "$C" > "$TMP/map.txt" 2>&1; then echo "a map with an undecided page that has clicks passed"; exit 1; fi
grep -q "undecided (1)" "$TMP/map.txt"
printf 'old_url,new_url,note\nhttps://acme.example/old,https://acme.example/new,\nhttps://acme.example/about,same,\n' > "$C/migration/redirects.csv"
$MIG map-check "$C" | grep -q "The map is ready to test"

echo "== research: this week's pick comes from the saved list, and a chosen line becomes a tracker row"
RS="$PY $SK/search-research/scripts/research.py"
mkdir -p "$C/research/2026-10-01"
printf 'id,group,lens,kind,key,page,weight,evidence,build,skill,first_seen,runs,status\nk00001,fix,keywords,striking-distance,dental implants cost,https://acme.example/implants,900,"position 8.4, 900 impressions",Improve the page that already ranks,seo-page,2026-10-01,1,new\ns00002,elsewhere,sources,list-to-join,healthlist.example/best-dentists,,2,Cited in 2 answers,Ask for a place on this list,link-building,2026-10-01,1,new\n' > "$C/research/2026-10-01/opportunities.csv"
$RS pick "$C" > "$TMP/pick.txt"
grep -q "dental implants cost" "$TMP/pick.txt"
$RS add "$C" k00001 --owner Claude > "$TMP/research-add.txt"
grep -q "research:k00001" "$C/tracker.csv"
$RS pick "$C" > "$TMP/pick2.txt"
if grep -q "dental implants cost" "$TMP/pick2.txt"; then echo "a line already in the plan was picked again"; exit 1; fi

echo "== monitoring: due list, enabling, schedule preview"
M="$PY $SK/search-monitoring/scripts/monitor.py"
$M due > "$TMP/due.txt"
grep -q "acme" "$TMP/due.txt"
grep -q "Research" "$TMP/due.txt"                            # a folder that uses research is reminded a month later
$M enable "$C" --panel-max 2 --engines chatgpt,aio > "$TMP/enable.json"
grep -q '"panel_engines": "chatgpt,aio"' "$TMP/enable.json"
$M list > "$TMP/list.txt"
grep -qF 'cap $2.00' "$TMP/list.txt"
if $M enable "$TMP" > /dev/null 2>&1; then echo "enabled a folder with no site"; exit 1; fi
$M schedule install --dry-run > "$TMP/schedule.txt"
grep -qE "com.seo-aeo-geo-kit.monitor|crontab_line" "$TMP/schedule.txt"
grep -q "monitor-job.py" "$TMP/schedule.txt"                 # the schedule runs the launcher, not a path that can move

echo "== the same skills installed as a Claude Code plugin (no ~/.claude/skills at all)"
export HOME="$TMP/home-plugin"
PLUGIN="$HOME/.claude/plugins/cache/seo-aeo-geo-kit/seo-aeo-geo-kit/1.0.0"
mkdir -p "$PLUGIN" "$HOME/.config/seo-aeo-geo-kit"
cp -R "$KIT/skills" "$KIT/.claude-plugin" "$PLUGIN/"
printf '{"version": 2, "plugins": {"seo-aeo-geo-kit@seo-aeo-geo-kit": [{"scope": "user", "installPath": "%s", "version": "1.0.0", "lastUpdated": "2026-12-09T00:00:00Z"}]}}\n' "$PLUGIN" \
  > "$HOME/.claude/plugins/installed_plugins.json"
$PY "$PLUGIN/skills/seo-client-setup/scripts/setup_check.py" --init --json > "$TMP/plugin-check.json" 2> "$TMP/plugin-init.txt"
grep -q "created from the example" "$TMP/plugin-init.txt"
test -f "$HOME/.config/seo-aeo-geo-kit/agency.json" && test -f "$HOME/.config/seo-aeo-geo-kit/setup-facts.md"
grep -q '"product-marketing"' "$TMP/plugin-check.json"        # third-party skills are reported missing...
if grep -q '"search-reporting"' "$TMP/plugin-check.json"; then echo "the kit's own skills were not found in the plugin"; exit 1; fi
$PY "$PLUGIN/skills/seo-client-setup/scripts/setup_check.py" --init > /dev/null 2> "$TMP/plugin-init2.txt"
grep -q "exists, left as is" "$TMP/plugin-init2.txt"         # a second --init never overwrites
uv run --quiet "$PLUGIN/skills/action-plan/scripts/tracker.py" --help > /dev/null
cp "$PLUGIN/skills/search-monitoring/scripts/job.py" "$HOME/.config/seo-aeo-geo-kit/monitor-job.py"
$PY "$HOME/.config/seo-aeo-geo-kit/monitor-job.py" "/nowhere/monitor.py" list > "$TMP/job.txt"   # the launcher finds the plugin's monitor.py
grep -qi "no clients" "$TMP/job.txt"

echo "OK: all smoke checks passed"
