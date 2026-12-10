---
name: search-reporting
description: Sets a client's SEO, AEO and GEO targets and produces client reports to agency standard, the monthly search performance report and the quarterly business review (QBR), as a PDF with an HTML copy and a cover email draft. Pulls Search Console (clicks, rankings, tracked keywords, clicks and impressions from Google's AI features), GA4 (including AI assistant visits and where they land), Bing, the AI answer panel, AI crawler hits, numbers entered by hand, the action-plan tracker and the work log. Leads with an executive summary and a KPI scorecard against targets, explains every big move, and ends with next steps and one ask. Use this whenever the user asks for a monthly report, a client report, a QBR or quarterly review, "how did this client do last month", targets, KPIs, goals or a baseline for a client. Not for an ad hoc Search Console or GA4 pull (use seo-google) or for the audit report (use seo-client-setup).
license: MIT
compatibility: Built for Claude Code on macOS or Linux (Windows through WSL). Runs its scripts with uv and needs network access, a Google service account with Search Console access, and the kit's other skills next to it. PDFs need Chrome, Chromium or Edge.
metadata:
  version: "1.1.0"
  source: https://github.com/pravinemani5545/seo-aeo-geo-kit
---

# Search reporting

Two jobs: agree targets once (week 0, then each quarter), and report against them every month and quarter. Numbers come from scripts, so they are the same every time and traceable; the words that explain them come from you, following `references/report-standards.md`.

Read both reference files before your first report for a client:
- `references/report-standards.md`: what each report contains, the principles (page one tells the story, few KPIs tied to the business, every number compared, every big move explained, one ask) and the sources.
- `references/metrics.md`: every metric's exact definition, the brand split, the target status rule, how panel runs map to periods.

Run `targets.py` and `report_data.py` as `uv run --quiet "${CLAUDE_SKILL_DIR}/scripts/<script>" <arguments>`. `${CLAUDE_SKILL_DIR}` is this skill's folder. If it appears here as that literal text rather than a path, use the base directory the skill was loaded from.

## Targets (week 0, and each quarter)

1. `targets.py init <folder>` measures the default KPIs for the last full month and writes `targets.csv` with baselines filled. Pick metrics with `--metrics` (keys from `metrics.md`, for example `--metrics manual:leads,nonbrand_clicks,queries_top10,ai_named_rate,aio_cited_rate`). Baselines that are partial (analytics set up mid-month) or that come from the first AI panel run are flagged in the notes column.
2. Propose a target and a stretch for each, from the client's starting point and the 90-day bands in `references/metrics.md` ("Setting targets"). Say why in the notes column. Don't set targets on metrics with no tracking yet (for example key events at 0 because GA4 has none): the target there is "tracking live by <date>", recorded as a plan row.
3. Confirm with the user (and through them, the client). Then `targets.py set <folder> <metric> --target N --stretch N --owner "<who>" --notes "<why>"`. Rates are fractions (0.35 = 35%).
4. `targets.py status <folder> [--month YYYY-MM]` shows Achieved, On track, At risk or Behind.

## Monthly report

Run in the first week of the next month, after Search Console's final data has settled (about 2 days).

