---
name: search-monitoring
description: Keeps watch on SEO, AEO and GEO clients between audits and says what's due. Runs a free weekly check per client (Google clicks and AI-feature impressions week on week, losing pages, tracked keywords, index status of the top pages, sitemap errors, robots.txt changes, whether search and AI crawlers can reach the site, overlapping Google updates), the monthly AI answer panel within a spending cap, counts AI crawler and AI assistant requests in server logs, writes alerts, and can schedule itself weekly. Use this whenever the user asks "what's due", "anything wrong with this client", "did anything break", "check this client this week", "monitor this client", "set up monitoring", "schedule the checks", "are AI bots crawling the site", "analyze these server logs", or which reports, panels, re-audits or client asks are overdue. Also run its due list at the start of a session in a client folder. Not for a one-off audit (use seo-client-setup) or a before and after of one page (use seo-drift).
license: MIT
compatibility: Built for Claude Code on macOS or Linux (Windows through WSL). Runs its scripts with uv and needs network access, a Google service account with Search Console access, and the kit's other skills next to it. The schedule is a LaunchAgent on macOS and a crontab line on Linux.
metadata:
  version: "1.1.0"
  source: https://github.com/pravinemani5545/seo-aeo-geo-kit
---

# Search monitoring

The step that used to rely on memory. A weekly check catches breakage early (a robots.txt change, a page dropping out of the index, a crawler getting blocked, a money keyword slipping), the AI panel runs monthly inside a cap, server logs show whether AI assistants really fetch the site, and the due list says what each client needs next.

Run `monitor.py` as `uv run --quiet "${CLAUDE_SKILL_DIR}/scripts/monitor.py" <command>`. `${CLAUDE_SKILL_DIR}` is this skill's folder. If it appears here as that literal text rather than a path, use the base directory the skill was loaded from.

```bash
monitor.py due                                   # every client: what's due or overdue (--folder <folder> for one client)
monitor.py run --folder <folder> --weekly        # the free weekly check, now
monitor.py run --folder <folder> --panel         # the AI panel now, within the cap
monitor.py enable <folder> --panel-max 1.50      # add a client to the scheduled runs (--no-panel: weekly check only)
monitor.py list
monitor.py schedule install                      # weekly, Mondays 07:00 (macOS LaunchAgent; prints a crontab line on Linux)
monitor.py schedule status | remove

uv run --quiet "${CLAUDE_SKILL_DIR}/scripts/crawler_hits.py" <log files> --folder <folder>
```

## What the weekly check does (free)

