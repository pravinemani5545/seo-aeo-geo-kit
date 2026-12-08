---
created: {{TODAY}}
updated: {{TODAY}}
---

# <Client name>

<One line: what the company does and for whom.> Client since <YYYY-MM-DD>. Engagement: <SEO, AEO and GEO; anything else>.

Before any marketing work, read `.agents/product-marketing.md` (product, buyers, positioning, competitors, voice, proof). This file holds how we work with this client.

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

## People
- Main contact:
- Decision maker:
- Website or dev contact:

## Access
Checklist in `access.md`. Client-only tokens live in `.env` here, never in `~/.env`.
Search Console and GA4 are read through our service account: {{SERVICE_ACCOUNT_EMAIL}}.
Our access email for this client's tools (Search Console, GA4, Tag Manager, Cloudflare, Business Profile): {{ACCESS_EMAIL}}.

## Working files
- `prompts.csv`: buyer questions tracked monthly in ChatGPT, Perplexity, Gemini and AI Overviews
- `competitors.txt`: competitors used in every comparison
- `audits/YYYY-MM-DD/`: raw data from each audit
- `reports/YYYY-MM/`: monthly reports and PDFs

## Open questions
-

## Log
- <YYYY-MM-DD>: folder created.
