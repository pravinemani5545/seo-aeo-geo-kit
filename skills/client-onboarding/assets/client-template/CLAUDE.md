---
created: {{TODAY}}
updated: {{TODAY}}
---

# <Client name>

<One line: what the company does and for whom.> Client since <YYYY-MM-DD>. Engagement: <SEO, AEO and GEO; anything else>.

Before any marketing work, read `.agents/product-marketing.md` (product, buyers, positioning, competitors, voice, proof). This file holds how we work with this client.

At the start of a session, read `monitoring/alerts.md` if it exists and run this client's due list (search-monitoring: `monitor.py due --folder .`), then say what needs attention.

## Business
- Site:
- What they sell, to whom:
- Primary buyer we're growing:
- Goal (what counts as a win):
- 90-day targets:
- Markets and languages:
- Pricing (public or private):

## Website and stack
- Platform and CMS:
- Hosting and CDN:
- Analytics and tags:
- Forms, booking and CRM:
- Other subdomains and apps:
- Who ships site changes:

## Rules
- Brand and copy rules:
- Compliance limits:
- Never:
- Approvals (who, turnaround):

## House rules
These apply to every piece of search work for this client, and they win over the advice or templates of any skill that says otherwise.
- **Measured or not said.** No forecast of traffic, rankings, citations or revenue, and no target on a third-party authority score, even where a skill's template has a table for one. Targets live in `targets.csv`.
- **No single "AI score" or "GEO score" as a result.** An audit's checklist score is a rough index of this site against its own last audit.
- **No llms.txt, Markdown copies of pages or special markup presented as a fix,** and no FAQ or HowTo markup added for rich results.
- **No paid followed links, link swaps or link networks.** A paid placement is marked `sponsored` and disclosed.
- **No fake, gated or rewarded reviews, no undisclosed posts or accounts,** never this client first on its own "best of" list, and no editing Wikipedia about them.
- **Google's AI-feature clicks and impressions come from the kit's own scripts,** which read Search Console's API. A skill that says only impressions exist is out of date.
- **Nothing the client sees carries a third-party footer, credit or promotion,** whatever a skill says to append.
- **Voice and facts come from `.agents/product-marketing.md`.** If a writing skill asks for a `BRAND.md` or `VOICE.md`, give it that file's voice and proof sections.
- **Nothing is published, deployed, sent or changed in an account without approval.**
- **No redesign, platform change or URL change ships without a redirect map that has been tested** (site-migration skill).
- If a skill points to another skill that isn't installed, use the routing table in the action-plan skill.

## People
- Main contact:
- Decision maker:
- Website or dev contact:

## Access
Checklist in `access.md`. Client-only tokens live in `.env` here, never in `~/.env`.
Search Console and GA4 are read through our service account: {{SERVICE_ACCOUNT_EMAIL}}.
Our access email for this client's tools (Search Console, GA4, Tag Manager, Cloudflare, Business Profile): {{ACCESS_EMAIL}}.

## Working files
- `prompts.csv`: buyer questions tracked monthly in ChatGPT, Google AI Mode, Perplexity, Gemini and Google's AI Overviews
- `competitors.txt`: competitors used in every comparison
- `brand.json`: the AI panel's names, domains, competitors and market (country, language)
- `keywords.csv`: the tracked searches, with the page meant to rank and a priority
- `audits/YYYY-MM-DD-audit/`: each full analysis (ACTION-PLAN.md is its snapshot); `audits/YYYY-MM-DD/`: AI panel runs
- `tracker.csv`: the live status of every action (action-plan skill); `worklog.csv`: what was done, when, with proof
- `targets.csv`: agreed targets with baselines (search-reporting skill)
- `monitoring/`: weekly checks and `alerts.md` (search-monitoring skill)
- `reports/YYYY-MM/` and `reports/YYYY-Qn/`: monthly reports and quarterly reviews (search-reporting skill)
- `migration/`: only when the site is redesigned or moved: the URL baseline, the redirect map and its checks (site-migration skill)

## Open questions
-

## Log
- <YYYY-MM-DD>: folder created.
