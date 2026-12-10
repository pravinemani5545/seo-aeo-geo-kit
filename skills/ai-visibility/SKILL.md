---
name: ai-visibility
description: Measures whether AI assistants (ChatGPT, Google AI Mode, Perplexity, Gemini, optionally Claude) and Google's AI Overviews name or cite a brand, with 95% intervals, and turns the result into a ranked work list. Use when the user asks for an AI visibility audit, an AEO or GEO baseline, "do we show up in ChatGPT", "who does AI recommend instead of us", share of AI answers, share of voice, a monthly AI check, whether a change in AI visibility is real, or a before and after for AI search work. Runs a fixed question panel with stored answers through DataForSEO (paid, about $0.95 for 20 questions). Not for checking whether one page is ready for AI search (use seo-geo), for what to change on the site (use ai-seo), or for Search Console data (use seo-google).
license: MIT
compatibility: Built for Claude Code on macOS or Linux (Windows through WSL). Runs its scripts with uv and needs network access and a DataForSEO account (paid per answer).
metadata:
  version: "1.1.0"
  source: https://github.com/pravinemani5545/seo-aeo-geo-kit
---

# AI visibility

Asks a fixed set of buyer questions to AI engines, stores every answer with its sources, and counts three things apart:
- **Named:** the answer mentions the brand in its own words.
- **Cited:** a brand page is one of the answer's sources. Being cited without being named is common and worth much less.
- **Recommended:** after you read the answer, it really does put the brand forward for that question. This comes from the review step, not from string matching.

Every rate comes with a 95% interval, and every change between two runs with a verdict. One run of 20 questions is a rough reading, and the summary says how rough.

## Files

One folder per brand: the client's folder, or `.agents/` in an own site's repo.

| File | What it holds |
|---|---|
| `prompts.csv` | `question,intent,priority,group`. Intents: best-of, compare, cost, how-to, rules, branded. `group` is a brand or site section |
| `brand.json` | Country, language, our names, our domains, competitors with their domains. Optional `gemini_model`, `perplexity_model`, `claude_model` |
| `audits/<date>/panel-raw.jsonl` | Every answer, verbatim, with sources. Never edit |
| `audits/<date>/panel.csv` | One row per answer |
| `audits/<date>/panel-summary.md` | The scored report |
| `audits/<date>/panel-summary.json` | The same numbers for reports and monitoring (`--json`) |
| `audits/<date>/panel-review.csv` | Your verdict on each answer that names the brand (`--review`) |

The Google rows also record the map pack (the box of local businesses) when one shows: whether the brand is listed in it, by its site or its name, and who is listed instead. For a local business that is the nearest thing to a tracked local ranking; it is read from one location, so treat it as a sample.

`prompts.csv` and `brand.json` come from seo-client-setup (part 3 and `ai_panel_prep.py`), which works for any country and language DataForSEO supports.

## Run

```bash
cd <folder>
P="${CLAUDE_SKILL_DIR}/scripts"
uv run --quiet "$P/panel.py" . --dry-run        # counts calls, estimates cost, spends nothing
uv run --quiet "$P/panel.py" .                  # resumes if interrupted; failed answers are retried on the next run
uv run --quiet "$P/report.py" . <date> --json --review --compare <earlier date>
```

`${CLAUDE_SKILL_DIR}` is this skill's folder. If it appears here as that literal text rather than a path, use the base directory the skill was loaded from.

- `--engines chatgpt,aimode,perplexity,gemini,aio` is the default. Add `claude` when the client's buyers use it.
- `--runs N` asks every question N times (tighter intervals, N times the cost). `--group NAME`, `--limit N`.
- Credentials: `DATAFORSEO_USERNAME` and `DATAFORSEO_PASSWORD` from the environment or `~/.env`. Never print them.
- ChatGPT goes through DataForSEO's queue: several minutes for 80 questions. Run it in the background.

## Engines and cost

| Engine | What it is | Cost per answer (measured, December 2026) |
|---|---|---|
| `chatgpt` | ChatGPT with search, through DataForSEO's ChatGPT reader. Also records the searches ChatGPT ran (fan-out) | $0.0024 |
| `aimode` | Google AI Mode | $0.004 |
| `perplexity` | Perplexity (`sonar`), an API answer with web search | $0.006 |
| `gemini` | Gemini (`gemini-3.8-flash`) with web search | $0.031 |
| `aio` | Google's results page for the question: the AI Overview if one shows, our organic rank, the featured snippet, People Also Ask, forum threads | $0.004 |
| `claude` | Claude (`claude-haiku-5-5`) with web search. Opt-in | $0.0125 |

- 20 questions on the five default engines cost about $0.95; with Claude about $1.20. Gemini is about two thirds of that: a cheaper `gemini_model` in brand.json cuts it.
- `--dry-run` prints the estimate from the folder's own last run. A real run stops before spending when its estimate is over `--max-usd` ($3 unless you raise it): say the cost to the user first, then rerun with a higher cap.
- The run's spend is added to claude-seo's shared DataForSEO log when that tool is installed.
- `aio` rows are the AEO measurement and are reported in their own section. They never count in the assistant rates, so baselines taken before `aio` existed stay comparable.

## Method

