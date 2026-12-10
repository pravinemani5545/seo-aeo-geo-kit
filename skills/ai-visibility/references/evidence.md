# The evidence behind the method

Why the panel measures the way it does, and what the research says about being cited. Each source was opened on 2026-12-08 or 2026-12-09 and each claim checked against the page itself (abstracts for the papers). Vendor research is marked: read it as direction, not proof. These are single studies, most of them preprints, so quote them as "one study found", never as settled fact.

## Measuring

**One run is a noisy sample, so every rate needs an interval.**
Sielinski (2026) treats citation visibility as a sample from a distribution of possible answers and concludes that "single-run visibility metrics provide a misleadingly precise picture of domain performance". Bootstrap intervals in the paper show that many apparent differences between sites fall within the noise, and it gives sample-size guidance.
Source: [Quantifying Uncertainty in AI Visibility](https://arxiv.org/abs/2603.08924).
What we do: `report.py` puts a 95% interval on every rate, tests every change, and prints the sample needed for a tighter reading.

**Visibility is a distribution, so measure it more than once.**
Schulte et al. (2026) conclude that answers "can vary across runs, prompts, and time, making one-off observations unreliable", and that a brand's visibility should be described "as a distribution rather than a single-point outcome".
Source: [arXiv 2604.07585](https://arxiv.org/abs/2604.07585).
What we do: `panel.py --runs N` asks every question N times, the summary shows how consistent each question is across runs, and a change is trusted only when the next run agrees.

**Real people get different brand lists from the same prompt.**
SparkToro, working with an AI tracking vendor (a disclosed interest), had 600 volunteers run 12 prompts through ChatGPT, Claude and Google's AI results 2,961 times. It found "a <1 in 100 chance" that two responses to the same prompt list the same brands, and about 1 in 1,000 that they list them in the same order. Its conclusion: the share of answers a brand appears in, across many prompts, is likely "a decent proxy" for how it really shows up, and tracking a "ranking position" in AI answers is not.
Source: [AIs are highly inconsistent when recommending brands or products](https://sparktoro.com/blog/new-research-ais-are-highly-inconsistent-when-recommending-brands-or-products-marketers-should-take-care-when-tracking-ai-visibility/) (SparkToro, 2026).
What we do: the headline numbers are rates (named, cited, recommended). Position in the answer is reported as context and never as a rank.

**Google counts its own AI features, and that count beats any sample.**
Search Console reports clicks and impressions from Google's generative AI features (AI Overviews and AI Mode together) for every search, by page, country and device, from 2026-05-18 on. Its API gives no queries and no positions for them.
Source: [Search Analytics: query](https://developers.google.com/webmaster-tools/v1/searchanalytics/query) (`scope: "generativeAi"`), [Generative AI performance report](https://support.google.com/webmasters/answer/16984139).
What we do: reports, targets and the weekly check read it through the API. It is the KPI for Google's AI features. The panel's Google rows cover what it can't show: which tracked questions get an AI Overview, and who is cited there instead.

**More AI traffic is not proof that the work caused it.**
Watanabe and Nakayashiki (2026) studied one site where a subset of pages was optimized. Total ChatGPT referrals grew 5.7x over the period and the untouched pages still grew 3.5x. The increase lined up with the work was 1.82x (95% CI 1.31 to 2.54), which the authors themselves call "suggestive, not conclusive".
Source: [Disentangling Answer Engine Optimization from Platform Growth](https://arxiv.org/abs/2606.04362).
What we do: reports say AI visits "coincide with" the work. The panel's named and cited rates don't rise just because more people use assistants, so they are the measure of the work.

**Testing without an account can undercount.**
A vendor post argues that incognito ChatGPT lacks the web search tooling of logged-in users, and gives an example of sites at 0% in incognito testing showing 5 to 8% under real conditions. It gives no dataset for that figure.
Source: [Why AI Visibility Trackers Are Not Measuring What You Think They Are](https://discoveredlabs.com/blog/ai-tracking-platforms-test-flaw) (Discovered Labs, a vendor of AI visibility testing, 2025).
What we do: the panel's ChatGPT answers come through a reader that does use web search (most answers carry sources and the searches ChatGPT ran). They are still asked without an account or history, and every report says so.

## Getting cited

**Answer the exact question; show prices and dates; formatting alone does little.**
Vishwakarma, Kumar and Jamidar (2026) ran 252,000 trials across six LLMs and 18 content factors in a controlled test where two sources compete. They found that "topical relevance and list position are the biggest drivers of being cited first", that an explicit price and a recent timestamp help consistently, and that "formatting-only edits have little impact".
Source: [What Gets Cited: Competitive GEO in AI Answer Engines](https://arxiv.org/abs/2605.25517).
What we do: the Extract lever asks for a page that answers the question in its first lines with numbers and dates, not for formatting tricks.

**Other sites vouching for the brand beat the brand's own pages.**
Chen, Wang, Chen and Koudas (2025) found that AI search shows "a systematic and overwhelming bias towards Earned media (third-party, authoritative sources)" over brand-owned and social content, compared with Google's more balanced mix.
Source: [Generative Engine Optimization: How to Dominate AI Search](https://arxiv.org/abs/2509.08919).
What we do: the Corroborate lever, and the outreach list built from the independent pages the engines cite.

**Where citations go.**
Kumar (2026, at a GEO vendor) analysed more than 100,000 prompt responses across more than 100 brands. About 78% of citations went to corporate websites. Ranked "best-of" lists were the most-cited format, at about 21% of all citations. Among non-corporate sources YouTube led, ahead of Reddit, editorial media and Wikipedia.
Source: [Generative Engine Optimization at Scale](https://arxiv.org/abs/2606.20065).
What we do: the summary breaks sources down by type and lists the threads and videos cited. Best-of lists on independent sites are the first outreach targets.

**Being known is not being recommended.**
Sharma (2026) tested 112 startups with 2,240 queries. ChatGPT recognized 99.4% of the products by name and Perplexity 94.3%, yet in open "which product should I use" questions they appeared only 3.32% and 8.29% of the time. For Perplexity, referring domains correlated with visibility (r = +0.319).
Source: [The Discovery Gap](https://arxiv.org/abs/2601.00912).
What we do: branded questions are reported apart and never count toward visibility. Ordinary SEO strength (links, rankings) is part of the plan, not a separate project.

**Content changes can move visibility.**
The paper that named the field (Aggarwal et al., accepted to KDD 2024) reports that its optimization methods "can boost visibility by up to 40%" in generative engine responses on its benchmark.
Source: [GEO: Generative Engine Optimization](https://arxiv.org/abs/2311.09735).
What we do: change one thing, re-run the panel, and believe the result only when the verdict says the change is likely real.

**Schema markup has not been shown to raise citations.**
Ahrefs (2026) followed 1,885 pages after they added schema markup and found that citations "barely moved" on any platform. Pages cited by AI do carry schema more often, but the study's own reading is that well-kept sites both add schema and earn citations.
Source: [We Tracked 1,885 Pages Adding Schema. AI Citations Barely Moved.](https://ahrefs.com/blog/schema-ai-citations/) (Ahrefs, a vendor of SEO tools).
What we do: structured data stays in the plan for rich results and for stating facts unambiguously. It is never sold as a way to get cited.

**Almost nothing reads llms.txt.**
Ahrefs (2026) analysed 137,000 sites: 28% publish an llms.txt file, and 97% of those files received no requests at all in May 2026.
Source: [We Analyzed 137K Sites: 97% of llms.txt Files Never Get Read](https://ahrefs.com/blog/llmstxt-study/) (Ahrefs).
What we do: llms.txt is an optional extra that never affects a score or a priority.

## What Google says

"You don't need to create new machine readable files, AI text files, markup, or Markdown to appear in Google Search." The same guide says structured data isn't required for generative AI search (it still helps rich results), and that a page must be indexed and eligible to show a snippet.
Source: [Optimizing your website for generative AI features on Google Search](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide).
What we do: llms.txt and special markup are never sold as fixes. Indexing, snippets and plain answers come first. The same guide adds that the property must be included in Search generative AI features, a Search Console setting: the connect step and the weekly check raise it when AI-feature impressions are zero.
