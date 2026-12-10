# seo-aeo-geo-kit

[![smoke](https://github.com/pravinemani5545/seo-aeo-geo-kit/actions/workflows/smoke.yml/badge.svg)](https://github.com/pravinemani5545/seo-aeo-geo-kit/actions/workflows/smoke.yml)

A Claude Code kit that runs a whole search engagement for a website: set the client up, audit the site, act on the audit, watch for problems, and report to the client.

- **SEO:** ranking on Google and Bing.
- **AEO:** being the answer in Google's AI Overviews and answer boxes.
- **GEO:** being named and cited by ChatGPT, Perplexity, Gemini, Claude and Google AI Mode.

Claude does the analysis and the drafting. You and the client make the account changes and approve every fix. The kit was built from real client work, and every cost in this README was measured on real runs or taken from the provider's own pricing page.

**Install** with one command, then say "check my SEO setup" in Claude Code:

```bash
git clone https://github.com/pravinemani5545/seo-aeo-geo-kit.git && cd seo-aeo-geo-kit && ./install.sh
```

Or as a plugin, from inside Claude Code: `/plugin install seo-aeo-geo-kit --marketplace pravinemani5545/seo-aeo-geo-kit`. The [Install](#install) section compares the three routes.

![Page 1 of the sample monthly report](docs/sample/report-page-1.png)

*Page 1 of the [sample report](docs/sample/report.pdf), built from made-up data by `tests/make_sample.py`.*

## Contents

1. [What you get](#what-you-get)
2. [Requirements and limits](#requirements-and-limits)
3. [Quick start](#quick-start)
4. [What you pay for](#what-you-pay-for)
5. [Install](#install)
6. [One-time setup](#one-time-setup)
7. [Setting up a client](#setting-up-a-client)
8. [The workflow, step by step](#the-workflow-step-by-step)
9. [A worked example: the first 90 days](#a-worked-example-the-first-90-days)
10. [What to say to Claude](#what-to-say-to-claude)
11. [Reading the numbers](#reading-the-numbers)
12. [Files reference](#files-reference)
13. [Command reference](#command-reference)
14. [Customizing](#customizing)
15. [Security and privacy](#security-and-privacy)
16. [Troubleshooting](#troubleshooting)
17. [Updating and removing](#updating-and-removing)
18. [Maintaining the kit](#maintaining-the-kit)

More: [the 90-day playbook](docs/playbook.md), [references: the repos and sources behind the kit](docs/references.md), [what the kit covers and what it leaves out](docs/coverage.md), [third-party packs](THIRD_PARTY.md), [changelog](CHANGELOG.md), [contributing](CONTRIBUTING.md), [security](SECURITY.md), [working on the kit](AGENTS.md).

## What you get

Six skills of the kit's own, which Claude Code loads on its own when a request matches:

| Skill | What it does |
|---|---|
| `client-onboarding` | Researches a client's website and public listings and writes their context files. Holds the client folder template |
| `seo-client-setup` | Checks your shared setup, connects a client's Search Console, GA4 and Bing, drafts the buyer questions, tracked keywords and competitor list, and runs the full analysis |
| `ai-visibility` | Asks every buyer question to the AI engines, stores each answer with its sources, and scores whether the brand is named, cited and recommended, with 95% intervals |
| `action-plan` | Turns an audit's plan into a live tracker and works through it: the right skill for each row, your approval, a live re-check, a work log |
| `search-monitoring` | A free weekly check (Google clicks, Google's AI features, tracked keywords, index status, crawler access), the monthly AI panel inside a spending cap, AI crawler hits from server logs, alerts, and a list of what's due across clients |
| `search-reporting` | Targets, the monthly client report and the quarterly business review, as a PDF with charts. Includes Google's own count of clicks and impressions from its AI features |

Plus:
- `install.sh`, which installs the kit and the three open-source skill packs it builds on, at pinned versions: [claude-seo](https://github.com/AgriciDaniel/claude-seo) (the audit passes and Google tooling), [claude-blog](https://github.com/AgriciDaniel/claude-blog) (writing) and 13 skills from [marketingskills](https://github.com/coreyhaines31/marketingskills). Details in [THIRD_PARTY.md](THIRD_PARTY.md).
- A client folder template, config examples, [the playbook](docs/playbook.md), a test suite and routing evals.
- A plugin manifest, so the six skills also install through Claude Code's plugin system or `npx skills add`.

What the kit measures, and where each number comes from:

| Question | Source | Cost |
|---|---|---|
| Do we rank, and for what? | Search Console: clicks, queries by position, tracked keywords | Free |
| Does Google's AI show us? | Search Console's own count of clicks and impressions in AI Overviews and AI Mode, for every search | Free |
| Do AI assistants name, cite and recommend us, and who instead? | The AI panel: tracked buyer questions asked to ChatGPT, Google AI Mode, Perplexity, Gemini and Google's AI Overviews, with 95% intervals | About $0.95 a run |
| Do AI answers send people? | GA4: visits from AI assistants and the pages they land on | Free |
| Can the engines fetch the site, and do they? | The weekly crawler check, and AI crawler hits from server logs | Free |
| Did the work get done? | The tracker and the work log | Free |

How the pieces fit:

```
ONCE PER OPERATOR                       PER CLIENT
install.sh                              1  Onboard          context files from the website
agency.json, keys, Google service       2  Access           the client grants Search Console, GA4, CMS
account, Bing                           3  Connect          each connection proved with real data
                                        4  Baseline inputs  buyer questions, tracked keywords, competitors
                                        5  Full analysis    setup gate, audit passes, AI panel, report, action plan
                                        6  Targets          baselines measured, targets agreed
                                        7  Act              each plan row: right skill, approval, verify, log
                                        8  Monitor          weekly check, monthly AI panel, alerts, what's due
                                        9  Report           monthly report, quarterly business review
                                       10  Re-audit         each quarter, starting from the tracker's history
```

## Requirements and limits

**You need**

| | |
|---|---|
| A computer | macOS or Linux. The whole kit is tested on macOS; the kit's own skills are tested on Linux on every push. Windows only through WSL, untested |
| Tools | `git`, [uv](https://docs.astral.sh/uv/getting-started/installation/), [Claude Code](https://code.claude.com/docs/en/setup) (2.1.275 or later for the one-line plugin install), Node.js. Chrome, Chromium or Edge for PDFs (the Chromium that claude-seo installs also works) |
| Accounts | A Claude plan that includes Claude Code; a DataForSEO account (paid as you go); a Google account for a free Cloud project; a Bing Webmaster Tools login |
| From each client | Search Console access. GA4, Bing, their CMS and a Business Profile are optional but each unlocks part of the work |

**Limits to know before you start**

- **Google and Bing only for search data.** Rankings and clicks come from Search Console and Bing Webmaster Tools.
- **Google's AI-feature numbers start on 2026-05-18,** the first day Search Console has them, and count AI Overviews and AI Mode together. Google gives no queries for them, so the AI panel covers which questions and who is named instead.
- **GA4 for visits and conversions.** For a client on another analytics tool, enter those numbers by hand as `manual:` metrics; everything else still works.
- **Any country and language DataForSEO supports** for the AI panel, but brand names are matched as whole words, which suits languages written with spaces. Chinese, Japanese and Korean names are matched anywhere in the text.
- **Report labels are in English.** Claude can write the narrative in the client's language.
- **AI answers are measured without an account or history,** from one country. Real users' answers differ. Every report says so.
- **Nothing is published or changed without a person.** Code deploys, CMS publishing, account settings and outreach are drafted and wait for approval.
- **Scheduling is built for macOS** (a LaunchAgent). On Linux the kit prints a crontab line for you to add.

## Quick start

1. **Install:**
   ```bash
   git clone https://github.com/pravinemani5545/seo-aeo-geo-kit.git && cd seo-aeo-geo-kit && ./install.sh
   ```
   Other routes (plugin, `npx skills add`) are under [Install](#install).
2. **Set up once** (plan for about an hour, mostly creating accounts): fill in `~/.config/seo-aeo-geo-kit/agency.json`, add your keys, and create the Google service account. See [One-time setup](#one-time-setup).
3. **Restart Claude Code** and say "check my SEO setup". It checks everything live and lists what's left to do, in order. Fix whatever it lists under next steps.
4. **First client:** say "onboard https://client.com as a client". Send the access email it writes. When the client has granted access: "client.com sent access", then "run the full analysis for client.com".
5. **After the audit:** "set targets", "work on the action plan", "monitor this client", and in the first week of each month "the monthly report".

## What you pay for

Prices checked on 2026-12-09.

| Item | Needed? | Cost | Notes |
|---|---|---|---|
| Claude plan with Claude Code | Required | Pro $20 a month ($17 billed yearly); Max $100 (5x Pro's usage); Ultra $200 (10x Pro's weekly usage, no 5-hour limit) | A full analysis runs up to 8 audit passes in parallel, so it uses a lot of a plan's limits at once. Weekly client work fits Max better |
| DataForSEO | Required | Pay as you go: $50 minimum top-up, no subscription, the balance never expires, $1 trial credit | One account covers every client |
| Google Cloud: Search Console, GA4 Data and Admin, PageSpeed Insights and Chrome UX Report APIs | Required | Free within Google's quotas | One project, one API key, one service account for every client |
| Bing Webmaster Tools API | Required | Free | One key reads every site in your Bing login |
| Moz API | Optional | Free plan, 50 rows a month | A second link source and the Domain Authority score |
| Pixabay, Gemini | Optional | Free | Images for blog posts |

**DataForSEO costs per client, measured on real runs in November and December 2026:**

| Step | Cost |
|---|---|
| Baseline inputs (5 to 8 Google results pages, domain checks) | About $0.02 |
| AI panel, 20 questions on the five default engines | About $0.95 |
| The same with Claude added | About $1.20 |
| A full first audit, end to end | About $4 to $5 |
| Weekly check, monthly report, quarterly review | Free |
| `--links` on a report (referring domains) | About $0.02 |
| A typical month on the default cadence (a panel each month, a re-audit each quarter) | About $2.50 |

AI panel cost per answer: ChatGPT $0.0024, Google AI Mode $0.004, Perplexity $0.006, Gemini $0.031, Google results with the AI Overview $0.004, Claude $0.0125. Gemini is about two thirds of a default run; `"gemini_model"` in `brand.json` picks a cheaper model, and `--engines` leaves one out.

Spending guards: every paid step prints its estimate first. The full analysis asks before going over $3. Scheduled panels are capped per client ($1.50 by default) and are skipped if they would leave under $5 in your DataForSEO balance. Spend is logged in claude-seo's DataForSEO log (`~/.config/claude-seo/dataforseo-ledger.json`).

**Skipped on purpose:** Ahrefs, Semrush, SE Ranking, Profound, Keywords Everywhere and paid Firecrawl. DataForSEO plus the free Google, Bing and Moz data covers what the workflow needs. claude-seo's `seo-ahrefs`, `seo-seranking` and `seo-profound` skills still work if a client already pays for one of those tools.

Sources: [DataForSEO minimum payment](https://dataforseo.com/help-center/minimum-payment), [Claude plans](https://claude.com/pricing), [the Max plan](https://support.claude.com/en/articles/11049741-what-is-the-max-plan), [Moz API pricing](https://moz.com/products/api/pricing).

## Install

Three routes. All of them end with the same six skills; they differ in who keeps them up to date.

| Route | Best when | Installs |
|---|---|---|
| **A. The installer** (recommended) | You want everything in one step, at the versions the workflow was tested on | The six kit skills, the three third-party packs, your config files |
| **B. Claude Code plugin** | You manage your skills as plugins and want `/plugin` to update the kit | The six kit skills. Run the installer once for the packs |
| **C. `npx skills add`** | You use the skills CLI, or want the skills in another agent too | The six kit skills. Run the installer once for the packs |

Pick one route for the kit's own skills. Installing them twice (say, the installer and the plugin) makes every skill appear twice. Each route is run from an empty home folder before a release; the full installer takes about a minute.

### A. The installer

```bash
git clone https://github.com/pravinemani5545/seo-aeo-geo-kit.git
cd seo-aeo-geo-kit
./install.sh
```

The installer:
- checks for `git` and `uv` (it stops without them) and warns if Claude Code, Node.js or agent-browser are missing. It installs no system packages and never uses pip.
- installs claude-seo v2.6.2 (the `seo` skill, 34 `seo-*` skills, 21 audit agents and its own Python runtime), claude-blog v2.3.2 and 13 marketingskills skills at release v2.14.53.
- copies the kit's six skills into `~/.claude/skills/`.
- creates `~/.config/seo-aeo-geo-kit/agency.json` and `setup-facts.md` from their examples.
- backs up anything it replaces to `~/.claude/backups/`, and skips what is already installed. It is safe to rerun.

| Option | Does |
|---|---|
| `--skip-third-party` | Only the kit's own skills and your config files |
| `--third-party-only` | Only the three packs and your config files: for routes B and C |
| `--link` | Symlinks the kit's skills to your checkout instead of copying, so your edits are git changes (for maintainers) |

### B. Claude Code plugin

In Claude Code (2.1.275 or later):

```
/plugin install seo-aeo-geo-kit --marketplace pravinemani5545/seo-aeo-geo-kit
```

On older versions, in two steps: `/plugin marketplace add pravinemani5545/seo-aeo-geo-kit`, then `/plugin install seo-aeo-geo-kit@seo-aeo-geo-kit`. From a terminal, the same commands start with `claude plugin`.

Then install the third-party packs once:

```bash
git clone https://github.com/pravinemani5545/seo-aeo-geo-kit.git && cd seo-aeo-geo-kit && ./install.sh --third-party-only
```

As a plugin the skills are named `seo-aeo-geo-kit:<skill>` (for example `/seo-aeo-geo-kit:search-reporting`); plain requests load them exactly as before. Claude Code does not update third-party plugins on its own unless you turn auto-update on for the marketplace in `/plugin`.

### C. The skills CLI

```bash
npx skills add pravinemani5545/seo-aeo-geo-kit --skill '*' -g -a claude-code -y
```

Install all six: they use each other's scripts. Then install the third-party packs once, as under B.

### After any route

- Optional, for sites that render with JavaScript: `npm i -g agent-browser && agent-browser install`, then `npx skills add vercel-labs/agent-browser`.
- Restart Claude Code so it loads the new skills, and say **"check my SEO setup"**. On a fresh install it creates your config files, then lists what is still missing, in order.

## One-time setup

Everything here is shared by all your clients.

### 1. Agency file

Edit `~/.config/seo-aeo-geo-kit/agency.json`. The installer creates it; after a plugin or skills CLI install, "check my SEO setup" does. It holds no secrets.

| Field | What it's for |
|---|---|
| `agency_name` | Signs the access-request email and the reports. Optional |
| `access_email` | The Google login clients add to Search Console, GA4, Tag Manager, Cloudflare and Business Profile |
| `bing_login` | The Bing Webmaster login that owns your API key, if it isn't `access_email` |
| `our_accounts` | Every login that's yours. Anyone else found with access to a client's Bing is flagged for review |
| `client_roots` | Folders that hold client folders. The first is where new clients go |
| `teardowns_root` | Where earlier competitor and site research lives, if you keep any |
| `playbook_url` | Optional link to your own playbook doc with a section per client; the audit reads the client's section first |
| `brand_color`, `logo_path` | The accent color (hex) and logo (PNG, JPG or SVG) on client reports |
| `report_paper` | `Letter` or `A4` |

### 2. Keys

Put the keys from [`env.example`](skills/seo-client-setup/assets/env.example) in `~/.env` (then `chmod 600 ~/.env`), or export the same names in your environment. A name set in both places is read from the environment. Paste values straight into the file, never into a chat or a doc.

| Key | Needed? | Where to get it |
|---|---|---|
| `DATAFORSEO_USERNAME`, `DATAFORSEO_PASSWORD` | Required | Sign up at dataforseo.com, top up, then API Access in the dashboard. These are the API login and API password, not your account password |
| `BING_WEBMASTER_API_KEY` | Required | Bing Webmaster Tools, signed in as your Bing login: Settings, API access, generate |
| `MOZ_API_KEY` | Optional | moz.com, API, free plan. Copy the base64 token |
| `PIXABAY_API_KEY` | Optional | pixabay.com/api/docs after signing up |
| `GEMINI_API_KEY` | Optional | aistudio.google.com |

If you plan to schedule monitoring, keep the keys in `~/.env`: a scheduled job doesn't see your shell's environment.

### 3. Google Cloud: one API key and one service account

claude-seo walks through this step by step: run `/seo google setup` in Claude Code, or read `~/.claude/skills/seo-google/references/auth-setup.md`. In short:

1. Create a Google Cloud project at console.cloud.google.com.
2. In APIs and Services, Library, enable: Google Search Console API, Google Analytics Data API, Google Analytics Admin API, PageSpeed Insights API and Chrome UX Report API. The Admin API lets the kit find a client's GA4 property without asking them for its ID.
3. In Credentials, create an API key and restrict it to PageSpeed Insights and Chrome UX Report.
4. In IAM and Admin, Service Accounts, create a service account with no roles. Add a JSON key and save it as `~/.config/claude-seo/service_account.json`, then `chmod 600` it. Its `client_email` is the address every client adds to Search Console and GA4.
5. Write `~/.config/claude-seo/google-api.json`:
   ```json
   {
     "service_account_path": "~/.config/claude-seo/service_account.json",
     "api_key": "<GOOGLE_API_KEY>",
     "default_property": "",
     "sites": {}
   }
   ```
   The kit adds each client to `sites` when it connects them.

One service account covers every client: it can read only what each client shares with it. Don't reuse a service account from one client's own Google Cloud project, because other clients would see that client's name in the email.

### 4. Bing

Sign in to Bing Webmaster Tools with your Bing login and create the API key (step 2). Per client, you import their site from Search Console; there is nothing else to set up here.

### 5. DataForSEO connector (optional)

The kit's scripts call DataForSEO's REST API directly. The connector also lets Claude call it as a tool during audits. This form reads the credentials from `~/.env` when it starts, so no second copy sits in a settings file:

```bash
curl -fsSL https://raw.githubusercontent.com/AgriciDaniel/claude-seo/v2.6.2/extensions/dataforseo/field-config.json \
  -o ~/.claude/skills/seo/dataforseo-field-config.json
claude mcp add -s user dataforseo \
  -e ENABLED_MODULES=SERP,KEYWORDS_DATA,ONPAGE,DATAFORSEO_LABS,BACKLINKS,DOMAIN_ANALYTICS,BUSINESS_DATA,CONTENT_ANALYSIS,AI_OPTIMIZATION \
  -e FIELD_CONFIG_PATH="$HOME/.claude/skills/seo/dataforseo-field-config.json" \
  -- bash -c 'eval "$(grep -E "^export DATAFORSEO_(USERNAME|PASSWORD)=" "$HOME/.env")"; exec npx -y dataforseo-mcp-server@2.8.10'
```

### 6. Check it

Say "check my SEO setup". Or run it yourself (this path is for routes A and C; a plugin keeps its scripts in its own folder, so ask Claude there):

```bash
uv run --quiet --with requests --with google-auth python -I ~/.claude/skills/seo-client-setup/scripts/setup_check.py
```

It reads everything live and changes nothing: the agency file, which keys are set (never their values), the DataForSEO balance, the service account and what it can read, the Bing key's sites, the installed skills and claude-seo's runtime wherever they are installed, then a table of every site it can see and the next steps. With `--init` it first creates the agency file and your setup notes from their examples if they don't exist; it never overwrites one.

### 7. Your setup notes

Fill in `~/.config/seo-aeo-geo-kit/setup-facts.md` as you go. It's your private record of where every key and login lives, and the skills read it first. It sits with your config, outside the kit, so it is never part of the repo and no update replaces it.

## Setting up a client

| Shared by all clients (done once, above) | Per client |
|---|---|
| Skills, agency file, keys | A client folder with `CLAUDE.md` and `.agents/product-marketing.md` |
| One service account and one Google API key | The client adds the service account and your access email to Search Console (Full) and GA4 (Viewer) |
| One Bing login and key | You import the client's site into your Bing login |
| One DataForSEO balance | An entry for the site in `google-api.json`, written when you connect it |
| | Buyer questions, tracked keywords, competitors, the AI panel's market |
| | Client-only tokens (CMS, Cloudflare, IndexNow) in the client folder's `.env`, never in `~/.env` |

Steps 1 to 4 of the workflow below do all of this. Start Claude Code anywhere for step 1; afterwards, start it inside the client's folder so it loads that client's context.

For your own sites, the same files go in the site repo's `.agents/` folder instead of a client folder.

## The workflow, step by step

### 1. Onboard

- **Say:** "onboard https://client.com as a client"
- **What happens:** `client-onboarding` creates the folder from the template, asks you once for whatever it can't find (the website is the only thing it must have), and researches the site: what they sell, to whom, the stack, the tracking, and whether AI crawlers can reach the site at each layer (code, CDN, host). It also reads public listings and reviews.
- **Writes:** `CLAUDE.md` (how you work with this client), `.agents/product-marketing.md` (product, buyers, positioning, competitors, voice, proof, with sources), `access-request-email.md` filled with your emails, and a list of open questions for the client.
- **Cost:** free.

### 2. Get access

- **You do:** send `access-request-email.md`. The client adds your service account and access email to Search Console (Full) and GA4 (Viewer), sends the GA4 property ID, and grants what applies of Tag Manager (read), the CMS, Cloudflare (read-only, only if Cloudflare proxies the site) and Business Profile (manager).
- **You do:** in Bing Webmaster Tools, Add site, Import from Google Search Console.
- **Tracks it:** `access.md` in the client folder.

### 3. Connect

- **Say:** "client.com sent access"
- **What happens:** `connect_site.py` proves each connection with real data: 28 days of Search Console clicks and top queries, how many of those came from Google's AI features, a GA4 query, the Bing site list. It lists anyone with Bing access who isn't you or the client. Then it records the site.
- **Writes:** the site's entry in `google-api.json`, dates in `access.md`, `audits/<date>-setup/connect.md`.
- **Never:** adds or removes users, or signs in for anyone. Those are the owner's to do.
- **Cost:** free.

### 4. Baseline inputs

- **Say:** "draft buyer questions, keywords and competitors for client.com"
- **What happens:** `query_evidence.py` sorts 90 days of Search Console queries into the questions people type (the nearest evidence of what they ask an AI assistant), the buying searches and the rest. From those and live Google results for the main buying searches, it drafts:
  - `prompts.csv`: 20 questions buyers ask AI assistants, each traced to a real search
  - `keywords.csv`: 10 to 30 searches the client most wants to rank for, with the page meant to rank and a priority
  - `competitors.txt`: competitor domains, each confirmed
  - `brand.json`: the AI panel's names, domains, competitors, country and language
- **You approve:** the lists. Once a question or keyword is in use it is never reworded, only added to, because every later run is compared with the first.
- **Cost:** about $0.02.

### 5. Full analysis

- **Say:** "run the full analysis for client.com"
- **What happens**, following `skills/seo-client-setup/references/full-analysis.md`:

| Phase | What happens | Writes |
|---|---|---|
| 0. Setup gate | Re-checks the context files, shared tools, the site, Search Console, GA4, Bing, the baseline inputs. Stops and says who does what if a person is needed | `00-setup-gate.md` |
| 1. History | Settled facts, the last plan row by row from the tracker, open questions | `known.md` |
| 2. Audit passes, in parallel | Technical, content, schema, AI search, Google data, AI visibility and authority, search experience; plus local, ecommerce or links when they apply | `findings/<pass>.md`, `raw/` |
| 3. AI panel, in the background | Every buyer question to ChatGPT, Google AI Mode, Perplexity and Gemini, and Google's results page for each (AI Overview, rank, featured snippet) | `audits/<date>/panel-*` |
| 4. Verify | Every Critical and High finding re-checked live | |
| 5. Report and plan | Verified issues by severity, the measured AI numbers, top issues, quick wins, then the plan with owners and due dates. The audit's checklist score is shown as a rough index, never as a result | `FULL-AUDIT-REPORT.md`, `ACTION-PLAN.md` |
| 6. Hand off | Imports the plan into the tracker, proposes targets, offers monitoring | `tracker.csv` |

- **You approve:** nothing yet. The whole run is read-only: nothing on the site, in the code or in any account changes.
- **Cost:** about $4 to $5 for a first audit. It asks before going over $3 in one go.

### 6. Targets

- **Say:** "set targets for client.com"
- **What happens:** `search-reporting` measures the baseline month and proposes a realistic target and a stretch for 5 to 7 KPIs, business outcomes first. It flags baselines that can't be trusted yet (analytics set up mid-month, no conversions tracked).
- **You approve:** the targets, with the client.
- **Writes:** `targets.csv`.
- **Cost:** free.

### 7. Act

- **Say:** "work on the action plan", "do row 5", "mark 3 done", "what's left?"
- **What happens:** for each row, `action-plan` reads the evidence, hands the work to the skill for that kind of work, shows you the result, then logs it and re-checks it live.

| Kind of action | Skill |
|---|---|
| Code: redirects, canonicals, robots.txt, headers, speed | Claude in the site's repo; `seo-technical` re-checks |
| Structured data | `seo-schema` |
| New or rewritten pages and posts | `seo-content-brief`, `blog-write`, `blog-rewrite`, `copywriting` |
| AI answers: can bots fetch it, does the page answer plainly | `ai-seo`, `seo-geo`, `seo-agentic` |
| AI answers: do other sites vouch for the brand | `link-building`, `directory-submissions`, `public-relations` |
| Wrong facts about the brand in AI answers | `ai-seo`, then the page or listing at fault |
| Comparison and alternatives pages | `competitors`, `seo-competitor-pages` |
| Free tools and other assets worth citing; community presence | `free-tools`, `community-marketing` |
| Tracking problems | `conversion-tracking` |
| Local listings and Business Profile | `seo-local`, `seo-maps` |
| A tracked keyword slipping; titles and snippets | `seo-page`, `seo-sxo`, `seo-google` |

- **You approve:** every change. Code shows the diff before any deploy. Content shows the draft. Outreach stays a draft until you say send. Account changes go to their owner and wait as `waiting-client`.
- **A changed page is left alone for 28 days,** unless something broke, so the next check can tell what the change did.
- **Writes:** `tracker.csv` (status of every row) and `worklog.csv` (what was done, when, with proof).
- **Rules the skills enforce:** no fake reviews, testimonials, accounts or undisclosed posts; no paid followed links; no promised lift in a plan or a report; the client is never ranked first on its own "best of" list.

### 8. Monitor

- **Say:** "monitor this client", "schedule the checks", "what's due?", "anything wrong this week?"
- **What happens:**
  - **Weekly, free:** Google clicks week on week, impressions and clicks in Google's AI features, tracked keywords, the index status of the top 20 pages, sitemap errors, robots.txt changes, and whether Googlebot, Bingbot, GPTBot, OAI-SearchBot, ClaudeBot and PerplexityBot can reach the site. A click drop that overlaps a Google ranking update says so.
  - **Monthly, paid:** the AI panel, inside the client's cap, compared with the last run.
  - **On request, free:** AI crawler hits from server logs you export: which bots visit, and which pages AI assistants fetch for people.
  - **"What's due":** missing weekly checks, panels older than 30 days, reports and quarterly reviews not produced, targets not set, re-audits due, overdue actions, client asks waiting more than two weeks.
- **You approve:** enabling a client (it starts the monthly panel spend) and installing the schedule.
- **Writes:** `monitoring/` in the client folder; alerts at the top of `monitoring/alerts.md`.

### 9. Report

- **Say:** "the November report for client.com", "the Q4 QBR for client.com". If the client gave you numbers the kit can't pull, say them too: "leads were 14".
- **What happens:** scripts pull every number and fill every table. Claude writes the narrative: the summary, the reason behind each big move, the next steps and the one thing you need from the client. Rendering refuses until every narrative part is written.
- **The monthly report contains:** executive summary; scorecard against targets (this month, last month, same month last year); 13 months of clicks with numbered events (your site changes, Google core updates); rankings (queries by position, tracked keywords); what moved; AI assistants (visits and where they land, crawler hits, named and cited rates with intervals, the change verdict, who is named instead, sources); Google's AI features (Search Console's clicks and impressions, the pages shown most, and AI Overviews on the tracked questions); work completed; next month; needs from you; data notes; appendix.
- **The quarterly review contains:** goals against results month by month; the quarter in numbers; initiatives and outcomes; what worked and what didn't; audit score change; AI visibility across panel runs; risks; proposed targets; decisions and asks.
- **You approve:** the report before it goes anywhere. The cover email is a draft; nothing is sent for you.
- **Writes:** `reports/<period>/report.pdf`, `report.html`, `report.md`, `data.json`, `email.md`.
- **Cost:** free.

### 10. Re-audit

- **Say:** "re-audit client.com" (each quarter, before the quarterly review)
- **What happens:** the full analysis again. It starts from the tracker, so it reports what was fixed, what is still open and what is new, and the new plan replaces the old one's open rows.

## A worked example: the first 90 days

For "Acme Dental", a made-up client. What you type is in quotes.

| When | You | Result |
|---|---|---|
| Day 0 | "onboard https://acme.example as a client" | Folder, context files, access email |
| Day 0 | Send the email | |
| Day 3 | "acme sent access" | Search Console, GA4 and Bing proved and recorded |
| Day 3 | "draft buyer questions, keywords and competitors for acme" | 20 questions, 15 keywords, 8 competitors. You review them with the client |
| Day 4 | "run the full analysis for acme" | Audit report, action plan of about 25 rows, first AI panel. About $5 |
| Day 4 | "set targets for acme" | Baselines and proposed targets; you agree them with the client |
| Day 4 | "monitor acme" then "schedule the checks" | Weekly check every Monday, panel monthly |
| Days 5 to 30 | "work on the action plan" a few times a week | Critical and High rows done, each approved, verified, logged |
| Each Monday | "what's due?" | Alerts and anything overdue |
| Day 33 | "the monthly report for acme" | PDF and cover email draft. You send it |
| Days 30 to 85 | Keep working the plan; two more monthly reports | The second panel run shows whether AI visibility moved, with a verdict |
| Day 88 | "re-audit acme" | New audit, score change, new plan |
| Day 90 | "the quarterly review for acme" | QBR with next quarter's targets |

The day-by-day plan behind this, and the weekly rhythm, are in [docs/playbook.md](docs/playbook.md).

## What to say to Claude

Every step is a plain request. The skill that handles it loads on its own.

| Say | Skill |
|---|---|
| "check my SEO setup" | `seo-client-setup` |
| "onboard https://client.com as a client" | `client-onboarding` |
| "client.com sent access" / "is client.com connected?" | `seo-client-setup` |
| "draft buyer questions, keywords and competitors for client.com" / "what do people ask about us on Google?" | `seo-client-setup` |
| "run the full analysis for client.com" / "re-audit client.com" | `seo-client-setup` |
| "do we show up in ChatGPT for client.com?" / "run the AI panel" / "is that change real?" | `ai-visibility` |
| "review the panel answers" | `ai-visibility` |
| "set targets for client.com" | `search-reporting` |
| "work on the action plan" / "do row 5" / "mark 3 done" / "what's left?" | `action-plan` |
| "what's due?" / "anything wrong with client.com?" / "monitor client.com" / "schedule the checks" | `search-monitoring` |
| "are AI bots crawling the site? here are the logs" | `search-monitoring` |
| "the November report for client.com" / "the Q4 QBR" | `search-reporting` |

## Reading the numbers

**Three ways an AI answer can involve the brand**
- **Named:** the answer mentions the brand in its own words.
- **Cited:** a brand page is one of the answer's sources. Cited without being named is common and worth much less.
- **Recommended:** after someone reads the answer, it really does put the brand forward. This comes from the review step, where each answer that names the brand gets a verdict (recommended, mentioned, negative, not us) and wrong facts are noted.

**Intervals.** "Named in 21 of 72 (29%; 95% interval 17% to 43%)" means the true rate for these questions is probably between 17% and 43%. A 20-question panel is a rough reading, and the interval says how rough. More questions or repeat runs (`--runs 3`) tighten it; each panel summary says how many would be needed.

**Change verdicts.** Comparing two runs on the same questions gives one of: `likely real` (the interval of the change excludes zero), `within noise`, `no change`, or `too few questions to tell`. Report a change to a client only when it is likely real, and confirm it on the next run before calling it a trend.

**Share of voice:** answers naming the brand, divided by those plus the answers naming each tracked competitor.

**Google's AI features** are reported apart from the assistants, from two sources:
- **Search Console's own count:** how often links to the site were shown in AI Overviews and AI Mode (impressions) and clicked, across every search by real users, with the pages shown most. This is the number to lead with. Google counts the two features together and gives no queries or positions for them.
- **The panel's Google rows:** for the tracked questions only, whether an AI Overview shows, whether it names or cites the brand, and who it cites instead.

**A first-party number beats a sample.** Where an engine reports its own data (Search Console for Google, GA4 for visits, Bing's AI Performance and ChatGPT's Business Hub entered by hand), use it as the KPI. The panel is for what no dashboard shows: who is named instead, which sources the engines draw on, and whether an answer really recommends the brand.

**No single "AI score".** The kit prints measured rates with their intervals, and checks that passed or failed. Nothing published shows that a composite score predicts being cited; the [references](docs/references.md#5-what-the-kit-refuses-and-the-evidence) list what the kit refuses and why.

**Rankings.** Search Console gives an average position per query. "Queries in the top 10" counts the queries the site appeared for whose average position rounds to 10 or better. Tracked keywords are matched to Search Console queries word for word.

**Brand and non-brand.** Non-brand clicks, from searches that don't name the client, are the clearest sign that the work is reaching new buyers.

**Visits from AI assistants** rise as more people use assistants, whatever the site does. Reports say they "coincide with" the work; the panel's rates are the measure of the work.

**Target status:** Achieved, On track, At risk or Behind, from progress against the time elapsed. A quarter is judged on its last month, because targets are monthly figures.

The definitions are in [`skills/search-reporting/references/metrics.md`](skills/search-reporting/references/metrics.md), the research behind the AI measurement in [`skills/ai-visibility/references/evidence.md`](skills/ai-visibility/references/evidence.md).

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
  monitoring/                    weekly checks, alerts.md, state.json, ai-crawlers.json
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
| `ACTION-PLAN.md` | Sections `## Critical`, `## High`, `## Medium`, `## Low`, `## Leave alone`, each a table `# \| Action \| Owner \| Due \| Evidence` |

## Command reference

You rarely need these: asking Claude runs them. They are here for scripting and for checking what a request does. Every script has `--help`, nothing here changes a site or an account, and the Cost column is what a run spends at DataForSEO.

Paths are relative to the folder that holds the skills: `~/.claude/skills/` after the installer or the skills CLI, or the plugin's own `skills/` folder (`setup_check.py` prints it as "Kit skills folder").

<details>
<summary><b>seo-client-setup</b>: setup check, connecting a site, baseline inputs</summary>

Run with `uv run --quiet --with requests --with google-auth python -I <script>`.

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

Run with `uv run --no-project --python 3.12 python <script>`.

| Command | Does | Cost |
|---|---|---|
| `ai-visibility/scripts/panel.py FOLDER --dry-run` | Counts the calls and estimates the cost | Free |
| `ai-visibility/scripts/panel.py FOLDER [--engines LIST] [--runs N] [--group NAME] [--limit N]` | Asks the questions. Engines: `chatgpt`, `aimode`, `perplexity`, `gemini`, `aio` (default: those five), `claude`. Resumes if interrupted; failed answers are retried on the next run | See the cost table |
| `ai-visibility/scripts/report.py FOLDER [DATE] [--compare DATE] [--json] [--review] [--print-json]` | Scores a run. `--compare` tests the change against an earlier run, `--json` also writes the numbers as a file, `--review` writes the review file, `--print-json` prints the numbers and writes nothing | Free |

</details>

<details>
<summary><b>action-plan</b>: the tracker</summary>

Run with `uv run --quiet python -I action-plan/scripts/tracker.py <command>`. `--folder` defaults to the current directory.

| Command | Does |
|---|---|
| `import <folder>/audits/<date>-audit/ACTION-PLAN.md` | Loads a plan. Older plans' open rows become `superseded`; re-importing the same plan keeps statuses |
| `next [--n 5] [--owner TEXT]` | The next open rows by priority, then due date |
| `list [--status a,b] [--owner TEXT] [--priority high] [--all]` | Rows, filtered |
| `set ID STATUS [--note TEXT] [--proof TEXT]` | Changes a row's status and logs it. `ID` is the row number (`5`, `L2`), or `<audit>:<id>` for an older plan |
| `log ID "summary" --type TYPE [--urls U,U] [--proof TEXT] [--date D]` | Adds to the work log. `ID` can be `-` for work not tied to a row |
| `summary [--month YYYY-MM] [--json]` | Progress, work done, what waits on the client, what is overdue |

</details>

<details>
<summary><b>search-monitoring</b>: weekly checks, the scheduled panel, server logs</summary>

Run with `uv run --quiet --with requests --with google-auth python -I search-monitoring/scripts/monitor.py <command>`.

| Command | Does | Cost |
|---|---|---|
| `due [--json]` | What every client needs next | Free |
| `run --folder FOLDER --weekly` | The weekly check now | Free |
| `run --folder FOLDER --panel` | The AI panel now, within the cap | The panel |
| `run --all` | What the schedule runs: weekly checks, and the panel for clients where it's due | Panels when due |
| `enable FOLDER [--panel-max 1.50] [--engines LIST] [--no-panel] [--alert-drop 25] [--min-clicks 50]` | Adds a client to the scheduled runs | Starts the monthly panel |
| `disable FOLDER`, `list` | Removes a client; shows who is enabled | Free |
| `schedule install [--weekday 1] [--hour 7]`, `schedule status`, `schedule remove` | The weekly job: a LaunchAgent on macOS, a printed crontab line on Linux. `--dry-run` shows it without installing | Free |

`uv run --quiet python -I search-monitoring/scripts/crawler_hits.py LOG [LOG ...] --folder FOLDER [--since D] [--until D] [--json]` counts AI crawler requests in access logs (combined format or JSON lines; `.gz` works; `-` reads stdin). Free.

</details>

<details>
<summary><b>search-reporting</b>: targets and reports</summary>

Run with `uv run --quiet --with requests --with google-auth python -I search-reporting/scripts/<script>`.

| Command | Does | Cost |
|---|---|---|
| `targets.py init FOLDER [--month YYYY-MM] [--metrics a,b] [--due DATE] [--force]` | Measures baselines and writes `targets.csv` | Free |
| `targets.py set FOLDER METRIC [--target N] [--stretch N] [--due DATE] [--owner TEXT] [--notes TEXT] [--baseline N]` | Sets a target. A metric added later gets a measured baseline | Free |
| `targets.py status FOLDER [--month YYYY-MM]` | Each target's status | Free |
| `report_data.py FOLDER --month YYYY-MM` or `--quarter YYYY-Qn` `[--manual name=value] [--links] [--domain D]` | Pulls the numbers; writes `data.json` and `skeleton.md` | Free; `--links` about $0.02 |
| `render.py FOLDER/reports/PERIOD [--draft] [--paper Letter\|A4] [--no-pdf]` (run with `--with markdown`) | Renders `report.md` to HTML and PDF, and drafts the cover email | Free |

</details>

## Customizing

| To change | Do this |
|---|---|
| The KPIs in the scorecard | `targets.py init <folder> --metrics manual:leads,nonbrand_clicks,queries_top10,ai_named_rate`, or add one with `targets.py set`. Keys are in `metrics.md` |
| Numbers from a CRM or another analytics tool | `report_data.py ... --manual leads=14 --manual sessions=2300`, then make `manual:leads` a target |
| Bing's AI citations, ChatGPT's Business Hub numbers | Read them off the dashboard each month: `--manual bing_ai_citations=210 --manual chatgpt_mentions=95`. Neither has an API yet |
| Report logo, color and paper size | `logo_path`, `brand_color`, `report_paper` in `agency.json` |
| The AI engines asked | `panel.py --engines chatgpt,aimode,perplexity,aio`, or per monitored client: `monitor.py enable <folder> --engines ...` |
| A cheaper or different model | `"gemini_model"`, `"perplexity_model"`, `"claude_model"` in the client's `brand.json` |
| Tighter AI numbers | More questions in `prompts.csv` (add to the end), or `panel.py --runs 3`. The panel summary says how many you need |
| A client's country or language | `ai_panel_prep.py --country DE --language de` when you first build `brand.json`. It is fixed after the first panel run |
| Alert thresholds and the panel cap | `monitor.py enable <folder> --alert-drop 30 --min-clicks 100 --panel-max 3` |
| When the schedule runs | `monitor.py schedule install --weekday 5 --hour 9` |
| Where new clients go | The first entry of `client_roots` in `agency.json` |

## Security and privacy

- **Keys** are read inside scripts, from your environment or `~/.env`, and every script redacts key values from what it prints. Never paste a key into a chat: session transcripts keep it on disk. Rotate any key that was ever pasted or printed.
- **Client tokens** (CMS, Cloudflare, IndexNow) live in each client folder's own `.env`, so clients stay separate.
- **The service account** can read only what each client shares with it, and the kit only requests read-only access.
- **What leaves your machine:** the buyer questions and search queries go to DataForSEO (and through it to the AI engines); read requests go to Google's and Bing's APIs; public pages are fetched from the client's site. Client reports, audits and answers stay in the client's folder on your disk.
- **Nothing is changed in any account.** Adding users, enabling APIs, CDN settings and Business Profile edits are listed for their owner.
- **Don't commit client folders to a public repo.** The template's `.gitignore` covers `.env`; the rest is client data.
- **Found a problem?** [Open an issue](https://github.com/pravinemani5545/seo-aeo-geo-kit/issues) ([what to include](CONTRIBUTING.md)). For anything that could expose a key or client data, report it privately as [SECURITY.md](SECURITY.md) describes. The kit sends no telemetry.

## Troubleshooting

| Problem | Cause and fix |
|---|---|
| Claude doesn't use the skills | Restart Claude Code after installing. Check `ls ~/.claude/skills` shows the six kit skills, or `/plugin` lists `seo-aeo-geo-kit` as enabled |
| Every kit skill appears twice | The kit is installed by two routes. Keep one: `/plugin uninstall seo-aeo-geo-kit@seo-aeo-geo-kit`, or delete the six folders from `~/.claude/skills` |
| `Missing skills: ...` in the setup check | The third-party packs aren't installed: `./install.sh --third-party-only` from a clone of this repo |
| Google's AI features show 0 impressions | Search Console has this data from 2026-05-18. If the site ranks and still shows none, the owner should check that the property is included in Search generative AI features (Search Console settings) and that pages allow snippets |
| `Agency file: NO ... still has the example values` | Edit `~/.config/seo-aeo-geo-kit/agency.json` |
| `DATAFORSEO_USERNAME / DATAFORSEO_PASSWORD are not set` | Add them to `~/.env` or export them. They are the API login and password from DataForSEO's API Access page |
| `Google service account key file missing` | Do [step 3 of the one-time setup](#3-google-cloud-one-api-key-and-one-service-account) |
| "the service account can't see any Search Console property" | The client hasn't added the service account's email yet, or added it to a different property. Prefer a Domain property (`sc-domain:client.com`) |
| GA4: "has not been used in project" or "disabled" | Enable the Google Analytics Data API (and the Admin API) in your Cloud project |
| Bing: "not in the Bing account that owns the API key" | Import the site into your Bing login from Search Console |
| `40101 Internal SE Server Error` on Google results | A transient DataForSEO error, not charged. The panel retries five times; run it again and it asks only what failed |
| "No Chrome or Chromium found" when rendering | Install Chrome, or set `CHROME_PATH`, or open `report.html` and print to PDF |
| `N <!-- WRITE --> marker(s) left in report.md` | The narrative isn't finished. Ask Claude to complete the report, or use `--draft` to preview |
| The scorecard says "(partial)" or "not comparable" | GA4 started recording partway through that period. The numbers settle after a full month; reset the baseline then |
| "No baseline" in the status column | The target has no baseline or due date: `targets.py set <folder> <metric> --baseline N --due YYYY-MM-DD` |
| The scheduled check didn't run | `monitor.py schedule status`, then read `~/Library/Logs/seo-aeo-geo-kit/monitor.log`. Keys must be in `~/.env`; a scheduled job doesn't see your shell's environment. If the log says the skill is no longer installed, reinstall the kit or run `schedule remove` |
| "AI panel skipped: estimate ... is over this client's cap" | Raise it: `monitor.py enable <folder> --panel-max 3` |
| Tracked keyword shows "not shown" | Search Console has no impressions for that exact query in the period. Write the keyword the way Search Console shows it |
| Uninstalling claude-seo removed `seo-client-setup` | Its uninstaller deletes every `seo-*` skill. Rerun `./install.sh --skip-third-party` |

More, from client work: Google hides most result domains in DataForSEO's data, so the kit reads the site from the breadcrumb or the site's name; "Create account" in GA4 or Tag Manager means that login has no access at all; a `GTM-` ID isn't always an editable Tag Manager container; Bing site roles collect stray users from old agencies.

## Updating and removing

| Route | Update | Remove |
|---|---|---|
| A. The installer | `git pull && ./install.sh`. It skips what is current and backs up what it replaces | Delete `~/.claude/skills/{seo-client-setup,client-onboarding,ai-visibility,action-plan,search-monitoring,search-reporting}` |
| B. Plugin | `claude plugin update seo-aeo-geo-kit@seo-aeo-geo-kit`, then restart Claude Code. A new version arrives when the kit's version number changes | `claude plugin uninstall seo-aeo-geo-kit@seo-aeo-geo-kit` |
| C. Skills CLI | `npx skills update -g` | `npx skills remove -g` and pick the six |

- **Never touched by an update:** `agency.json`, your keys, `setup-facts.md`, the monitoring registry and your client folders.
- **Check after updating:** "check my SEO setup".
- **Stable versions:** releases are tagged (`v1.0.0`, ...) and listed in the [changelog](CHANGELOG.md). `git checkout v1.0.0` before `./install.sh` pins one; `owner/repo@v1.0.0` does the same for the skills CLI.
- **Third-party packs** are updated only by the kit's installer, when the kit moves a pin. Their own uninstallers are in [THIRD_PARTY.md](THIRD_PARTY.md).
- **Removing everything:** run `monitor.py schedule remove` first if you scheduled monitoring, remove the skills as above, then delete `~/.config/seo-aeo-geo-kit/`.

## Maintaining the kit

The rules for changing the kit are in [AGENTS.md](AGENTS.md). In short:

Install with `./install.sh --link --skip-third-party`: the six kit skills become symlinks into your checkout, so every edit is a git change.

Before every commit:
1. `bash tests/smoke.sh` (CI runs it on every push). It runs the unit tests, installs the kit into a throwaway home, and exercises the setup check, the client template, the tracker, the AI panel scoring, the log parser, report rendering, monitoring and the plugin layout, all without accounts.
2. `claude plugin validate --strict .` checks the manifests and every skill's frontmatter the way Claude Code reads them.
3. After changing a skill's description: `claude plugin eval . --ablation none` runs the 14 [routing cases](evals/README.md). It uses model sessions on your plan.
4. Keep personal and client details out of tracked files: emails, service accounts, project and property IDs, client names and keys belong in `~/.config/seo-aeo-geo-kit/` or the client folders.
5. To move a third-party pin, follow "Updating a pin" in [THIRD_PARTY.md](THIRD_PARTY.md).
6. To rebuild the sample report: `uv run --quiet --with requests --with markdown python tests/make_sample.py`.

## References and credits

The kit stands on other people's work. [docs/references.md](docs/references.md) lists every repo, standard and primary source it was built from or checked against: the three skill packs it installs, the Agent Skills specification and Claude Code's plugin docs it is packaged to, the twelve SEO, AEO and GEO skill repos reviewed (with what was taken from each and what was left out), the sources for every fact the scripts encode, and the practices the kit refuses with the evidence for refusing them.

## License

MIT for this repo. The third-party packs keep their own licenses; see [THIRD_PARTY.md](THIRD_PARTY.md).