| Check | Alerts when |
|---|---|
| Search Console clicks, the last 7 final days vs the 7 before, total and non-brand | Either falls by `alert_drop_pct` (25%) or more, from at least `min_clicks` (50) |
| Impressions and clicks in Google's AI features (AI Overviews and AI Mode), from Search Console | They go from 100 or more impressions to none: the property may have been excluded from Search generative AI features, or its pages may have stopped allowing snippets |
| Google ranking updates that began in the last three weeks (Google's Search Status Dashboard) | Added to a click-drop alert: an update's effect can't be fixed page by page, so look at competitors first |
| Pages losing the most clicks; queries that left the top 10 | Reported, no alert (normal week-to-week movement) |
| Tracked keywords (`keywords.csv`), the last 28 days vs the 28 before | A priority-1 keyword drops 5 positions or more, or leaves the top 10 |
| URL Inspection of the top 20 pages by clicks (28 days) | A top page is no longer indexed |
| Sitemaps in Search Console | A sitemap has errors |
| GA4 visits (all channels and organic search) and key events, and Bing clicks, for the same two weeks | Key events go from five or more to none (a form, a button or its tracking probably broke), or visits go to none (the tag is gone) |
| Index and snippet tags on the homepage and the top five pages: the `robots` and `googlebot` meta tags and the `X-Robots-Tag` header | A page is set to `noindex`, `nosnippet` or `max-snippet:0`. Said once, and again only if it changes. A page that allows no snippet can't be used in Google's AI features |
| robots.txt (status and a hash) | It changed since the last check, or returns 401, 403 or 5xx |
| The homepage requested as each crawler | A crawler doesn't get a 200: on the first check as "may be blocked", later when it changed (the `server` header shows which layer answered) |

Output goes to the client folder: `monitoring/<date>-weekly.md`, `monitoring/state.json`, and new alerts at the top of `monitoring/alerts.md`. On macOS a desktop notification appears when there are alerts.

Two limits to say out loud. The check sees a page the way a crawler's request does, so it can't tell that a form stopped sending: the key-events row is the only sign, and it needs GA4 key events to exist. And it is weekly: for a site that must never be down, the owner wants an uptime monitor from their host or a monitoring service as well.

## The monthly AI panel (paid, capped)

`run` (without `--weekly`) also runs the ai-visibility panel when the last run is older than `panel_every_days` (30), for a client that was enabled with the panel on. For a folder that was never enabled, `run --folder` does the free weekly check only; the panel runs only when asked for with `--panel`, and its report goes to `monitoring/<date>-panel.md`.
- It first does a free dry run, and skips with an alert if the estimate is over the client's `panel_max_usd` (default $1.50) or would leave the DataForSEO balance under $5.
- The estimate uses the cost of the client's own last run: about $0.95 for 20 questions on the five default engines.
- Then it scores the run against the previous one, with intervals and a verdict on the change, and logs it in the work log. Review the answers afterwards (`report.py --review`, in the ai-visibility skill).
- `enable --engines chatgpt,aimode,perplexity,aio` sets a client's engines (to drop Gemini, the most expensive, or add `claude`).

Enabling a client with the panel on is the user's standing approval for these runs. Ask before enabling, and say the monthly cost.

## AI crawler hits from server logs

Whether crawlers *can* reach the site is the weekly check. Whether they *do*, and which pages AI assistants fetch for people, is in the logs:

```bash
uv run --quiet "${CLAUDE_SKILL_DIR}/scripts/crawler_hits.py" access.log access.log.1.gz --folder <folder>
```

- **Reads:** combined or common access logs (nginx, Apache, most hosts) and JSON-lines logs (Vercel log drains, Cloudflare Logpush, most log shippers). Gzipped files work; `-` reads stdin.
- **Groups each bot by purpose:**
  - `user`: fetched because a person asked an assistant (ChatGPT-User, Claude-User, Perplexity-User, Google-Agent, meta-externalfetcher, MistralAI-User, DuckAssistBot). This is the clearest sign that answers are built from the site.
  - `search`: builds an AI search index (OAI-SearchBot, Claude-SearchBot, PerplexityBot)
  - `training`: may train models (GPTBot, ClaudeBot, meta-externalagent, CCBot)
  - `classic`: Googlebot, bingbot, Applebot, whose index also feeds AI Overviews, AI Mode and Copilot
- **Reports:** requests by bot and purpose, the pages fetched most for users, bots getting errors on 20% or more of their requests ("possibly blocked"), and other bots it saw but doesn't classify.
- **Writes:** `monitoring/ai-crawlers.json` (daily counts, merged with earlier runs; a day seen again keeps its larger count per bot, so feeding the same log twice, or a log that covers part of a day, never lowers a count) and a dated report. Monthly reports include the counts on their own.
- **Getting logs:** export access logs from the host or CDN for the period. The owner of that account does the export; never ask for a hosting password.
- **Limits:** a user agent can be faked and IP ranges aren't checked, so small counts mean little. `Google-Extended` and `Applebot-Extended` are robots.txt tokens, not crawlers, and never appear in logs.
- **robots.txt doesn't bind every fetcher.** Fetches made for a user may skip it: OpenAI says robots.txt rules "may not apply" to ChatGPT-User, and Perplexity says Perplexity-User "generally ignores" them. Blocking those takes a firewall rule at the CDN or host. Crawlers that build search indexes or training sets (OAI-SearchBot, GPTBot, ClaudeBot, Claude-SearchBot, PerplexityBot) do follow robots.txt.

Bot names come from each operator's documentation: [OpenAI](https://developers.openai.com/api/docs/bots), [Anthropic](https://support.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler), [Perplexity](https://docs.perplexity.ai/docs/resources/perplexity-crawlers), [Google](https://developers.google.com/crawling/docs/crawlers-fetchers/overview-google-crawlers), [Meta](https://developers.facebook.com/docs/sharing/webmasters/web-crawlers), [Apple](https://support.apple.com/en-us/119829), [Mistral](https://docs.mistral.ai/robots), [DuckDuckGo](https://duckduckgo.com/duckduckgo-help-pages/results/duckassistbot), [Common Crawl](https://commoncrawl.org/ccbot).

## What's due

`due` scans the registered clients and every onboarded client folder under the `client_roots` in agency.json:
- Weekly check older than 8 days (registered clients)
- AI panel older than 30 days
- Last month's report not produced (from the 3rd of the month); the quarter's QBR after a quarter ends
- Targets not set
- Full analysis never run, or a re-audit due (over 90 days)
- Search Console by hand, when the work log has no such entry in the last 35 days (see below)
- Research, 30 days after the last run, and only for a folder that has used the search-research skill
- Overdue plan rows, and client asks waiting more than 14 days
- Open alerts

Own sites outside the client roots appear once they're enabled.

## Search Console by hand, once a month

Some of what Search Console knows is on its screens and not in its API, so someone with the login reads it. It takes five minutes:

| Screen | Read | Then |
|---|---|---|
| Security & Manual actions: Manual actions, Security issues | Both should say "No issues detected" | Anything else is the top priority: tell the owner today and add a Critical row to the plan |
| Links: External links, "Top linking sites", More | The number of sites in the full list, and any new ones near the top | `report_data.py <folder> --month YYYY-MM --manual gsc_linking_sites=N` (search-reporting), so reports show it |
| Insights | The AI query groups: which kinds of questions Google's AI features answered with the site, and the share of impressions | Ideas for `prompts.csv` and for content. The API gives totals and pages only |
| Settings: Crawl stats | Host status, and any jump in errors or response time | A host problem is the owner's to fix: tell them |
| Settings | The property is still included in Search generative AI features | If it was switched off, ask why before anything else |

Then log it, which is what clears it from the due list:

```bash
uv run --quiet "${CLAUDE_SKILL_DIR}/../action-plan/scripts/tracker.py" log - "Search Console by hand: no manual actions or security issues, 37 linking sites" --type monitoring --folder <folder>
```

The summary must start with "Search Console by hand". If the user can't log in to the property, the client reads the screens and sends screenshots.

## Handling an alert

1. Read the weekly report and the alert. Confirm it live before acting (open the page, request robots.txt, rerun the inspection).
2. If it's real, add a row to the plan through action-plan (`tracker.py add "<what to fix>" --priority high --evidence monitoring/<date>-weekly.md`, then the fix loop), or tell the owner if it's theirs to fix (Cloudflare, hosting, Search Console).
3. Delete the alert from `alerts.md` once handled, and say what was done.

## Rules

- Never change a site, account or setting from here. Monitoring reads and reports; fixes go through action-plan with approval.
- The scheduled job runs `run --all` with the user's own keys; it spends only on clients enabled with the panel on, within their caps.
- Install the schedule only when the user asks. `schedule status` shows whether it's loaded; logs are in `~/Library/Logs/seo-aeo-geo-kit/monitor.log`. The schedule runs a small launcher (`~/.config/seo-aeo-geo-kit/monitor-job.py`) that finds the kit wherever it is installed, so it survives kit updates.
- The scheduled job doesn't inherit your shell's environment: keep the keys it needs in `~/.env`.
