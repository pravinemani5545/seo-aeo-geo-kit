---
name: ai-visibility
description: Measure whether AI assistants (ChatGPT, Google AI Mode, Perplexity, Gemini) name or cite a brand, and turn the result into a ranked work list. Use when the user asks for an AI visibility audit, AEO or GEO baseline, "do we show up in ChatGPT", "who does AI recommend instead of us", share of AI answers, a monthly AI check, or a before and after for AI search work. Runs a fixed question panel with stored answers; pair with ai-seo for what to change and seo-google for Search Console.
---

# AI visibility

Asks a fixed set of buyer questions to four AI engines, stores every answer with its sources, and counts two things apart: **named** (the answer recommends or mentions the brand in its prose) and **cited** (a brand page is a source). Being cited without being named is common and is worth much less.

## Files

One folder per brand, kept in the client's folder (under a `client_roots` entry in `~/.config/seo-aeo-geo-kit/agency.json`) or an own site's `.agents/`.

| File | What it holds |
|---|---|
| `prompts.csv` | `question,intent,priority,group`. Intents: best-of, compare, cost, how-to, rules, branded. `group` is a brand or site section |
| `brand.json` | Country, our names, our domains, competitors with their domains |
| `audits/<date>/panel-raw.jsonl` | Every answer, verbatim, with sources. Never edit |
| `audits/<date>/panel.csv` | One row per answer |
| `audits/<date>/panel-summary.md` | The scored report |

## Run

```bash
cd <folder>
P=~/.claude/skills/ai-visibility/scripts
uv run --no-project --python 3.12 python $P/panel.py . --dry-run        # counts calls, spends nothing
uv run --no-project --python 3.12 python $P/panel.py .                  # resumes if interrupted
uv run --no-project --python 3.12 python $P/report.py . <date> --compare <earlier date>
```

- Options: `--engines chatgpt,aimode,perplexity,gemini`, `--runs N`, `--group NAME`, `--limit N`.
- Cost: about $0.008 an answer. 62 questions (310 answers, ChatGPT asked twice) cost $2.56 on 2026-12-02. Say the cost before a run over $5.
- Time: ChatGPT goes through the DataForSEO queue, several minutes for 80 questions. Run it in the background.
- Credentials: `DATAFORSEO_USERNAME` and `DATAFORSEO_PASSWORD` in `~/.env`. Never print them.

## Method

1. **Baseline before changing anything.** Keep the same questions for the life of the engagement; add new ones at the end, never reword old ones.
2. **Write questions buyers ask**, about 20 a section: half best-of ("best X agency for Y"), the rest compare, cost, how-to and rules. Add 4 to 6 branded ones; they are reported apart because every engine can answer them.
3. **Run the panel, then read the answers.** Open `panel-raw.jsonl` for every NAMED hit and for five misses a section. Check each hit is a real recommendation, not a source label or image caption.
4. **Sort the gap into four levers.** Access (can bots fetch it), Extract (does the page answer in a plain sentence), Corroborate (do other sites say it), Remember (branded search, video, community). Most agencies fail on Corroborate.
5. **Build the target list from `Sources engines use`.** Independent pages cited for best-of questions are the outreach list. Leave out competitors' own lists.
6. **Re-run monthly** with `--compare`. One run is noisy: call a change real only when it holds over two runs.
7. **Report in plain words**: named x of y, cited x of y, who is named instead, what to do, what was not measured.

## Rules

- Never rank the client first on its own "best of" list. Lily Ray's June 2026 sample found brands left out of 224 of 323 (69%) answers that cited their own self-promotional list: https://lilyraynyc.substack.com/p/why-calling-yourself-the-best-could
- Never invent reviews, ratings, case numbers or quotes. Missing proof goes on the owner's list.
- No fake accounts or undisclosed posts on Reddit, Quora or review sites.
- Correlation studies (Ahrefs on mentions and YouTube, vendor citation studies) are direction, not proof. Say so.
- Outreach stays as drafts until the user says send.
- Google says llms.txt and special markup are not needed for AI features: https://developers.google.com/search/docs/fundamentals/ai-optimization-guide . Do not sell them as fixes.

## Limits to state in every report

- **Google rank checks through DataForSEO are unreliable as of 2026-12**: live results come back as `google.com/goto` links, so the ranking domain is hidden. Use Search Console for positions. AI Mode citations are undercounted for the same reason.
- Answers are asked logged out, from one country, with no memory. A real user's answer differs.
- Gemini and Perplexity are API answers with web search, not their apps.
- Scores come from the stored prose: images, citations and URLs are stripped first, names are matched case-sensitively as whole words.
- Percentages under about 30 answers are anecdotes.

## Reading a result

| Pattern | Likely cause | First move |
|---|---|---|
| Not named, not cited | Nothing to cite, or nobody else mentions the brand | Service and industry pages for the exact question, then third-party mentions |
| Cited, not named | Our page informs the answer but nobody vouches for us | Reviews, independent lists, case studies. More articles will not fix it |
| Named on branded only | Entity is known but not trusted for the category | Third-party pages that pair the name with the category |
| Mixed up with another company | Same name elsewhere, thin entity facts | One company entity in schema, About facts, matching profiles |
| Cited at the old domain | Migration not yet recrawled | Check redirects, wait, re-run in four weeks |
