---
name: search-monitoring
description: Keep watch on SEO, AEO and GEO clients between audits, and say what's due. Runs a free weekly check per client (Google clicks week on week, losing pages, queries that left the top 10, index status of the top pages, sitemap errors, robots.txt changes, whether Googlebot, Bingbot, GPTBot, OAI-SearchBot, ClaudeBot and PerplexityBot can reach the site), the monthly AI answer panel within a spending cap, writes alerts, and can schedule itself weekly. Use this whenever the user asks "what's due", "anything wrong with <client>", "did anything break", "check <client> this week", "monitor <client>", "set up monitoring", "schedule the checks", or wants to know which reports, panels, re-audits or client asks are overdue. Also run its due list at the start of a session in a client folder.
---

# Search monitoring

The step that used to rely on memory. A weekly check catches breakage early (a robots.txt change, a page dropping out of the index, a crawler getting blocked), the AI panel runs monthly inside a cap, and the due list says what each client needs next.

```bash
M="uv run --quiet --with requests --with google-auth python -I $HOME/.claude/skills/search-monitoring/scripts/monitor.py"
$M due                                   # every client: what's due or overdue
$M run --folder <folder> --weekly        # the free weekly check, now
$M enable <folder> --panel-max 1.00      # add a client to the scheduled runs
$M list
$M schedule install                      # weekly, Mondays 07:00 (macOS LaunchAgent; prints a crontab line on Linux)
$M schedule status | remove
```

## What the weekly check does (free)

| Check | Alerts when |
|---|---|
| Search Console clicks, the last 7 final days vs the 7 before, total and non-brand | Either falls by `alert_drop_pct` (25%) or more, from at least `min_clicks` (50) |
| Pages losing the most clicks; queries that left the top 10 | Reported, no alert (normal week-to-week movement) |
| URL Inspection of the top 20 pages by clicks (28 days) | A top page is no longer indexed |
| Sitemaps in Search Console | A sitemap has errors |
| robots.txt (status and a hash) | It changed since the last check, or returns 401, 403 or 5xx |
| The homepage requested as each crawler | A crawler that used to get a 200 now doesn't (the `server` header shows which layer answered) |

Output goes to the client folder: `monitoring/<date>-weekly.md`, `monitoring/state.json`, and new alerts at the top of `monitoring/alerts.md`. On macOS a desktop notification appears when there are alerts.

## The monthly AI panel (paid, capped)

`run` (without `--weekly`) also runs the ai-visibility panel when the last run is older than `panel_every_days` (30). It first does a free dry run, and skips with an alert if the estimate (about $0.008 an answer) is over the client's `panel_max_usd` or would leave the DataForSEO balance under $5. Then it scores the run against the previous one (`report.py --compare --json`) and logs it in the work log. Enabling a client with the panel on is the user's standing approval for these runs; ask before enabling, and say the monthly cost (20 questions x 4 engines is about $0.64).

## What's due

`due` scans the registered clients and every onboarded client folder under the `client_roots` in agency.json:
- Weekly check older than 8 days (registered clients)
- AI panel older than 30 days
- Last month's report not produced (from the 3rd of the month); the quarter's QBR after a quarter ends
- Targets not set
- Full analysis never run, or a re-audit due (over 90 days)
- Overdue plan rows, and client asks waiting more than 14 days
- Open alerts

Own sites outside the client roots appear once they're enabled.

## Handling an alert

1. Read the weekly report and the alert. Confirm it live before acting (open the page, request robots.txt, rerun the inspection).
2. If it's real, add a row to the plan through action-plan (`tracker.py log` and the fix loop), or tell the owner if it's theirs to fix (Cloudflare, hosting, Search Console).
3. Delete the alert from `alerts.md` once handled, and say what was done.

## Rules

- Never change a site, account or setting from here. Monitoring reads and reports; fixes go through action-plan with approval.
- The scheduled job runs `run --all` with the user's own keys; it spends only on clients enabled with the panel on, within their caps.
- Install the schedule only when the user asks. `schedule status` shows whether it's loaded; logs are in `~/Library/Logs/seo-aeo-geo-kit/monitor.log`.
