# Capabilities

Every kind of SEO, AEO and GEO work, and what does it: one of the kit's own skills, a skill from the three packs the kit installs, or a person.

Part of the [seo-aeo-geo-kit](../README.md) manual. All pages: [index](README.md).

On this page: [How to read it](#how-to-read-it) · [Setup and access](#setup-and-access) · [Research and planning](#research-and-planning) · [Technical SEO](#technical-seo) · [Content and on-page](#content-and-on-page) · [AEO](#aeo-googles-ai-features-and-answer-boxes) · [GEO](#geo-ai-assistants) · [Local](#local-search) · [Stores](#stores) · [International](#international) · [Authority](#authority-links-mentions-reviews) · [Site moves](#site-moves-and-redesigns) · [Measuring](#measuring-watching-and-reporting) · [Running the engagement](#running-the-engagement) · [Where skills overlap](#where-skills-overlap) · [Not built](#not-built)

## How to read it

| Mark | Means |
|---|---|
| **kit** | One of this repo's eight skills. Its scripts are in `skills/<name>/scripts/` |
| `seo-*` | [claude-seo](https://github.com/AgriciDaniel/claude-seo), installed by `install.sh` |
| `blog-*` | [claude-blog](https://github.com/AgriciDaniel/claude-blog), installed by `install.sh` |
| (mkt) | [marketingskills](https://github.com/coreyhaines31/marketingskills), 16 of its skills installed by `install.sh` |
| **Person** | Nobody's skill can do it. [Outside the repo](outside-the-repo.md) says who, and what the kit prepares |

You don't call any of these by name. You ask for the job ("work on the action plan", "check my redirects") and the right skill loads. The table is here so you can see that a job is covered, by what, and where the kit stops.

Paid means DataForSEO spend. Every paid step prints an estimate first and stops at a cap.

## Setup and access

| Job | Done by | Notes |
|---|---|---|
| Check keys, the Google service account and the installed packs | **kit** `seo-client-setup` | "check my SEO setup". Free |
| Create a client folder with its context files | **kit** `client-onboarding`, with `product-marketing` (mkt) for the context file's format | Researches the site and public listings |
| Draft the access request | **kit** `client-onboarding` | You send it |
| Grant access, verify properties, change account settings | **Person** (the owner) | [Accounts and settings](outside-the-repo.md#1-accounts-and-settings) |
| Prove Search Console, GA4 and Bing access with real data | **kit** `seo-client-setup` | Free |

## Research and planning

| Job | Done by | Notes |
|---|---|---|
| Buyer questions to track in AI answers | **kit** `seo-client-setup` | Drafted from the questions people already type into Google (Search Console) and live results |
| Keywords to track | **kit** `seo-client-setup` | From the site's own Search Console queries |
| What to build next, every week: searches within reach, searches with no strong page, pages losing clicks, questions people ask, the pages the AI engines cite | **kit** `search-research` | Optional. Free: it reads Search Console and the stored AI answers, and says what to build for each finding |
| Keyword research for topics the site doesn't rank for yet: volume, difficulty, intent | `seo-dataforseo` | Paid per lookup. The baseline step uses it for a new site with no search history |
| Competitor list, each domain confirmed | **kit** `seo-client-setup` | About $0.02 for the live Google results |
| Competitor teardown | `competitor-profiling`, `reverse-engineer-marketing` (mkt) | |
| Topic clusters and the internal links between them | `seo-cluster` | `blog-cluster` when the cluster is all blog posts |
| A content plan for the quarter | `seo-plan`, `content-strategy` (mkt) | The kit keeps the plan and drops any forecast table: targets come from the client's own baseline |
| A brief for one page | `seo-content-brief` | `blog-brief` for a blog post |
| An editorial calendar | `blog-calendar` | |
| Pages generated from data (locations, integrations) | `seo-programmatic` | Only when pages of that template already earn traffic |

## Technical SEO

| Job | Done by | Notes |
|---|---|---|
| Crawlability, indexability, canonicals, redirects, security headers, rendering | `seo-technical` (a pass of the full analysis) | |
| A crawl of the site, up to 500 pages: broken links, orphan pages, internal linking gaps | `seo-audit` inside the full analysis | A full crawl of a large site needs `seo-firecrawl` (a paid tool) or the owner's own crawler |
| Sitemaps: validate, generate | `seo-sitemap`; errors watched weekly by **kit** `search-monitoring` | |
| Index status of the pages that matter | **kit** `search-monitoring` (weekly, top 20 pages), `seo-google` | Google's URL Inspection API, free |
| Speed and Core Web Vitals: lab tests | `seo-technical`, `seo-unlighthouse` (many pages) | |
| Speed and Core Web Vitals: real visitors, month by month | **kit** `search-reporting` | Chrome's public data. Free |
| robots.txt, `noindex` and snippet tags, crawler access per bot | **kit** `search-monitoring` (weekly), `seo-agentic` | |
| JavaScript rendering: is the text in the page itself | `seo-technical`, `seo-geo` | |
| Images: size, format, alt text | `seo-images` | |
| Fixing any of it in code | Claude in the site's repo, through **kit** `action-plan` | You approve the diff. On a hosted CMS, a draft through its API when a token exists; otherwise instructions for the owner |
| Request indexing in Google | **Person**, signed in | Bing gets IndexNow from `seo-bing` |

## Content and on-page

| Job | Done by | Notes |
|---|---|---|
| Audit a page for usefulness, expertise, thin content | `seo-content` (a pass of the full analysis), `seo-page` for one URL | |
| Titles, descriptions, headings | `seo-page`, `seo-google` | Look at the live results page first |
| Write a new post | `blog-write` | Facts only from the client's context file or a source opened |
| Rewrite an existing post or page | `blog-rewrite`, `copywriting` (mkt) | |
| Landing and service page copy | `copywriting` (mkt) | |
| Comparison and alternatives pages | `competitors` (mkt), `seo-competitor-pages` | Never the client ranked first on its own "best of" list |
| Free tools and calculators worth citing | `free-tools` (mkt) | |
| Check the facts in a draft | `blog-factcheck` | Opens each cited source |
| Content that is decaying, or pages competing with each other | `blog-decay`, `blog-cannibalization` | |
| Does the page match what the search wants | `seo-sxo` | |
| A page that gets visits and few enquiries | `cro` (mkt), `seo-sxo` | One change at a time |
| Structured data | `seo-schema` | `blog-schema` for a post. No FAQ or HowTo markup added for rich results |
| Images for a post | `blog-image`, `seo-image-gen` | Billed image generation; asks first |
| Facts, proof, bylines, expert review | **Person** (the business) | [What only the business can supply](outside-the-repo.md#5-what-only-the-business-can-supply) |

## AEO: Google's AI features and answer boxes

| Job | Done by | Notes |
|---|---|---|
| How often Google's AI features show and send clicks to the site, and for which pages | **kit** `search-reporting`, `search-monitoring` | Search Console's own count for every search. Free |
| On the tracked questions: is there an AI Overview, does it name or cite the brand, who instead, who holds the featured snippet | **kit** `ai-visibility` (the `aio` engine) | About $0.004 a question |
| Eligibility: indexed, snippets allowed, property included in AI features | **kit** `search-monitoring` (tags and impressions), **Person** for the Search Console setting | |
| Answer-first rewrites: the page answers in its opening lines | `seo-geo`, `seo-content`, `blog-rewrite` | |
| Which questions Google's AI answered with the site | **Person**, signed in: Search Console's Insights report | No API |

## GEO: AI assistants

| Job | Done by | Notes |
|---|---|---|
| Measure whether ChatGPT, Google AI Mode, Perplexity, Gemini (and Claude) name, cite and recommend the brand, with intervals | **kit** `ai-visibility` | About $0.95 for 20 questions on the five default engines |
| Is a change between two runs real | **kit** `ai-visibility` | A verdict on every change |
| Who is named instead, and which sources the engines draw on | **kit** `ai-visibility` | The target list for the outside work |
| What to do about each source the engines cite (a list to join, a thread to answer, a competitor's page to beat) | **kit** `search-research` | Optional. From the same stored answers |
| Wrong facts about the brand in answers | **kit** `ai-visibility` (review step), then `ai-seo` (mkt) and the page or listing at fault | |
| Can AI crawlers reach the site | **kit** `search-monitoring` (weekly), `seo-geo`, `seo-agentic` | |
| Do AI crawlers and assistants really fetch it | **kit** `search-monitoring` (`crawler_hits.py`) | From server logs the owner exports |
| Visits from AI assistants and where they land | **kit** `search-reporting` | GA4 |
| Citations in Bing's AI answers; ChatGPT's business numbers | **Person** reads the dashboards; **kit** `search-reporting` records them | No API for either yet |
| What to change on the site | `ai-seo` (mkt), `seo-geo` | The kit's rules apply: no llms.txt or special markup sold as the fix |
| Getting named by other sites | **Person**, prepared by the skills under [Authority](#authority-links-mentions-reviews) | |
| Agent readiness: Markdown delivery, WebMCP | `seo-agentic` | Optional extras, never presented as a ranking fix |
| Copilot, Meta AI, Grok answers | Not measured | The panel's provider doesn't offer them. Copilot's citations come from Bing's AI Performance screen, by hand |

## Local search

| Job | Done by | Notes |
|---|---|---|
| Audit the Business Profile, listings, reviews, local pages | `seo-local` (a pass of the full analysis when the business serves a place) | |
| Rankings across a map grid, review analysis across sites | `seo-maps` | Partly paid data |
| Is the business in the map pack on the tracked questions | **kit** `ai-visibility` | From one location: a sample |
| Business Profile numbers in the report | **kit** `search-reporting` | Read off the profile by hand: Google gives no open API |
| Claim, verify and update the profile; Bing Places; Apple Business | **Person** (the owner) | [Listings](outside-the-repo.md#2-listings) |
| Review requests and replies | `referrals` (mkt) drafts; the owner sends | [Reviews](outside-the-repo.md#4-reviews) |

## Stores

| Job | Done by | Notes |
|---|---|---|
| Product pages, product markup, Shopping visibility | `seo-ecommerce`, `seo-shopify` | |
| Revenue and purchases from organic search and from AI assistants | **kit** `search-reporting` | From GA4, when it records purchases |
| The Merchant Center feed; ChatGPT's product programs | **Person** (the owner) | [Listings](outside-the-repo.md#2-listings) |

## International

| Job | Done by | Notes |
|---|---|---|
| hreflang and language targeting | `seo-hreflang` (a pass of the full analysis when the site has more than one language or country) | |
| Translate and localize posts | `blog-translate`, `blog-localize` | |
| AI answers in another country or language | **kit** `ai-visibility` | One country and language per client folder. A second market is a second folder |
| Report labels in another language | Not built | Reports are in English |

## Authority: links, mentions, reviews

All of it is done by people. The kit finds the targets, drafts, tracks and measures. The detail and the evidence are in [outside the repo](outside-the-repo.md#3-links-and-mentions).

| Job | Prepared by | Measured by |
|---|---|---|
| Audit the links the site has | `seo-backlinks` | |
| Find link targets and draft outreach | `link-building` (mkt) | Linking sites in Search Console (by hand); `referring_domains` with `--links` |
| Press pitches and answers to journalists | `public-relations` (mkt) | The panel's named rate and source list |
| A place on the lists and comparison pages the engines cite | The panel's "Sources engines use" list; `link-building`, `competitors` (mkt) | The panel |
| Directory and review-site listings | `directory-submissions` (mkt), `seo-local` | The panel's source list |
| Answers in Reddit threads and forums | The panel's thread list; `copywriting` (mkt) drafts; a named person posts | The panel |
| Videos | Outline and description drafted; `blog-repurpose` turns a post into a script; the business records | The panel's source list |
| Reviews | `referrals` (mkt) drafts requests and replies | Review count and rating in the report |
| The business's own community | `community-marketing` (mkt) | |

## Site moves and redesigns

| Job | Done by | Notes |
|---|---|---|
| Record every URL worth protecting before the change | **kit** `site-migration` (`baseline`) | Search Console pages, the sitemap, any list you add. Free |
| Build and check the redirect map | **kit** `site-migration` (`map-check`) | You and the developer fill the map; the script finds gaps, chains and loops |
| Test every redirect, on staging and after launch | **kit** `site-migration` (`check`) | One hop, permanent, to a page that is indexable |
| Watch the weeks after launch | **kit** `site-migration` (`watch`), `search-monitoring` | Old and new URLs side by side in Search Console |
| Set the redirects up on the server or platform | The developer or the owner | |
| File a Change of Address; update listings and the biggest links | **Person** | [Search Console by hand](outside-the-repo.md#6-search-console-by-hand) |

## Measuring, watching and reporting

| Job | Done by | Notes |
|---|---|---|
| Set targets from a measured baseline | **kit** `search-reporting` | |
| What to track; GA4 key events; Tag Manager | `analytics` (mkt), `conversion-tracking` (mkt) | The owner makes the account changes |
| A weekly check with alerts | **kit** `search-monitoring` | Free. Can schedule itself |
| The monthly AI panel inside a cap | **kit** `search-monitoring`, `ai-visibility` | |
| What is due across every client | **kit** `search-monitoring` | |
| Monthly report and quarterly review, as a PDF | **kit** `search-reporting` | |
| Before and after of one page's titles, headings and markup | `seo-drift` | By hand |
| Numbers from a CRM or other analytics | **kit** `search-reporting` (`--manual`) | `seo-matomo` and `seo-posthog` can pull from those tools during an audit |
| Uptime monitoring | Not built | The owner's host or a monitoring service |

## Running the engagement

| Job | Done by | Notes |
|---|---|---|
| The full analysis: every audit pass, the AI panel, verification, one plan with owners | **kit** `seo-client-setup` | About $1.50 to $2.50 |
| Turn the plan into a tracker and work each row with approval and a live re-check | **kit** `action-plan` | |
| A work log that feeds the reports | **kit** `action-plan` | |
| A row added between audits: an alert, a research pick, a client request | **kit** `action-plan` (`tracker.py add`) | |
| Rules that hold whichever skill is loaded | The client folder's `CLAUDE.md` | Written by `client-onboarding` |
| Proposals, pricing, contracts, invoicing | Not built | |
| Sending anything to a client | **Person** | Reports and emails are drafts |

## Where skills overlap

Three packs written by different people cover some jobs twice. The kit's procedures use one, and the house rules in each client folder settle the rest.

| Job | The kit uses | Also installed | Why |
|---|---|---|---|
| A full audit | **kit** `seo-client-setup`'s full analysis | `seo-audit` alone | The full analysis adds the setup gate, the AI panel, verification and a tracked plan |
| "Did anything break" | **kit** `search-monitoring` | `seo-drift` | Monitoring runs by itself each week; drift is a by-hand before and after |
| AI visibility numbers | **kit** `ai-visibility` and Search Console | `seo-geo`'s and `blog-geo`'s scores, `seo-profound`, `seo-seranking` | Measured rates with intervals, not a score. The last two need their own paid accounts |
| Search Console and GA4 numbers in a report | **kit** `search-reporting` | `seo-google`, `blog-google` | One definition per metric, the same in targets and reports |
| A brief | `seo-content-brief` | `blog-brief` | `blog-brief` when the page is a blog post |
| Clusters | `seo-cluster` | `blog-cluster` | Same reason |
| Comparison pages | `competitors` (mkt) | `seo-competitor-pages` | Either; the rule about "best of" lists applies to both |
| What to write next | **kit** `search-research` | `blog-strategy`, `content-strategy`, `seo-plan` | From this site's measured searches and cited sources, where the others start from a template. Use them to shape a plan once you know what is worth building |
| Strategy | `seo-plan` | `content-strategy` (mkt), `blog-strategy` | Its forecast table is dropped: nothing a client sees carries a forecast |
| Brand voice | `.agents/product-marketing.md` | claude-blog's `BRAND.md` and `VOICE.md` | The blog skills are pointed at the client's context file |
| Advice on llms.txt, FAQ markup, buying links, self-written "best of" lists | The kit's rules: no | `ai-seo`, `link-building`, `directory-submissions` suggest some of these | [THIRD_PARTY.md](../THIRD_PARTY.md) lists each disagreement |

## Not built

Said plainly, so nobody finds out halfway through a client engagement.

| Gap | Instead |
|---|---|
| Publishing or sending anything without a person | By design. See [outside the repo](outside-the-repo.md) |
| Reading Business Profile, Merchant Center, Bing AI Performance or ChatGPT business data | Their dashboards, by hand, into `--manual` numbers. None has an open API |
| Search Console's Links, Manual actions, Security issues, Insights and Crawl stats screens | A monthly look by hand, raised by the due list |
| A full crawl of a large site | `seo-firecrawl`, or the owner's crawler; the audit crawls up to 500 pages |
| Uptime monitoring | The owner's host |
| Copilot, Meta AI and Grok in the panel; more than one country per folder | Not offered by the panel's data provider; a second folder for a second market |
| Analytics other than GA4 in reports | `--manual` numbers |
| Report labels in languages other than English | |
| Video production, Wikipedia or knowledge panel work, app store listings, paid ads | Out of scope |
| Native Windows | WSL |
