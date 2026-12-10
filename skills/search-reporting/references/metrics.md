# Metric catalog

Every number in a report or a target comes from this list, computed the same way each time. `targets.csv` names metrics by these keys. Periods are calendar months. A quarter is its three months together: clicks and visits are summed, rankings and rates are measured over the whole quarter, and AI panel rates come from the latest run in it.

## Business outcomes

| Key | Definition | Source | Better |
|---|---|---|---|
| `organic_key_events` | GA4 key events in sessions whose default channel group is Organic Search | GA4 Data API | Higher |
| `organic_sessions` | GA4 sessions, default channel group Organic Search | GA4 Data API | Higher |
| `organic_revenue` | GA4 purchase revenue in sessions whose channel is Organic Search, in the property's own currency. Zero for a site that sends no ecommerce events; a store's scorecard leads with it | GA4 Data API | Higher |
| `organic_purchases` | GA4 ecommerce purchases in those sessions | GA4 Data API | Higher |
| `ai_referral_sessions` | GA4 sessions in the AI Assistant channel, plus Referral sessions from known AI hosts (Perplexity and others the channel misses) | GA4 Data API | Higher |
| `ai_referral_revenue` | GA4 purchase revenue in those AI assistant sessions | GA4 Data API | Higher |
| `manual:<name>` | A number entered by hand: leads from the CRM, revenue, calls, or visits from an analytics tool other than GA4. Enter it with `report_data.py --manual name=value`; it is stored per period in `metrics-manual.csv` | The client or the operator | As stated in `notes` |

GA4's Organic Search channel is every search engine, not only Google, so these rows are labelled "from organic search". Search Console's rows (`organic_clicks` and the ones below) are Google alone.

## SEO: Google and Bing

| Key | Definition | Source | Better |
|---|---|---|---|
| `organic_clicks` | Google web search clicks, all queries | Search Console API, final data | Higher |
| `nonbrand_clicks` | `organic_clicks` minus clicks on queries matching the brand names in `brand.json` | Search Console API | Higher |
| `impressions` | Google web search impressions | Search Console API | Higher |
| `ctr` | clicks / impressions | Search Console API | Higher |
| `avg_position` | Impression-weighted average position | Search Console API | Lower |
| `queries_top3` | Queries the site appeared for whose average position rounds to 3 or better | Search Console API (up to 25,000 queries) | Higher |
| `queries_top10` | The same, for position 10 or better (includes the top 3) | Search Console API | Higher |
| `tracked_top10` | Keywords in `keywords.csv` whose average position rounds to 10 or better. The position is the site's best result for that search, whichever page it is; for a local search that can be the Business Profile's link to the site | Search Console API | Higher |
| `bing_clicks` | Bing clicks, summed over the account's sites for the domain. Bing keeps about six months | Bing Webmaster API | Higher |
| `referring_domains` | Referring domains from DataForSEO's backlinks summary (about $0.02 a run; only with `--links`) | DataForSEO | Higher |
| `cwv_lcp_ms`, `cwv_inp_ms`, `cwv_cls` | Core Web Vitals as real visitors had them: the 75th percentile of Largest Contentful Paint (ms), Interaction to Next Paint (ms) and Cumulative Layout Shift for the whole site, over the 28 days ending inside the period. Phones when Chrome has enough phone visits, else every device. Good is 2,500 ms, 200 ms and 0.1 or less. Missing for a small site (Chrome publishes nothing) and for periods more than about nine months back | Chrome UX Report History API, with the Google API key | Lower |

## AEO: Google's AI features

Two sources, and they answer different questions.

**Search Console's own count** (free, first-party, every search by real users). Google reports AI Overviews and AI Mode together, with no queries and no positions in the API (the Insights report shows query groups on screen), from 2026-05-18 on. Use these as the AEO KPIs.

| Key | Definition | Source | Better |
|---|---|---|---|
| `google_ai_impressions` | Times a link to the site was shown inside Google's generative AI features | Search Console API, `scope: generativeAi` | Higher |
| `google_ai_clicks` | Clicks to the site from those features. Already included in `organic_clicks` | Search Console API, `scope: generativeAi` | Higher |

Reports also show both as a share of the site's Google total, and the pages the AI features link to most. A period that begins before 2026-05-18 is marked partial and is not compared.

