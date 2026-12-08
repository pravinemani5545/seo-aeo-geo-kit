# seo-aeo-geo-kit

A Claude Code kit for auditing a website for **SEO** (ranking on Google and Bing), **AEO** (being the answer in AI Overviews and answer boxes) and **GEO** (being named and cited by ChatGPT, Perplexity, Gemini and Google AI Mode), then acting on what the audit finds. It was built from real client work, and every number in this README comes from those runs or from the providers' own pricing pages.

You get three skills of its own, an installer for the open-source skill packs it builds on, a client folder template, and the operating playbook. Claude does the analysis and the drafting; you and the client make the account changes and approve every fix.

## How it works

```
GLOBAL SETUP (once per operator)          PER CLIENT
install.sh  ->  agency.json, ~/.env keys,  1  Onboard         client-onboarding writes CLAUDE.md and .agents/product-marketing.md
                Google service account     2  Access          the client grants Search Console, GA4, Tag Manager, CMS
                                           3  Connect         connect_site.py proves and records each connection
                                           4  Baseline        prompts.csv, competitors.txt, brand.json from real search data
                                           5  Full analysis   setup gate, 8 audit passes, AI answer panel, verify, report
                                                              -> FULL-AUDIT-REPORT.md and ACTION-PLAN.md (owners, deadlines)
                                           6  Act             each plan row has a skill (table below), fixes approved first
                                           7  Repeat          AI panel monthly, drift weekly, full re-audit quarterly
```

## What's in the repo

| Path | What it is |
|---|---|
| `skills/seo-client-setup/` | Checks the shared setup, connects a client's Search Console, GA4 and Bing, drafts the buyer questions and competitor list, and runs the full analysis (`references/full-analysis.md`) |
| `skills/client-onboarding/` | Researches a client's website and public listings and writes their context files; holds the client folder template and `new_client.py` |
| `skills/ai-visibility/` | Asks every buyer question to four AI engines, stores each answer with its sources, and scores whether the brand is named and cited |
| `install.sh` | Installs the pinned third-party packs and the three skills above |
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
| Moz API | Checked by `setup_check.py`, optional for audits | Free plan, 50 rows a month; paid from $20/month for 3,000 rows | A second backlink source and the Domain Authority score clients recognise |
| Pixabay API | For blog images | Free | |
| Gemini API | Optional | Free tier | Blog images and AI features |
| uv, Node.js, agent-browser, GitHub | Required tooling | Free | |

**Measured per-client DataForSEO costs** (from real runs, November and December 2026):

| Step | Cost |
|---|---|
| Baseline inputs (5 to 8 Google results pages, domain checks) | About $0.02 |
| Audit passes during the full analysis | $1 or less (a hard cap in the workflow) |
| AI answer panel | About $0.008 an answer. 20 questions x 4 engines = 80 answers, about $0.64. A 62-question run (310 answers) cost $2.56 |
| A full first audit, end to end | About $4 to $5 |
| Ongoing (monthly panel, checks, re-audits) | About $10 to $12 a month per client |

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
- copies this kit's three skills into `~/.claude/skills/`.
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

### 3. API keys in `~/.env`

Add the names from [`config/env.example`](config/env.example) to `~/.env`, `chmod 600 ~/.env`, and source it from your shell profile. Paste values straight into the file, never into a chat or a doc. The scripts read keys inside the script and redact them from everything they print.

| Key | Where to get it |
|---|---|
| `DATAFORSEO_USERNAME`, `DATAFORSEO_PASSWORD` | Sign up at dataforseo.com, top up $50, then API Access in the dashboard. These are the API login and API password, not your account password |
| `BING_WEBMASTER_API_KEY` | Sign in to Bing Webmaster Tools as your access email, then Settings, API access, generate |
| `MOZ_API_KEY` | moz.com, API, free plan. Copy the base64 token |
| `PIXABAY_API_KEY` | pixabay.com/api/docs after signing up |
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
  reports/                       monthly reports and PDFs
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
| 6. Hand off | A log line in the client's CLAUDE.md; a PDF if you ask (`google_report.py --type full`) | |

The whole run is read-only. Nothing on the site, in the code or in any account changes until you pick items from the plan.

