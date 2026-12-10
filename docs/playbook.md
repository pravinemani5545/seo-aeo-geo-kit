# 90-Day SEO and AI Search Playbook

What to do with a client after the first full analysis: the 90-day plan, the weekly rhythm, the skills behind each task, and the setup questions that come up with every new client. The tools and keys themselves are in [setup](setup.md). The work that happens off the site and outside this repo (links, reviews, listings, mentions, videos) has its own page, with the evidence for each: [outside the repo](outside-the-repo.md).

Ninety days is enough to fix what leaks, ship a few assets that search and AI engines cite, and start earning links. It is not enough to build high authority, which compounds over 6 to 12 months. For an established small site done well, expect 30% to 100% more clicks, page 1 for long-tail and local searches, and head terms still a quarter or two away.

## What to expect in 90 days

Rules of thumb from client work, not guarantees. Set each client's numbers from their own baseline in week 0. One established small site in this work went from 35 to 116 Google clicks a week between June and November 2026.

| Starting point | Typical 90-day result, plan done well | What 90 days will not do |
|---|---|---|
| New site: under 6 months old, under 10 referring domains | Core pages indexed, first brand and long-tail rankings, tens of clicks a week; first AI citations only if the site has a tool or original data | Page-1 rankings for competitive terms; any meaningful authority |
| Established small site: indexed, 50 to 500 clicks a week, few links | Clicks up 30% to 100%; page 1 for long-tail and local searches; head terms move from pages 3 and 4 toward page 2; AI referrals grow if the site has tools or answer-first pages | Top-5 rankings for head terms owned by national brands |
| Strong site: thousands of clicks a week, healthy links | Clicks up 10% to 30%, mostly from click-through fixes, content refreshes and AI citations | Step changes; growth here compounds slowly |

Authority is the slow part everywhere: a new link takes weeks to be crawled and counted, and rankings follow one to three months later. This playbook starts that clock in month one so it pays off in months four to twelve.

## Week 0: set up before day 1

One to two days per client. Nothing in the plan is measurable without these. The kit's skills do most of it: `client-onboarding`, then `seo-client-setup` (connect, baseline inputs, full analysis).

- [ ] Access: Google Search Console (full user, plus the service account for the API), the site's analytics, Bing Webmaster Tools (imports from Search Console in minutes), Google Business Profile if local, and the CMS or code repo.
- [ ] Two owner checks for AI search: in Search Console, the property is included in Search generative AI features (the connect step raises it when Google's AI features show no links to the site); and, where the business is eligible, the owner claims its profile in ChatGPT's Business Hub, which then reports mentions and website clicks.
- [ ] Baseline audit: the full analysis (`seo-client-setup`, `references/full-analysis.md`). It runs the specialist passes and sets what everything later is compared with.
- [ ] Optional: a `seo-drift` baseline on the top 20 pages, for a before and after of titles, headings and schema when pages change. It is a manual tool; the weekly check watches index status, `noindex` and no-snippet tags, robots.txt and crawler access on its own.
- [ ] Baseline numbers: 28-day and 90-day clicks, impressions, click-through rate and position; clicks and impressions from Google's AI features (Search Console's own count); indexed vs submitted pages (a URL inspection sweep); the number of linking sites from Search Console's Links report (read by hand and entered with `--manual gsc_linking_sites=N`, because the API doesn't return it), or DataForSEO's referring-domain count with `--links`; AI referral sessions (ChatGPT tags its visits `utm_source=chatgpt.com`).
- [ ] Target searches: `keywords.csv` (keyword, page, priority), drafted from the Search Console queries the site already shows for (`query_evidence.py` sorts them into buying searches and typed questions) and trimmed with the client. Reports and the weekly check track these.
- [ ] AI prompt portfolio: 20 to 40 buyer questions asked to ChatGPT, Perplexity, Gemini, Google AI Mode and Google's AI Overviews, recording who is named and cited, with a 95% interval on each rate (`ai-visibility`, with the method from `ai-seo`). Review the answers that name the client, so the baseline says "recommended", not just "named" (`report.py --review`).
- [ ] Business facts sheet: one name, address, phone, founding year and price list; find every listing that disagrees (`seo-local`).
- [ ] Targets: `search-reporting` measures the baselines into `targets.csv` and proposes realistic and stretch values; agree them with the client and name an owner per metric.
- [ ] Tracker and monitoring: import the audit's plan into `tracker.csv` (`action-plan`) and enable the weekly check and monthly panel (`search-monitoring`).
- [ ] Owners: who decides, who publishes, who does outreach, and how fast approvals come back.

