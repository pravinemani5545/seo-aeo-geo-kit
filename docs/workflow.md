# The workflow

Every step of an engagement: what to say, what happens, what you approve, what is written and what it costs.

Part of the [seo-aeo-geo-kit](../README.md) manual. All pages: [index](README.md).

On this page: [The workflow, step by step](#the-workflow-step-by-step) · [A worked example: the first 90 days](#a-worked-example-the-first-90-days) · [What to say to Claude](#what-to-say-to-claude)

## The workflow, step by step

### 1. Onboard

- **Say:** "onboard https://client.com as a client"
- **What happens:** `client-onboarding` creates the folder from the template, asks you once for whatever it can't find (the website is the only thing it must have), and researches the site: what they sell, to whom, the stack, the tracking, and whether AI crawlers can reach the site at each layer (code, CDN, host). It also reads public listings and reviews.
- **Writes:** `CLAUDE.md` (how you work with this client), `.agents/product-marketing.md` (product, buyers, positioning, competitors, voice, proof, with sources), `access-request-email.md` filled with your emails, and a list of open questions for the client.
- **Cost:** free.

### 2. Get access

- **You do:** send `access-request-email.md`. The client adds your service account and access email to Search Console (Full) and GA4 (Viewer), sends the GA4 property ID, and grants what applies of Tag Manager (read), the CMS, Cloudflare (read-only, only if Cloudflare proxies the site), Business Profile (manager) and the review sites that matter in their trade. The email also asks them to check that the Search Console property is included in Search generative AI features.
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
- **Cost:** about $1.50 to $2.50 for a first audit ($1.35 on the last measured run). It asks before going over $3 in one go.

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
| Free tools and other assets worth citing | `free-tools` |
| Answers in the Reddit threads and forums the engines cite | `copywriting` drafts; a named person posts under their own name |
| Reviews: asking customers, replying, reusing a quote | `referrals` |
| Analytics setup, GA4 key events, Tag Manager | `analytics`, `conversion-tracking` |
| A page that gets visits and few enquiries | `cro`, `seo-sxo` |
| Local listings and Business Profile | `seo-local`, `seo-maps` |
| A tracked keyword slipping; titles and snippets | `seo-page`, `seo-sxo`, `seo-google` |

- **You approve:** every change. Code shows the diff before any deploy. Content shows the draft. Outreach stays a draft until you say send. Account changes go to their owner and wait as `waiting-client`.
- **A changed page is left alone for 28 days,** unless something broke, so the next check can tell what the change did.
- **Writes:** `tracker.csv` (status of every row) and `worklog.csv` (what was done, when, with proof).
- **Rules the skills enforce:** no fake reviews, testimonials, accounts or undisclosed posts; no paid followed links; no promised lift in a plan or a report; the client is never ranked first on its own "best of" list.

### 8. Monitor

- **Say:** "monitor this client", "schedule the checks", "what's due?", "anything wrong this week?"
- **What happens:**
  - **Weekly, free:** Google clicks week on week, impressions and clicks in Google's AI features, tracked keywords, the index status of the top 20 pages, sitemap errors, GA4 visits and key events and Bing clicks for the same two weeks, `noindex` and no-snippet tags on the homepage and top pages, robots.txt changes, and whether Googlebot, Bingbot, GPTBot, OAI-SearchBot, ClaudeBot and PerplexityBot can reach the site. A click drop that overlaps a Google ranking update says so, and a week with no key events after a week with five or more raises an alert, because a form or its tracking has probably broken.
  - **Monthly, paid:** the AI panel, inside the client's cap, compared with the last run.
  - **On request, free:** AI crawler hits from server logs you export: which bots visit, and which pages AI assistants fetch for people.
  - **"What's due":** missing weekly checks, panels older than 30 days, reports and quarterly reviews not produced, targets not set, re-audits due, the monthly look at the Search Console screens that have no API (manual actions, security issues, linking sites, AI query groups, crawl stats), overdue actions, client asks waiting more than two weeks.
- **You approve:** enabling a client (it starts the monthly panel spend) and installing the schedule.
- **Writes:** `monitoring/` in the client folder; alerts at the top of `monitoring/alerts.md`.

### 9. Report

- **Say:** "the November report for client.com", "the Q4 QBR for client.com". If the client gave you numbers the kit can't pull, say them too: "leads were 14", or for a local business "the profile had 46 calls and 88 direction requests".
- **What happens:** scripts pull every number and fill every table. Claude writes the narrative: the summary, the reason behind each big move, the next steps and the one thing you need from the client. Rendering refuses until every narrative part is written.
- **The monthly report contains:** executive summary; scorecard against targets (this month, last month, same month last year); 13 months of clicks with numbered events (your site changes, Google core updates); rankings (queries by position, tracked keywords); what moved; AI assistants (visits and where they land, crawler hits, named and cited rates with intervals, the change verdict, who is named instead, sources); Google's AI features (Search Console's clicks and impressions, the pages shown most, and AI Overviews on the tracked questions); local search, for a business that serves a place (Business Profile numbers and the map pack); site speed for real visitors (Core Web Vitals from Chrome's public data, when Chrome has enough visits to report); work completed; next month; needs from you; data notes; appendix.
- **The quarterly review contains:** goals against results month by month; the quarter in numbers; initiatives and outcomes; what worked and what didn't; audit score change; AI visibility across panel runs; risks; proposed targets; decisions and asks.
- **You approve:** the report before it goes anywhere. The cover email is a draft; nothing is sent for you.
- **Writes:** `reports/<period>/report.pdf`, `report.html`, `report.md`, `data.json`, `email.md`.
- **Cost:** free.

### 10. Re-audit

- **Say:** "re-audit client.com" (each quarter, before the quarterly review)
- **What happens:** the full analysis again. It starts from the tracker, so it reports what was fixed, what is still open and what is new, and the new plan replaces the old one's open rows.

## Research: what to build next (optional)

The audit's plan runs out. After that the question every week is what to build next, and `search-research` answers it from what the kit has already measured. It is optional: a plan written by hand works the same way.

- **Say:** "what should we build this week?", "do the keyword research for client.com", "what do the AI engines cite for us?", "refresh the research"
- **What happens:** three kinds of research feed one ranked list.

| Research | Reads | Finds |
|---|---|---|
| Keywords | Search Console, the last 28 days against the 28 before | Searches within reach of page one, searches with no strong page, few clicks for the position, pages losing clicks, two pages competing |
| Prompts | Question-style searches and the latest AI panel run | Questions worth tracking, the searches ChatGPT ran by itself, tracked questions where the brand is never named, AI Overviews that leave out a page that ranks |
| Sources | Every source cited in the stored AI answers | The exact pages the engines read: a competitor's page, a list, a thread, a video, a review site |

- **Each finding says what to build:** a new page, a post, a free tool, a comparison, a rewrite of a ranking page's opening, a pitch for a place on a list, an answer in a thread. And which skill builds it.
- **Every week:** "what should we build this week?" gives three candidates: one to build, one to fix, one off the site. The ones you choose become tracker rows, and the action plan does the rest with your approval.
- **Every month,** after the AI panel: "refresh the research". The new list says what is new, what is still there and what has gone. "What's due?" raises it once a folder has used it.
- **You approve:** which findings become work, and any question or keyword added to the tracked lists.
- **Writes:** `research/<date>/opportunities.md` and `.csv`; chosen findings as rows in `tracker.csv`.
- **Cost:** free. Looking at a live results page before building costs about $0.002 to $0.004 a search, and wider keyword research with volume data is paid per lookup; both are asked for first.

How each kind of research is done, and how to choose among findings, is in [the method](../skills/search-research/references/method.md).

## When the site itself changes

A redesign, a new platform, a new URL structure or a new domain is not one of the ten steps: it happens when the client decides, and it is the riskiest thing that can happen to their search traffic. Say "we're relaunching the site" (or "check the redirects", or "traffic fell after the relaunch") and `site-migration` takes it from there:

| When | What happens | Writes |
|---|---|---|
| Before anything changes | Every URL worth protecting is recorded with its Search Console clicks and what it returned: from 16 months of Search Console, the sitemap, and any list you add | `migration/baseline.csv`, and the start of `migration/redirects.csv` |
| While the new site is built | You, the developer and the client fill the map: each old URL goes to a new URL, stays, or is removed on purpose. The script finds URLs with no decision, chains, loops and pages dumped on the homepage | `migration/redirects.csv` |
| On staging, then on launch day | Every row is requested: one permanent hop, to a page that returns 200, is indexable and names itself as canonical | `migration/check-<date>.md` and `.csv` |
| Launch day, by people | The developer turns the redirects on and takes the staging blocks off. Someone signed in submits the new sitemap and, for a new domain, files the Change of Address | A work log entry, so reports mark the date |
| For eight weeks after | The same days before and after, for the site and for each mapped URL; pages that kept under half their clicks; index status of the top new URLs | `migration/watch-<date>.md` |

- **You approve:** the map. Marking a page as removed is the client's decision.
- **Cost:** free.
- **If the move already happened** with no plan, the same steps recover what can be recovered: Search Console still holds the old URLs and their clicks.

## A worked example: the first 90 days

For "Acme Dental", a made-up client. What you type is in quotes.

| When | You | Result |
|---|---|---|
| Day 0 | "onboard https://acme.example as a client" | Folder, context files, access email |
| Day 0 | Send the email | |
| Day 3 | "acme sent access" | Search Console, GA4 and Bing proved and recorded |
| Day 3 | "draft buyer questions, keywords and competitors for acme" | 20 questions, 15 keywords, 8 competitors. You review them with the client |
| Day 4 | "run the full analysis for acme" | Audit report, action plan of about 25 rows, first AI panel. About $2 |
| Day 4 | "set targets for acme" | Baselines and proposed targets; you agree them with the client |
| Day 4 | "monitor acme" then "schedule the checks" | Weekly check every Monday, panel monthly |
| Days 5 to 30 | "work on the action plan" a few times a week | Critical and High rows done, each approved, verified, logged |
| Each Monday | "what's due?" | Alerts and anything overdue |
| Day 33 | "the monthly report for acme" | PDF and cover email draft. You send it |
| Days 30 to 85 | Keep working the plan; two more monthly reports | The second panel run shows whether AI visibility moved, with a verdict |
| Day 88 | "re-audit acme" | New audit, score change, new plan |
| Day 90 | "the quarterly review for acme" | QBR with next quarter's targets |

The day-by-day plan behind this, and the weekly rhythm, are in [docs/playbook.md](playbook.md).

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
| "what should we build this week?" / "do the keyword research" / "what do the AI engines cite for us?" / "refresh the research" | `search-research` |
| "we're redesigning the site" / "we're moving to a new platform" / "we're changing domain" / "check the redirects" / "traffic fell after the relaunch" | `site-migration` |
