# Metric catalog

Every number in a report or a target comes from this list, computed the same way each time. `targets.csv` names metrics by these keys. Periods are calendar months (a quarter is three months summed, or averaged for rates).

| Key | Definition | Source | Better |
|---|---|---|---|
| `organic_key_events` | GA4 key events in sessions whose default channel group is Organic Search | GA4 Data API | Higher |
| `organic_sessions` | GA4 sessions, default channel group Organic Search | GA4 Data API | Higher |
| `ai_referral_sessions` | GA4 sessions in the AI Assistant channel, plus Referral sessions from known AI hosts (Perplexity and others the channel misses) | GA4 Data API | Higher |
| `organic_clicks` | Google web search clicks, all queries | Search Console API, final data | Higher |
| `nonbrand_clicks` | `organic_clicks` minus clicks on queries matching the brand names in `brand.json` | Search Console API | Higher |
| `impressions` | Google web search impressions | Search Console API | Higher |
| `ctr` | clicks / impressions | Search Console API | Higher |
| `avg_position` | Impression-weighted average position | Search Console API | Lower |
| `bing_clicks` | Bing clicks, summed over the account's sites for the domain | Bing Webmaster API | Higher |
| `ai_named_rate` | Share of non-branded panel answers that name the brand, latest panel run on or before the period end | ai-visibility panel | Higher |
| `ai_cited_rate` | Share of non-branded panel answers that cite a brand page | ai-visibility panel | Higher |
| `ai_share_of_voice` | Answers naming us / (those + answers naming each tracked competitor), non-branded | ai-visibility panel | Higher |
| `referring_domains` | Referring domains from DataForSEO's backlinks summary (about $0.02 a run; only with `--links`) | DataForSEO | Higher |
| `manual:<name>` | Anything else (leads from the CRM, revenue, calls). Enter the value with `--manual name=value` | The client | As stated in `notes` |

## Why these, in this order

Reports lead with business outcomes (key events, sessions), then the search traffic that feeds them, then visibility. A client reads the first rows; those should be the ones tied to money. If GA4 has no key events set up, the report says so plainly rather than leading with traffic: tracking is then the first action.

## Brand and non-brand

Brand queries are matched with the names in `brand.json` (`any_names` and each brand's `names`), case-insensitive, with and without spaces. Search Console leaves anonymized (rare) queries out of query-filtered results, so brand is counted directly and non-brand is total minus brand. Non-brand growth is the clearest sign that SEO work is reaching new buyers; brand growth usually reflects other marketing.

## Setting targets

Rules of thumb from client work for 90 days of the plan done well; set each client's numbers from their own baseline, never from these alone.

| Starting point | Realistic 90-day target | Stretch |
|---|---|---|
| New site: under 6 months old, under 10 referring domains | Core pages indexed, first brand and long-tail clicks (tens a week) | First AI citations, only if the site has a tool or original data |
| Established small site: 50 to 500 clicks a week, few links | Non-brand clicks +30% | +100% |
| Strong site: thousands of clicks a week | Non-brand clicks +10% | +30% |

- AI rates (named, cited, share of voice): +5 to +10 points over a quarter is realistic once the Access and Extract fixes ship; Corroborate work (third-party mentions) takes longer.
- Key events and leads: no target until tracking has run a full month; the first target is "tracking live", recorded as a plan row.
- Seasonal businesses: compare with the same months last year, not the last three.

## Target status rule

For a metric with a baseline (`baseline`, from `baseline_period`), a `target` and a `due` date:

- **Achieved**: the actual meets the target (at or above it, or at or below it for `avg_position`).
- Otherwise, `progress = (actual − baseline) / (target − baseline)` and `elapsed` is the share of time from the end of the baseline period to `due` that has passed at the end of the reported period (0 to 1).
- **On track**: progress ≥ elapsed − 0.10. **At risk**: progress ≥ elapsed − 0.30. **Behind**: below that.
- **No target**: the metric is reported without a status.

`stretch` is shown beside the target, never used for status. A target set on a month with a one-off spike should be reset, not met by luck: the notes column says why a target is what it is.

## Panel metrics across periods

The AI panel runs about monthly, not continuously. A report uses the latest run on or before the period's last day, and compares it with the run before that. When both periods map to the same run, the change is shown as "same run" rather than 0. A change is called real only when it holds over two runs.
