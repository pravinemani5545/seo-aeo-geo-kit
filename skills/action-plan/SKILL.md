---
name: action-plan
description: Works through a client's SEO, AEO and GEO action plan after an audit and keeps its status current. Imports an audit's ACTION-PLAN.md into a live tracker, picks the next rows, routes each one to the right skill, enforces the approval gates (diffs before deploys, drafts before sends, account changes left to their owner), verifies fixes live, requests indexing and logs every piece of work for the monthly report. Use this whenever the user says "work on the action plan", "do row 5", "what's next for this client", "what's left", "mark 3 done", "the client did X", "log that we published Y", or asks what is open, blocked or waiting on the client. Use it right after a full analysis to import the new plan. Not for writing a new strategy or content plan (use seo-plan) or for running the audit itself (use seo-client-setup).
license: MIT
compatibility: Built for Claude Code on macOS or Linux (Windows through WSL). Runs its script with uv. Routes work to skills from claude-seo, claude-blog and marketingskills, which the kit's install.sh installs.
metadata:
  version: "1.1.1"
  source: https://github.com/pravinemani5545/seo-aeo-geo-kit
---

# Action plan

The full analysis (seo-client-setup, `references/full-analysis.md`) ends with `ACTION-PLAN.md`, a dated snapshot. This skill turns it into work: a live tracker, one row at a time, each change approved and logged, so the next report and the next re-audit know exactly what happened.

```
ACTION-PLAN.md --import--> tracker.csv --pick--> route to a skill --approve--> do it --log--> verify live --> index --> report
```

## Files (in the client folder, next to prompts.csv)

| File | What it holds |
|---|---|
| `tracker.csv` | One row per action: `id, audit, priority, action, owner, due, status, status_date, evidence, notes`. The live status |
| `worklog.csv` | One row per thing done: `date, id, type, summary, urls, by, proof`. The monthly report's "work completed" and its chart annotations |
| `audits/<date>-audit/ACTION-PLAN.md` | The snapshot the tracker came from. Never edit it |