## Acting on the audit

`ACTION-PLAN.md` sorts every action into Critical (this week), High (two weeks), Medium (this month), Low (backlog) and "Leave alone". Each row has an owner and the evidence behind it. Pick rows and ask Claude to do them:

| Kind of action in the plan | Skill | Example request |
|---|---|---|
| Code fixes: redirects, canonicals, robots.txt, headers, speed | Claude in the site's repo; `seo-technical` re-checks | "Fix rows 1 to 3 of the action plan; show me the diff first" |
| Structured data | `seo-schema` | "Add Organization and Service schema to the service pages" |
| New or rewritten pages and posts | `seo-content-brief`, `blog-write`, `blog-rewrite`, `copywriting` | "Write a brief for 'bookkeeping training cost toronto', then the page" |
| AI answer gaps: Access and Extract | `ai-seo`, `seo-geo` | "Rewrite the pricing page so it answers in the first two lines" |
| AI answer gaps: Corroborate (third-party mentions) | `link-building`, `directory-submissions`, `public-relations` | "Draft pitches to the 10 pages engines cite for best-of questions" |
| Comparison and alternatives pages | `competitors`, `seo-competitor-pages` | "Draft a '<client> vs <competitor>' page" |
| Citation assets | `free-tools` | "Plan a free cost calculator that earns links" |
| Tracking problems | `conversion-tracking` | "Audit the Tag Manager setup for doubled conversions" |
| Local listings and Business Profile | `seo-local`, `seo-maps` | "List every directory where the phone number disagrees" |
| Indexing after fixes | `seo-google`, `seo-bing` (IndexNow) | "Request indexing for the pages we changed" |
| Monitoring | `seo-drift`, `ai-visibility` | "Set a drift baseline on the top 20 pages" |

Rules the skills enforce: code changes show the diff before anything deploys; outreach stays as drafts until you say send; no fake reviews, testimonials, accounts or undisclosed posts; and the client is never ranked first on its own "best of" list. Account changes (adding users, enabling APIs, Cloudflare settings) are listed for their owner, never made by Claude.

## Ongoing cadence

| When | What |
|---|---|
| Weekly | Search Console movers (`seo-google`), drift check on the top 20 pages (`seo-drift`), one content task, two link actions |
| Every 2 to 4 weeks | The AI panel, compared with the last run: `report.py <folder> <date> --compare <earlier date>`. Call a change real only when it holds across two runs |
| Monthly | Technical audit and speed (`seo-audit`, `seo-unlighthouse`) |
| Quarterly | The full analysis again: it reads the last ACTION-PLAN.md and reports what's fixed, still open and new |

The 12-week plan, the weekly rhythm in detail and the setup FAQ (Cloudflare vs DNS vs host, why one service account covers every client, GA4 and Tag Manager) are in [docs/playbook.md](docs/playbook.md).

## Gotchas

- **Google hides result domains.** DataForSEO's live Google results often show `google.com` links instead of the ranking domain, so `verify_domains.py` confirms competitor domains, and positions come from Search Console.
- **"Create account" in GA4 or Tag Manager** means that login has no access; the property lives under someone else's login.
- **A `GTM-` ID isn't always an editable Tag Manager container.** Check before planning Tag Manager work.
- **Prefer a Domain property in Search Console** (`sc-domain:example.com`, a DNS TXT record): it covers every subdomain and protocol.
- **Bing site roles collect stray users** from old agencies and tools. `connect_site.py` lists them; removing one is the owner's call.
- **One AI panel run is noisy.** Answers are asked logged out, from one country, with no memory; percentages under about 30 answers are anecdotes.

## Maintaining the kit

If you maintain the kit, install with `./install.sh --link --skip-third-party`. The three kit skills become symlinks into your checkout, so every edit lands in git. Your own `setup-facts.md` and any `evals/` folders stay in the checkout but are gitignored. To move a third-party pin, follow "Updating a pin" in [THIRD_PARTY.md](THIRD_PARTY.md).

## License

MIT for this repo. The third-party packs keep their own licenses; see [THIRD_PARTY.md](THIRD_PARTY.md).
