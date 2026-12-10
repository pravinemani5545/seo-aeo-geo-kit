# Setup

What you need, what it costs, the one-time setup shared by all your clients, and what is set up per client.

Part of the [seo-aeo-geo-kit](../README.md) manual. All pages: [index](README.md).

On this page: [Requirements and limits](#requirements-and-limits) · [What you pay for](#what-you-pay-for) · [One-time setup](#one-time-setup) · [Setting up a client](#setting-up-a-client)

## Requirements and limits

**You need**

| | |
|---|---|
| A computer | macOS or Linux. Every change is tested on both in CI, and the full installer (all three skill packs) runs on clean macOS and Ubuntu machines every week. On Windows, use WSL (Ubuntu) and install Claude Code inside it: the installer stops in a native Windows shell, because the skill packs' own installers need a POSIX system |
| Tools | `git`, [uv](https://docs.astral.sh/uv/getting-started/installation/), [Claude Code](https://code.claude.com/docs/en/setup) (2.1.275 or later for the one-line plugin install), Node.js. Chrome, Chromium or Edge for PDFs (the Chromium that claude-seo installs also works) |
| Accounts | A Claude plan that includes Claude Code; a DataForSEO account (paid as you go); a Google account for a free Cloud project; a Bing Webmaster Tools login |
| From each client | Search Console access. GA4, Bing, their CMS and a Business Profile are optional but each unlocks part of the work |

**Limits to know before you start**

- **Google and Bing only for search data.** Rankings and clicks come from Search Console and Bing Webmaster Tools.
- **Google's AI-feature numbers start on 2026-05-18,** the first day Search Console has them, and count AI Overviews and AI Mode together. Google's API gives no queries for them (its Insights report shows groups of them on screen only), so the AI panel covers which questions and who is named instead.
- **GA4 for visits and conversions.** For a client on another analytics tool, enter those numbers by hand as `manual:` metrics; everything else still works.
- **Any country and language DataForSEO supports** for the AI panel, but brand names are matched as whole words, which suits languages written with spaces. Chinese, Japanese and Korean names are matched anywhere in the text.
- **Report labels are in English.** Claude can write the narrative in the client's language.
- **AI answers are measured without an account or history,** from one country. Real users' answers differ. Every report says so.
- **Nothing is published or changed without a person.** Code deploys, CMS publishing, account settings and outreach are drafted and wait for approval.
- **Scheduling is built for macOS** (a LaunchAgent). On Linux the kit prints a crontab line for you to add.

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
| A full first audit, end to end | About $1.50 to $2.50. Measured at $1.35 in December 2026: $0.03 of results-page checks, $0.90 for a 20-question panel, $0.42 for the authority pass. A local rank grid or backlink data adds to it |
| Weekly check, monthly report, quarterly review | Free |
| `--links` on a report (referring domains) | About $0.02 |
| A typical month on the default cadence (a panel each month, a re-audit each quarter) | About $1.50 |

AI panel cost per answer: ChatGPT $0.0024, Google AI Mode $0.004, Perplexity $0.006, Gemini $0.031, Google results with the AI Overview $0.004, Claude $0.0125. Gemini is about two thirds of a default run; `"gemini_model"` in `brand.json` picks a cheaper model, and `--engines` leaves one out.

Spending guards: every paid step prints its estimate first. The full analysis asks before going over $3. A panel run by hand stops before spending when its estimate is over $3, until you raise `--max-usd`. Scheduled panels are capped per client ($1.50 by default) and are skipped if they would leave under $5 in your DataForSEO balance. Spend is logged in claude-seo's DataForSEO log (`~/.config/claude-seo/dataforseo-ledger.json`).

**Skipped on purpose:** Ahrefs, Semrush, SE Ranking, Profound, Keywords Everywhere and paid Firecrawl. DataForSEO plus the free Google, Bing and Moz data covers what the workflow needs. claude-seo's `seo-ahrefs`, `seo-seranking` and `seo-profound` skills still work if a client already pays for one of those tools.

Sources: [DataForSEO minimum payment](https://dataforseo.com/help-center/minimum-payment), [Claude plans](https://claude.com/pricing), [the Max plan](https://support.claude.com/en/articles/11049741-what-is-the-max-plan), [Moz API pricing](https://moz.com/products/api/pricing).

## One-time setup

Everything here is shared by all your clients.

### 1. Agency file

Edit `~/.config/seo-aeo-geo-kit/agency.json`. The installer creates it; after a plugin or skills CLI install, "check my SEO setup" does. It holds no secrets.

| Field | What it's for |
|---|---|
| `agency_name` | Signs the access-request email and the reports. Optional |
| `sender_name` | Your own name, above the agency's in the access-request email. Optional. The setup check reminds you while this or `agency_name` is empty or still the example's |
| `access_email` | The Google login clients add to Search Console, GA4, Tag Manager, Cloudflare and Business Profile |
| `bing_login` | The Bing Webmaster login that owns your API key, if it isn't `access_email` |
| `our_accounts` | Every login that's yours. Anyone else found with access to a client's Bing is flagged for review |
| `client_roots` | Folders that hold client folders. The first is where new clients go |
| `teardowns_root` | Where earlier competitor and site research lives, if you keep any |
| `playbook_url` | Optional link to your own playbook doc with a section per client; the audit reads the client's section first |
| `brand_color`, `logo_path` | The accent color (hex) and logo (PNG, JPG or SVG) on client reports |
| `report_paper` | `Letter` or `A4` |

### 2. Keys

Put the keys from [`env.example`](../skills/seo-client-setup/assets/env.example) in `~/.env` (then `chmod 600 ~/.env`), or export the same names in your environment. A name set in both places is read from the environment. Paste values straight into the file, never into a chat or a doc.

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
uv run --quiet ~/.claude/skills/seo-client-setup/scripts/setup_check.py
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