1. **Data:** `report_data.py <folder> --month YYYY-MM` writes `reports/YYYY-MM/data.json` (every number, with sources and ranges) and `skeleton.md` (the report with every table filled).
   - `--manual leads=14 --manual revenue=8200` records numbers the kit can't pull (a CRM, a booking system, analytics other than GA4). Ask the user for them before the run; they are kept per period in `metrics-manual.csv` and appear in the scorecard (Business Profile numbers, `gbp_*`, go to the Local search section instead, unless one is a target).
   - `--links` adds referring domains (about $0.02 of DataForSEO, through the budget check).
   - Bing's AI Performance report and ChatGPT's Business Hub have no API: if the client uses them, read the month's numbers off the dashboard and pass them as `--manual bing_ai_citations=N`, `--manual chatgpt_mentions=N` (names in `references/metrics.md`).
   - **A local business:** ask for the month's Business Profile numbers (calls, direction requests, website clicks, reviews, rating, from the profile's Performance screen) and pass them as `--manual gbp_calls=N --manual gbp_directions=N ...`. With those, or with a map pack on the tracked questions, the report gains a "Local search" section.
   - The number of sites linking in comes from Search Console's Links report, which has no API: when the monthly look by hand has been done (search-monitoring), pass `--manual gsc_linking_sites=N`.
   - **A store:** nothing to do. If GA4 records purchases, revenue and purchases from organic search and from AI assistant visits are pulled on their own, and revenue leads the scorecard.
   - The Rankings section needs nothing extra; the tracked keywords table appears once `keywords.csv` exists. "Google's AI features" fills itself from Search Console (clicks and impressions in AI Overviews and AI Mode together, with the pages they link to); its table for the tracked questions needs a panel run with the `aio` engine. AI crawler counts appear when `monitoring/ai-crawlers.json` covers the period (search-monitoring's `crawler_hits.py`). "Site speed for real visitors" fills itself from Chrome's public data (Core Web Vitals at the 75th percentile, 28 days) and is left out when Chrome has too few visits from the site to report; it is one ranking signal among many, so never give it as the cause of a traffic change.
2. **Read the data notes first.** Partial GA4 data, a missing panel, an unfinished period: each changes what you can claim.
3. **Write:** copy `skeleton.md` to `report.md` (if `report.md` exists from an earlier run, merge the new tables into it instead of overwriting your words). Replace every `<!-- WRITE: ... -->` marker following `report-standards.md`:
   - Executive summary, 3 to 5 sentences: the headline result against target, the main reason, what happens next, the one ask.
   - Context for any At risk or Behind status and any move over 20%. Use the numbered annotations (Google updates, logged site changes); write "coincides with" unless the cause is proven.
   - The AI paragraph, covering assistants and Google's AI features: what the numbers mean for the business. Lead with Search Console's AI-feature clicks and impressions, because they count every real search; use the panel for who is named instead and what to do next. Report a panel change only when its verdict is "likely real"; otherwise say there is no clear change yet. AI visits "coincide with" the work (assistant usage is growing everywhere); the panel's rates are the measure of the work.
   - Next month's 3 to 5 priorities and the one ask (the same one as in the summary).
   - Every number you write must be in the tables or `data.json`. Check them.
4. **Render:** `uv run --quiet "${CLAUDE_SKILL_DIR}/scripts/render.py" <folder>/reports/YYYY-MM` writes `report.html`, `report.pdf` and `email.md`. It refuses while `WRITE` markers remain (`--draft` to preview). Paper size comes from `report_paper` in agency.json (Letter or A4), or `--paper`. The logo and accent color come from `logo_path` and `brand_color` there.
5. **Look at it.** Open the PDF (or render page 1 to a small image) and check the charts and tables before handing it over.
6. **Hand off:** the PDF path, the three-line summary and the cover email draft. Never send the email yourself; it's a draft until the user sends it. Once the user confirms it went out, log it with the action-plan skill's tracker: `tracker.py log - "Sent the YYYY-MM report" --type report --folder <folder>`.

## Quarterly business review

Same pipeline with `--quarter YYYY-Qn`, written to `reports/YYYY-Qn/`. A QBR is strategic, not a long monthly report:
- Goals vs results: each target month by month, with its status.
- Initiatives and outcomes: group the quarter's work into 3 to 5 initiatives with measured results.
- What worked and what didn't, each tied to evidence. Risks for next quarter with mitigations.
- Proposed targets for next quarter (baseline = the quarter's last month) and the roadmap from open plan rows.
- Numbered decisions and asks with dates.

If a full re-audit ran this quarter, its score change is in the skeleton; run the re-audit before the QBR when one is due (every quarter).

## Rules

- Facts only from `data.json`, the tracker, the work log or a page you opened. If something wasn't measured, the report says so; never estimate a number and present it as data.
- Plain language for a business owner, no em dashes, no hype. Explain a term the first time it appears.
- AI panel limits always appear in the data notes. Never claim an AI visibility change whose verdict is "within noise", and never from one run alone.
- Report labels and section titles are in English. Write the narrative in the client's language if asked; the tables stay as they are.
- Reports and emails are drafts until the user sends them. Client names, data and reports stay in the client's folder.