## The 12-week plan

Three four-week phases. Each ends at a gate; start the next phase's builds only when its gate is met. Copy this checklist into each client's notes and add owners. The first full analysis's ACTION-PLAN.md feeds weeks 1 to 4.

**How the plan covers all three layers.** Every phase works on SEO, AEO and GEO together:

| Layer | Weeks 1 to 4 | Weeks 5 to 8 | Weeks 9 to 12 | Measured by |
|---|---|---|---|---|
| SEO: rank on Google and Bing | Technical fixes, click-through fixes, Bing and IndexNow | Referring domains, reviews | Content cluster, fact and date refresh | Search Console rankings, impressions and clicks |
| AEO: be the answer | Indexing and snippets; AI-feature baseline from Search Console; AI Overview baseline on the tracked questions | Answer-first rewrites of the top pages | AI Overview re-check | Clicks and impressions in Google's AI features (Search Console), and on the tracked questions, who the AI Overview names and cites |
| GEO: be recommended by AI | AI crawler access, consistent facts, AI prompt baseline | Citation assets, roundups and review sites, videos, open community presence | AI prompt re-run | Share of AI answers naming the brand, citations, AI referral visits |

### Weeks 1 to 4: fix what leaks

- [ ] Fix the audit's critical issues: indexing blockers, broken pages, redirect chains, missing canonicals (`seo-technical`, `seo-google`).
- [ ] Fix pages already ranking 1 to 10 with low click-through: check the live results page first, then the title, description and opening answer (`seo-google`, `seo-page`).
- [ ] Make business facts identical everywhere and claim review profiles (`seo-local`, `ai-seo`).
- [ ] Check reliability: hosting limits, that a failed database read is never cached as a "not found" page, and that the owner has uptime alerts on at their host or a monitoring service. The kit's own check is weekly, which is too slow for an outage.
- [ ] Verify Bing Webmaster Tools and turn on IndexNow (`seo-bing`).
- [ ] Check AI crawler access: robots.txt, any Cloudflare or host firewall rules, and that key text is in the page itself, not added by scripts (`seo-agentic`, `seo-geo`).
- [ ] Add structured data to the main templates: Organization, Article with a named author, Service or Product, Breadcrumb (`seo-schema`). It earns rich results and states the facts plainly; it has not been shown to raise AI citations.
- [ ] Record which buyer questions show an AI Overview, who it cites and where the site ranks for them: the `aio` rows of the week-0 panel already hold this (`ai-visibility`).

Gate: no critical audit issues open, baselines recorded, top-10 click-through fixes live.

### Weeks 5 to 8: build and earn

- [ ] Ship two to four citation assets: a free tool, calculator, original data set or practice quiz; these are what answer engines cite and people link to (`free-tools`, `seo-content`, `seo-geo`).
- [ ] Rewrite the five pages with the most impressions so each opens with a quotable answer, numbers and dates (`seo-content`, `seo-geo`, `copywriting`).
- [ ] Earn 10 to 20 relevant referring domains: associations, partners, directories, press answers, guest pieces (`link-building`, `directory-submissions`, `public-relations`).
- [ ] Start a reviews routine: ask every customer the same way, reply to every review, and collect first-party testimonials for the site (`referrals` drafts the requests and replies; the owner or their staff send them). No rewards, and no asking only the happy ones.
- [ ] Publish two videos on the asset topics, with chapters and a link back. The client records them; Claude drafts the outline, title, description and chapters.
- [ ] Pitch inclusion in the "best X" roundups and review sites that AI answers draw on. The ai-visibility panel's "Sources engines use" list is the target list (`link-building`, `competitors`).
- [ ] Start an open community presence: a named person at the client answering questions in the Reddit threads and forums the panel shows the engines citing, under their own name, with their link to the business disclosed. `copywriting` drafts; the person posts. Never an undisclosed post, and each community's rules come first.

