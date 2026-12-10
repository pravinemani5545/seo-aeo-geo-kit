---
name: search-research
description: Finds what to build next for a site, as one ranked list kept from run to run. Keyword research from Search Console (searches within reach of page one, searches with no strong page, low click-through, pages losing clicks, pages competing with each other), prompt research (questions people type, questions Google suggests, the searches ChatGPT runs for the tracked questions, tracked questions where the brand is never named) and source research (the pages, lists, threads and videos AI engines cite). Each finding says what to build (a page, a post, a tool, a comparison, a listing, a forum answer) and which skill builds it. Optional, free, safe to repeat weekly. Use this whenever the user asks for keyword research, prompt research, content ideas, what to write or build next, content gaps, what AI engines cite or pull from, or this week's content task. Not for a new client's first buyer questions and keywords (use seo-client-setup), measuring AI answers (use ai-visibility) or doing the work (use action-plan).
license: MIT
compatibility: Built for Claude Code on macOS or Linux (Windows through WSL). Runs its script with uv and needs network access. Keyword research needs Search Console access through the kit's Google service account. Prompt and source research need an AI panel run in the client folder (the ai-visibility skill). Either part works without the other.
metadata:
  version: "1.1.1"
  source: https://github.com/pravinemani5545/seo-aeo-geo-kit
---

# Search research

An audit says what is wrong today. This skill answers the question that comes back every week after that: what should we build next? It reads what the kit has already measured, turns it into one ranked list, and says for each line what to build and with which skill.

It is optional. Nothing else in the kit needs it, and a plan written by hand works just as well with the tracker. Use it when you want the next piece of work to come from evidence.

Run the script as `uv run --quiet "${CLAUDE_SKILL_DIR}/scripts/research.py" <command>`. `${CLAUDE_SKILL_DIR}` is this skill's folder. If it appears here as that literal text rather than a path, use the base directory the skill was loaded from.

```bash
research.py run  <folder>                  # all three kinds of research; free
research.py run  <folder> --only keywords  # or prompts, or sources
research.py pick <folder>                  # this week's short list, from the latest run
research.py add  <folder> k00833 pf4a10    # put the chosen ones into the action plan's tracker
```

`run` writes `research/<date>/opportunities.md` and `.csv` in the client folder, and remembers each finding in `research/state.json`, so the next run says what is new, what is still there and what has gone.

## Three kinds of research, one list

| Research | Reads | Finds |
|---|---|---|
| **Keywords** (SEO) | Search Console: every search and the page shown for it, the last 28 days against the 28 before | Searches the site is close to page one for. Searches Google shows the site for with no strong page. Searches with far fewer clicks than the site's own average for that position. Pages losing clicks. Two pages competing for one search |
| **Prompts** (AEO and GEO) | Search Console's question-style searches, and the latest AI panel run | Questions people type that aren't tracked yet. Questions Google lists under the tracked searches. The searches ChatGPT ran by itself to answer the tracked questions. Tracked questions where the brand is never named and someone else is. Questions where an AI Overview shows, the site ranks, and it is left out |
| **Sources** (GEO) | Every source cited in the stored panel answers | The exact pages the engines read: a competitor's page, a list, a forum thread, a video, a review site, a publication. And the site's own pages they already use |

The list has four parts: **fix what already ranks**, **build on the site**, **get named elsewhere**, and **questions and searches to start tracking**. Within a part, the strongest finding of each kind comes first; impressions and answer counts are never ranked against each other.

## Each time

1. **Check what it can read.** Keyword research needs Search Console connected. Prompt and source research need a panel run in the folder, and one older than 45 days gets a warning. A part with nothing to read is skipped with a note; say so.
2. **Run it**, then read `opportunities.md` top to bottom.
3. **Judge before you propose.** The script measures; it can't tell a buyer's question from a quiz question, or a publication from a competitor. For the top few of each part:
   - open the page that ranks, and see whether it really answers the search
   - look at what ranks above it. One Google results check per search is about $0.002 to $0.004 with `serp_landscape.py` (seo-client-setup): ask first
   - open each cited source and see what it is. A site that could never mention this business (the vendor of the product, a competitor the list missed) is dropped, or added to `competitors.txt`
