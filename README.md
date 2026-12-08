# seo-aeo-geo-kit

A Claude Code kit for auditing a website for **SEO** (ranking on Google and Bing), **AEO** (being the answer in AI Overviews and answer boxes) and **GEO** (being named and cited by ChatGPT, Perplexity, Gemini and Google AI Mode), then acting on what the audit finds. It was built from real client work, and every number in this README comes from those runs or from the providers' own pricing pages.

You get six skills of its own covering the whole engagement (set up, audit, act, monitor, report), an installer for the open-source skill packs it builds on, a client folder template, and the operating playbook. Claude does the analysis and the drafting; you and the client make the account changes and approve every fix.

## Quick start

1. **Install** (about 5 minutes; needs `git`, [uv](https://docs.astral.sh/uv/getting-started/installation/), [Claude Code](https://docs.claude.com/en/docs/claude-code/setup) and Node.js):
   ```bash
   git clone https://github.com/pravinemani5545/seo-aeo-geo-kit.git && cd seo-aeo-geo-kit && ./install.sh
   ```
2. **Set up once** (about an hour): fill `~/.config/seo-aeo-geo-kit/agency.json`, add the keys from `config/env.example` to `~/.env`, and create the Google service account. Step-by-step: [Global setup](#global-setup-once-per-operator).
3. **Restart Claude Code** and say "check my SEO setup". Fix whatever it lists under next steps.
4. **First client:** say "onboard https://client.com as a client", send the access email it writes, then "<client> sent access", then "run the full analysis for <client>".
5. **After the audit:** "set targets for <client>", "work on the action plan for <client>", and in the first week of each month "the <month> report for <client>".

## What to say to Claude

Every step is a plain request; the skill that handles it loads on its own. Start Claude Code inside a client's folder when you can, so it loads that client's context.

| Say | Skill | What happens | Writes |
|---|---|---|---|
| "check my SEO setup" | seo-client-setup | Live check of every key, account and skill; lists what's missing | Nothing |
| "onboard https://client.com as a client" | client-onboarding | Creates the folder, researches the site and listings, asks once for what it can't find | `CLAUDE.md`, `.agents/product-marketing.md`, access email |
| "<client> sent access" | seo-client-setup | Proves Search Console, GA4 and Bing access with real data; flags stray users | `access.md`, the site entry, `audits/<date>-setup/` |
| "draft buyer questions and competitors for <client>" | seo-client-setup | Builds the AI panel inputs from real searches (about $0.02) | `prompts.csv`, `competitors.txt`, `brand.json` |
| "run the full analysis for <client>" | seo-client-setup | Setup gate, 8 audit passes, AI panel, live verification, report, owner-by-owner plan | `audits/<date>-audit/`, `tracker.csv` |
| "set targets for <client>" | search-reporting | Measures baselines and proposes realistic and stretch targets for you to confirm | `targets.csv` |
| "work on the action plan for <client>", "do row 5", "mark 3 done" | action-plan | Routes the row to the right skill, shows the diff or draft, verifies live, logs it | `tracker.csv`, `worklog.csv` |
| "what's due", "anything wrong with <client>?" | search-monitoring | Overdue reports, panels, re-audits and client asks; the weekly check on demand | `monitoring/` |
| "monitor <client>", "schedule the checks" | search-monitoring | Adds the client to the weekly run (and the monthly panel, within a cap you set) | `~/.config/seo-aeo-geo-kit/monitoring.json` |
| "the November report for <client>" | search-reporting | Pulls the numbers, writes the story, renders a PDF and a cover email draft | `reports/YYYY-MM/` |
| "the Q4 QBR for <client>" | search-reporting | Quarterly business review: goals vs results, lessons, risks, next quarter | `reports/YYYY-Qn/` |
| "re-audit <client>" | seo-client-setup | The full analysis again, starting from the tracker's history | A new `audits/<date>-audit/` |

## How it works

```
GLOBAL SETUP (once per operator)          PER CLIENT
install.sh  ->  agency.json, ~/.env keys,  1  Onboard         client-onboarding writes CLAUDE.md and .agents/product-marketing.md
                Google service account     2  Access          the client grants Search Console, GA4, Tag Manager, CMS
                                           3  Connect         connect_site.py proves and records each connection
                                           4  Baseline        prompts.csv, competitors.txt, brand.json from real search data
                                           5  Full analysis   setup gate, 8 audit passes, AI answer panel, verify, report
                                                              -> FULL-AUDIT-REPORT.md and ACTION-PLAN.md (owners, deadlines)
                                           6  Targets         targets.csv: baselines, targets agreed with the client
                                           7  Act             action-plan: tracker.csv, each row routed, approved, verified, logged
                                           8  Monitor         search-monitoring: free weekly check, monthly AI panel, alerts, due list
                                           9  Report          search-reporting: monthly report and quarterly business review (PDF)
                                          10  Repeat          full re-audit each quarter; the tracker carries the history
```

## What's in the repo

| Path | What it is |
|---|---|
| `skills/seo-client-setup/` | Checks the shared setup, connects a client's Search Console, GA4 and Bing, drafts the buyer questions and competitor list, and runs the full analysis (`references/full-analysis.md`) |
| `skills/client-onboarding/` | Researches a client's website and public listings and writes their context files; holds the client folder template and `new_client.py` |
| `skills/ai-visibility/` | Asks every buyer question to four AI engines, stores each answer with its sources, and scores whether the brand is named and cited |
| `skills/action-plan/` | Turns an audit's ACTION-PLAN.md into a live tracker and works through it: routing, approvals, live verification, indexing, a work log |
| `skills/search-monitoring/` | The free weekly check, the capped monthly AI panel, alerts, a due list across clients, and a weekly schedule |
| `skills/search-reporting/` | Targets, the monthly client report and the quarterly business review, as PDF with charts, to agency reporting standards |
| `install.sh` | Installs the pinned third-party packs and the six skills above |
| `config/agency.example.json` | Who "we" are: your access email, your accounts, where client folders live |
| `config/env.example` | The global API keys, by name |
| `docs/playbook.md` | The 90-day plan, weekly rhythm, ranked skill stack and setup FAQ |
| `THIRD_PARTY.md` | Every third-party pack: pinned version, license, why it's needed |

## What you pay for

Prices checked on 2026-12-08 from the providers' own pages (sources at the end of this section).

| Item | Needed? | Cost | Notes |
|---|---|---|---|
| Claude plan with Claude Code | Required | Pro $20/month; Max $100/month (5x Pro's usage) or $200/month (20x) | A full analysis runs up to 8 audit passes in parallel plus background work, so it uses a lot of a plan's limits at once. Weekly client work fits Max better |
| DataForSEO | Required | Pay as you go. $50 minimum top-up, no subscription, balance never expires, $1 trial credit | One account covers every client. See the per-client costs below |
| Google Cloud: Search Console API, GA4 Data and Admin APIs, PageSpeed Insights and Chrome UX Report APIs | Required | Free within Google's quotas | One project, one API key, one service account for every client |
| Bing Webmaster Tools API | Required | Free | One key reads every site in your Bing login |
| Moz API | Optional | Free plan, 50 rows a month; paid from $20/month for 3,000 rows | A second backlink source and the Domain Authority score clients recognise |
| Pixabay API | Optional, for blog images | Free | |
| Gemini API | Optional | Free tier | Blog images and AI features |
| uv, Node.js, agent-browser, GitHub | Required tooling | Free | |

**Measured per-client DataForSEO costs** (from real runs, November and December 2026):

| Step | Cost |
|---|---|
| Baseline inputs (5 to 8 Google results pages, domain checks) | About $0.02 |
| Audit passes during the full analysis | $1 or less (a hard cap in the workflow) |
| AI answer panel | About $0.008 an answer. 20 questions x 4 engines = 80 answers, about $0.64. A 62-question run (310 answers) cost $2.56 |
| A full first audit, end to end | About $4 to $5 |
| Weekly monitoring check, monthly report, quarterly review | Free (Search Console, GA4, Bing and URL Inspection are free); `--links` adds referring domains for about $0.02 |
| Ongoing (monthly panel, checks, quarterly re-audits) | About $10 to $12 a month per client |

The workflow states the estimate before every paid call and asks before anything over $3 (your cap; change it in the request). DataForSEO calls also go through claude-seo's budget tool, which approves calls under $0.50 and asks above that.

**Skipped on purpose:** Ahrefs, Semrush, SE Ranking, Profound, Keywords Everywhere and paid Firecrawl. DataForSEO plus the free Google, Bing and Moz data covers what the workflow needs. claude-seo's `seo-ahrefs`, `seo-seranking` and `seo-profound` skills still work if a client already pays for one of those tools.

Sources: [DataForSEO minimum payment](https://dataforseo.com/help-center/minimum-payment), [DataForSEO LLM scraper pricing](https://dataforseo.com/pricing/ai-optimization/llm-scraper), [Claude Max plan pricing](https://support.claude.com/en/articles/11049744-how-much-does-the-max-plan-cost), [Claude plans](https://claude.com/pricing), [Moz API pricing](https://moz.com/products/api/pricing).

## Global setup (once per operator)

Everything here is shared by all clients. Per client, you only collect access grants and site IDs.

### 1. Install

```bash
git clone https://github.com/pravinemani5545/seo-aeo-geo-kit.git
cd seo-aeo-geo-kit
./install.sh
```

Prerequisites: `git` and [uv](https://docs.astral.sh/uv/getting-started/installation/) (every Python script runs through uv; nothing uses pip), [Claude Code](https://docs.claude.com/en/docs/claude-code/setup), and Node.js for agent-browser. The installer:

- installs claude-seo v2.6.2 (the `seo-*` skills, 21 audit agents and its own Python runtime), claude-blog v2.3.2 and 13 marketingskills skills at a pinned commit. See [THIRD_PARTY.md](THIRD_PARTY.md).
- copies this kit's six skills into `~/.claude/skills/`.
- creates `~/.config/seo-aeo-geo-kit/agency.json` from the example.
- backs up anything it replaces to `~/.claude/backups/`, and skips what's already installed. It's safe to rerun.

Optional: `npm i -g agent-browser && agent-browser install`, then `npx skills add vercel-labs/agent-browser`, for sites that render with JavaScript.

### 2. Agency file

Edit `~/.config/seo-aeo-geo-kit/agency.json`. It holds no secrets.

| Field | What it's for |
|---|---|
| `agency_name` | Signs the access-request email. Optional |
| `access_email` | The Google login clients add to Search Console, GA4, Tag Manager, Cloudflare and Business Profile. Create your Bing key under this login too |
| `our_accounts` | Every login that's yours. Anyone else found with access to a client's Bing is flagged for review |
| `client_roots` | Folders that hold client folders. The first is where new clients go |
| `teardowns_root` | Where earlier competitor and site research lives, if you keep any |
| `playbook_url` | Optional link to a playbook doc with a section per client; the audit reads the client's section first |
| `bing_login` | Optional: the Bing Webmaster login that owns your API key, if it isn't `access_email` |
| `brand_color`, `logo_path` | Optional: white-label the client reports (a hex color and a PNG, JPG or SVG logo) |

### 3. API keys in `~/.env`

Add the names from [`config/env.example`](config/env.example) to `~/.env`, `chmod 600 ~/.env`, and source it from your shell profile. Paste values straight into the file, never into a chat or a doc. The scripts read keys inside the script and redact them from everything they print.

| Key | Where to get it |
|---|---|
| `DATAFORSEO_USERNAME`, `DATAFORSEO_PASSWORD` | Sign up at dataforseo.com, top up $50, then API Access in the dashboard. These are the API login and API password, not your account password |
| `BING_WEBMASTER_API_KEY` | Sign in to Bing Webmaster Tools as your access email, then Settings, API access, generate |
| `MOZ_API_KEY` (optional) | moz.com, API, free plan. Copy the base64 token |
| `PIXABAY_API_KEY` (optional) | pixabay.com/api/docs after signing up |
| `GEMINI_API_KEY` (optional) | aistudio.google.com |

### 4. Google Cloud: one API key and one service account

claude-seo's guide walks through this step by step: run `/seo google setup` in Claude Code, or read `~/.claude/skills/seo-google/references/auth-setup.md`. In short:

1. Create a Google Cloud project.
2. Enable the Google Search Console API, Google Analytics Data API, PageSpeed Insights API and Chrome UX Report API. Also enable the Google Analytics Admin API: it lets `connect_site.py` find a client's GA4 property without asking them for the ID.
3. Create an API key restricted to PageSpeed Insights and Chrome UX Report.
4. Create a service account (no roles), add a JSON key, and save it as `~/.config/claude-seo/service_account.json` with `chmod 600`. Its `client_email` is the address every client adds to Search Console and GA4.
5. Write `~/.config/claude-seo/google-api.json`:
   ```json
   {
     "service_account_path": "~/.config/claude-seo/service_account.json",
     "api_key": "<GOOGLE_API_KEY>",
     "default_property": "",
     "sites": {}
   }
   ```
   `connect_site.py --write` adds each client to `sites` later.

### 5. DataForSEO connector (optional)

The kit's scripts call DataForSEO's REST API directly. The connector also lets Claude call it as a tool. This version reads the credentials from `~/.env` when it starts, so no second copy sits in a settings file:

```bash
curl -fsSL https://raw.githubusercontent.com/AgriciDaniel/claude-seo/v2.6.2/extensions/dataforseo/field-config.json \
  -o ~/.claude/skills/seo/dataforseo-field-config.json
claude mcp add -s user dataforseo \
  -e ENABLED_MODULES=SERP,KEYWORDS_DATA,ONPAGE,DATAFORSEO_LABS,BACKLINKS,DOMAIN_ANALYTICS,BUSINESS_DATA,CONTENT_ANALYSIS,AI_OPTIMIZATION \
  -e FIELD_CONFIG_PATH="$HOME/.claude/skills/seo/dataforseo-field-config.json" \
  -- bash -c 'eval "$(grep -E "^export DATAFORSEO_(USERNAME|PASSWORD)=" "$HOME/.env")"; exec npx -y dataforseo-mcp-server@2.8.10'
```

### 6. Check it

```bash
uv run --quiet --with requests --with google-auth python -I ~/.claude/skills/seo-client-setup/scripts/setup_check.py
```

It reads everything live and changes nothing: the agency file, which keys are present (never their values), the DataForSEO balance, the service account and what it can read, the Bing key's sites, the installed skills and claude-seo's runtime, then a table of every site it can see and the next steps. Or ask Claude: "check my SEO setup".

Then copy `~/.claude/skills/seo-client-setup/references/setup-facts.example.md` to `setup-facts.md` in the same folder and fill it in. It's your private record of where every key and login lives, and the skills read it first.

## Per-client setup

| Global (done once, above) | Per client |
|---|---|
| Skills, agency file, `~/.env` keys | A client folder with `CLAUDE.md` and `.agents/product-marketing.md` |
| One service account and one Google API key | The client adds the service account and your access email to Search Console (Full) and GA4 (Viewer), and sends the GA4 property ID |
| One Bing login and key | You import the client's site into your Bing login |
| One DataForSEO balance | A `sites` entry in `google-api.json` (written by `connect_site.py`) |
| | Buyer questions, competitor list, AI panel file |
| | Client-only tokens (CMS, Cloudflare, IndexNow) in the client folder's `.env`, never in `~/.env` |

### Steps

Start Claude Code anywhere. Once a client folder exists, starting it inside that folder loads the client's context automatically.

1. **Onboard.** Say "onboard https://client.com as a client". client-onboarding creates the folder (`new_client.py`), asks once for what it can't find, researches the site, its stack and its AI crawler access, and writes `CLAUDE.md` and `.agents/product-marketing.md` with sources and open questions for the client.
2. **Ask for access.** Send the folder's `access-request-email.md`, already filled with your emails. The client grants Search Console, GA4 (plus the property ID), Tag Manager read access, CMS access, read-only Cloudflare if Cloudflare proxies the site, and Business Profile manager access if they're local. Track it in `access.md`.
3. **Bing.** In Bing Webmaster Tools, signed in as your access email: Add site, Import from Google Search Console.
4. **Connect.** Say "<client> sent access". `connect_site.py` proves each connection with real data (28 days of Search Console clicks, a GA4 query, the Bing site list), lists stray Bing users to review, then records the site with `--write`.
5. **Baseline inputs.** Say "draft buyer questions and competitors for <client>". From 90 days of Search Console queries and live Google results (about $0.02), it writes `prompts.csv` (20 questions buyers ask AI assistants), `competitors.txt` (verified domains) and `brand.json` (the AI panel's names, domains and country). Questions are never reworded once used, because runs are compared question by question.

### Client folder

```
<client root>/<slug>/
  CLAUDE.md                      how we work with this client: business, stack, rules, people, access, log
  .agents/product-marketing.md   product, buyers, positioning, competitors, voice, proof
  .env                           chmod 600: CMS token, Cloudflare token, IndexNow key
  access.md                      access checklist with dates
  access-request-email.md        the email to send
  prompts.csv  competitors.txt  brand.json
  audits/<date>-setup/           connect.md, serp.json
  audits/<date>/                 AI panel: panel-raw.jsonl, panel.csv, panel-summary.md
  audits/<date>-audit/           00-setup-gate.md, known.md, findings/, FULL-AUDIT-REPORT.md, ACTION-PLAN.md
  tracker.csv  worklog.csv       live status of every action, and what was done when (action-plan)
  targets.csv                    baselines and agreed targets (search-reporting)
  monitoring/                    weekly checks, state.json, alerts.md (search-monitoring)
  reports/YYYY-MM/  YYYY-Qn/     data.json, report.md, report.html, report.pdf, email.md (search-reporting)
```

For your own sites, the same files go in the repo's `.agents/` folder; pass `--folder` to the scripts.

## Running the audit

Say: **"Run the full analysis for <client>"**. Claude follows `skills/seo-client-setup/references/full-analysis.md`:

| Phase | What happens | Writes |
|---|---|---|
| 0. Setup gate | Re-checks the context file, shared tools, site reachability, Search Console, GA4, Bing, stray users, buyer questions and panel files. Stops and lists who does what if a person is needed | `00-setup-gate.md` |
| 1. History | Settled facts, the last action plan item by item, open questions | `known.md` |
| 2. Audit passes, in parallel | Technical, content, schema, AI search (GEO), Google data, AI visibility and authority, search experience; plus local, ecommerce or backlinks when they apply | `findings/<pass>.md`, `raw/` |
| 3. AI answer panel, in the background | Every buyer question to ChatGPT, Google AI Mode, Perplexity and Gemini; named vs cited | `audits/<date>/panel-*` |
| 4. Verify | Every Critical and High finding re-checked live; scores checked against raw data | |
| 5. Report and plan | Health score with category weights, AI panel headline, top 5 issues, quick wins, then the owner-by-owner plan | `FULL-AUDIT-REPORT.md`, `ACTION-PLAN.md`, `audit-data.json` |
| 6. Hand off | Imports the plan into the tracker, proposes targets if none exist, offers monitoring, logs the run; a PDF if you ask (`google_report.py --type full`) | `tracker.csv`, `targets.csv` |

The whole run is read-only. Nothing on the site, in the code or in any account changes until you pick items from the plan.

## Targets

Right after the first audit, say **"set targets for <client>"**. search-reporting measures the baseline month (Search Console, GA4 including AI assistant visits, Bing, the AI panel) into `targets.csv`, proposes a realistic target and a stretch for each KPI from the client's starting point, and you confirm them with the client. It flags baselines that can't be trusted yet: analytics set up mid-month, or no key events tracked.

## Acting on the audit

Say **"work on the action plan for <client>"** or **"do row 5"**. The action-plan skill keeps `tracker.csv` (one row per action: priority, owner, due date, status) and `worklog.csv` (what was done, when, with proof). For each row it:

1. reads the evidence, then routes the work to the right skill:

| Kind of action in the plan | Skill |
|---|---|
| Code fixes: redirects, canonicals, robots.txt, headers, speed | Claude in the site's repo; `seo-technical` re-checks |
| Structured data | `seo-schema` |
| New or rewritten pages and posts | `seo-content-brief`, `blog-write`, `blog-rewrite`, `copywriting` |
| AI answer gaps: Access and Extract | `ai-seo`, `seo-geo`, `seo-agentic` |
| AI answer gaps: Corroborate (third-party mentions) | `link-building`, `directory-submissions`, `public-relations` |
| Comparison and alternatives pages | `competitors`, `seo-competitor-pages` |
| Citation assets and community | `free-tools`, `community-marketing` |
| Tracking problems | `conversion-tracking` |
| Local listings and Business Profile | `seo-local`, `seo-maps` |

2. gets approval: code shows the diff before any deploy, content shows the draft, outreach stays a draft until you say send, and account changes go to their owner as `waiting-client`
3. does it, marks it `done` with proof, re-checks it live (`verified`), submits changed URLs through IndexNow (`seo-bing`), puts Google's manual "Request indexing" on the owner's list, and refreshes a `seo-drift` baseline

The next re-audit starts from the tracker instead of rediscovering what changed. Rules the skills enforce: no fake reviews, testimonials, accounts or undisclosed posts, and the client is never ranked first on its own "best of" list.

## Monitoring

search-monitoring replaces remembering. Enable a client once (`monitor.py enable <folder> --panel-max 1.00`) and schedule the run (`monitor.py schedule install`: a macOS LaunchAgent, Mondays 07:00; it prints a crontab line on Linux). Each week, for free, it compares Google clicks week on week, inspects the index status of the top 20 pages, reads sitemap errors, watches robots.txt for changes, and requests the homepage as Googlebot, Bingbot, GPTBot, OAI-SearchBot, ClaudeBot and PerplexityBot. Alerts land in the client's `monitoring/alerts.md` with a desktop notification. Once a month it runs the AI panel within the client's spending cap and compares it with the last run.

Say **"what's due"** at any time: it lists, across every client, missing weekly checks, AI panels older than 30 days, monthly reports and quarterly reviews not produced, targets not set, re-audits due (over 90 days), overdue actions and client asks waiting more than two weeks.

## Reporting

search-reporting produces the two reports agencies send, following common SEO reporting practice (the sources are in `skills/search-reporting/references/report-standards.md`):

- **Monthly report** ("the November report for <client>"): the executive summary first, then a KPI scorecard (this month, last month, same month last year, target, status), 13 months of clicks split into brand and non-brand with numbered annotations (logged site work, Google core updates), the queries and pages that moved, AI search (AI assistant visits, named and cited rates by engine, share of voice, the independent sites engines cite), work completed, next month's priorities, what's needed from the client, and data notes.
- **Quarterly business review** ("the Q4 QBR for <client>"): goals against results month by month, initiatives and outcomes, what worked and what didn't, the audit score change, the AI visibility trend, risks, proposed targets for next quarter, and the decisions needed.

Scripts pull every number (`data.json` keeps them with their sources) and fill every table; Claude writes only the narrative, and rendering refuses until every narrative section is written. The output is a print-ready PDF with charts, an HTML copy and a cover email draft that is never sent automatically.

## Ongoing cadence

| When | What |
|---|---|
| Weekly (scheduled) | search-monitoring's check; one content task and two link actions from the tracker |
| Monthly | The AI panel (scheduled), the monthly report in the first week, technical audit and speed (`seo-audit`, `seo-unlighthouse`) |
| Quarterly | The full analysis again, then the QBR with next quarter's targets |

The 12-week plan, the weekly rhythm in detail and the setup FAQ (Cloudflare vs DNS vs host, why one service account covers every client, GA4 and Tag Manager) are in [docs/playbook.md](docs/playbook.md).

## Gotchas

- **Google hides result domains.** DataForSEO's live Google results often show `google.com` links instead of the ranking domain, so `verify_domains.py` confirms competitor domains, and positions come from Search Console.
- **"Create account" in GA4 or Tag Manager** means that login has no access; the property lives under someone else's login.
- **A `GTM-` ID isn't always an editable Tag Manager container.** Check before planning Tag Manager work.
- **Prefer a Domain property in Search Console** (`sc-domain:example.com`, a DNS TXT record): it covers every subdomain and protocol.
- **Bing site roles collect stray users** from old agencies and tools. `connect_site.py` lists them; removing one is the owner's call.
- **One AI panel run is noisy.** Answers are asked logged out, from one country, with no memory; percentages under about 30 answers are anecdotes.
- **GA4 set up mid-period gives partial numbers.** Reports and targets flag it ("GA4 data starts on ..."); reset baselines once a full month exists.
- **Rotate any key that was ever pasted into a chat or printed in a tool output.** Session transcripts keep it on disk. Paste keys straight into `~/.env` instead.
- **Uninstalling claude-seo deletes every `~/.claude/skills/seo-*` folder**, which includes a copied `seo-client-setup`. Rerun `./install.sh --skip-third-party` afterwards. With `--link` installs, only the symlink goes and your checkout keeps every file.

## Updating and removing

- **Update:** `git pull && ./install.sh`. It skips whatever is already current and backs up anything it replaces to `~/.claude/backups/`. Your `agency.json`, `~/.env`, `setup-facts.md` and client folders are never touched.
- **Check after updating:** say "check my SEO setup" (or run `setup_check.py`).
- **Remove the kit's skills:** delete `~/.claude/skills/{seo-client-setup,client-onboarding,ai-visibility,action-plan,search-monitoring,search-reporting}`, and run `monitor.py schedule remove` first if you scheduled monitoring. The third-party packs have their own uninstallers (see [THIRD_PARTY.md](THIRD_PARTY.md)).

## Maintaining the kit

If you maintain the kit, install with `./install.sh --link --skip-third-party`. The six kit skills become symlinks into your checkout, so every edit lands in git. Your own `setup-facts.md` and any `evals/` folders stay in the checkout but are gitignored.

Before every commit:
1. `bash tests/smoke.sh` (CI runs it on every push): compiles every script, installs the kit into a throwaway home, and exercises the setup check, the client template, the tracker, report rendering and monitoring without any accounts.
2. Keep personal and client details out of tracked files: emails, service accounts, project IDs, property IDs, client names and keys belong in `agency.json`, `setup-facts.md` or the client folders. Grep the staged files for them.
3. To move a third-party pin, follow "Updating a pin" in [THIRD_PARTY.md](THIRD_PARTY.md).

## License

MIT for this repo. The third-party packs keep their own licenses; see [THIRD_PARTY.md](THIRD_PARTY.md).