Gate: new assets indexed, first new linking sites visible in Search Console's Links report (the monthly look by hand).

### Weeks 9 to 12: compound

- [ ] Build one content cluster from queries that show impressions but have no page (`seo-cluster`, `seo-plan`, `blog-write`).
- [ ] Refresh facts and dates on the top pages ahead of the client's peak season.
- [ ] Re-run the AI prompt panel and compare with week 0 (`ai-visibility`, `report.py --compare`). The comparison covers the assistants and AI Overviews, and says whether each change is likely real or within noise; only report the first kind as a result.
- [ ] Day-90: a re-audit (the full analysis again), then the quarterly business review (`search-reporting --quarter`) against the targets, with next quarter's targets and plan.

Gate: review done and next-quarter targets agreed.

## Weekly rhythm

About three hours of the client's or your time a week; Claude does the analysis and drafting.

| When | What | Skill | Output |
|---|---|---|---|
| Monday (scheduled) | This week vs last: Google clicks, Google's AI features, tracked keywords that dropped, top pages' index status, sitemaps, GA4 visits and key events, Bing clicks, `noindex` and no-snippet tags, robots.txt, crawler access | `search-monitoring` | `monitoring/<date>-weekly.md`, alerts only when something changed |
| Monday | Read the alerts and the due list. For pages changed last week, an optional before and after by hand | `search-monitoring`; `seo-drift` | Fixes added to the tracker |
| Monday | Optional: "what should we build this week?" One thing to build, one to fix, one off the site, each with its evidence | `search-research` | The chosen ones become tracker rows |
| Tuesday | One content task from the tracker: a new page, asset or rewrite | `action-plan`, `seo-content-brief`, `seo-content`, `seo-geo` | Page live, indexing requested, row marked done |
| Wednesday | Two link actions | `link-building`, `directory-submissions` | Two submissions, logged |
| Monthly (scheduled) | The tracked AI prompts, within the client's cap (about $0.95 for 20 questions on the five default engines) | `search-monitoring`, `ai-visibility` | Named and cited vs last run, with a verdict on each change |
| Monthly, if the host gives access logs | AI crawler hits by bot and purpose | `search-monitoring` (`crawler_hits.py`) | `monitoring/ai-crawlers.json`, shown in the report |
| Friday | Leads or sales that came from search, from the client's CRM or inbox. GA4 visits and key events are already in Monday's check | The client | A number for the monthly report (`--manual leads=N`) |
| Once a month | The Search Console screens with no API: manual actions, security issues, linking sites, AI query groups, crawl stats | You or the client, signed in (`search-monitoring` lists the steps) | Logged in the work log; the linking-sites count in the report |
| First week of the month | The monthly client report; technical audit and speed | `search-reporting`, `seo-audit`, `seo-unlighthouse` | Report PDF to the client; fix list into the tracker |

## The skill stack, ranked

