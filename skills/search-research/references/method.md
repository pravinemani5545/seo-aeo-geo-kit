# How the research is done

The method behind `research.py`: where each finding comes from, the rule that produces it, how to choose among findings, and how a finding becomes something on the site. Read it before judging a list for the first time.

Three questions, three sets of data, one list:

| Question | Data | Kind of search work |
|---|---|---|
| What do people search for that this site could win? | Search Console | SEO |
| What do people ask, and does the answer include this business? | Question-style searches, Google's own suggestions, the stored AI answers | AEO and GEO |
| What do the AI engines read when they answer? | The sources cited in the stored AI answers | GEO |

Everything is read from what was measured for this one site. Nothing is estimated from an industry average.

## 1. Keyword research

**Start with Search Console.** It is the only place that holds the searches real people made before seeing this site: each search, the page Google showed, how often, at what position, and the clicks. It is free and it is the site's own. Its limits: Google leaves out rare searches, and it keeps 16 months.

The script reads the last 28 days against the 28 before, search by page, and applies five rules. Searches that name the brand are left out.

| Finding | Rule | Why it is worth the work |
|---|---|---|
| Within reach of page one | Average position between 3 and 20, at least 30 impressions | The page exists and Google already connects it with the search. Improving a page is cheaper than earning a new ranking |
| No strong page | Position past 20, at least 30 impressions | Google is trying the site for a search it has nothing good to show for. That is demand, already pointed at the site |
| Few clicks for its position | In the top three, with a click-through rate under half the site's own median for searches in the top five (when there are at least eight such searches to take a median from) | Something on the results page is taking the click: an AI Overview, a snippet, a weak title |
| A page losing clicks | At least 20 clicks in the earlier period, 70% of that or less now | The cheapest traffic to get is the traffic the site already had |
| Two pages competing | A second page takes a quarter or more of one search's impressions | Google can't tell which page is the answer, so neither ranks as well as one would |

A search whose impressions at least doubled is marked "rising". A search that is already in `keywords.csv` is marked and ranked first.

**Choosing among them.** Impressions say how much demand there is, not whether it is worth having. Before proposing a search, ask:

1. **Would this searcher buy?** Searches with a buying word (best, cost, near me, vs) or the name of the thing the business sells come first. A definition search with ten times the impressions can bring nobody who buys.
2. **Does the business really do this?** Drop searches for things it doesn't offer, however close the words are.
3. **Who ranks now?** Look at the results page. If the top is the product's own vendor, a government site or a marketplace, a small site will not displace it; pick the next search. If it is forums and thin pages, the door is open. One results check costs about $0.002 to $0.004 with `serp_landscape.py`.
4. **What kind of page ranks?** If the results are all tools, a blog post won't rank; build the tool. If they are all lists, the search wants a comparison.

**What Search Console can't show** is a search the site has never appeared for. That takes outside data: `seo-dataforseo` gives ideas with volume, difficulty and intent for a topic, and the searches a competitor ranks for that this site doesn't. It is paid per lookup, its volumes are a third party's estimates, and it is worth doing once a quarter, or at the start for a new site with no history.

## 2. Prompt research

A prompt here is a question a buyer asks an AI assistant. No assistant publishes what people ask it, and Google's API gives no queries for its AI features. So the questions are built from the nearest evidence, strongest first:

1. **What customers ask the business.** Sales calls, the support inbox, the front desk. Only the client has these; ask for ten.
2. **Question-style searches in Search Console:** typed as a question, or seven words or longer. It is the nearest thing to what they would ask an assistant.
3. **Questions Google lists** under the tracked searches ("People also ask"). The AI panel records them on every run.
4. **The searches ChatGPT runs by itself.** To answer one question it makes several searches of its own, and the panel stores them. They show how an assistant rewords a question (for example by adding the year, the city or "reviews"), which is wording worth using on the page that should answer it.
5. **Search Console's Insights report,** which groups the questions Google's AI features answered with the site. It is on screen only, so someone signed in reads it out.
6. **Thread titles** in the forums the engines cite.

**Two things to do with a question,** and they are separate decisions:

- **Track it,** by adding it to the end of `prompts.csv`, when a buyer would really ask an assistant this and the answer could name a business. Keep 20 to 40 questions, mixed (best-of, cost, comparison, how-to, with questions that name the brand kept apart), and never reword one: every later run is compared question by question.
- **Answer it** on the site, in the first two sentences of the page that should rank for it, in plain words with the numbers and dates.

**Which questions come first:** the ones closest to a purchase; then tracked questions where the answers name competitors and never this business; then questions where Google shows an AI Overview, the site already ranks in the top ten, and the overview leaves it out. That last group is the cheapest: the page is already trusted enough to rank, and only its opening needs rewriting.

