# References

The repos, standards and sources this kit was built from and checked against, with what was taken from each and what was left out. Reviewed on 2026-12-09. Star counts and versions are as GitHub reported them that day.

How the review was done: 57 GitHub searches (667 repos), the top ones read file by file; the packaging rules read from the specifications and Claude Code's own docs; and every factual claim the kit encodes opened at its primary source. Nothing in these repos was run.

Contents: [what the kit installs](#1-what-the-kit-installs) · [packaging standards](#2-packaging-and-skill-writing-standards) · [skill repos reviewed](#3-seo-aeo-and-geo-skill-repos-reviewed) · [primary sources](#4-primary-sources-for-the-facts-the-kit-encodes) · [what the kit refuses](#5-what-the-kit-refuses-and-the-evidence) · [not built yet](#6-considered-not-built-yet)

## 1. What the kit installs

Installed by `install.sh` from their own repositories, never copied into this one. Versions and reasons are in [THIRD_PARTY.md](../THIRD_PARTY.md).

| Repo | Stars | What the kit uses it for |
|---|---|---|
| [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills) | 65,377 | 16 skills: the client context format (`product-marketing`), the AI search method (`ai-seo`), and the skills that act on a plan (links, directories, PR, community, copy, tracking and analytics, reviews, page conversion, free tools, competitor work) |
| [AgriciDaniel/claude-seo](https://github.com/AgriciDaniel/claude-seo) | 35,253 | The audit passes and their subagents, the Google and DataForSEO tooling, the budget tool and the Chromium the report renderer can use |
| [AgriciDaniel/claude-blog](https://github.com/AgriciDaniel/claude-blog) | 3,046 | Writing and refreshing the posts and pages a plan calls for |
| [vercel-labs/agent-browser](https://github.com/vercel-labs/agent-browser) | optional | Reading sites that render with JavaScript |

## 2. Packaging and skill-writing standards

| Source | What the kit follows from it |
|---|---|
| [Agent Skills specification](https://agentskills.io/specification) | `skills/<name>/SKILL.md` with the name equal to the folder, a description of 1,024 characters or fewer that says what the skill does and when to use it, only the spec's frontmatter keys (`name`, `description`, `license`, `compatibility`, `metadata`), and `scripts/`, `references/`, `assets/` inside each skill. `tests/test_kit.py` enforces all of it |
| [Anthropic: skill authoring best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices) | SKILL.md under 500 lines with detail moved to reference files one level deep; descriptions in the third person with what and when; scripts for the steps that must be exact; scripts that explain their own errors |
| [Claude Code: skills](https://code.claude.com/docs/en/skills) | `${CLAUDE_SKILL_DIR}` for script paths, so the same SKILL.md works as a personal skill and inside a plugin; descriptions kept well under the listing's cut-off |
| [Claude Code: plugins](https://code.claude.com/docs/en/plugins) and [marketplaces](https://code.claude.com/docs/en/plugin-marketplaces) | `.claude-plugin/plugin.json` and `marketplace.json` with the plugin at the repo root; one version, in `plugin.json`, bumped with each release; `claude plugin validate --strict` before every release |
| [Claude Code: plugin evals](https://code.claude.com/docs/en/plugin-evals.md) | The routing cases in [`evals/`](../evals/README.md): which skill a request should load, and which it must not |
| [vercel-labs/skills](https://github.com/vercel-labs/skills) | The layout `npx skills add` discovers. It copies each skill folder whole, which is why each skill carries its own examples and nothing a skill needs sits outside `skills/` |

Repos compared for how they package and document a skills project:

| Repo | What the kit took |
|---|---|
| [anthropics/skills](https://github.com/anthropics/skills) | The plugin-marketplace install as the first route in the README; skills at `skills/` in the root |
| [obra/superpowers](https://github.com/obra/superpowers) | One version in `plugin.json` matched by release tags; tests that check skill layout and size |
| [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills) | A version in each skill's `metadata`; a check in CI that the skills meet the spec; `npx skills add` documented beside the plugin route |
| [AgriciDaniel/claude-seo](https://github.com/AgriciDaniel/claude-seo) | A changelog with tagged releases; a tag-pinned `install.sh` kept as a route of its own; tests that keep the manifests and the docs in step |
| [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills) | A skill table near the top of the README that says when each skill is used |

## 3. SEO, AEO and GEO skill repos reviewed

"Taken" names where the idea landed in this kit. "Left out" is a pattern this kit does not use; section 5 gives the evidence. Leaving a pattern out says nothing about the rest of a repo.

| Repo | Stars | Taken | Left out |
|---|---|---|---|
| [iannuttall/seo](https://github.com/iannuttall/seo) | 682 | Search Console queries that read like questions to an AI assistant, as evidence for the tracked questions (`query_evidence.py`). A cool-down after a page changes (action-plan: leave it 28 days). Checking a drop against Google's updates before acting (the weekly check). A test that keeps em dashes out of the docs | Paid indexing submissions through a third party |
| [everyinfra/seo-skills](https://github.com/everyinfra/seo-skills) | 1,263 | Telling a Google update from a site problem (the weekly check names updates that overlap a drop). Eval cases in Claude Code's plugin eval format (`evals/`) | Traffic forecasts from a click-through curve. Hooks that block edits. Difference-in-differences attribution is noted in section 6 |
| [nowork-studio/notfair-plugin](https://github.com/nowork-studio/notfair-plugin) | 4,388 | First-party AI reports as the numbers to lead with (Search Console's AI-feature data, pulled through the API; Bing's AI Performance as a hand-entered metric). No overall score when its checks could not all run (the audit report rule in `full-analysis.md`) | Expected lift per technique from the 2024 GEO paper as a planning basis; invented pillar weights |
| [aaron-he-zhu/aaron-marketing-skills](https://github.com/aaron-he-zhu/aaron-marketing-skills) | 3,252 | "Not for X, use Y" in skill descriptions (all six). The `compatibility` field. Labelling numbers as measured or entered by hand (reports already did; the rule is now in `metrics.md`) | In-house composite scores; a very large skill set |
| [Auriti-Labs/geo-optimizer-skill](https://github.com/Auriti-Labs/geo-optimizer-skill) | 1,465 | Saying for every command what it costs and what it writes (the README's command reference) | Scoring llms.txt. Its citation fidelity check is noted in section 6 |
| [Illyism/seo-skills](https://github.com/Illyism/seo-skills) | 2,359 | Nothing yet. Its site migration workflow and competitor sitemap watch are noted in section 6 | Paid followed links; publishing on other sites to borrow their authority |
| [zubair-trabzada/geo-seo-claude](https://github.com/zubair-trabzada/geo-seo-claude) | 12,213 | Nothing | Composite citability scores, llms.txt as a scored item, projected citation or traffic lift, proposals that promise a score change |
| [Ryze-AI-Adgent/open-seo-mcp-claude-skills](https://github.com/Ryze-AI-Adgent/open-seo-mcp-claude-skills) | 11,770 | Nothing: its paid-and-organic overlap is ads work, outside this kit | Skills that need a hosted, paid connector. Treating AI referral visits as "AI visibility" |
| [ReScienceLab/opc-skills](https://github.com/ReScienceLab/opc-skills) | 1,958 | Nothing (one `seo-geo` skill over DataForSEO, already covered) | |
| [onvoyage-ai/gtm-engineer-skills](https://github.com/onvoyage-ai/gtm-engineer-skills) | 1,392 | Nothing new. It pins the format of each CSV its skills exchange with fixture files, which the kit's own tests already do | |
| [aleclindz/seo-skill-bench](https://github.com/aleclindz/seo-skill-bench) | n/a | Measuring whether a skill loads for a request at all, and what its description costs in context (the routing evals, the description length test) | Its rankings: the maintainer is also an entrant, and most results sit inside the noise it reports |
| [discoveredlabs/awesome-aeo-seo-tools](https://github.com/discoveredlabs/awesome-aeo-seo-tools) | n/a | The list the kit was first checked against, section by section, in [coverage.md](coverage.md) | Self-hosted dashboards, Markdown served to bots, llms.txt generators |

Also read and not used: [every-app/open-seo](https://github.com/every-app/open-seo) (a self-hosted app, not skills), [seo-skills/seo-audit-skill](https://github.com/seo-skills/seo-audit-skill), [garrettjsmith/localseoskills](https://github.com/garrettjsmith/localseoskills), [tigerless-labs/seo-ops](https://github.com/tigerless-labs/seo-ops) and [squirrelscan/skills](https://github.com/squirrelscan/skills).

## 4. Primary sources for the facts the kit encodes

| Fact | Source | Where the kit uses it |
|---|---|---|
| Search Console's API returns clicks and impressions from Google's generative AI features alone (`scope: "generativeAi"`, data from 2026-05-18, no queries, no positions) | [Search Analytics: query](https://developers.google.com/webmaster-tools/v1/searchanalytics/query), [Generative AI performance report](https://support.google.com/webmasters/answer/16984139) | `search_data.py`, reports, targets, the weekly check, `connect_site.py`. Tested live on 2026-12-09 |
| A site appears in Google's AI features when its pages are indexed, allow a snippet, and the property is included in Search generative AI features. No special files, markup or schema are needed | [Optimizing your website for generative AI features on Google Search](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide), [Control how your content is used for generative AI](https://developers.google.com/search/docs/fundamentals/gen-ai-controls) | The access checklist, the connect step, the zero-impressions alert, `evidence.md` |
| Google's ranking updates and their dates | [Google Search Status Dashboard](https://status.search.google.com/summary) | Report chart markers, the weekly check |
| Bing reports AI citations (Copilot and Bing's AI answers), cited pages and sample grounding queries. No API yet | [AI Performance in Bing Webmaster Tools](https://blogs.bing.com/webmaster/February-2026/Introducing-AI-Performance-in-Bing-Webmaster-Tools-Public-Preview) | `manual:bing_ai_citations` in `metrics.md` |
| ChatGPT's Business Hub shows a claimed business its mentions and website clicks | [Setting up your business on ChatGPT](https://help.openai.com/en/articles/20001635-businesses-in-chatgpt) | The access checklist, `manual:chatgpt_mentions` |
| AI crawler names, what each is for, and which follow robots.txt | [OpenAI](https://developers.openai.com/api/docs/bots), [Anthropic](https://privacy.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler), [Perplexity](https://docs.perplexity.ai/docs/resources/perplexity-crawlers), [Google](https://developers.google.com/crawling/docs/crawlers-fetchers/overview-google-crawlers), [Meta](https://developers.facebook.com/docs/sharing/webmasters/web-crawlers), [Apple](https://support.apple.com/en-us/119829), [Mistral](https://docs.mistral.ai/robots), [DuckDuckGo](https://duckduckgo.com/duckduckgo-help-pages/results/duckassistbot), [Common Crawl](https://commoncrawl.org/ccbot) | `crawler_hits.py`, the weekly crawler check |
| GA4's AI Assistant channel | [GA4 default channel group](https://support.google.com/analytics/answer/9164320) | Visits from AI assistants |
| The AI engines' answers, sources and prices | [DataForSEO API](https://docs.dataforseo.com/v3/) | The AI panel. Costs in the docs were measured on real runs |
| How much AI answers vary, and what moves citations | The studies listed there, each opened and checked | [`evidence.md`](../skills/ai-visibility/references/evidence.md) |
| Core Web Vitals for real visitors: the 75th percentile of LCP, INP and CLS per 28-day window, about nine months back | [CrUX History API](https://developer.chrome.com/docs/crux/history-api); [page experience](https://developers.google.com/search/docs/appearance/page-experience) for how Google uses them | `search_data.crux_history`, the reports' speed section |
| The robots meta tag and `X-Robots-Tag`: `noindex`, `nosnippet`, `max-snippet`, rules addressed to one crawler | [Robots meta tag specifications](https://developers.google.com/search/docs/crawling-indexing/robots-meta-tag) | The weekly snippet-tag check, the migration check |
| Site moves: map every URL, permanent server-side redirects, no chains, no mass redirect to the homepage, keep redirects a year, Change of Address for a new domain | [Site moves with URL changes](https://developers.google.com/search/docs/crawling-indexing/site-move-with-url-changes), [redirects](https://developers.google.com/search/docs/crawling-indexing/301-redirects), [Change of Address](https://support.google.com/webmasters/answer/9370220) | The `site-migration` skill |
| Search Console's Links report: linking sites by root domain, tables capped at 1,000 rows, no API | [Links report](https://support.google.com/webmasters/answer/9049606) | `manual:gsc_linking_sites`, the monthly look by hand |
| What links, listings, reviews, mentions, forum threads and videos do for ranking and for AI answers | Google, Microsoft, OpenAI, Apple, Cloudflare and Reddit's own pages, and the studies by Ahrefs, Semrush, BrightLocal and G2, each quoted and linked where it is used | [Outside the repo](outside-the-repo.md) |

## 5. What the kit refuses, and the evidence

| Common practice | Why the kit doesn't do it | Evidence |
|---|---|---|
| Scoring a site on llms.txt, or selling it as a fix | Google says its Search and AI features don't use such files. In one study of 137,000 sites, 97% of llms.txt files got no requests at all in a month | [Google's guide](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide), [Ahrefs, 2026](https://ahrefs.com/blog/llmstxt-study/) |
| A single "GEO score", "AI readiness score" or "citability score" | No published study shows such a score predicts being cited. The kit reports checks that passed or failed and rates that were measured, with intervals | Section 3; [`evidence.md`](../skills/ai-visibility/references/evidence.md) |
| "Add FAQ or other schema to get cited by AI" | A study that followed 1,885 pages after they added schema found citations barely moved on any platform. Google says structured data isn't required for its AI features. Schema stays in the plan for what it does do: rich results and clear facts | [Ahrefs, 2026](https://ahrefs.com/blog/schema-ai-citations/), [Google's guide](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide) |
| An AI "rank", or a claim from one run | The same question gives different answers each time. Rates need intervals and a change needs a test | [Sielinski, 2026](https://arxiv.org/abs/2603.08924), [Schulte et al., 2026](https://arxiv.org/abs/2604.07585), [SparkToro, 2026](https://sparktoro.com/blog/new-research-ais-are-highly-inconsistent-when-recommending-brands-or-products-marketers-should-take-care-when-tracking-ai-visibility/) |
| Forecasts and promised lift in a plan or a proposal | They come from a click-through curve or a score, not from the client's site. Targets are set from the client's own baseline and judged on what was measured | `metrics.md`, "Setting targets" |
| "AI visits went up, so the work worked" | Visits from assistants are rising for every site | [Watanabe and Nakayashiki, 2026](https://arxiv.org/abs/2606.04362) |
| Paid followed links, fake reviews, undisclosed posts | Outside Google's spam policies, and the penalty lands on the client | [Google's spam policies](https://developers.google.com/search/docs/essentials/spam-policies) |

## 6. Considered, not built yet

Ideas from the review that would fit the workflow and are not in this release, so nobody assumes the kit does them.

| Idea | Seen in | Why not yet |
|---|---|---|
| Did a change work? Clicks on the changed pages against the rest of the site, before and after, with an interval | everyinfra/seo-skills | A wrong verdict here is worse than none. It needs testing on several sites first. Until then reports say "coincides with" |
| Checking each sentence of an AI answer against the pages it cites | Auriti-Labs/geo-optimizer-skill | The review step has Claude read every answer that names the brand; an automatic pre-sort would help on large panels |
| A site or domain migration workflow (baseline, redirect map, compare) | Illyism/seo-skills, everyinfra/seo-skills | A skill of its own. `seo-drift` covers the before-and-after of single pages |
| Watching competitors' sitemaps for new pages | Illyism/seo-skills | Sitemaps vary too much for a check that must run unattended every week without false alarms |
| Paid and organic search overlap | Ryze-AI-Adgent/open-seo-mcp-claude-skills, everyinfra/seo-skills | Needs Google Ads data; the kit covers organic and AI search |
| Entity checks without keys (Wikidata, news mentions, archive history) | aaron-he-zhu/aaron-marketing-skills | Useful in onboarding; not yet weighed against what `seo-local` and `ai-seo` already check |