Ranked by impact for a typical client. Unmarked skills come from [claude-seo](https://github.com/AgriciDaniel/claude-seo); `(kit)` is this repo; `(mkt)` is [marketingskills](https://github.com/coreyhaines31/marketingskills).

| Rank | Skill | What it does | Use |
|---|---|---|---|
| 1 | `seo-client-setup` (kit) | Connects a site, drafts buyer questions and competitors, runs the full analysis | Week 0, then each re-audit |
| 2 | `seo-audit` and the specialist passes | Full-site crawl and prioritized fix list | Inside the full analysis; monthly on its own |
| 3 | `seo-google` | Search Console clicks, positions and movers; URL inspection; speed data | Weekly |
| 4 | `ai-visibility` (kit) + `ai-seo` (mkt) | Who AI engines name and cite for buyer questions; what to change | Monthly |
| 4b | `action-plan`, `search-monitoring`, `search-reporting` (kit) | Work the plan with a tracker; weekly checks and alerts; monthly reports and QBRs | Every week |
| 4b | `search-research` (kit, optional) | What to build next, from the site's own searches and the pages the AI engines cite | Weekly pick, monthly refresh |
| 4c | `site-migration` (kit) | A redesign, platform change or domain move without losing the traffic: baseline, redirect map, checks, the weeks after | Whenever the site itself changes |
| 5 | `seo-content-brief` + `seo-content` | Briefs from real queries; E-E-A-T and quality review | Every page |
| 6 | `seo-geo` | Quotable passages, AI crawler access, citability | Every page |
| 7 | `seo-backlinks` + `link-building` + `directory-submissions` (mkt) | Link profile, outreach targets, directory listings | Weekly |
| 8 | `seo-technical` + `seo-drift` + `seo-unlighthouse` | Crawl, Core Web Vitals, regression alerts, Lighthouse across many pages | Drift weekly, the rest monthly |
| 9 | `seo-bing` | Bing index and IndexNow. Copilot's answers are grounded in Bing's results, and OpenAI says ChatGPT search also uses outside search providers, without naming them | Monthly |
| 10 | `seo-agentic` | Whether AI agents can read and use the site | Once, then quarterly |
| 11 | `seo-schema` | Structured data per page type | Each new page type |
| 12 | `seo-cluster` + `seo-plan` + `blog-*` | Topic clusters, the next quarter's content plan, writing the posts | Monthly |
| 13 | `seo-page`, `seo-sxo`, `seo-competitor-pages`, `competitors` (mkt) | Single-page fixes, search-intent fit, comparison pages | As needed |
| 14 | `seo-local` + `seo-maps` | Business Profile, local rankings, listing consistency | Local businesses only |
| 15 | `seo-dataforseo`, `seo-ahrefs`, `seo-seranking`, `seo-profound` | Keyword volumes, backlink data, AI share-of-voice | DataForSEO: every client. The others: only if the client already pays for them |
| 16 | `seo-ecommerce`, `seo-shopify`, `seo-hreflang`, `seo-programmatic` | Stores, multi-language sites, data-backed page sets | Only for that kind of site |
| 17 | `free-tools`, `public-relations`, `referrals`, `analytics`, `conversion-tracking`, `cro`, `community-marketing` (mkt) | Free tools that earn links; press; review requests and replies; analytics setup and tracking audits; pages that get visits and few enquiries; the client's own community | As needed |

Skip packs that duplicate claude-seo; one well-run stack beats three overlapping ones. Installed with claude-seo but not used by default: `seo-profound` and `seo-ahrefs` (paid tools), `seo-matomo` and `seo-posthog` (only if a client uses that analytics), `seo-hreflang` (multi-language sites only) and `seo-image-gen` (billed image generation). `directory-submissions` suits SaaS and AI products best; for local and training businesses lean on `link-building` and `seo-local`.

## Authority and AI citations

Authority comes from relevant sites linking to you, and AI citations come from being the clearest, most consistent source on a question. Both are slower and more manual than on-page fixes.

**Measure authority by referring domains**: the number of linking sites in Search Console's Links report (free, read by hand once a month and entered with `--manual gsc_linking_sites=N`) or DataForSEO's count (`--links`, about $0.02). Third-party scores such as DR or DA are estimates of the same thing. A small business doing two link actions a week typically confirms 3 to 8 relevant new domains a month.

| Business type | Best link sources |
|---|---|
| Local services | Chamber of commerce, local directories and news, sponsorships, supplier pages |
| Training and education | Vendor partner directories, colleges and career centres, newcomer and job boards, alumni |
| B2B and SaaS | Integration and partner pages, podcasts, data studies, comparison sites |
| Ecommerce | Manufacturer and supplier pages, gift guides, product reviews |

**What AI engines draw on,** in the order the evidence supports it: other people's "best X" and comparison pages; for a local business, its listings (the Business Profile above all); discussion on Reddit and forums; YouTube videos; and news and other pages that mention the brand. Every one of those is correlation, not proof that doing it moves an answer, and none of it lives in a repo. [Outside the repo](outside-the-repo.md) takes each in turn: who does it, what the kit prepares and measures, and how strong the evidence is. On the site itself, the engines need pages they can fetch that answer in the first lines with numbers and dates, in Bing's index as well as Google's.

**Measure AI visibility** four ways, and the kit does all four:

| What | Where it comes from | What it tells you |
|---|---|---|
| Clicks and impressions in Google's AI features, and the pages shown | Search Console's own count, for every search (`search-reporting`, the weekly check) | How much of the site's Google traffic already comes through AI Overviews and AI Mode. First-party and free: the number to lead with |
| AI referral sessions and the pages they land on | GA4, by `utm_source` and referrer, since referrers are often stripped (`search-reporting`) | Whether AI answers send people, and to which pages |
| Named, cited and recommended rates on the tracked questions | The prompt panel (`ai-visibility`) | Whether the engines put the client in the answer, and who they name instead |
| AI crawler hits | The site's access logs (`search-monitoring`, `crawler_hits.py`) | Whether the engines can fetch the pages at all, and which pages they fetch when a person asks |

Read panel numbers with their intervals. AI answers change from run to run, so a small panel cannot tell a 5-point move from noise; the panel report says how big a change it can detect. And when AI referrals grow, write "coincides with", not "caused by": all sites' AI referrals are growing. The research behind both rules is in [`skills/ai-visibility/references/evidence.md`](../skills/ai-visibility/references/evidence.md).

## What not to do

- No batches of templated pages (cities, comparisons) unless pages of that template already earn traffic; Google rations crawling, and thin pages spend it.
- No bought links, link exchanges or private blog networks; one manual penalty undoes the quarter.
- No mass AI-written content; answer engines quote mistakes word for word, so every fact needs a source.
- No FAQ markup added for rich results: Google stopped showing FAQ rich results in 2026 and removed the feature's documentation.
- No llms.txt, special markup or "AI score" sold as a fix. Google says its AI features need none of them, and no score has been shown to predict citations ([references](references.md#5-what-the-kit-refuses-and-the-evidence)).
- No forecast of traffic or citations in a plan or a proposal. Targets come from the client's own baseline.
- No chasing third-party authority scores; track referring domains and real rankings.
- No retitling a top-10 page before looking at the live results page; an AI Overview may be taking the click, not the title.
- No deleted redirects; each protects an indexed URL.
- No fake reviews, testimonials or undisclosed posts, and never rank the client first on its own "best of" list.

## Setup FAQ

Answers to the questions that come up when setting up the tools and each new client.

### What is the Google API key, and how does one key work for every client?

It identifies your Google Cloud project when it calls Google's public-data services: PageSpeed Insights, Chrome's real-user speed data and entity analysis. Those services analyze any public page, so no client permission is involved. The key only tracks your free quota and never touches a client's private data.

### How can one service account cover every client?

A service account is a robot Google account that starts with access to nothing, for example `seo-audit@your-project.iam.gserviceaccount.com`. Each client adds that email to their own Search Console and GA4, and it can read only what has been shared with it, so one account serves every client. Don't reuse a service account from one client's own Google Cloud project: other clients would see that client's name in the email, and it keeps the businesses tied together.

### How does one Bing key cover every client?

The key belongs to your Bing Webmaster Tools login, not to a site, so it can read every site in that account. Add each client's site with "Import from Google Search Console" (this needs your access email in their Search Console), or the client adds you as a user in their own Bing account.

### What is the Moz key, and do we need it?

Moz is a link-data company known for Domain Authority. Its API gives Domain Authority, Page Authority, Spam Score and linking-domain counts for any site. It is optional when DataForSEO's backlink data works: useful as a second opinion, and for the score clients recognise.

### What are Domain Authority, Page Authority and Spam Score, and how do we raise them?

- **Domain Authority (1 to 100):** Moz's estimate of how well a whole site can rank, driven mostly by how many different trusted sites link to it. The scale gets harder as it climbs, and Google doesn't use it, so use it to compare against competitors.
- **Page Authority:** the same for one page. A homepage usually scores higher than the domain because most links point at it.
- **Spam Score:** the share of sites with similar features that Moz has seen Google penalize, based on 27 features of the site itself. DataForSEO's backlink spam score is different: it judges the sites linking to you.
- **Raising them:** earn links from relevant, trusted sites (data and free tools worth citing, industry and education organisations, partner directories where the client qualifies, press quotes, local listings). Directory blasts and bought links don't move the score and can break Google's spam rules.

### What is GA4, is it needed for SEO, and is it per client?

Google Analytics 4 measures what visitors do after they arrive: where they came from (Google, ChatGPT, Perplexity), which page they landed on, and whether they converted. Search Console covers what happens in Google before the click; GA4 covers what happens on the site after it. It isn't needed to do SEO, but it is how results are proven, so ask every client for it.

It is per client: each client has their own property, adds the service account and your access email as Viewers, and sends the property ID. claude-seo keeps one entry per client domain. A client without GA4 gets one created in their own Google account, never yours, so they keep their data if they leave.

### Why do we need Tag Manager access?

Google Tag Manager loads a site's tracking: GA4, ad pixels and conversion events such as "demo booked". It doesn't affect rankings. Read access lets you check that conversions fire once and correctly (one client fired the same tags from two containers), see which third-party scripts slow the site, and spot SEO changes made through tags that AI crawlers can't see. Read access can't change anything; skip it if the client doesn't use Tag Manager.

### When do we need Cloudflare access? Is it always Cloudflare, or wherever they bought the domain?

Four layers get mixed up, and each can be a different company:

| Layer | What it is | Examples | When we need access |
|---|---|---|---|
| Registrar | Where the domain was bought | GoDaddy, Namecheap, Squarespace Domains, CentralNic | Almost never: renewals and transfers only |
| DNS | Where the domain's records live (its name servers) | The registrar's own DNS, Cloudflare, Route 53, WordPress.com | Only to add a verification record or fix a domain-level redirect, and usually the client adds the record we send |
| Host or website platform | Where the site is built and served | Webflow, Vercel, WordPress hosts, Shopify, Wix, Squarespace | Always: most fixes happen here |
| Proxy or firewall in front | A service between visitors and the site | Cloudflare (proxied), Sucuri, Akamai, Fastly | Only if one is there: it can block crawlers, set redirects and cache old pages |

Buying a domain at GoDaddy says nothing about Cloudflare. Real setups from client work:

| Site | Bought at | DNS | Site hosted on | In front |
|---|---|---|---|---|
| A B2B SaaS site | GoDaddy | Cloudflare | Webflow | Cloudflare (proxied): AI crawler settings live here |
| A training business | CentralNic | Cloudflare | Vercel | Nothing: Cloudflare is DNS only |
| An agency site | GoDaddy | GoDaddy | Vercel | Nothing |
| A second agency site | WordPress.com | WordPress.com | Vercel | Nothing |

How to tell: the name servers show where DNS lives (Cloudflare's end in `ns.cloudflare.com`, GoDaddy's in `domaincontrol.com`), and response headers show what serves the site. Cloudflare headers alone can mislead, because Webflow and Shopify use Cloudflare internally even when the client has no Cloudflare account. The client-onboarding skill checks all of this.

When there's no Cloudflare in front, look for the same settings in the host or platform instead: some site builders (Squarespace, for one) have a "block AI crawlers" option, and WordPress security plugins or host firewalls can block crawlers too. Never ask a client for a registrar password: most registrars, GoDaddy included, let the owner grant limited delegate access, and DNS records can simply be sent to whoever manages them.

### If the domain is at GoDaddy and there's no Cloudflare, where do the crawler settings live?

Not at GoDaddy, in most cases. A registrar's DNS only tells browsers and crawlers which server to go to; after that, every request goes straight to the website's host, so DNS never sees or filters crawlers. The settings live wherever the request lands:

| Where | What it controls | Examples |
|---|---|---|
| The site's robots.txt | Which crawlers are asked to stay out | Webflow and Wix SEO settings, a WordPress SEO plugin or file, Shopify's robots.txt template, a file in the code on Vercel or Next.js |
| Built-in platform switches | One-click AI crawler blocking | Squarespace has a "block known AI crawlers" setting |
| A firewall or security plugin | Refuses crawlers outright, even ones robots.txt allows | Sucuri, Wordfence on WordPress, host firewalls, Vercel or Netlify rules |
| GoDaddy itself, only if it also hosts the site or they bought its Website Security add-on | The site builder's settings, or a firewall (GoDaddy's add-on runs on Sucuri) | GoDaddy Website Builder, GoDaddy WordPress hosting |

To find where any site's rules live, check its name servers and response headers, then request the homepage as each crawler; the client-onboarding skill does this.

### Why does Cloudflare have crawler settings, and what if the site's code blocks a crawler but Cloudflare doesn't?

Because a proxied Cloudflare (orange cloud) sits in the path of every request. Its DNS answers with Cloudflare's own address, so visitors and crawlers reach Cloudflare first, and Cloudflare fetches the page from the host. From there it can add lines to the robots.txt it passes on, or refuse a request outright.

A DNS that only hands out the host's address never sees the request, so it can't filter anything. That covers GoDaddy's DNS and Cloudflare set to DNS only (grey cloud).

Each layer decides on its own, and a crawler gets through only if every layer lets it:

| Site code (robots.txt or app rules) | Cloudflare | What the crawler gets | Fix it in |
|---|---|---|---|
| Blocks | Off, or DNS only | Blocked by the code | The code |
| Allows | Blocks | Blocked at Cloudflare; the request never reaches the site | Cloudflare |
| Blocks | Blocks | Blocked by both | Both |
| Allows | Off, or DNS only | Allowed | Nothing |

When both write robots.txt rules, the crawler reads one combined file. Cloudflare's lines come first, between `# BEGIN Cloudflare Managed content` and `# END Cloudflare Managed Content`, and the site's own rules follow. If they disagree about the same crawler, the outcome depends on how that crawler reads the file, so keep the rules in one place.

To check any site, open its `/robots.txt` and look for Cloudflare's markers. Then request the homepage as each crawler (`curl -I -A "GPTBot" https://example.com/`): a 403 with `server: cloudflare` came from Cloudflare, and any other server name means the host or the code answered. Real crawlers come from their companies' own IP addresses, so confirm in the client's Cloudflare dashboard (AI Crawl Control); that's why we ask for read-only Cloudflare access.

### How do clients add the service account and our email?

The steps are in each client folder's `access-request-email.md`: Search Console (both emails, Full), GA4 (both emails, Viewer, plus the property ID), Tag Manager (Read), the website platform, and Cloudflare read-only if they use it. Bing is an import you do yourself.

## Sources

- [claude-seo releases](https://github.com/AgriciDaniel/claude-seo/releases): the kit installs v2.6.2 of Nov 15, 2026
- [marketingskills](https://github.com/coreyhaines31/marketingskills), including `ai-seo`, `link-building` and `directory-submissions`
- [awesome-aeo-seo-tools](https://github.com/discoveredlabs/awesome-aeo-seo-tools), the tool directory reviewed for this playbook; the section-by-section check is in [coverage.md](coverage.md)
- [References](references.md): every repo, standard and primary source the kit was built from, with what was taken and what was left out
- [The evidence behind the measurement method](../skills/ai-visibility/references/evidence.md): the studies on how much AI answers vary and what moves citations, each checked at its source
- [Google's guide to AI features and your website](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide): llms.txt and special markup are not needed