## 3. Source research

Every stored answer lists the pages the engine read. The script counts each cited page across engines and questions, notes whether the business was named in those answers, and sorts the pages by what they are:

| The source is | It means | Do |
|---|---|---|
| A page of this site | The site's share of the answers today | Keep it accurate and dated. Don't rewrite what is working |
| A competitor's page | They have the page the engines want for that question | Read it. Build the page that answers better, with facts only this business has |
| A list or comparison on someone else's site | The engines take their shortlist from it | Pitch for a place on it |
| A forum thread | A real conversation is the source | A named person at the business answers there |
| A video | The engines cite a video for this question | Record one |
| A review site or directory | The profile is being read | Claim it and make it match the facts everywhere else |
| A publication, a guide, a college, a vendor | It depends | Open it. Some can mention the business (a pitch, a quote, data). Some never will (the vendor of the product). Some are competitors the list missed: add them to `competitors.txt` |

**Reading it honestly:**

- A source cited in one answer is noise. The script asks for two by default, and a source that lasts two runs in a row is the one to act on.
- Engines differ. Reddit is a large share of what some cite and a small share of what others do, so compare an engine only with itself over time.
- Being cited by a source the engines read goes together with being named. Nobody has shown that it causes it. The evidence, each figure checked at its source, is in [outside the repo](https://github.com/pravinemani5545/seo-aeo-geo-kit/blob/main/docs/outside-the-repo.md#3-links-and-mentions).
- Wikipedia is left out on purpose: the business must not edit its own article.

## 4. What comes first

When the list is long, work it in this order. It runs from the surest gain to the least sure.

1. Anything an audit marked Critical or High. That is the action plan's job, not research, and it comes before all of this.
2. **Fix what already ranks:** tracked keywords first, then by impressions.
3. **Tracked questions where the business is never named:** the page that should answer the question, and the sources cited for it.
4. **Searches with no strong page,** where the searcher would buy.
5. **Sources cited in two or more answers,** on two or more engines: lists, then threads, then videos.
6. **New questions and searches to track.**

A steady week is one thing built on the site, one thing fixed, and one action off the site. The `pick` command proposes exactly that.

## 5. From a finding to something on the site

The words of the search say what to build. The script reads them in this order and stops at the first match:

| The search or question has | Build | Skill |
|---|---|---|
| best, top, vs, alternatives, compare, reviews | A comparison page: what each option is, how they differ, who each suits. For "best", also a place on other people's lists | `competitors`, `link-building` |
| how much, cost, price, fees, salary, calculator | The number stated plainly, with what changes it. A calculator when it depends on the visitor's inputs | `copywriting`, `free-tools` |
| template, checklist, generator, quiz, practice questions, cheat sheet | A free tool or download, on its own page | `free-tools` |
| near me, nearby, open now | A service or location page (area, hours, prices, proof) and a current Business Profile | `seo-local` |
| how, what, why, which, can, is, should | A post or section: the answer in two sentences, then the detail | `seo-content-brief`, then `blog-write` or `blog-rewrite` |
| none of these | A page for the search, or a section on the closest page | `seo-content-brief` |

The script's suggestion is a starting point. The results page decides: build what ranks there.

**It doesn't always take a new page.** In rising order of effort:

1. Rewrite a ranking page's opening so it answers the question outright.
2. Add the missing answer as a short section on a page that already ranks. No FAQ markup for rich results; Google no longer shows them.
3. Link to the page from the pages that get the most visits, using the words of the search.
4. A row in a comparison table, a glossary entry, a line in a pricing table.
5. A page of the business's own numbers (prices over time, results, a small survey), which is what other sites cite.
6. A transcript under an embedded video.
7. A new post, page or tool.

Every one of these goes through the action plan: a brief or a diff, the user's approval, a live check, then 28 days untouched so the next report can show what it did.

## 6. The loop

| When | What | Result |
|---|---|---|
| Monday | The weekly check's alerts and the due list, then `research.py pick` | Three candidates; the user chooses |
| During the week | The chosen rows, through the action plan | Something shipped, verified, logged |
| Monthly, after the AI panel | `research.py run` | A fresh list: what is new, what has gone |
| Monthly | The report | Whether the tracked keywords and the named rate moved, with a verdict |
| Quarterly | Wider keyword research with paid data; a re-audit | New tracked keywords and questions, added at the end of their files |

What shows that it worked: the tracked keyword's position in the next report, the search's clicks in Search Console after 28 days, and for questions and sources the panel's named and cited rates, counted as a change only when the verdict says "likely real".
