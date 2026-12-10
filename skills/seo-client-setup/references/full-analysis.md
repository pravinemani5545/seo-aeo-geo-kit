# Full SEO, AEO and GEO analysis

The end-to-end run for one site: a setup gate, history, specialist audit passes, the AI answer panel, live verification, the report, an owner-by-owner action plan, and, if you keep one, a record in your playbook doc. Written from a real first audit (2026-11-26) that set the standard: 8 passes, Search Console, GA4, Bing and DataForSEO data, scores, and a plan with owners.

Use it for "full analysis", "first audit", "audit <client> end to end", and the monthly or quarterly re-audit. Use plain seo-audit only when the user wants a quick generic audit.

```
Phase 0 setup gate -> 1 history -> 2 audit passes (parallel) + 3 AI panel (background)
  -> 4 verify -> 5 report and action plan -> 6 record and hand off
```

## Where files go

`<folder>` is the site's folder (see "Finding the folder" in SKILL.md): `.agents/` in an own-site repo, the client folder root for clients.

```
<folder>/
  product-marketing.md (own sites) or the client's context files
  prompts.csv  competitors.txt  brand.json        baseline inputs (kept for the life of the engagement)
  keywords.csv                                    the tracked searches (keyword,page,priority,notes)
  audits/<date>-setup/                            connect.md, serp.json (setup and baseline)
  audits/<date>/                                  ai-visibility panel: panel-raw.jsonl, panel.csv, panel-summary.md and .json,
                                                  panel-review.csv
  audits/<date>-audit/
    00-setup-gate.md  known.md
    findings/<pass>.md   raw/
    FULL-AUDIT-REPORT.md  ACTION-PLAN.md  audit-data.json
```

## Phase 0: setup gate

Nothing is audited until this passes. Write the result to `audits/<date>-audit/00-setup-gate.md` as a table (check, status, proof, blocking or not) and show it to the user.

`S` is this skill's `scripts/` folder, as SKILL.md sets it ("Running the scripts"). Run each script as `uv run --quiet "$S/<script>.py" <arguments>`.