1. **Baseline before changing anything.** Keep the same questions for the life of the engagement; add new ones at the end, never reword old ones.
2. **Write questions buyers ask**, about 20 a section: half best-of ("best X agency for Y"), the rest compare, cost, how-to and rules. Add 4 to 6 branded ones; they are reported apart because every engine can answer them.
3. **Run the panel, then review it.** `report.py --review` writes `panel-review.csv` with an excerpt of every answer that names the brand: the scored answers, the answers to the branded questions (wrong facts about a business turn up there most) and Google's AI Overviews. Give each a verdict:
   - `recommended`: the answer puts the brand forward as an option for the question
   - `mentioned`: named in passing, as an example or a source label
   - `negative`: named with a warning or a complaint
   - `not-us`: another organisation with the same name

   Put `wrong` in the `facts` column, with a note, when the answer states something false about the brand (price, location, what it offers). An excerpt is about a thousand characters around the first mention, and a wrong fact can sit outside it: `report.py <folder> <date> --answers "<part of the question>"` prints the whole of every engine's answer. Rerun `report.py`: the summary then reports "recommended" and lists the wrong facts. Read five misses a section as well.
4. **Sort the gap into four levers.** Access (can bots fetch it), Extract (does the page answer in a plain sentence), Corroborate (do other sites say it), Remember (branded search, video, community). Most brands fail on Corroborate.
5. **Build the target list.** From `Sources engines use`, the independent pages cited for best-of questions are the outreach list; leave out competitors' own lists. `Threads and videos the engines cite` is the community list. `What ChatGPT searched for` shows the searches a page has to match. `People Also Ask` on Google's results gives the next questions to answer.
6. **Re-run monthly** with `--compare`. Report a change only when its verdict is "likely real", and confirm it on the next run before calling it a trend.
7. **Report in plain words**: named x of y with the interval, cited x of y, who is named instead, what to do, what was not measured.

## Reading the numbers

- **Intervals.** "Named in 21 of 72 (29%; 95% interval 17% to 43%)" means the true rate for these questions is probably between 17% and 43%. Answers to one question are related, so the interval resamples whole questions, not single answers. Wide intervals are honest: they shrink with more questions or repeat runs.
- **Change verdicts** (`--compare`), on the question and engine pairs asked both times:
  - `likely real`: the 95% interval of the change excludes zero
  - `within noise`: it doesn't; report "no clear change"
  - `no change`: identical counts
  - `too few questions to tell`: under 5 questions in common
- **How precise is this.** The summary ends with the run's precision, the size of move that is just noise between two separate runs, and how many questions (asked once or three times) would pin the rate to ±10 or ±5 points, with the cost. Use it when a client wants firmer numbers.
- **Share of voice:** answers naming us, divided by those plus the answers naming each tracked competitor. It moves when a competitor is added to `brand.json`, so say when that happens.
- **Position:** when the brand is named, where it first appears among the tracked brands in the answer.
- **Per-engine rates are not comparable with each other.** Engines search, read and cite in different ways; compare an engine with itself over time.

The research behind these choices, with sources, is in `references/evidence.md`.

## Rules

- Never rank the client first on its own "best of" list. Lily Ray's June 2026 sample found brands left out of 224 of 323 (69%) answers that cited their own self-promotional list: https://lilyraynyc.substack.com/p/why-calling-yourself-the-best-could
- Never invent reviews, ratings, case numbers or quotes. Missing proof goes on the owner's list.
- No fake accounts or undisclosed posts on Reddit, Quora or review sites.
- Correlation studies (vendor citation studies above all) are direction, not proof. Say so.
- Outreach stays as drafts until the user says send.
- Google says special files and markup are not needed for its AI features: "You don't need to create new machine readable files, AI text files, markup, or Markdown to appear in Google Search" (https://developers.google.com/search/docs/fundamentals/ai-optimization-guide). Do not sell llms.txt as a fix.
- Growth in visits from AI assistants is not proof that the work caused it: assistant usage is growing everywhere. The panel's rates don't depend on that growth, so they are the measure of the work.

## Limits to state in every report

- Answers are asked without an account, history or memory, from one country. A real user's answer differs. The ChatGPT answers do use web search (most carry sources and the searches it ran).
- Gemini, Perplexity and Claude are API answers with web search, not their apps.
- Google wraps most result links, so a site cited in an AI Overview is often known only by its name. A citation of ours is counted when the name matches one in `brand.json`; some are missed.
- Names are matched in the answer's own words, case-sensitively and as whole words (anywhere, for Chinese, Japanese and Korean names). Images, citation labels and URLs are stripped first. The review step is what separates a mention from a recommendation.
- Rates from fewer than about 30 answers are anecdotes: read the interval, not the percentage.
- The panel covers the questions you chose. It says nothing about questions you didn't ask.

## Reading a result

| Pattern | Likely cause | First move |
|---|---|---|
| Not named, not cited | Nothing to cite, or nobody else mentions the brand | Service and industry pages for the exact question, then third-party mentions |
| Cited, not named | Our page informs the answer but nobody vouches for us | Reviews, independent lists, case studies. More articles will not fix it |
| Named on branded only | Entity is known but not trusted for the category | Third-party pages that pair the name with the category |
| Named but `mentioned`, not `recommended` | The brand appears as a source or an aside | The same proof work as "cited, not named" |
| Wrong facts about us | An old page, a listing or a third party says it | Fix the source the answer cites, then our own page, then re-run |
| Mixed up with another company | Same name elsewhere, thin entity facts | One company entity in schema, About facts, matching profiles |
| Cited at the old domain | Migration not yet recrawled | Check redirects, wait, re-run in four weeks |
| AI Overview shows but leaves us out, and we rank in the top 10 | The page doesn't answer the question in a liftable passage | Answer in the first lines, with numbers and dates |
