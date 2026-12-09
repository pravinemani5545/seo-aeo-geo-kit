# Report standards

What a client report contains and how it reads. These follow common agency practice for SEO reporting (sources at the end), adapted for AI search.

## Principles

1. **Page one tells the whole story.** The executive summary and the scorecard come first. A client who reads only page one knows the result, the reason, what happens next, and what you need from them.
2. **Few KPIs, tied to the business.** Five to seven, chosen from the targets agreed in week 0, business outcomes first (leads, sales, key events), then traffic, then visibility. The same KPIs every month, so trends are comparable.
3. **Every number has a comparison.** This period, the previous period and the same period last year (seasonality), plus the target and its status. A number with no comparison tells the reader nothing.
4. **Every big move has a reason.** Any change over 20% (or any status of At risk or Behind) gets one or two sentences of context: what changed and why. Use the annotations (work done, Google updates). When the cause isn't proven, say "coincides with", not "caused by": an update starting the same week is timing, not proof.
5. **Show the work, then the plan.** What was done this period (with links), plan progress, and the next three to five actions with owners and dates.
6. **One ask.** End the summary and the "Needs from you" section with the single most important decision or action for the client.
7. **Plain language.** No jargon without a short explanation; "clicks from Google" before "organic clicks". Sentences under 25 words. No hype, no exclamation marks, no em dashes.
8. **Honest about the data.** Data notes say what each number comes from, the date range, the Search Console lag, what wasn't measured and why. Never fill a gap with an estimate presented as data.
9. **Sampled numbers carry their uncertainty.** AI panel rates are estimates from a sample of questions: show the 95% interval, and report a change only when its verdict is "likely real". "No clear change yet" is a valid finding.
10. **Traffic from AI assistants is context, not proof.** It grows as assistant usage grows. Say it "coincides with" the work, and use the panel's rates as the measure of the work (see `metrics.md`).

## Monthly report sections

| Section | Content | Written by |
|---|---|---|
| Header | Client, period, prepared by and date | Script |
| Executive summary | 3 to 5 sentences: headline result vs target, the main reason, what we do next, one decision for the client | Claude |
| Scorecard | KPI, this month, last month, change, same month last year, change, target, status | Script; one line of context under it where needed |
| Organic search trend | 13 months of clicks (non-brand and brand) and impressions, numbered annotations below | Script charts; Claude explains the trend in 2 or 3 sentences |
| Rankings | Queries by Google position (top 3, 4 to 10, 11 to 20, beyond) against last period; tracked keywords with their moves | Script |
| What moved | Top gaining and losing queries and pages | Script tables; Claude explains the biggest moves |
| AI assistants | AI assistant visits and the pages they land on, AI crawler hits from logs, panel named and cited rates with intervals, the change verdict, rates by engine, share of voice, who is named instead, sources and threads engines cite | Script |
| Google AI Overviews | How often an AI Overview shows for the tracked questions, whether it names or cites us, our organic rank for them, featured snippets, who is cited instead | Script; Claude then says what AI search as a whole means and what's next |
| Work completed | Work log entries with links; plan progress | Script |
| Next month | The next open plan rows | Script; Claude confirms or reorders |
| Needs from you | Rows waiting on the client, with days waiting; overdue owner rows | Script; Claude states the one ask |
| Data notes | Sources, ranges, lag, coverage gaps, what wasn't measured | Script, plus anything Claude found |
| Appendix | Top 20 queries and pages | Script |

## Quarterly business review sections

A QBR is strategic, not a longer monthly report. It answers: did we hit the goals, what did we learn, what's next and what does it need?

| Section | Content |
|---|---|
| Executive summary | Goals vs results in one paragraph, the biggest lesson, next quarter's focus, the decisions needed |
| Goals vs results | Every target: baseline, each month of the quarter, target, status |
| The quarter in numbers | Scorecard for the quarter vs the previous quarter and the same quarter last year |
| Initiatives and outcomes | What was shipped (from the work log and finished plan rows), grouped by type, with the result where measurable |
| What worked and what didn't | Two short lists, each item tied to evidence |
| Audit change | What the re-audit found fixed, still open and new, if one ran this quarter. Its checklist score is shown as a rough index of this site against its own last audit, never as a result in itself |
| AI visibility trend | Panel runs over the quarter: named, cited and share of voice; competitors gaining or losing; Google AI Overviews |
| Rankings | Queries by position this quarter against last; tracked keywords |
| Risks | What could stall next quarter (access, approvals, tracking, competition, Google updates) and the mitigation |
| Next quarter | Proposed targets (baseline = this quarter's last month) and the roadmap of open plan rows |
| Decisions and asks | Numbered list of what the client must decide or provide, with dates |

Send a QBR a few weeks before the client plans its next quarter or year, so the proposals can be budgeted.

## Tone and format

- Write for the business owner, not an SEO. Explain a term the first time it appears.
- Numbers: thousands separators, percentages rounded to whole numbers unless under 10%, positions to one decimal.
- Charts: one message each; titles say what the chart shows. No dual axes.
- Deliver as PDF (the record) with the HTML alongside. The cover email gives the three-line summary and the one ask; it's a draft until the user sends it.

## Sources

- AgencyAnalytics, how to create SEO reports for clients: https://agencyanalytics.com/blog/how-to-make-an-seo-report-for-clients
- The Blueprint Training, what to include in a monthly SEO report: https://theblueprint.training/seo-report/
- palvdm.com, the SEO report clients should get every month: https://palvdm.com/blog/monthly-seo-report/
- WordStream, quarterly business reviews: https://www.wordstream.com/blog/quarterly-business-reviews
- AgencyAnalytics, quarterly business review: https://agencyanalytics.com/blog/quarterly-business-review-qbr
- AI visibility metric formulas (mention rate, citation rate, share of voice): https://nicklafferty.com/blog/ai-visibility-metrics-reference/
- Why single-run AI visibility numbers need intervals (Sielinski, 2026): https://arxiv.org/abs/2603.08924
- Separating the effect of the work from platform growth (Watanabe and Nakayashiki, 2026): https://arxiv.org/abs/2606.04362
- GA4's AI Assistant channel and what it misses: https://www.searchenginejournal.com/google-analytics-adds-ai-assistant-as-default-channel-group/574974/
- Google Search Status Dashboard (ranking updates): https://status.search.google.com/