Statuses: `open`, `in-progress`, `waiting-client` (the client or owner has to act), `blocked` (something else must happen first; say what in the note), `done`, `verified` (re-checked live after done), `wont-do` (with the reason), `superseded` (a newer audit's plan replaced it).

## Commands

Run every command as `uv run --quiet "${CLAUDE_SKILL_DIR}/scripts/tracker.py" <command>`. `${CLAUDE_SKILL_DIR}` is this skill's folder. If it appears here as that literal text rather than a path, use the base directory the skill was loaded from.

```bash
tracker.py import <folder>/audits/<date>-audit/ACTION-PLAN.md      # after every full analysis
tracker.py next --folder <folder>                                   # the next 5 open rows by priority, then due date
tracker.py list --folder <folder> --status waiting-client           # filters: --status --owner --priority --all
tracker.py set 5 done --folder <folder> --note "what changed" --proof "<commit, PR or URL>"
tracker.py log 5 "Rewrote the pricing FAQ" --type content --urls <url> --proof <commit> --folder <folder>
tracker.py log - "Requested indexing for 3 pages" --type indexing --folder <folder>   # work not tied to a row
tracker.py add "Fix the broken booking form" --priority high --owner "Claude" --folder <folder>   # a row between audits: an alert, a client request
tracker.py summary --folder <folder> --month YYYY-MM                # what the report reads
```

An id is the plan's row number (`5`, `L2`) in the current audit, or `<audit>:<id>` for an older one. Importing a newer audit marks the older plan's open rows `superseded`; the re-audit already carried forward whatever still applies. Re-importing the same audit refreshes the text and keeps the statuses. Low rows import as `L1…`; "Leave alone" rows as `X1…` with status `wont-do`. Due dates come from the plan's Due column, or default to 7 days (Critical), 14 (High) and 30 (Medium) after the audit.

## The loop for each row

1. **Pick.** `next`, or the row the user names. Read its evidence (the findings file and line) before doing anything.
2. **Route** it to the skill that does that kind of work:

| Kind of action | Skill | Notes |
|---|---|---|
| Code: redirects, canonicals, robots.txt, headers, speed, rendering | Claude in the site's repo; `seo-technical` to re-check | Show the diff and wait for approval before any deploy |
| Structured data | `seo-schema` | Validate after deploy |
| New or rewritten pages and posts | `seo-content-brief`, then `blog-write` / `blog-rewrite` / `copywriting` | Facts only from the client's context file or a source you opened |
| AI answer gaps: Access (can bots fetch it) and Extract (does the page answer plainly) | `ai-seo`, `seo-geo`, `seo-agentic` | Answer-first openings, plain facts with numbers and dates |
| AI answer gaps: Corroborate (do other sites say it) | `link-building`, `directory-submissions`, `public-relations` | The panel's "Sources engines use" list is the target list. Outreach stays as drafts until the user says send. No paid followed links for a client (see Rules) |
| Comparison and alternatives pages | `competitors`, `seo-competitor-pages` | Never rank the client first on its own "best of" list |
| Citation assets (calculators, tools, data) | `free-tools` | |
| Answers in the Reddit threads and forums the engines cite | `copywriting` for the draft; a named person posts it | The panel's "Threads and videos the engines cite" list is where to answer. Named, disclosed accounts only, and each community's own rules first. `community-marketing` is for running the client's own community |
| Reviews: asking customers, replying, reusing a quote | `referrals` (its review-program references) | No rewards and no picking only the happy customers. Requests and replies are drafts; the owner or their staff send them |
| Analytics setup: what to track, GA4 key events, Tag Manager | `analytics`; `conversion-tracking` for ad platforms | Tag Manager and GA4 changes are the owner's to make unless they gave edit access and approved |
| A page that gets visits and few enquiries | `cro`, `seo-sxo` | One change at a time, so the next report can tell what it did |
| Local listings, Business Profile | `seo-local`, `seo-maps` | Profile changes are the owner's |
| Titles and snippets | `seo-page`, `seo-google` | Look at the live results page first: an AI Overview may be taking the click |
| A tracked keyword slipping (from monitoring or the report's Rankings table) | `seo-page`, `seo-sxo` | Check what Google ranks for it now before rewriting: the intent may have shifted |
| Wrong facts about the brand in AI answers (from the panel review) | `ai-seo`, then the page or listing at fault | Fix the source the answer cites first (an old page, a directory listing), then say it plainly on our own page, then re-run the panel |
| A change that moves many URLs at once: a redesign, a new platform, a new URL structure, a new domain | `site-migration` | Before any of it ships: the baseline, the redirect map and the staging check come first |
| "What should we build next": a row that came from research | The skill named in the row's notes | `search-research` adds these rows (their ids start with A) with the evidence and the skill that builds it. They are worked like any other row |
| Agent readiness: Markdown delivery, WebMCP, llms.txt | `seo-agentic` | Optional extras. Google says they aren't needed for its AI features: never present them as a ranking fix |

3. **Approve.** Code shows the diff; content shows the draft; outreach stays a draft. Account changes (users, API settings, Cloudflare, Business Profile, Ads) go to their owner: set the row `waiting-client` with a note saying exactly what to click.
4. **Do it**, then `set <id> done --proof <commit or URL>` and `log` anything worth reporting with its URLs.
5. **Verify live.** Open the page, read the header, rerun the query or the check that found the issue. If it holds, `set <id> verified`. If not, back to `in-progress` with a note.
6. **Index.** For changed or new URLs: IndexNow through `seo-bing` (Bing, Yandex and others). A client's own IndexNow key lives in their folder's `.env`; load it for that command (`set -a; . <folder>/.env; set +a`). Google has no public API for ordinary pages, so "Request indexing" in Search Console's URL Inspection is a manual step for whoever has access: log it as `waiting-client` or do it if the user has the login.
7. **Watch.** After page changes, set or refresh a `seo-drift` baseline on those pages so a later regression is caught.

## Rules

- Never mark a row `done` without proof (a commit, a URL, a screenshot path or the owner's word), and never `verified` without a live re-check.
- Rows owned by the client go to `waiting-client`, never quietly dropped. Reports list them under "Needs from you" with how long they've waited.
- One row at a time unless the user asks for a batch. Small, reviewable changes.
- **Leave a changed page alone for 28 days** unless something broke. The weekly check and the reports compare 28-day windows, and a second change inside the window makes it impossible to say what the first one did. Pick rows that touch other pages meanwhile.
- **No paid followed links for a client.** `link-building` explains the risk and will help a site owner who decides to buy anyway; for client work the answer is no, because a manual action lands on the client's site, not on us. A paid placement is fine when its link is marked `sponsored` or `nofollow` and the sponsorship is disclosed: judge it on audience and on whether AI engines cite that page, and promise no ranking lift from it.
- **Never promise a lift.** No forecast of traffic, rankings, citations or a score goes into a plan, a proposal or a report. Targets come from the client's own baseline (search-reporting), and results are what was measured.
- Everything in `rules` of the full analysis still applies: no fake reviews, testimonials or accounts; health clients get no unsupported claims; secrets never printed.
- **The kit's rules win over a routed skill's advice.** The skills in the table come from other projects, and a few suggest things this kit does not do. Whatever one of them proposes: no llms.txt or special markup as a fix; no FAQ or HowTo markup for rich results; no forecast or authority-score target (targets come from search-reporting only, even if `seo-plan` drafts a KPI table); no single "AI score" as a result; no footer, credit or promotion on anything a client sees. If a skill points to one that isn't installed, come back to this table.
- **On a hosted site** (Webflow, WordPress, Shopify) with a token in the client's `.env`, make the change through the platform's API as a draft, show it, and publish only when the user says so. For writing skills that ask for `BRAND.md` or `VOICE.md`, use the voice and proof sections of `.agents/product-marketing.md`.
- If a fix reveals that a finding was wrong, set `wont-do` with the reason; the next audit's history step reads it.

## Handoff

Reply with: what changed (with the proof), the row's new status, what's waiting on whom, and the next row from `next`.
