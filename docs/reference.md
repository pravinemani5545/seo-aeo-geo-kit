# Reference

How to read the numbers, every file and its format, every command, and how to change the defaults.

Part of the [seo-aeo-geo-kit](../README.md) manual. All pages: [index](README.md).

On this page: [Reading the numbers](#reading-the-numbers) · [Files reference](#files-reference) · [Command reference](#command-reference) · [Customizing](#customizing)

## Reading the numbers

**Three ways an AI answer can involve the brand**
- **Named:** the answer mentions the brand in its own words.
- **Cited:** a brand page is one of the answer's sources. Cited without being named is common and worth much less.
- **Recommended:** after someone reads the answer, it really does put the brand forward. This comes from the review step, where each answer that names the brand gets a verdict (recommended, mentioned, negative, not us) and wrong facts are noted.

**Intervals.** "Named in 21 of 72 (29%; 95% interval 17% to 43%)" means the true rate for these questions is probably between 17% and 43%. A 20-question panel is a rough reading, and the interval says how rough. More questions or repeat runs (`--runs 3`) tighten it; each panel summary says how many would be needed.

**Change verdicts.** Comparing two runs on the same questions gives one of: `likely real` (the interval of the change excludes zero), `within noise`, `no change`, or `too few questions to tell`. Report a change to a client only when it is likely real, and confirm it on the next run before calling it a trend.

**Share of voice:** answers naming the brand, divided by those plus the answers naming each tracked competitor.

**Google's AI features** are reported apart from the assistants, from two sources:
- **Search Console's own count:** how often links to the site were shown in AI Overviews and AI Mode (impressions) and clicked, across every search by real users, with the pages shown most. This is the number to lead with. Google counts the two features together, and its API gives no queries or positions for them. On screen, Search Console's Insights report groups the questions its AI features answered with the site; someone signed in can read those out, and the monthly look by hand asks for it.
- **The panel's Google rows:** for the tracked questions only, whether an AI Overview shows, whether it names or cites the brand, and who it cites instead.

**A first-party number beats a sample.** Where an engine reports its own data (Search Console for Google, GA4 for visits, Bing's AI Performance and ChatGPT's Business Hub entered by hand), use it as the KPI. The panel is for what no dashboard shows: who is named instead, which sources the engines draw on, and whether an answer really recommends the brand.

**No single "AI score".** The kit prints measured rates with their intervals, and checks that passed or failed. Nothing published shows that a composite score predicts being cited; the [references](references.md#5-what-the-kit-refuses-and-the-evidence) list what the kit refuses and why.

**Local search.** For a business that serves a place, reports add a "Local search" section: the Business Profile's own numbers (calls, direction requests, website clicks, reviews), which you read off the profile's Performance screen and enter by hand, and how often the business is in Google's map pack on the tracked questions. The map pack depends on where the searcher stands; the panel asks from one location, so read it as a sample.

**Revenue.** If GA4 records purchases, reports pull purchase revenue and purchases for visits from organic search (GA4's Organic Search channel, which is every search engine) and from AI assistants, in the GA4 property's own currency, and a store's scorecard leads with revenue. A site that doesn't sell online never sees a zero revenue row.

**Rankings.** Search Console gives an average position per query. "Queries in the top 10" counts the queries the site appeared for whose average position rounds to 10 or better. Tracked keywords are matched to Search Console queries word for word.

**Site speed.** Reports show Core Web Vitals as Chrome measured them for real visitors (loading, responsiveness, visual stability), at the 75th percentile over 28 days, with Google's own "good" limits. It is one ranking signal among many, so treat a fail as a fix to schedule, not as the reason for a drop. A site with few Chrome visits has no reading, and the section is left out.

**Brand and non-brand.** Non-brand clicks, from searches that don't name the client, are the clearest sign that the work is reaching new buyers.

**Visits from AI assistants** rise as more people use assistants, whatever the site does. Reports say they "coincide with" the work; the panel's rates are the measure of the work.

**Target status:** Achieved, On track, At risk or Behind, from progress against the time elapsed. A quarter is judged on its last month, because targets are monthly figures.

The definitions are in [`skills/search-reporting/references/metrics.md`](../skills/search-reporting/references/metrics.md), the research behind the AI measurement in [`skills/ai-visibility/references/evidence.md`](../skills/ai-visibility/references/evidence.md).

## Files reference

### Your machine

| File | Holds |
|---|---|
| `~/.config/seo-aeo-geo-kit/agency.json` | Who you are: emails, client folders, report branding. No secrets |
| `~/.config/seo-aeo-geo-kit/monitoring.json` | Which clients are monitored, and each one's cap and thresholds |
| `~/.env` | API keys (chmod 600) |
| `~/.config/claude-seo/google-api.json` | Google API key, the service account's path, one entry per connected site |
| `~/.config/claude-seo/service_account.json` | The service account's private key (chmod 600) |
| `~/.config/claude-seo/dataforseo-ledger.json` | DataForSEO spend log |
| `~/.config/seo-aeo-geo-kit/setup-facts.md` | Your private notes on where everything lives |
| `~/.config/seo-aeo-geo-kit/monitor-job.py` | The scheduled job's launcher, written by `schedule install`. It finds the kit wherever it is installed, so an update never breaks the schedule |
| `~/Library/Logs/seo-aeo-geo-kit/monitor.log` | The scheduled job's output (macOS) |

### A client folder

```
<client root>/<slug>/
  CLAUDE.md                      how you work with this client: business, stack, rules, people, access, log
  .agents/product-marketing.md   product, buyers, positioning, competitors, voice, proof
  .env                           chmod 600: CMS token, Cloudflare token, IndexNow key
  access.md                      access checklist with dates
  access-request-email.md        the email to send
  prompts.csv                    buyer questions for the AI panel
  keywords.csv                   tracked searches
  competitors.txt                competitor domains
  brand.json                     the panel's names, domains, competitors, country and language
  tracker.csv  worklog.csv       status of every action; what was done, when
  targets.csv                    baselines and targets
  metrics-manual.csv             numbers entered by hand, by period
  audits/<date>-setup/           connect.md, serp.json
  audits/<date>/                 an AI panel run: panel-raw.jsonl, panel.csv, panel-summary.md and .json, panel-review.csv
  audits/<date>-audit/           a full analysis: 00-setup-gate.md, known.md, findings/, FULL-AUDIT-REPORT.md, ACTION-PLAN.md
  monitoring/                    <date>-weekly.md, <date>-panel.md, alerts.md, state.json, ai-crawlers.json
  research/<date>/               only if you use research: opportunities.md and .csv; research/state.json remembers findings between runs
  migration/                     only for a site move: baseline.csv, redirects.csv, check-<date>.md and .csv, watch-<date>.md
  reports/<YYYY-MM>/  <YYYY-Qn>/ data.json, skeleton.md, report.md, report.html, report.pdf, email.md
```

### File formats

| File | Columns or fields |
|---|---|
| `prompts.csv` | `question,intent,priority,group`. Intent: `best-of`, `compare`, `cost`, `how-to`, `rules`, `branded`. Priority 1 to 3. Group: `core`, or a section name |
| `keywords.csv` | `keyword,page,priority,notes`. The keyword as Search Console shows it (lowercase). Priority 1 keywords raise alerts |
| `competitors.txt` | One per line: `domain`, `domain  # Name` or `Name=domain`. `#` lines are headings |
| `brand.json` | `country`, `location_code`, `language_code`, `any_names`, `own_domains`, `competitors` (name to domains); optional `brands` (sections), `gemini_model`, `perplexity_model`, `claude_model` |
| `tracker.csv` | `id,audit,priority,action,owner,due,status,status_date,evidence,notes`. Status: `open`, `in-progress`, `waiting-client`, `blocked`, `done`, `verified`, `wont-do`, `superseded` |
| `worklog.csv` | `date,id,type,summary,urls,by,proof`. Type: `code`, `content`, `schema`, `technical`, `outreach`, `listing`, `tracking`, `indexing`, `account`, `decision`, `status`, `report`, `monitoring` |
| `targets.csv` | `metric,baseline,baseline_period,target,stretch,due,owner,notes`. Rates are fractions (0.35 is 35%) |
| `metrics-manual.csv` | `period,metric,value` |
| `panel-review.csv` | `question,engine,run,verdict,facts,note,excerpt`. Verdict: `recommended`, `mentioned`, `negative`, `not-us`. Facts: `wrong` or empty |
| `migration/redirects.csv` | `old_url,new_url,note`. `new_url` is a full URL, `same` (the URL stays) or `gone` (removed on purpose; it should return 404 or 410) |
| `migration/baseline.csv` | `url,clicks,impressions,sources,status,location,indexable,canonical,title`: each URL before the move. `location` is where a URL that already redirected ended up |
| `ACTION-PLAN.md` | Sections `## Critical`, `## High`, `## Medium`, `## Low`, `## Leave alone`, each a table `# \| Action \| Owner \| Due \| Evidence` |

## Command reference

You rarely need these: asking Claude runs them. They are here for scripting and for checking what a request does. Every script has `--help`, nothing here changes a site or an account, and the Cost column is what a run spends at DataForSEO.

Every script runs as `uv run --quiet <script> <arguments>`. Each declares the Python version and packages it needs, and uv fetches them on first use. The command works from any folder, including inside a client's own Python project, and leaves nothing behind there.

Paths are relative to the folder that holds the skills: `~/.claude/skills/` after the installer or the skills CLI, or the plugin's own `skills/` folder (`setup_check.py` prints it as "Kit skills folder").

<details>
<summary><b>seo-client-setup</b>: setup check, connecting a site, baseline inputs</summary>

Run with `uv run --quiet <script>`.

| Command | Does | Cost |
|---|---|---|
| `seo-client-setup/scripts/setup_check.py [--init] [--deep] [--json]` | Checks the whole shared setup live. `--init` first creates your config files from the examples if they are missing. `--deep` also tests the Moz key (uses one Moz row) | Free |
| `seo-client-setup/scripts/connect_site.py DOMAIN [--ga4 ID] [--folder PATH] [--known EMAILS] [--write] [--json]` | Proves Search Console, GA4 and Bing access. Without `--write` nothing changes. `--known` lists the client's own emails so they aren't flagged | Free |
| `seo-client-setup/scripts/query_evidence.py DOMAIN [--names "Brand,Other"] [--folder PATH] [--days 90] [--limit 30] [--json]` | Sorts the site's Search Console queries into questions people type, buying searches, other and brand: the evidence for `prompts.csv` and `keywords.csv` | Free |
| `seo-client-setup/scripts/serp_landscape.py "search one" "search two" --location "City,Region,Country" [--language en] [--yes] [--no-ai-overview] [--out FILE]` | Google's results for buying searches: who shows, AI Overviews, People Also Ask. Stops for approval above the budget threshold unless `--yes` | About $0.002 to $0.004 a search |
| `seo-client-setup/scripts/verify_domains.py "Name=domain.com" ...` | Confirms a domain belongs to the business | Free |
| `seo-client-setup/scripts/ai_panel_prep.py FOLDER --names "Brand,Other" --domains site.com [--country CC] [--language xx] [--location-code N] [--group core] [--write]` | Builds `brand.json` and brings `prompts.csv` into the panel's format. Any country and language DataForSEO supports | Free |
| `client-onboarding/scripts/new_client.py SLUG [--root PATH]` | Creates a client folder from the template | Free |

</details>

<details>
<summary><b>ai-visibility</b>: the AI panel</summary>

Run with `uv run --quiet <script>`.

| Command | Does | Cost |
|---|---|---|
| `ai-visibility/scripts/panel.py FOLDER --dry-run` | Counts the calls and estimates the cost | Free |
| `ai-visibility/scripts/panel.py FOLDER [--engines LIST] [--runs N] [--group NAME] [--limit N] [--max-usd 3]` | Asks the questions. Engines: `chatgpt`, `aimode`, `perplexity`, `gemini`, `aio` (default: those five), `claude`. Resumes if interrupted; failed answers are retried on the next run. Stops before spending when the estimate is over `--max-usd` | See the cost table |
| `ai-visibility/scripts/report.py FOLDER [DATE] [--compare DATE] [--json] [--review] [--print-json] [--answers TEXT]` | Scores a run. `--answers` prints in full every stored answer whose question contains the text, for checking facts. `--compare` tests the change against an earlier run, `--json` also writes the numbers as a file, `--review` writes the review file, `--print-json` prints the numbers and writes nothing | Free |

</details>

<details>
<summary><b>action-plan</b>: the tracker</summary>

Run with `uv run --quiet action-plan/scripts/tracker.py <command>`. `--folder` defaults to the current directory.

| Command | Does |
|---|---|
| `import <folder>/audits/<date>-audit/ACTION-PLAN.md` | Loads a plan. Older plans' open rows become `superseded`; re-importing the same plan keeps statuses |
| `next [--n 5] [--owner TEXT]` | The next open rows by priority, then due date |
| `list [--status a,b] [--owner TEXT] [--priority high] [--all]` | Rows, filtered |
| `set ID STATUS [--note TEXT] [--proof TEXT]` | Changes a row's status and logs it. `ID` is the row number (`5`, `L2`), or `<audit>:<id>` for an older plan |
| `log ID "summary" --type TYPE [--urls U,U] [--proof TEXT] [--date D]` | Adds to the work log. `ID` can be `-` for work not tied to a row |
| `add "ACTION" [--priority medium] [--owner TEXT] [--due DATE] [--evidence TEXT] [--note TEXT]` | Adds a row between audits (an alert, a research pick, a client request). Its id is `A1`, `A2`, ... in the current plan |
| `summary [--month YYYY-MM] [--json]` | Progress, work done, what waits on the client, what is overdue |

</details>

<details>
<summary><b>search-monitoring</b>: weekly checks, the scheduled panel, server logs</summary>

Run with `uv run --quiet search-monitoring/scripts/monitor.py <command>`.

| Command | Does | Cost |
|---|---|---|
| `due [--folder FOLDER] [--json]` | What every client needs next, or one client with `--folder` | Free |
| `run --folder FOLDER --weekly` | The weekly check now: Google clicks, Google's AI features, tracked keywords, index status, sitemaps, GA4 visits and key events, Bing clicks, index and snippet tags, robots.txt, crawler access | Free |
| `run --folder FOLDER --panel` | The AI panel now, within the cap. Writes `monitoring/<date>-panel.md` | The panel |
| `run --folder FOLDER` | Both for an enabled client (the panel only when it is due). For a folder that was never enabled, the weekly check only | Free unless a panel is due |
| `run --all` | What the schedule runs: weekly checks, and the panel for clients where it's due | Panels when due |
| `enable FOLDER [--panel-max 1.50] [--engines LIST] [--panel \| --no-panel] [--alert-drop 25] [--min-clicks 50]` | Adds a client to the scheduled runs. Run it again to change one setting; the others stay as they were | Starts the monthly panel, unless `--no-panel` |
| `disable FOLDER`, `list` | Removes a client; shows who is enabled | Free |
| `schedule install [--weekday 1] [--hour 7]`, `schedule status`, `schedule remove` | The weekly job: a LaunchAgent on macOS, a printed crontab line on Linux. `--dry-run` shows it without installing | Free |

`uv run --quiet search-monitoring/scripts/crawler_hits.py LOG [LOG ...] --folder FOLDER [--since D] [--until D] [--json]` counts AI crawler requests in access logs (combined format or JSON lines; `.gz` works; `-` reads stdin). Free.

</details>

<details>
<summary><b>search-reporting</b>: targets and reports</summary>

Run with `uv run --quiet search-reporting/scripts/<script>`.

| Command | Does | Cost |
|---|---|---|
| `targets.py init FOLDER [--month YYYY-MM] [--metrics a,b] [--due DATE] [--force]` | Measures baselines and writes `targets.csv` | Free |
| `targets.py set FOLDER METRIC [--target N] [--stretch N] [--due DATE] [--owner TEXT] [--notes TEXT] [--baseline N]` | Sets a target. A metric added later gets a measured baseline | Free |
| `targets.py status FOLDER [--month YYYY-MM]` | Each target's status | Free |
| `report_data.py FOLDER --month YYYY-MM` or `--quarter YYYY-Qn` `[--manual name=value] [--links] [--domain D]` | Pulls the numbers; writes `data.json` and `skeleton.md` | Free; `--links` about $0.02 |
| `render.py FOLDER/reports/PERIOD [--draft] [--paper Letter\|A4] [--no-pdf]` | Renders `report.md` to HTML and PDF, and drafts the cover email | Free |

</details>

<details>
<summary><b>search-research</b>: what to build next (optional)</summary>

Run with `uv run --quiet search-research/scripts/research.py <command>`. Free and read-only.

| Command | Does |
|---|---|
| `run FOLDER [--only keywords\|prompts\|sources] [--min-impressions 30] [--min-answers 2] [--domain D] [--json]` | Reads Search Console (28 days against the 28 before, and 90 days of searches) and the latest AI panel run in the folder. Writes `research/<date>/opportunities.md` and `.csv`, and remembers each finding in `research/state.json` |
| `pick FOLDER [--n 3] [--json]` | This week's short list from the latest run: the strongest finding not yet in the plan from each part of the list |
| `add FOLDER ID [ID ...] [--owner NAME] [--priority medium]` | Turns chosen findings into tracker rows, with their evidence |

</details>

<details>
<summary><b>site-migration</b>: redesigns, platform changes, domain moves</summary>

Run with `uv run --quiet site-migration/scripts/migration.py <command>`. All free and read-only. `map-check` needs no network and no packages; the other three run in `migration_net.py`, which `migration.py` starts for you.

| Command | Does |
|---|---|
| `baseline FOLDER [--months 16] [--sitemap URL] [--urls FILE] [--limit 2000] [--no-fetch] [--domain D]` | Records every URL from Search Console, the sitemap and your lists, with clicks and what each returns now. Starts or extends the redirect map; rows you filled in are kept |
| `map-check FOLDER` | Checks the map without a request: undecided URLs, chains, loops, duplicates, many pages sent to the homepage. Exits with an error while anything blocks a launch |
| `check FOLDER [--host STAGING] [--limit N] [--json]` | Requests every decided row and judges the redirect and the page it ends on. `--host` runs the same map against a staging host. Exits with an error while a row fails |
| `watch FOLDER --launched YYYY-MM-DD [--new-domain D]` | After launch: clicks before and after for the site and each mapped URL, and index status of the top new URLs |

</details>

## Customizing

| To change | Do this |
|---|---|
| The KPIs in the scorecard | `targets.py init <folder> --metrics manual:leads,nonbrand_clicks,queries_top10,ai_named_rate`, or add one with `targets.py set`. Keys are in `metrics.md` |
| Numbers from a CRM or another analytics tool | `report_data.py ... --manual leads=14 --manual sessions=2300`, then make `manual:leads` a target |
| Bing's AI citations, ChatGPT's Business Hub numbers | Read them off the dashboard each month: `--manual bing_ai_citations=210 --manual chatgpt_mentions=95`. Neither has an API yet |
| The number of sites linking in, from Search Console's Links report | Read it once a month: `--manual gsc_linking_sites=37`. The API doesn't return it |
| A local business's Business Profile numbers | `--manual gbp_calls=46 --manual gbp_directions=88 --manual gbp_website_clicks=131 --manual gbp_reviews=214 --manual gbp_rating=4.8`. They fill the report's "Local search" section. All names are in `metrics.md` |
| Report logo, color and paper size | `logo_path`, `brand_color`, `report_paper` in `agency.json` |
| The AI engines asked | `panel.py --engines chatgpt,aimode,perplexity,aio`, or per monitored client: `monitor.py enable <folder> --engines ...` |
| A cheaper or different model | `"gemini_model"`, `"perplexity_model"`, `"claude_model"` in the client's `brand.json` |
| Tighter AI numbers | More questions in `prompts.csv` (add to the end), or `panel.py --runs 3`. The panel summary says how many you need |
| A client's country or language | `ai_panel_prep.py --country DE --language de` when you first build `brand.json`. It is fixed after the first panel run |
| Alert thresholds and the panel cap | `monitor.py enable <folder> --alert-drop 30 --min-clicks 100 --panel-max 3` |
| When the schedule runs | `monitor.py schedule install --weekday 5 --hour 9` |
| Where new clients go | The first entry of `client_roots` in `agency.json` |