**The AI panel's `aio` rows** (one Google results page per tracked question). They say what Search Console can't: which questions show an AI Overview, whether it names the brand, and who it cites instead.

| Key | Definition | Better |
|---|---|---|
| `aio_shown_rate` | Share of tracked questions where Google shows an AI Overview. Context, not a goal: it says how much of the market the next two rows cover | n/a |
| `aio_named_rate` | Of the AI Overviews shown, the share that name the brand | Higher |
| `aio_cited_rate` | Of the AI Overviews shown, the share that cite a brand page | Higher |

## Local search

For a business that serves a place. Two sources.

**The map pack on the tracked questions** (from the AI panel's Google rows, at no extra cost): the box of local businesses Google shows above the ordinary results.

| Key | Definition | Better |
|---|---|---|
| `local_pack_shown_rate` | Share of tracked questions where Google shows a map pack. Context, not a goal | n/a |
| `local_pack_listed_rate` | Of the map packs shown, the share that list the business. A listing counts as ours when its site is one of `own_domains` or its name is one of `any_names` | Higher |

Read these with care: Google's map pack depends on where the searcher is, and the panel asks from one place (the country, or the location in `brand.json`). For a street-level view, claude-seo's `seo-maps` runs a grid of locations.

**The Business Profile's own numbers.** Google shows them on the profile's Performance screen and offers no open API for them (its Business Profile APIs need an access request that Google approves case by case). Read them off the screen each month and enter them by hand:

| Name to enter | What it is |
|---|---|
| `gbp_calls` | Calls started from the profile |
| `gbp_directions` | Direction requests |
| `gbp_website_clicks` | Clicks from the profile to the website |
| `gbp_views` | People who viewed the profile |
| `gbp_bookings`, `gbp_messages` | Bookings and messages, where the profile has them |
| `gbp_reviews`, `gbp_rating` | Total Google reviews and the star rating, as shown on the profile on the day |

`report_data.py <folder> --month YYYY-MM --manual gbp_calls=46 --manual gbp_directions=88 --manual gbp_reviews=214 --manual gbp_rating=4.8`. They appear in the report's "Local search" section, which only exists when a client has these numbers or a map pack. To put one in the scorecard, make it a target: `targets.py set <folder> manual:gbp_calls --target 60`.

## GEO: AI assistants

From the AI panel: ChatGPT, Google AI Mode, Perplexity, Gemini, and Claude when it is switched on. Non-branded questions only.

| Key | Definition | Better |
|---|---|---|
| `ai_named_rate` | Share of answers that name the brand | Higher |
| `ai_cited_rate` | Share of answers that cite a brand page | Higher |
| `ai_recommended_rate` | Share of answers that recommend the brand, from the review file. Only available once every named answer has a verdict | Higher |
| `ai_share_of_voice` | Answers naming us / (those + answers naming each tracked competitor) | Higher |

**First-party numbers the kit can't pull.** Three dashboards hold numbers from the engines' own data that no API returns yet: two report AI visibility, and Search Console's Links report counts the sites linking in. Read them off the dashboard and enter them as `manual:` metrics, so they sit in the scorecard with everything else:

| Suggested key | Where to read it | Entered with |
|---|---|---|
| `manual:bing_ai_citations` | Bing Webmaster Tools, AI Performance: total citations in Copilot and Bing's AI answers for the month. The same report lists cited pages and sample "grounding queries", which are worth reading for content ideas | `--manual bing_ai_citations=210` |
| `manual:chatgpt_mentions`, `manual:chatgpt_clicks` | ChatGPT's Business Hub insights, for a business that has claimed its profile: mentions and website clicks | `--manual chatgpt_mentions=95 --manual chatgpt_clicks=40` |
| `manual:gsc_linking_sites` | Search Console, Links, External links, "Top linking sites", More: the number of sites in the full list (root domains; the list stops at 1,000). Search Console's API doesn't return it. It is Google's own sample of the links it knows; `referring_domains` (with `--links`) is DataForSEO's separate count, and the two never match | `--manual gsc_linking_sites=37` |

## Why these, in this order

Reports lead with business outcomes (key events, sessions, leads), then the search traffic that feeds them, then visibility. A client reads the first rows; those should be the ones tied to money. If GA4 has no key events set up, the report says so plainly rather than leading with traffic: tracking is then the first action. For a client whose analytics isn't GA4, enter visits and conversions as `manual:` metrics and make them the first targets.

Pick 5 to 7 for the scorecard. The rest stay available in the report's sections. Without a `targets.csv`, the scorecard shows these defaults when they have a reading: key events and visits from organic search, non-brand clicks, all clicks, clicks from Google's AI features, visits from AI assistants, and AI answers naming the brand. A site with purchase revenue in GA4 gets revenue from organic search as its first row, whether or not it has a target. Numbers entered by hand join the scorecard too, except the Business Profile ones, which have their own section.

Prefer a first-party number to a panel rate as a KPI when both exist. Search Console's AI-feature clicks count every real search; a 20-question panel is a sample with a wide interval. The panel's job is the part no dashboard gives: who is named instead, which sources the engines use, and whether an answer really recommends the brand.

## Brand and non-brand

Brand queries are matched with the names in `brand.json` (`any_names` and each brand's `names`), case-insensitive, with and without spaces. Search Console leaves anonymized (rare) queries out of query-filtered results, so brand is counted directly and non-brand is total minus brand. Non-brand growth is the clearest sign that SEO work is reaching new buyers; brand growth usually reflects other marketing.

## Rankings

Search Console reports an average position per query, not a daily rank. The ranking counts round that average to a whole position: under 3.5 is "top 3", under 10.5 is "top 10". They count only queries the site appeared for, so a growing total is itself a sign of wider visibility. Tracked keywords are matched to Search Console queries word for word (lowercase), so write them the way Search Console shows them. The AI panel's `aio` rows add the exact organic rank for each tracked question on the day of the run, from one location.

## Setting targets

Rules of thumb from client work for 90 days of the plan done well; set each client's numbers from their own baseline, never from these alone.

| Starting point | Realistic 90-day target | Stretch |
|---|---|---|
| New site: under 6 months old, under 10 referring domains | Core pages indexed, first brand and long-tail clicks (tens a week) | First AI citations, only if the site has a tool or original data |
| Established small site: 50 to 500 clicks a week, few links | Non-brand clicks +30% | +100% |
| Strong site: thousands of clicks a week | Non-brand clicks +10% | +30% |

- AI rates (named, cited, share of voice): +5 to +10 points over a quarter is realistic once the Access and Extract fixes ship; Corroborate work (third-party mentions) takes longer. A 20-question panel can't confirm a move that small (see "How precise is this" in the panel summary): either set the target at a size the panel can detect, or grow the panel.
- Key events and leads: no target until tracking has run a full month; the first target is "tracking live", recorded as a plan row.
- Seasonal businesses: compare with the same months last year, not the last three.

## Target status rule

For a metric with a baseline (`baseline`, from `baseline_period`), a `target` and a `due` date:

- **Achieved**: the actual meets the target (at or above it, or at or below it for `avg_position`).
- Otherwise, `progress = (actual − baseline) / (target − baseline)` and `elapsed` is the share of time from the end of the baseline period to `due` that has passed at the end of the reported period (0 to 1).
- **On track**: progress ≥ elapsed − 0.10. **At risk**: progress ≥ elapsed − 0.30. **Behind**: below that.
- **No target**: the metric is reported without a status. **Not measured**: there is no reading for the period. **No baseline**: a target exists but the baseline or due date is missing, so progress can't be judged (`targets.py set <folder> <metric> --baseline N --due YYYY-MM-DD`).

`stretch` is shown beside the target, never used for status. A target set on a month with a one-off spike should be reset, not met by luck: the notes column says why a target is what it is.

## Panel metrics across periods

The AI panel runs about monthly, not continuously. A report uses the latest run on or before the period's last day, and compares it with the run before that, on the question and engine pairs asked both times. Each rate carries a 95% interval and each change a verdict: report a change only when the verdict is "likely real", and confirm it on the next run.

## AI visits are not a clean measure of the work

Visits from AI assistants rise as more people use assistants, whatever the site does. One 2026 study of a single site found total ChatGPT referrals up 5.7x and untouched pages up 3.5x over the same period; the part lined up with the work was 1.82x, which its authors called suggestive, not conclusive ([source](https://arxiv.org/abs/2606.04362)). Report AI visits and where they land, say they "coincide with" the work, and use the panel's rates as the measure of the work itself.