4. **Propose three to five,** each with its evidence and what would be built. One from each part is a good week. The user picks.
5. **Put the chosen ones in the plan:** `research.py add <folder> <id> ...`. Each becomes a tracker row with its evidence, and the action-plan skill takes it from there with the usual approvals.
6. **Tracked lists:** a new question or keyword worth following goes at the end of `prompts.csv` or `keywords.csv`, with the user's yes. Never reword a row that is already there: every later run is compared on it.

## What to build for each finding

| The finding | Build | With |
|---|---|---|
| A search within reach of page one | Improve the page that already ranks: the answer in its opening lines, what the pages above it cover and it doesn't, links to it from related pages | `seo-page`, `seo-content`, `blog-rewrite` |
| A search with no strong page | A new page whose type fits the search (next rows) | `seo-content-brief` first |
| "How much", "cost", "price" | The price or the calculation stated plainly. A calculator if it depends on the visitor's numbers | `copywriting`, `free-tools` |
| "Template", "checklist", "practice questions", "generator" | A free tool or download on its own page | `free-tools` |
| "Best", "vs", "alternatives" | A comparison page that is fair to every option, and a place on other people's lists | `competitors`, `link-building` |
| A question | A post or a section that answers in the first two sentences, then the detail | `blog-write`, `blog-rewrite` |
| A local search | A service or location page, and the Business Profile kept current | `seo-local` |
| Few clicks for its position | The live results page first, then the title and description | `seo-page`, `seo-google` |
| A page losing clicks | A refresh: facts, dates, what changed on the results page | `blog-rewrite` |
| Two pages competing | One page that should rank; the other merged or pointed at it | `blog-cannibalization` |
| A competitor's page is the source | The page that answers the same question better, with facts only this business has | `seo-content-brief`, `blog-write` |
| A list is the source | A pitch for a place on it | `link-building` |
| A thread is the source | An answer from a named person at the business | `copywriting` drafts; they post |
| A video is the source | A video on the same question, with chapters | The business records |
| A review site is the source | The profile claimed and complete | `directory-submissions`, `seo-local` |

Other ways onto the site, when a finding doesn't call for a whole page: an answer added to a page that already ranks, a glossary entry, a row in a comparison table, a page of the business's own data, a case study, a transcript under an embedded video, and internal links from the pages that get the most visits. `references/method.md` explains how each kind of research is done and how to choose among findings.

## How often

| When | Do | Cost |
|---|---|---|
| Every week | `pick`, then build one or two things through the action plan | Free |
| Every month, after the AI panel has run | `run`, so the source and question findings are fresh | Free |
| Every quarter | Widen the keyword list with volume and difficulty for topics the site doesn't rank for yet (`seo-dataforseo`), and review the tracked lists | Paid per lookup: ask first |

Once a folder has a research run, search-monitoring's due list raises it again after 30 days. A page that was just changed is left alone for 28 days before it is judged, so don't pick a finding about a page that changed last week.

## Rules

- Measured, never forecast. The list shows impressions, positions, clicks and counts of answers. It never prints an expected traffic gain, and it compares click-through only with the site's own.
- One panel run is a small sample. A source or a question that shows up in two runs in a row is steadier than a new one; the `runs` column counts them.
- Google's position stands in for ChatGPT's: nobody outside OpenAI can see which index its own searches use. Say so when using those findings.
- Everything the kit refuses still holds: no paid links, no undisclosed posts, no list with the client ranked first by itself, no editing Wikipedia.
- This skill finds and proposes. Building, publishing and outreach go through action-plan, with a person's approval each time.
