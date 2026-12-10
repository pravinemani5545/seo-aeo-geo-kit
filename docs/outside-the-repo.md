# Outside the repo

The work that moves SEO, AEO and GEO but can't be done from a repo, a terminal or a skill: who does it, what the kit prepares and measures, which of the three it helps, and how good the evidence is.

Part of the [seo-aeo-geo-kit](../README.md) manual. All pages: [index](README.md).

On this page: [Why this page exists](#why-this-page-exists) · [How to read it](#how-to-read-it) · [At a glance](#at-a-glance) · [Accounts and settings](#1-accounts-and-settings) · [Listings](#2-listings) · [Links and mentions](#3-links-and-mentions) · [Reviews](#4-reviews) · [What only the business can supply](#5-what-only-the-business-can-supply) · [Search Console by hand](#6-search-console-by-hand) · [What not to do](#what-not-to-do) · [Checklist by cadence](#checklist-by-cadence) · [How to tell whether it worked](#how-to-tell-whether-it-worked) · [Out of scope](#out-of-scope)

## Why this page exists

The kit audits a site, drafts every fix, measures the results and reports them. Everything it changes is on the site or in the client's folder. A large part of what search engines and AI assistants respond to is somewhere else: another site links to the business, a customer writes a review, an editor puts it on a list, a platform verifies a listing, someone at the business answers a question in a forum under their own name.

The kit can't do those things, and it is built not to fake them. It does three things for each:

1. **Prepares it:** finds the targets, drafts the pitch, the request or the listing text, and puts the job in the tracker with an owner.
2. **Waits for a person:** nothing is sent, posted, claimed or changed in an account by the kit. Outreach stays a draft until you say send, and account changes wait as `waiting-client`.
3. **Measures it:** each job below names the number that shows whether it happened and whether anything moved.

So "is this in the repo?" has three answers on this page: **built in** (a kit skill or script does it), **prepared here, done outside** (the kit drafts and measures, a person acts), and **outside entirely** (the kit only reminds you).

## How to read it

**SEO, AEO and GEO** mean here what they mean in the README:

- **SEO:** ranking on Google and Bing, including the map pack for a local business.
- **AEO:** being the answer on Google's results page: AI Overviews, featured snippets, People Also Ask.
- **GEO:** being named, cited and recommended by AI assistants: ChatGPT, Perplexity, Gemini, Claude, Copilot and Google AI Mode.

**Evidence labels.** Every claim on this page carries one:

| Label | Means |
|---|---|
| **The provider says so** | The search engine or assistant states it in its own documentation, quoted and linked |
| **Studied** | Published studies find it goes together with the result. That is correlation: brands that have X also get Y. It does not show that doing X causes Y |
| **Unproven** | Widely recommended, with no provider statement and no solid study behind it |

One caution covers every GEO row. A 2026 review of 45 studies of generative engine optimization found that no technique it reviewed shows "a stable, longitudinal, cross-platform causal effect" ([arXiv 2607.14035](https://arxiv.org/abs/2607.14035)). The studies below are the best there is, and they are still correlations measured on one date. That is why the kit measures each client's own answers before and after, with intervals, instead of promising a lift.

## At a glance

"Needed" means nothing works or can be measured without it. "Direct" means the provider says it affects that result. "Indirect" means it helps through something else, usually ranking.

| Job | Who does it | SEO | AEO | GEO | Evidence | In the kit |
|---|---|---|---|---|---|---|
| Search Console: verify, add users, stay included in AI features | Owner | Needed | Needed | Needed for AI Mode | Provider says so | Access email, connect step, weekly check |
| GA4 with key events | Owner | Needed to prove results | Same | Same | n/a (measurement) | `analytics`; weekly conversion watch |
| Bing Webmaster Tools, sitemap, IndexNow | You and the owner | Direct (Bing) | Bing's AI answers | Direct (Copilot) | Provider says so | `seo-bing`, connect step |
| Let search and AI crawlers through the CDN and host | Owner | Needed | Needed | Needed | Provider says so | Weekly crawler check, `crawler_hits.py` |
| Hosting, speed, uptime | Owner | Direct, small | Indirect | Indirect | Provider says so | Audit pass; no uptime monitor |
| Google Business Profile: claim, complete, keep current | Owner | Direct (local) | Direct | Direct (Google), little (ChatGPT) | Provider says so; studied | `seo-local`, `seo-maps`; Local section of reports |
| Bing Places, Apple Business | Owner | Direct (Bing, Apple Maps) | No | Some (Copilot, Siri) | Provider says so | Listed in the plan |
| Directory and review-site profiles, kept accurate | Owner, you draft | Unproven for ranking | Unproven | Studied (local), weak (software) | Studied | `directory-submissions`, `seo-local` |
| Merchant Center product feed (stores) | Owner | Direct (free listings) | Direct | Direct (Gemini, AI Mode) | Provider says so | `seo-ecommerce` audits; the feed is the owner's |
| ChatGPT: claim the business, share product data | Owner | No | No | Eligibility only | Provider says so | Reminder; numbers entered by hand |
| Knowledge panel claim; Wikipedia left alone | Owner | Branded results | Indirect | Unproven | Provider says so | Not built |
| Links from relevant sites | You draft, a person sends | Direct | Indirect | Studied, weak | Provider says so | `link-building`, `public-relations`; linking-sites count |
| A place on other people's "best X" and comparison pages | You draft, an editor decides | Indirect | Indirect | Studied | Studied | Panel's source list; `link-building`, `competitors` |
| Press and other earned mentions | You draft, a person sends | Indirect (links) | Indirect | Studied | Studied | `public-relations` |
| Answers in Reddit threads and forums | A named person at the business | Some | Some | Studied | Studied | Panel's thread list; `copywriting` drafts |
| Videos | The business records | Some (video results) | Studied | Studied | Studied | Outline and description drafted |
| Reviews: ask, reply, reuse | Owner and staff | Direct (local) | Indirect | Weak | Provider says so; studied | `referrals` drafts; review count and rating in reports |
| Facts, proof, expert review, bylines | The business | Indirect | Indirect | Indirect | Provider says so | `client-onboarding` collects; every draft uses them |
| Approving, publishing, deploying | You and the owner | Needed | Needed | Needed | n/a | The action plan's approval step |
| Leads and sales numbers | The business | Proves results | Same | Same | n/a | `--manual leads=N` |
| Search Console by hand: request indexing, manual actions, change of address | Someone signed in | Direct | Direct | No | Provider says so | Monthly reminder in "what's due" |

## 1. Accounts and settings

These are not tactics. They are the switches that decide whether the site can be found and measured at all, and each belongs to the site's owner. The kit never signs in for anyone, never asks for a password, and never adds or removes a user.

### Search Console

- **Who:** the owner verifies the property and adds your service account and access email. The [access email](../skills/client-onboarding/assets/client-template/access-request-email.md) the kit drafts walks them through it.
- **Helps:** all three, as measurement. And AEO directly: Google says a page must be indexed and able to show with a snippet, and "a site must be included in Search generative AI features in Search Console to be eligible" to appear in them ([Google, AI features and your website](https://developers.google.com/search/docs/appearance/ai-features)). That inclusion is a setting in the property, so only someone signed in can check it.
- **Evidence:** the provider says so.
- **In the kit:** the connect step proves access with real data and raises the setting when Google's AI features show no links to the site. The weekly check alerts when AI-feature impressions fall to zero, and when a top page gains a `noindex` or no-snippet tag.

### GA4 with key events

- **Who:** the owner, in their own Google account, so they keep the data if you part ways. Marking the enquiry form, the booking or the purchase as a key event is a setting in GA4 or Tag Manager.
- **Helps:** none of the three directly. It is how results are proven: visits from organic search and from AI assistants, and what those visitors did.
- **In the kit:** `analytics` plans what to track and `conversion-tracking` checks the tags. The weekly check alerts when key events stop. Reports lead with key events, and say plainly when there are none to report.

### Bing Webmaster Tools, a sitemap and IndexNow

- **Who:** you import the site from Search Console (two minutes, with your access email in the client's property), or the owner adds you. The IndexNow key file is published on the site.
- **Helps:** SEO on Bing. GEO for Copilot: Microsoft says consumer "Copilot is grounded in web search results" ([Microsoft](https://support.microsoft.com/en-us/microsoft-copilot/transparency-note-for-microsoft-copilot)), and Bing Webmaster Tools' AI Performance report "shows how publisher content appears across Microsoft Copilot, AI-generated summaries in Bing, and select partner integrations" ([Bing](https://blogs.bing.com/webmaster/2026/2/Introducing-AI-Performance-in-Bing-Webmaster-Tools-Public-Preview/)). OpenAI says "ChatGPT search sometimes partners with other search providers" and names none ([OpenAI](https://help.openai.com/en/articles/9237897-chatgpt-search)), so "ChatGPT runs on Bing" is not something to tell a client as fact.
- **Evidence:** the provider says so.
- **In the kit:** `seo-bing` submits changed URLs through IndexNow after a fix is verified. The weekly check and reports include Bing clicks. Bing's AI citation count has no API: read it monthly and enter it (`--manual bing_ai_citations=N`).

### Crawler access at the CDN and host

- **Who:** the owner of the Cloudflare, host or firewall account. A setting there can block a crawler that robots.txt allows.
- **Helps:** all three, as a precondition. OpenAI: "To make a website eligible for inclusion, allow OAI-Searchbot to crawl the site" ([OpenAI](https://help.openai.com/en/articles/9237897-chatgpt-search)). Cloudflare's current default for a new domain is to allow search, agent and training crawlers, but its "Block" settings "now apply to mixed-use crawlers, including Applebot, Bingbot, and Googlebot, so either setting impacts search as well as training" ([Cloudflare](https://blog.cloudflare.com/accountable-mixed-use-ai-crawlers)). One switch flipped for AI training can take the site out of search.
- **Evidence:** the provider says so.
- **In the kit:** the weekly check requests the homepage as Googlebot, Bingbot, GPTBot, OAI-SearchBot, ClaudeBot and PerplexityBot and alerts on a change. `crawler_hits.py` reads server logs the owner exports and shows which bots really come. The fix is the owner's to make; the kit tells them which layer answered.

### Hosting, speed and uptime

- **Who:** the owner and their host.
- **Helps:** SEO a little: "Core Web Vitals are used by our ranking systems", and also "Google Search always seeks to show the most relevant content, even if the page experience is sub-par" ([Google](https://developers.google.com/search/docs/appearance/page-experience)). For AEO and GEO there is no provider statement; a page that times out can't be fetched by anyone.
- **Evidence:** the provider says so, for SEO.
- **In the kit:** the audit measures speed and reports show real-user Core Web Vitals. The kit's check is weekly, so it is not an uptime monitor: ask the owner to switch on their host's alerts or a monitoring service.

## 2. Listings

### Google Business Profile

- **Who:** the owner claims and verifies it, then adds you as a manager. Hours, categories, services, photos, posts and answers to questions are theirs to keep current.
- **Helps:** local SEO directly. Google: "Businesses with complete and accurate info are more likely to show up in local search results" ([Google](https://support.google.com/business/answer/7091)). AEO and GEO on Google's side: "Using products like Merchant Center (such as Merchant Center feeds) and Google Business Profiles can help your products and services to be visible in both AI responses and other Google Search results" ([Google](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide)).
- **Evidence:** the provider says so. Studied as well: across about 1.97 million citations in local answers from ChatGPT, AI Overviews and AI Mode, 28.6% were Google Business Profile, 42% were the businesses' own websites and 9.5% were Yelp, and the study adds that the profile is "hardly used by ChatGPT" ([BrightLocal, 2026](https://www.brightlocal.com/research/local-ai-visibility-study/)).
- **In the kit:** `seo-local` and `seo-maps` audit the profile and draft changes. The profile's own numbers (calls, direction requests, website clicks, reviews) have no open API (Google approves access project by project), so you read them off the Performance screen each month and say them when you ask for the report. The panel measures how often the business is in the map pack on the tracked questions.

### Bing Places and Apple Business

- **Who:** the owner. Bing Places imports a listing from Google, so it takes minutes once the Google profile is right.
- **Helps:** local results on Bing and Apple Maps. Apple: a place card "appears in many Apple apps, from Maps to Siri to Calendar, Messages, and Spotlight searches" ([Apple](https://support.apple.com/guide/business/intro-to-apple-business-axm7909096bf/web)). Bing listings "appear in Bing search results and Bing Maps" ([Bing](https://blogs.bing.com/search/2025/10/Introducing-the-New-Bing-Places-for-Business-Built-for-Business-Owners,-Powered-by-Research/)).
- **Evidence:** the provider says so. Neither says a listing changes what an assistant recommends.
- **In the kit:** a row in the plan for a local business. Not measured.

### Directories and review-site profiles

- **Who:** the owner claims each profile; you draft the listing text from the client's facts sheet so the name, address, phone, prices and description match everywhere.
- **Helps:** less than usually claimed. Google's page on local ranking names links and reviews, and does not mention directory listings. For local AI answers the study above found Yelp in 9.5% of citations. For software, a regression across 500 categories found that review counts on G2 explain about 1% of the difference in AI visibility (R² of 0.009 to 0.012) ([G2, 2025](https://learn.g2.com/do-more-g2-reviews-mean-more-ai-visibility)).
- **Evidence:** unproven for ranking; studied and small for AI answers. Worth doing for accuracy: these are the pages people and engines read the facts from, and a wrong price on an old listing is a common source of wrong answers.
- **In the kit:** `directory-submissions` (strongest for software and AI products) and `seo-local` (citations for a local business) pick the few that matter and draft them. The panel's source list shows which directories the engines really cite for this client's questions: start there, and skip the rest.

### Merchant Center, for a store

- **Who:** the owner, or their ecommerce platform's Google channel.
- **Helps:** all three on Google. "With a free listing, the products you sell can appear at no cost on Google Search, Google Maps, Gemini, YouTube, the Shopping tab, Google Images, and Google Lens" ([Google](https://support.google.com/merchants/answer/9199328)).
- **Evidence:** the provider says so.
- **In the kit:** `seo-ecommerce` and `seo-shopify` audit product pages and structured data. The feed and its disapprovals live in the Merchant Center account; nothing in the kit reads it.

### ChatGPT's business and merchant programs

- **Who:** the owner.
- **Helps:** GEO, as eligibility. A business can claim its profile, and OpenAI says "Claiming does not guarantee higher placement or sales" ([OpenAI](https://openai.com/business/businesses-in-chatgpt/)). Merchants can apply to share product data; shopping results are live in the US only, and a catalog on Shopify or Etsy is already included ([OpenAI](https://chatgpt.com/merchants/)).
- **Evidence:** the provider says so, and promises nothing about placement.
- **In the kit:** a reminder in the playbook's week 0. The claimed profile reports mentions and website clicks: enter them monthly (`--manual chatgpt_mentions=N --manual chatgpt_clicks=N`).

### Knowledge panel and Wikipedia

- **Who:** the owner can claim a knowledge panel once Google has made one. Nobody connected to the business should write or edit its Wikipedia article.
- **Helps:** a claimed panel tidies branded results. Google says its AI answers are "grounded in and checked against a range of reliable sources, such as web results, data feeds, and Google's Knowledge Graph" ([Google](https://developers.google.com/search/docs/fundamentals/gen-ai-attribution-factuality)), and that panels "are automatically generated" from sources across the web ([Google](https://support.google.com/knowledgepanel/answer/9163198)). You can't create one.
- **Evidence:** Wikipedia is the source ChatGPT cites most (10.1% among its top 50 sources, [Ahrefs, November 2026](https://ahrefs.com/blog/most-cited-domains-in-chatgpt/)), and nothing shows that creating an article gets a brand named. Wikipedia's own rule: "COI editing is strongly discouraged on Wikipedia" ([Wikipedia](https://en.wikipedia.org/wiki/Wikipedia:Conflict_of_interest)). An article written by the business tends to be removed, and the removal is public.
- **In the kit:** not built, on purpose. If the business is notable, independent coverage (section 3) is what earns an article written by someone else.

## 3. Links and mentions

This is the "backlinks and authority" work. It is the slowest part, it is the part most often faked, and none of it can be done from a repo, because the whole value of a link or a mention is that someone else chose to give it.

### Links from relevant sites

- **What:** partners, suppliers, associations, local organisations, customers' case studies, journalists and bloggers linking to a page because it is useful to their readers.
- **Who:** you find and draft; a named person at the business or the agency sends, because replies need a real person.
- **Helps:** SEO directly. "Google uses links as a signal when determining the relevancy of pages and to find new pages to crawl" ([Google](https://developers.google.com/search/docs/crawling-indexing/links-crawlable)). For a local business, prominence is "also based on info like how many websites link to your business and how many reviews you have" ([Google](https://support.google.com/business/answer/7091)). AEO indirectly: a page has to be indexed and rank to be drawn on. GEO weakly: across 75,000 brands, how often a brand was mentioned in AI Overviews tracked its number of referring domains at 0.295 and its backlinks at 0.218, against 0.664 for plain mentions of the brand on other sites ([Ahrefs, 2025](https://ahrefs.com/blog/ai-overview-brand-correlation/)).
- **Evidence:** the provider says so for SEO; studied and weak for GEO.
- **In the kit:** `link-building` finds the gaps and drafts outreach, `public-relations` handles press, and `seo-backlinks` audits what exists. Each action is a tracker row of type `outreach`, and nothing is sent without your word. Measured by the number of linking sites in Search Console (read by hand monthly: `--manual gsc_linking_sites=N`) or DataForSEO's count (`--links`).
- **Expect:** as a rule of thumb from client work, not a study: a small business doing two link actions a week confirms three to eight relevant new sites a month. A new link takes weeks to be crawled and counted.

### A place on other people's lists

- **What:** the "best X" roundups, comparison pages and buying guides that assistants read when someone asks for a recommendation.
- **Who:** you find them and draft the pitch; the list's editor decides.
- **Helps:** GEO, more than anything else on this page that has been studied. In 750 prompts, "best X" lists were 43.8% of the kinds of page ChatGPT cited, and a higher place on the list went with being recommended ([Ahrefs, 2025](https://ahrefs.com/blog/best-lists-research/)). AEO and SEO indirectly, since the same pages rank for "best" searches.
- **Evidence:** studied.
- **In the kit:** the AI panel's "Sources engines use" section lists the exact pages the engines cited for this client's buyer questions. That is the target list; work it top down. The optional `search-research` skill turns it into ranked findings (a list to join, a thread to answer, a competitor's page to beat) and remembers them from month to month.
- **The shortcut the kit refuses:** writing your own "best X" page with the client first. In one before-and-after test, 82% of a new brand's new mentions came in answers citing its own pages, with no control group, and 43% of the answers citing those pages still left the brand out ([Ahrefs, 2026](https://ahrefs.com/blog/self-promotional-content-ai-seo-experiment/)). It can work for a while and it is a claim about yourself dressed as a review. A fair comparison page that says who each option suits, the client included, is fine and `competitors` writes those.

### Press and other earned mentions

- **What:** being quoted, interviewed, reviewed or written about: news, trade press, podcasts, newsletters, original data other people cite.
- **Who:** you draft; a person pitches; a journalist decides.
- **Helps:** SEO when the mention links. GEO is where the studies point: mentions of the brand on other sites are the strongest correlate of being named in AI answers that has been measured (0.664 across 75,000 brands), and in a later study of 10,000 brands the correlations were 0.75 for Reddit mentions, 0.70 for web pages, 0.67 for news and 0.64 for YouTube ([Ahrefs, 2026](https://ahrefs.com/blog/mention-types-ai-visibility/)).
- **Evidence:** studied, and it is correlation. Well-known brands are mentioned more and named more; the mention may not be the cause. Google's own guide warns that "seeking inauthentic 'mentions' across the web isn't as helpful as it might seem" ([Google](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide)).
- **In the kit:** `public-relations` drafts pitches and answers to journalists' requests; `free-tools` and original data give them something to cite. Measured by the panel's named rate and its source list, with a verdict on whether a change is real.

### Reddit and forums

- **What:** useful answers in the threads where buyers ask, from a person who says who they work for.
- **Who:** a named person at the business. Not an agency account, and never an account pretending to be a customer.
- **Helps:** these threads are on the results page and in the answers. A "Discussions and forums" block showed on 11.7% of 145 million US results pages, with Reddit in 83.9% of them ([Ahrefs, 2026](https://ahrefs.com/blog/discussions-and-forums-serps/)). Among the 50 sources each engine cites most, Reddit's share in November 2026 was 18.1% for [AI Overviews](https://ahrefs.com/blog/most-cited-domains-ai-overviews/), 24.6% for [Perplexity](https://ahrefs.com/blog/most-cited-domains-perplexity/), 29.9% for [Gemini](https://ahrefs.com/blog/most-cited-domains-gemini/) and 6.2% for [ChatGPT](https://ahrefs.com/blog/most-cited-domains-in-chatgpt/) (Ahrefs). And 80% of the Reddit posts cited had fewer than 20 upvotes ([Semrush, 2025](https://www.semrush.com/blog/reddit-ai-search-visibility-study/)): small, specific threads get used, so one good answer in the right thread can matter.
- **Evidence:** studied for which sources get cited. Whether a business taking part changes what is said about it is unproven.
- **The rule:** Reddit's own: "Participate authentically in communities where you have a personal interest, and do not spam or engage in disruptive behaviors (including content manipulation) that interfere with Reddit communities" ([Reddit](https://redditinc.com/policies/reddit-rules)). Each community has stricter rules of its own; read them first.
- **In the kit:** the panel's "Threads and videos the engines cite" list names the threads. `copywriting` drafts an answer in the person's own voice; they edit and post it. `community-marketing` is for running the business's own community, which is a different job.

### Videos

- **What:** short, specific videos that answer one buyer question each, on YouTube, with chapters, a full description and a link to the matching page.
- **Who:** the business records. Claude can draft the outline, title, description and chapters, and turn the transcript into a page.
- **Helps:** AEO: YouTube was the most-cited source in AI Overviews, at 24.5% among the top 50 sources ([Ahrefs, 2026](https://ahrefs.com/blog/most-cited-domains-ai-overviews/)), 5.6% of all AI Overview citations, and 18.2% of the cited pages that rank outside Google's top 100 ([Ahrefs, 2026](https://ahrefs.com/blog/ai-overview-citations-top-10/)). A video can be cited for a search the site doesn't rank for.
- **Evidence:** studied for what gets cited. The benefit to the brand is correlation (0.64 for YouTube mentions, above).
- **In the kit:** a plan row. Not produced by any skill.

## 4. Reviews

- **What:** asking every customer for a review the same way, replying to all of them, and reusing the words (with permission) on the site.
- **Who:** the owner and their staff. A review has to come from the customer, on their own device.
- **Helps:** local SEO directly: "More reviews and positive ratings can help your business's local ranking" ([Google](https://support.google.com/business/answer/7091)). Replies: "Positive reviews and helpful replies can help your business stand out", which is not a claim about ranking. GEO weakly: see the G2 figure above.
- **Evidence:** the provider says so for local SEO; weak for AI answers.
- **The rules:** Google does not allow anyone to "Offer incentives – such as payment, discounts, free goods and/or services - in exchange for posting any review or revision or removal of a negative review" ([Google](https://support.google.com/contributionpolicy/answer/7400114)). In the US, a federal rule makes it unlawful to pay or reward for reviews "expressing a particular sentiment", for a manager to review their own business without saying so, or to write fake ones ([16 CFR Part 465](https://www.ecfr.gov/current/title-16/part-465)). So: no rewards, no asking only the happy customers, no reviews written by staff.
- **In the kit:** `referrals` drafts the request (email, text, a card at the counter) and replies to each review for the owner to post. Review count and rating are read off the profile monthly (`--manual gbp_reviews=N --manual gbp_rating=N`) and shown in the report's Local section.

## 5. What only the business can supply

Nothing here is a tactic, and everything in the repo depends on it.

- **True facts and proof.** Prices, services, areas served, credentials, years, numbers, customer stories, photos of real work. Every draft the kit writes takes its facts from the client's context file or a source it opened, so a gap there is a gap in every page. On AI answers it matters more than anywhere: in one test, invented claims planted in a handful of posts were repeated in 37% to 39% of Gemini's and Perplexity's answers about a made-up brand ([Ahrefs, 2025](https://ahrefs.com/blog/ai-vs-made-up-brand-experiment/)). Engines repeat what they find, right or wrong.
- **Named people with real experience.** Google: "While E-E-A-T itself isn't a specific ranking factor, using a mix of factors that can identify content with good E-E-A-T is useful", and "We strongly encourage adding accurate authorship information, such as bylines to content where readers might expect it" ([Google](https://developers.google.com/search/docs/fundamentals/creating-helpful-content)). The kit can add the byline and the markup. It can't supply the person or their experience.
- **Expert review.** For health, legal, financial or safety topics, someone qualified reads every draft before it is published.
- **Approval, publishing and deploys.** Code shows a diff and waits. Content shows a draft and waits. Nothing has any effect until a person ships it.
- **Leads and sales.** What came of the traffic is in the client's CRM or inbox. Say it when you ask for the report ("leads were 14") and it becomes a tracked number.
- **The product and the service.** Reviews, mentions and recommendations follow from these, and no part of this kit changes them.

## 6. Search Console by hand

Some of Search Console exists only on its screens. Someone signed in to the property does these; the kit's due list raises the monthly look.

| Job | Why | Helps |
|---|---|---|
| Request indexing for a new or fixed page (URL Inspection) | It asks Google to crawl one URL. The API can inspect a URL and can't request this. IndexNow covers Bing | SEO, AEO |
| Read Manual actions and Security issues | Either one removes pages from results until fixed, and neither is in the API | SEO, AEO |
| Read the Links report | Google's own sample of who links to the site | SEO |
| Read the Insights report's AI query groups | The only place Google shows what kinds of questions its AI features answered with the site | AEO |
| Check the property is included in Search generative AI features | Required to appear in them | AEO, GEO (AI Mode) |
| File a Change of Address after moving to a new domain | Google: "submit a Change of Address in Search Console for the old site" ([Google](https://developers.google.com/search/docs/crawling-indexing/site-move-with-url-changes)) | SEO |

The steps, and how to log the look so it clears from the due list, are in the [search-monitoring skill](../skills/search-monitoring/SKILL.md#search-console-by-hand-once-a-month).

## What not to do

Each of these is offered by someone, and each either breaks a published rule or has evidence against it. The kit's skills refuse them, and the client folder's `CLAUDE.md` carries the same rules so they hold whichever skill is loaded.

| Don't | Why |
|---|---|
| Buy links, swap them in bulk, or pay for posts that pass ranking credit | Google lists "Buying or selling links for ranking purposes" and "Excessive link exchanges" as link spam. A paid link is fine only when "qualified with a rel="nofollow" or rel="sponsored" attribute value" ([Google](https://developers.google.com/search/docs/essentials/spam-policies)). A manual action lands on the client's domain, not on yours |
| Send press releases or guest posts for the links | The same policy names "links with optimized anchor text in articles, guest posts, or press releases distributed on other sites" ([Google](https://developers.google.com/search/docs/essentials/spam-policies)) |
| Blast a site into hundreds of directories | "Low-quality directory or bookmark site links" is on the same list ([Google](https://developers.google.com/search/docs/essentials/spam-policies)). Pick the few the engines cite |
| Reward, gate or write reviews | Against Google's policy and, in the US, against federal rules. See [Reviews](#4-reviews) |
| Post as a customer, or without saying who you work for | Against Reddit's rules and most forums', and it is deception |
| Write or edit the business's own Wikipedia article | Wikipedia's conflict-of-interest guideline |
| Rank the client first on its own "best of" list | A claim about yourself presented as a review. See [A place on other people's lists](#a-place-on-other-peoples-lists) |
| Seed mentions you didn't earn | Google: "seeking inauthentic 'mentions' across the web isn't as helpful as it might seem" ([Google](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide)) |
| Sell llms.txt, special markup or an "AI score" as the fix | Google says its AI features need none of them. The evidence is in the [references](references.md#5-what-the-kit-refuses-and-the-evidence) |
| Promise a result | No study shows a technique that reliably moves AI answers, and rankings depend on what competitors do |

## Checklist by cadence

Copy this into a client's notes. "Owner" is the client; "you" is whoever runs the kit.

**Once, at the start**
- [ ] Owner: add the service account and access email to Search Console and GA4; send the GA4 property ID.
- [ ] Owner: confirm the property is included in Search generative AI features.
- [ ] Owner: mark the main enquiry, booking or purchase as a GA4 key event.
- [ ] You: import the site into Bing Webmaster Tools; submit the sitemap.
- [ ] Owner: check the CDN or host isn't blocking search or AI crawlers (the kit's first weekly check says which, if any).
- [ ] Owner: switch on uptime alerts at the host.
- [ ] Owner, local business: claim and verify the Business Profile, add you as a manager; claim Bing Places and Apple Business.
- [ ] Owner, store: connect Merchant Center; apply to share product data with ChatGPT if eligible.
- [ ] Owner: claim the business in ChatGPT where it is offered.
- [ ] Owner: write down the facts sheet (name, address, phone, prices, services, credentials) and name who approves, who publishes and who answers in public.

**Every week**
- [ ] You: two link or mention actions from the tracker, drafted; a person sends them.
- [ ] Named person: one useful answer in a thread from the panel's list.
- [ ] Owner or staff: ask this week's customers for a review, the same way every time; reply to every new review.
- [ ] You: read Monday's check and its alerts.

**Every month**
- [ ] Someone signed in: the Search Console screens with no API (section 6), then log it.
- [ ] You: read the Business Profile's numbers, Bing's AI citations and ChatGPT's business numbers off their dashboards, for the report.
- [ ] Owner: send leads or sales that came from search.
- [ ] Owner, local business: add a photo or a post to the profile, and check the hours.
- [ ] Owner: export a month of access logs, if the host allows, for the AI crawler count.

**Every quarter**
- [ ] You: re-check every listing against the facts sheet.
- [ ] You: work the panel's source list again: which lists and directories do the engines cite now?
- [ ] The business: record one or two videos on the questions that came up most.
- [ ] Owner: refresh prices, dates and proof on the top pages ahead of the busy season.

## How to tell whether it worked

Every job above has a number in the kit. Read each with two habits: leave a change alone for 28 days before judging it, and write "coincides with", not "caused by", unless a panel verdict says the change is likely real.

| Job | The number | Where it comes from |
|---|---|---|
| Links | Sites linking to the site | Search Console's Links report, by hand (`manual:gsc_linking_sites`), or `referring_domains` with `--links` |
| Lists, press, mentions, threads, videos | Named, cited and recommended rates on the tracked questions; which sources the engines cite | The AI panel, with 95% intervals and a verdict on each change |
| Anything aimed at Google's AI features | Clicks and impressions in AI Overviews and AI Mode | Search Console's own count, in every report and weekly check |
| Whether AI answers send people | Visits from AI assistants and the pages they land on | GA4 |
| Business Profile and reviews | Calls, direction requests, website clicks, review count, rating; share of tracked questions with the business in the map pack | The profile's dashboard, by hand; the panel |
| Bing and Copilot | Bing clicks; citations in Bing's AI answers | Bing's API; the AI Performance screen, by hand |
| ChatGPT's business profile | Mentions and website clicks | Its dashboard, by hand |
| Crawler access | Homepage status per crawler; requests per bot | The weekly check; server logs |
| What it all came to | Key events, leads, revenue from organic search and from AI assistants | GA4; the client's own numbers |

## Out of scope

Things that share a budget with search work and are not SEO, AEO or GEO, so neither the kit nor this page covers them: paid search and social ads, email marketing, app store listings, influencer deals, and affiliate programs. The marketing skill pack the kit draws on has skills for most of them; they are not installed by `install.sh`.

What the kit does cover, skill by skill, is in [capabilities](capabilities.md).