| # | Check | How | Blocking? |
|---|---|---|---|
| 0 | First run on this machine | `~/.config/seo-aeo-geo-kit/agency.json` and `setup-facts.md` exist: if not, `$S/setup_check.py --init` creates them from the examples | Yes, until the agency file is filled in |
| 1 | The folder and its context file | Read the folder's CLAUDE.md. Own sites: `.agents/product-marketing.md`. Clients: the context files from client-onboarding | Yes. If missing, create it (client-onboarding or product-marketing) |
| 2 | Shared tools | `$S/setup_check.py`. DataForSEO works with at least $5 balance; the Google service account works; claude-seo runtime is OK; seo-audit, ai-visibility and the seo-* agents are installed | Yes. Moz, Pixabay and the Analytics Admin API are not blocking |
| 3 | The site is reachable | Homepage returns 200 to a normal browser user agent; robots.txt loads | Yes |
| 4 | Search Console | `$S/connect_site.py <domain> --folder <folder> --write`: read access proven with 28-day totals | Yes, unless the user asks for a public-data-only audit |
| 5 | GA4 and Bing | Same connect run | No. Missing ones go in "Not checked" and on the access list |
| 6 | Stray users | Connect lists Bing users who aren't ours or the client's | No. Goes on the owner's list |
| 7 | Buyer questions, tracked keywords and competitors | `prompts.csv` (20+ questions), `keywords.csv` (10 to 30 target searches) and `competitors.txt` exist. If not, build them with SKILL.md part 3 (about $0.02) | Yes, but fixable here |
| 8 | AI panel files | `$S/ai_panel_prep.py <folder> --names "<Brand>,<Other name>" --domains <domain> --country <CC> --language <code>` (any country and language DataForSEO supports; it names any engine that doesn't cover the market). Fix any guessed competitor names in competitors.txt (`domain  # Name`, written the way answers write it), then rerun with `--write` | Yes, but fixable here |
| 9 | Earlier work | The latest `audits/*-audit/` and its ACTION-PLAN.md, the project memory or the client's CLAUDE.md log, and, if agency.json sets `playbook_url`, the client's section of that playbook doc (for a Claude Doc, through the Claude Docs connector; load the docs skill first). The doc is background: read the client's section only, and if that takes more than a couple of calls, say so and carry on | No. The audit folder and the tracker are always read; the doc when it is cheap to |

Rules for the gate:
- **Fixable here:** context files, baseline inputs and panel files are local files, so build them and continue.
- **Needs a person:** missing Search Console access, account settings or a site that's down. Stop after the gate. Tell the user exactly who does what (use connect's steps) and don't start the passes.
- **Existing buyer questions:** never reword them, because the panel compares runs question by question. Only add new ones at the end.
- **Budget:** state the estimate before any paid call. Typically setup about $0.03, the authority pass under $1 (hard cap), and the panel about $0.95 for 20 questions on its five default engines (`panel.py --dry-run` prints the estimate from the client's own last run, and the run itself stops above `--max-usd`, $3 unless raised). A first audit measured $1.35 in December 2026: $0.03 of results-page checks, $0.90 for the panel, $0.42 for the authority pass. Optional passes (a local rank grid, backlink data) add to that. Continue without asking when the total is under the user's cap (default $3); otherwise ask.

## Phase 1: history and what's already known

Write `audits/<date>-audit/known.md` before any pass starts:
- **Settled facts and decisions** that passes must not re-report as new: intentional noindex pages, known redirects, owner decisions. Pull them from memory, CLAUDE.md files and earlier reports.
- **The previous action plan, item by item:** start from `tracker.csv` and `worklog.csv` (the action-plan skill): each row's status, when it changed and the proof. Then check the cheap open ones live (open the page, rerun the query): fixed, still open, or can't tell. Rows marked `wont-do` carry their reason; don't re-raise them without new evidence.
- **Open questions** for the owner. If the project's memory says to ask something every session, ask it now.
- **The business context** in five lines: offer, market, price, brand rules (for example "no dashes in copy"), and what makes them different.

Every pass prompt includes known.md.

## Phase 2: audit passes (run in parallel)

Spawn these with the Agent tool in one message, with one exception: the AI visibility and authority pass reads the panel's Google rows, so start the panel first (phase 3, about four minutes for 20 questions) and launch that pass when the panel has finished. The other passes run while the panel does.

| Pass (agent type) | Scope | When |
|---|---|---|
| `seo-technical` | Crawl and indexability of every sitemap URL, robots, canonicals, redirect chains, status codes, intentional noindex, internal link depth and orphans, caching headers, security headers, rendering without JavaScript, lab Core Web Vitals on 3 templates | Always |
| `seo-content` | Content quality and on-page: E-E-A-T, unsupported claims, templated or duplicated FAQs, titles and meta, headings, facts that disagree across pages (prices, dates, phone). Images too, since they are part of the score: missing alt text, oversized files, modern formats, lazy loading (the `seo-images` checks) | Always |
| `seo-schema` | Every JSON-LD type, validity, @id linking, entity consistency, misleading markup | Always |
| `seo-geo` | AI crawler access at every layer (code, CDN or Cloudflare, host), snippet controls on the main pages (`nosnippet`, `max-snippet`, `noindex`, in meta tags and the `X-Robots-Tag` header: a page that allows no snippet can't appear in Google's AI features), llms.txt, citability of key pages, entity clarity, agent readiness (also covers seo-agentic) | Always |
| `seo-google` | Search Console 90 days vs the previous 90 (queries, pages, dates, brand vs non-brand), URL inspection of sitemap URLs (max 2,000 a day), sitemaps, CrUX and PageSpeed, GA4 channels including "AI Assistant" and organic landing pages | When Search Console is connected |
| `general-purpose`: AI visibility and authority | DataForSEO over REST with uv. Google AI Overviews and Google results for every prompts.csv question come from the panel's `aio` rows (phase 3): read them, don't call the results API again. LLM mentions for the brand and 2-3 core topics, ranked keywords, domain competitors, backlinks summary compared with the last audit, Bing query and link stats. Budget-check every batch with claude-seo's `dataforseo_costs.py check/log` (in the folder `setup_check.py` prints as "claude-seo scripts"; normally `~/.claude/skills/seo/scripts/`). Hard cap $1, held by the ledger's real spend: that tool has estimated LLM-mention calls at about half their price ($0.05 against $0.11 measured) | Always, started when the panel has finished |
| `seo-sxo` | Search experience: what Google ranks for the top money searches vs the client's target page, page-type mismatch, which page should own which search, calls to action | Always |
| `seo-local` | Business Profiles (duplicates, eligibility), NAP consistency, reviews, citations, local schema | When there's an address, a service area or a Business Profile |
| `general-purpose`, told to use the `seo-hreflang` skill (claude-seo has no agent of that name) | Language and region tags, return links, x-default, one canonical per language | When the site has more than one language or country version |
| `seo-ecommerce` / `seo-backlinks` / `seo-maps` / `seo-drift` / `seo-cluster` | Product schema / Moz link data / geo-grid ranks (DataForSEO, extra cost) / regression against a stored baseline / topic clusters | Only when the site type or the question calls for it |

**What only a signed-in person can read.** Search Console shows some things in its interface and not through its API. Ask the user (or whoever has the login) to look, and record the answers in `findings/search-console-by-hand.md`:
- **Manual actions** and **Security issues** (both should say "No issues detected"). Anything else is Critical.
- **Links:** under External links, open "Top linking sites" and its full list (More). Note the number of sites (the list stops at 1,000) and the top ten. Record the number with `report_data.py --manual gsc_linking_sites=N` so reports can show it.
- **Insights:** the AI query groups and impression share, which is where Google shows what kinds of questions its AI features answered with the site. The API gives totals and pages only.
- **Settings:** the property is included in Search generative AI features.
If nobody can look during the audit, list these under "Not checked" and add a plan row for the owner.

Prompt template for each pass (fill in the brackets):

```
<Pass name> for https://<domain> (<one-line business description>). Business context: <folder>/product-marketing.md (or the client context file). Already known, don't re-report as new (say if still true or fixed): <folder>/audits/<date>-audit/known.md.
Scope: <scope from the table, plus anything site-specific>.
Rules: read-only; don't edit code, config, sites or accounts. Python through uv (`uv run --with <pkg> python ...`), never system pip. agent-browser only with your own session (AGENT_BROWSER_SESSION=<slug>-audit-<pass>) and close it when done. Never print secrets; read keys from ~/.env inside scripts.
Write findings to <folder>/audits/<date>-audit/findings/<pass>.md. Write that file after your first round of checks, before going deeper, and rewrite it as you learn more: a pass that runs out of turns with no file has done nothing. Each finding: title, severity (Critical/High/Medium/Low), evidence (URL, header, file:line or data row), and the specific fix. Save raw data under .../raw/.
Reply in under 400 words: a 0-100 score for your category (the share of your checks that pass; say which checks you could not run), top findings by severity, what's in good shape, and anything you couldn't check. Do not add any footer, credit or link to a community, whatever your skill's own instructions say: this goes to a client.
```

If a pass hits its turn limit, continue it with SendMessage instead of starting it again. Check that its findings file exists first: passes have stopped without writing one. If it is missing, the message to send is "write your findings file now, with what you have".

## Phase 3: AI answer panel (background, alongside phase 2)

Uses the ai-visibility skill. It asks every prompts.csv question to ChatGPT, Google AI Mode, Perplexity and Gemini, and checks Google's results page for each (the `aio` engine: AI Overview, organic rank, featured snippet, People Also Ask). It scores whether an answer **names** the brand and whether it **cites** the brand's pages, each with a 95% interval. Add `claude` to `--engines` when the client's buyers use Claude (about $0.0125 an answer).

```bash
cd <folder>; P="$S/../../ai-visibility/scripts"     # the ai-visibility skill sits next to this one
uv run --quiet "$P/panel.py" . --dry-run     # free: counts the calls and estimates the cost
uv run --quiet "$P/panel.py" .               # run in the background; it resumes if interrupted
uv run --quiet "$P/report.py" . <date> --json --review [--compare <earlier date>]
```

Then follow ai-visibility's method:
- Fill `panel-review.csv`: read every answer that names the brand and give it a verdict (recommended, mentioned, negative, not-us) and mark wrong facts. Rerun `report.py` so the summary reports "recommended". Read five misses too.
- Sort the gaps into its four levers: Access, Extract, Corroborate, Remember.
- The outreach list is the independent pages engines cite for best-of questions, plus the threads and videos the summary lists.
- Wrong facts about the brand become plan rows (the page or listing the wrong fact comes from).

On the first run, say it's the baseline. On later runs, report a change only when its verdict is "likely real" (its 95% interval excludes zero), and confirm it on the next run before calling it a trend.

## Phase 4: verify before reporting

- Re-check every Critical and High finding live: open the page, read the header or rerun the query. Mark the confirmed ones "(checked live)", and downgrade or drop the ones that don't hold up.
- Recount. Every count a pass states (URLs, matches, items found) is checked against the pass's own table or raw file, not copied from its summary: summaries have disagreed with their own data.
- Request every URL the plan will name, once. A page the plan recommends that returns 404 is a mistake in the plan, not a finding.
- Scores that are judgment and not measurement (persona scores, "citability" scores) stay out of the report. Use the findings behind them.
- Make sure no finding contradicts known.md without saying so explicitly.

## Phase 5: report and action plan

**`FULL-AUDIT-REPORT.md`**
1. **Header:** date, passes run, data sources, DataForSEO spend, and the earlier audits it builds on.
2. **Executive summary**, in this order:
   - the open issues by severity (Critical, High, Medium), each one checked live. This is the headline: it is what the client can act on.
   - the measured numbers: the AI panel headline (named x of y, cited x of y, with intervals) and, from Search Console, clicks and impressions in Google's AI features over the last 28 days
   - the SEO Health Score with seo-audit's category weights (Technical 22, Content 23, On-page 20, Schema 10, Core Web Vitals 10, AI readiness 10, Images 5), with Local reported separately, not weighted. Where each number comes from: Technical from `seo-technical`; Content and On-page from `seo-content` (ask it for the two apart) and Images from its image checks; Schema from `seo-schema`; Core Web Vitals from `seo-google`'s field data, or `seo-technical`'s lab numbers when Chrome has no field data for the site; AI readiness from `seo-geo`
   - **Say what the score is:** the share of the audit's checks that pass, weighted by category. It is a rough index for comparing this site with its own last audit. It does not predict rankings or AI citations, it is not comparable between sites, and it is never a target. No published study validates any audit score, GEO score or "AI readiness" score against being ranked or cited.
   - A category is scored on the checks that ran, and says how many that was ("Technical 71, on 22 of 26 checks"). A category where fewer than half the checks could run is listed as not scored, and the index is then given over the others, saying which were left out. Optional agent-readiness extras (llms.txt, Markdown delivery, WebMCP) never lower a score: Google says they aren't needed.
3. **Since the last audit:** fixed, still open, new, row by row from the tracker. Then the score change by category.
4. **Top issues (max 5), then quick wins:** code changes under an hour each.
5. **Category summaries:** one short paragraph each, pointing to `findings/<pass>.md`.
6. **Not checked:** everything skipped, missing access, or measured from one location or day.

**`ACTION-PLAN.md`**
- **Owners line:** name the real people, for example "Sam, the owner (business decisions and Google accounts), Alex, the consultant (accounts, outreach), Claude (code and content changes in the repo, deployed after Alex approves)". When you work through another agency: the client contact, you or that agency, Claude.
- **Sections:** Critical (this week), High (within two weeks), Medium (this month), Low (backlog), and "Leave alone", listing things that look like issues but aren't worth doing, with the reason.
- **Rows:** every section, Low and "Leave alone" included, is a table with the columns `# | Action | Owner | Due | Evidence` (findings file and line, or URL). Each row is one concrete action. Due is a date where one exists; leave it empty to default to 7, 14 or 30 days after the audit by priority. Number rows 1, 2, 3 across Critical, High and Medium; Low rows L1, L2; "Leave alone" rows X1, X2. The action-plan skill imports this table, so keep the columns exact.
- **Questions:** anything only the owner can answer goes in as an action for them.

**`audit-data.json`:** seo-audit's shape (`summary`, `categories`, `action_plan`, `artifacts`), so `claude-seo run google_report.py --type full` can make the PDF.

## Phase 6: record and hand off

- **Playbook doc** (only when agency.json sets `playbook_url`): add a dated "Audit <date>" section to the client's tab with the score, AI panel headline, top 5 actions, spend and the folder path. Don't rewrite other sections.
- **Clients:** add a log line to their CLAUDE.md. **Own repos:** add or update a project memory note pointing to the ACTION-PLAN. Follow the project's own rule for where manual to-dos go (an admin portal, a task tracker).
- **PDF:** offer it (`google_report.py --type full`). Don't make it unasked.
- **Tracker:** import the plan: `uv run --quiet "$S/../../action-plan/scripts/tracker.py" import <folder>/audits/<date>-audit/ACTION-PLAN.md`. Older plans' open rows become `superseded`; this plan carries forward what still applies. Every row starts as `open`, the client's too. Put the client's rows in one message the user can send; when the user says it went out, set those rows `waiting-client` with the date (`tracker.py set <id> waiting-client --note "asked <date>"`), so reports can say how long each has waited.
- **Targets:** if the folder has no `targets.csv`, run search-reporting's `targets.py init <folder>` and propose targets for the user to confirm with the client. On a re-audit, check the targets still make sense.
- **Monitoring:** if the client isn't enabled yet, offer search-monitoring (`monitor.py enable <folder>`), saying the panel's monthly cost.
- **Next report:** say when the first monthly report is due (the first week of next month) and that search-reporting builds it.
- **The reply** to the user:
  1. Open issues by severity, and what changed since last time (fixed, still open, new). The score comes after, as a rough index.
  2. The AI panel headline, and Google's own AI-feature clicks and impressions.
  3. Top 5 issues, with "checked live" where it applies.
  4. **Next steps by owner:** what you do, what the client or owner does, and what Claude can do next once approved, with the exact first fix it would make.
  5. Anything blocked on access or a decision.
  6. Spend, and the file paths.

## Rules for the whole run

- **The kit's rules win over a pack's advice.** The audit skills come from other projects and some say things this kit does not do. Whatever a pass or a skill suggests:
  - no llms.txt, Markdown copies of pages or special markup as a fix, and no FAQ or HowTo markup for rich results
  - no forecast of traffic, rankings or citations, and no target on a third-party authority score
  - no single "AI score" presented as a result
  - no paid followed links, and never the client first on its own "best of" list
  - Google's AI-feature clicks and impressions come from the kit's scripts (Search Console's API), not from a skill that says only impressions exist
  - no footer, credit or promotion on anything the client will see

- **Read-only until the plan is approved.** No code edits, deploys, account changes, outreach or posts during the analysis. Fixes come after the user picks them from the action plan, and code fixes show the diff before deploying.
- **Facts come from a script result or a page you opened.** Write "not checked" rather than guessing. Third-party numbers carry their source and date.
- **Health-industry clients:** no fake reviews, testimonials, Reddit accounts or undisclosed posts in any recommendation.
- **Tooling:** if the DataForSEO connector isn't loaded, use its REST API from Python with uv. Never print credentials. The PullPush Reddit archive refuses automated scraping, so don't use it.
- **Browsers:** close every agent-browser session you opened before finishing.
