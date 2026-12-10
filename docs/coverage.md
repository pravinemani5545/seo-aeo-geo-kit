# What the kit covers

A check of the kit against [awesome-aeo-seo-tools](https://github.com/discoveredlabs/awesome-aeo-seo-tools), a directory of AEO, GEO and SEO tools and research kept by Discovered Labs (an AEO agency; several entries are its own tools), and its two sister lists. Reviewed section by section on 2026-12-08. For each area: what the kit does, and what it leaves out on purpose.

The short version: the list's content guidance and audit tools were already covered by the skill packs the kit installs. Its measurement method, monitoring features and log analysis were not, and were added in v1.0.

This page maps one list. The wider review, of the most used SEO, AEO and GEO skill repos on GitHub, the packaging standards and the primary sources, is in [references.md](references.md).

## How AI search works, and content strategy

| The list covers | In the kit |
|---|---|
| How ChatGPT, AI Overviews, AI Mode and Gemini retrieve and cite; query fan-out | `ai-seo` (how AI search works, fan-out, platform factors) and `seo-geo`. The panel also records the searches ChatGPT actually ran for each tracked question |
| Content frameworks for getting cited (answer-first passages, entity clarity, third-party validation, freshness, schema) | `ai-seo` (structure, authority, presence), `seo-geo` (a checklist of what makes a passage quotable; the kit uses its findings and drops its score), `seo-content`, `seo-schema`. The kit's four levers (Access, Extract, Corroborate, Remember) sort an audit's gaps into the same ground |
| The research: what drives citations, earned media bias, listicles, Reddit and YouTube | Summarized with sources, each checked at the source, in [`skills/ai-visibility/references/evidence.md`](../skills/ai-visibility/references/evidence.md) |
| Engines differ, so per-engine numbers aren't comparable | The panel reports every engine apart and compares an engine only with itself over time |

## Measurement

| The list covers | In the kit |
|---|---|
| Single runs are noisy; use confidence intervals and repeat runs | Every panel rate has a 95% interval that resamples whole questions. `--runs N` repeats the panel and reports consistency |
| Sample-size calculators | Each panel summary ends with its own precision and the number of questions (asked once or three times) needed for ±10 or ±5 points, with the cost |
| Telling a real change from noise | `--compare` tests each change on the questions asked both times and labels it "likely real" or "within noise" |
| Separating the effect of the work from platform growth | Reports say AI visits "coincide with" the work, and use panel rates, which don't grow with assistant usage, as the measure |
| Logged-out testing can undercount | Stated as a limit in every report. The ChatGPT engine does use web search |
| First-party AI reports from the engines themselves | Search Console's generative AI numbers (clicks and impressions in AI Overviews and AI Mode, every search, real users) are read through its API into reports, targets and the weekly check. Bing's AI Performance and ChatGPT's Business Hub have no API yet and are entered by hand as `manual:` metrics |
| Mention rate, citation rate, share of voice, position, sentiment | Named, cited, share of voice and position are computed. Sentiment and "is this a real recommendation" come from the review step: a person (or Claude) reads each answer that names the brand and records a verdict, and wrong facts are listed |

## Monitoring and tracking

| The list covers | In the kit |
|---|---|
| Tracking ChatGPT, Perplexity, Gemini, Claude, AI Overviews over time | The `ai-visibility` panel: ChatGPT, Google AI Mode, Perplexity, Gemini and Google's results with AI Overviews by default, Claude as an option. `search-monitoring` runs it monthly inside a spending cap |
| Competitor benchmarking | Share of voice against the competitors in `brand.json`, "who is named instead", and who AI Overviews cite instead |
| Citation sources by type; Reddit threads worth joining | "Sources by type" and "Threads and videos the engines cite" in each summary, plus the forum threads Google itself shows for the questions |
| Search Console, GA4 and Bing in one place | `search_data.py` reads all three for monitoring and reports; `seo-google` and `seo-bing` for deeper pulls |
| Server logs: which AI crawlers visit | `crawler_hits.py` reads access logs and counts requests by bot and purpose, including pages fetched for a user's question |
| Self-hosted dashboards (elmo, canonry, ansvisor, ai-cmo) | **Not included.** They are separate systems to host and keep running. The kit keeps plain files in each client's folder and produces reports from them. If you want a live dashboard, those projects are the place to look |

## Audits

| The list covers | In the kit |
|---|---|
| All-in-one GEO and AEO audit tools | The full analysis runs specialist passes (technical, content, schema, AI search, Google data, authority, search experience, local) through claude-seo's agents, then verifies every serious finding live |
| Agent readiness: can AI agents read and use the site | `seo-agentic` (accessibility tree, robots and content signals, Markdown delivery, WebMCP, discovery files) |
| Rewriting content automatically to raise citations (AutoGEO and similar research code) | **Not included.** Research code tuned to benchmarks. Content changes go through a person: brief, draft, approval, then a panel re-run to see whether it worked |

## Technical infrastructure

| The list covers | In the kit |
|---|---|
| llms.txt generators and registries | `seo-geo` and `seo-agentic` check for llms.txt and can draft one. **It is never sold as a fix:** Google states that no special files or markup are needed for its AI features, and the evidence that other engines use it is thin |
| Serving Markdown to AI bots from the same URL (dualmark, agent-seo) | `seo-agentic` audits whether a site does this. **Not installed by the kit:** it changes how the client's site serves pages, the benefit is unproven, and it belongs in the client's codebase with their developer's sign-off |
| Putting link graphs in HTTP headers; AI share widgets | **Not included.** One-off experiments, not established practice |
| Crawler access: robots.txt, CDN and firewall layers | Checked at onboarding (layer by layer), in the audit, and every week by monitoring |

## Research and data platforms

| The list covers | In the kit |
|---|---|
| SERP, keyword and backlink data | DataForSEO through `seo-dataforseo` and the kit's own scripts; Search Console as the source of truth for rankings; Moz and Bing as free second sources |
| Topic clustering, content gaps | `seo-cluster`, `seo-plan`, `competitors`, `seo-competitor-pages` |
| Page extraction for JavaScript sites | claude-seo's own renderer, `agent-browser`, and `seo-firecrawl` if you have a Firecrawl key |
| Other skill packs (NotFair, Agentic-SEO-Skill, recomby-geo, codex-seo) | **Not installed.** They overlap claude-seo, target other markets or other agents. One well-run stack beats three overlapping ones; see [THIRD_PARTY.md](../THIRD_PARTY.md) for what is installed and why |
| Ahrefs, SE Ranking and other paid data MCP servers | **Not required.** claude-seo's `seo-ahrefs` and `seo-seranking` skills work if a client already pays for those tools |

## What the kit does not do

- **It doesn't publish or post for you.** Code deploys, CMS publishing, outreach emails and community posts are drafted and wait for a person.
- **It doesn't measure logged-in, personalized answers.** Nobody outside the AI companies can, at scale.
- **It doesn't report from analytics tools other than GA4.** Enter those numbers by hand as `manual:` metrics; claude-seo's `seo-matomo` and `seo-posthog` can pull them for you.
- **Its report labels are in English.** The narrative can be written in any language.
- **It doesn't run on Windows natively.** macOS and Linux only, both tested in CI. On Windows it runs inside WSL, which is Linux.
- **It doesn't forecast, and it prints no single "AI score".** The reasons, and the ideas that were considered and not built yet (page-level attribution, site migrations, competitor sitemap watching), are in [references.md](references.md#5-what-the-kit-refuses-and-the-evidence).
