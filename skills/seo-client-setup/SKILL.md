---
name: seo-client-setup
description: Checks and connects the SEO, AEO and GEO setup for a client or one of the user's own sites, drafts the inputs a first audit needs, and runs the full end-to-end analysis. Use this whenever the user asks whether the SEO tools or keys are set up or working ("check my SEO setup"), says a client has given access (Search Console, GA4, Bing), wants a site connected, asks for buyer questions, AI prompts to track, keywords to track or a competitor list, or asks for a full SEO/AEO/GEO analysis, a first audit, a re-audit or "audit this client end to end". The full analysis gates on setup first, then runs the seo-audit passes and the ai-visibility panel and ends with an owner-by-owner action plan. Runs live checks (DataForSEO, the Google service account, Bing, Moz), records what is connected, flags stray users and lists what the user or client still has to do. Use it even for "is everything connected for X" or "X sent access". For a quick audit of a site or page with no client setup, use seo-audit or seo-page.
license: MIT
compatibility: Built for Claude Code on macOS or Linux (Windows through WSL). Runs its scripts with uv and needs network access, a Google service account, a Bing Webmaster key and a DataForSEO account. The full analysis also needs claude-seo and marketingskills, which the kit's install.sh installs.
metadata:
  version: "1.1.1"
  source: https://github.com/pravinemani5545/seo-aeo-geo-kit
---

# SEO client setup

This skill takes a site from "context files written" to "ready for its first audit", and runs the full analysis. It works for client sites and your own sites.

```
client-onboarding (context files) -> seo-client-setup: check + connect + baseline inputs -> full analysis
```

It has four parts. Run the ones the request needs:
1. **Check**: is the shared setup working?
2. **Connect**: is this site's Search Console, GA4 and Bing access live? Record it.
3. **Baseline inputs**: the buyer questions (`prompts.csv`), tracked keywords (`keywords.csv`), competitor list (`competitors.txt`) and AI panel file (`brand.json`).
4. **Full analysis**: for "full analysis", "first audit", "re-audit" or "audit X end to end", read `references/full-analysis.md` and follow it phase by phase. It starts with a setup gate built from parts 1 to 3 and stops if anything blocking is missing, then runs the seo-audit passes and the ai-visibility panel and ends with the report, the action plan and next steps.

Read `~/.config/seo-aeo-geo-kit/setup-facts.md` first. It is the user's private record of where every key, login and config lives, with the gotchas already found. If it doesn't exist yet, this is a new install: run `setup_check.py --init` (below), which creates it and the agency file from their examples without overwriting anything, then help the user fill both in as setup goes. The scripts check everything live, so trust their output over that file for status.

Agency details live in `~/.config/seo-aeo-geo-kit/agency.json` (no secrets): `access_email` (the login clients add to their tools), `our_accounts`, `client_roots`, `teardowns_root` and an optional `playbook_url`. The scripts read it; `setup_check.py` reports it if it's missing.

## Running the scripts

All scripts live in this skill's `scripts/` folder. Each one declares the Python version and packages it needs, and uv fetches them on first use, so one short command runs any of them from any folder, including inside a client's own Python project:

```bash
S="${CLAUDE_SKILL_DIR}/scripts"
uv run --quiet "$S/<script>.py" <args>
```

`${CLAUDE_SKILL_DIR}` is this skill's folder. If it appears here as that literal text rather than a path, use the base directory the skill was loaded from. The kit's other skills sit next to this one, so their scripts are at `$S/../../<skill>/scripts/`.

Add `--json` when you need to parse the output. The scripts read keys from the environment or `~/.env` (the environment wins) and the claude-seo config, and redact them from everything they print. Never print or paste a key yourself: if a step needs a key's value, pass it inside a script, not on a command line you show.

## Finding the folder

Work out where the site's files belong before writing anything:
- **Client:** `<client root>/<slug>/`, under one of the `client_roots` in agency.json. If the folder already has its own CLAUDE.md (a build project or a team's rules), add files next to it and never replace it.
- **Own site:** the repo, with files in `.agents/`. Pass `--folder` to the scripts.

`connect_site.py` finds client folders by name or domain on its own. If none matches and the site is a client, offer to run client-onboarding first.

## 1. Check the shared setup

```bash
uv run --quiet "$S/setup_check.py"            # add --init on a new install
```

`--init` creates `~/.config/seo-aeo-geo-kit/agency.json` and `setup-facts.md` from their examples when they don't exist (it never overwrites). The key names to set are in `assets/env.example`.

It reports:
- which keys are set, in the environment or `~/.env` (never values)
- the DataForSEO balance
- the service account and what it can read in Search Console
- whether the GA4 Data and Admin APIs are on
- the Bing key's sites
- Pixabay and Moz, both optional (Moz is only tested with `--deep`, which uses one Moz row)
- installed skills and the claude-seo runtime, wherever they are installed (the skills folder or a plugin), and the folders it found them in
- a per-site table: Search Console, GA4, Bing, site list

If skills are missing, they are the third-party packs: the kit's `install.sh` installs them at tested versions (`./install.sh --third-party-only` when the kit itself came as a plugin; the script is in the kit's root, two folders above this skill's folder, or in a clone of the repo).

Without `--init`, nothing changes. Show the user the table and the next steps in plain words. Don't paste the raw JSON.

## 2. Connect a site

Use this when a client says they've granted access, or the user asks whether a site is connected.

1. Run a dry run first:
   ```bash
   uv run --quiet "$S/connect_site.py" example.com [--ga4 123456789] [--known owner@client.com]
   ```
   - **Search Console:** finds the property (Domain property first) and proves read access with 28 days of totals and top queries. It also reads Google's own count of clicks and impressions in its AI features (AI Overviews and AI Mode together). If those are zero on a site with search impressions, the next steps ask the owner to check that the property is included in Search generative AI features.
   - **GA4:** tests the property ID given, or the one already in the site list. Without either, it looks the property up through the Analytics Admin API, which only works once that API is on (see setup-facts). Otherwise, ask the user once for the property ID: it's the plain number under Admin, then Property details, not the `G-` tag.
   - **Bing:** confirms the site is in the key's Bing login and lists everyone with access. Users who aren't ours and aren't at the client's domain come back as "users to review". Emails in the client's CLAUDE.md count as the client's; pass any others with `--known`.
2. If anything is connected, rerun with `--write`. It records the site in the claude-seo `sites` map, with a dated backup and 0600 permissions. It marks the matching Pending rows in the client's `access.md` and saves `audits/<date>-setup/connect.md`. These are local files only, and they're what "connect" means, so no extra confirmation is needed.
3. Report back:
   - a short table of Search Console, GA4 and Bing
   - the Search Console clicks and impressions as proof, and how many came from Google's AI features
   - GA4's "AI Assistant" channel, if it has sessions
   - any Bing users to review
   - who has to do what next, using the script's exact steps

Never add or remove users in Google or Bing yourself, and never sign in for the user. Those are account changes the owner makes.

## 3. Baseline inputs: buyer questions, tracked keywords and competitors

These feed the AI baseline (which brands ChatGPT, Perplexity, Gemini and AI Overviews name), the rankings in every report, and every comparison later. They need to sound like real buyers, so build them from evidence, not imagination.

1. **Context first.** Read `.agents/product-marketing.md`. If it's missing, create it: client-onboarding for clients, product-marketing for own sites. Take the market (city or country), the offer and the brand name from it.
2. **Real searches.** Pull 90 days of Search Console queries (Search Console must be connected):
   ```bash
   uv run --quiet "$S/query_evidence.py" example.com --names "Brand,Other name"
   ```
   It sorts every query the site appeared for into four lists, most impressions first:
   - **Questions people type** (typed as a question, or seven words or longer). Search Console's API gives no queries for Google's AI features, so these are the nearest evidence of what people ask an AI assistant: the raw material for `prompts.csv`. If someone can sign in to Search Console, ask them to read out the AI query groups in its Insights report as well; that screen has no API.
   - **Buying searches** (best, vs, cost, reviews, near me): the raw material for `keywords.csv`. The list is made by words, so it needs your judgment: "vs" between two concepts (tcp vs udp) is a study question, not a purchase. Leave those out.
   - **Other non-brand searches** and **brand searches**.
   Note the buying words this market uses beyond the built-in list (course, training, clinic, software) and look for them in the "other" list.
   **A new site, or one with almost no search history** (fewer than about twenty non-brand queries): the lists above will be thin, so add researched demand. Use `seo-dataforseo` for keyword ideas with volume, difficulty and intent for the offer and the market. It is paid per lookup: say the estimate and get the user's yes first. Put `researched, no Search Console history yet` in the notes column of every keyword that comes from it, and keep the People Also Ask questions from the next step as the main source for buyer questions.
3. **The results page.** Pick 5 to 8 non-brand buying searches from step 2, adding the market where it fits ("bookkeeping training toronto"). Run them through Google results:
   ```bash
   uv run --quiet "$S/serp_landscape.py" "search one" "search two" --location "Toronto,Ontario,Canada" --out <folder>/audits/<date>-setup/serp.json
   ```
   It costs about $0.002 a search and checks the shared DataForSEO budget first. If it exits with "needs approval", tell the user the estimate and rerun with `--yes` only after they agree. The output shows:
   - map-pack businesses
   - top titles
   - whether an AI Overview appears and which sites it cites
   - People Also Ask questions
4. **Competitors.** Collect candidates from the map pack, the organic titles, the AI Overview sources and the context file. Google hides most result domains, so guess each business's domain and confirm it:
   ```bash
   uv run --quiet "$S/verify_domains.py" "Business Name=domain.com" ...
   ```
   Write `competitors.txt`: confirmed domains one per line under `#` group headings, and unconfirmed names as comments. Leave out directories, job boards, Reddit and Quora; they're channels, not competitors.
5. **Buyer questions.** Write `prompts.csv` with the header `question,intent,priority,group`, the format the ai-visibility panel reads. Write 20 questions unless the user asks for 40.
   - **Phrasing:** each question is how a person would ask an AI assistant, in their words: "best bookkeeping course in Canada", "how much does bookkeeping training cost in Toronto".
   - **Evidence:** each one traces to a real Search Console query, a People Also Ask question or the results page. Don't invent demand. `prompts.csv` has no column for the trace, so keep it beside the other setup files, in `audits/<date>-setup/baseline-inputs-evidence.md`: one line a question, with the search or page it came from.
   - **Mix for 20:** about 8 `best-of` ("best X in <market>", "X course online"), 3 `cost`, 3 `branded` ("is <brand> legit", "<brand> reviews"), 2 `compare`, and 4 `how-to` questions that lead to the offer ("how to become…", "is X worth it"). Use `rules` for questions about regulations or eligibility. Branded questions are reported apart and never count toward visibility.
   - **Priority:** 1 for the closest to a purchase and for reputation risks, 2 for the rest of the core, 3 for nice-to-track.
   - **Group:** `core`, or a section name when one brand has several offers (for example `health`, `media`).
   - **Competitor names** in no more than two questions. AI answers name competitors on their own; that's what we measure.
   - **Once used, never reword a question.** Runs are compared question by question, so add new ones at the end instead.
6. **Tracked keywords.** Write `keywords.csv` with the header `keyword,page,priority,notes`: 10 to 30 searches the client most wants to rank for.
   - **Source:** the non-brand buying searches from step 2 and step 3, written exactly as Search Console shows them (lowercase), because reports match them to Search Console queries word for word.
   - **Page:** the page meant to rank for it, as a full URL the way Search Console shows it. A keyword with no page is a content gap: say so in `notes`. Reports follow the keyword, not the page: the position shown is the site's best result for that search, which for a local search can be the Business Profile's link.
   - **Priority:** 1 for the money searches (monitoring alerts when one drops 5 positions or leaves the top 10), 2 and 3 for the rest.
   - Reports show each keyword's position month on month; like the questions, keep the list stable and add to the end.
7. **Where files go.**
   - **Client folders:** the folder root, as in the template. **Own sites:** `.agents/`.
   - **If a file already has real content:** merge new rows and say what was added, rather than overwriting.
   - **For clients:** add a Log line to their CLAUDE.md, for example `2026-11-26: buyer questions and competitors drafted (seo-client-setup)`.
8. **AI panel files.** The ai-visibility panel also needs `brand.json`: country, language, our names, our domains and competitor names. Build it, and bring an older `prompts.csv` (intents buyer, brand, comparison, research, no group) into the panel format:
   ```bash
   uv run --quiet "$S/ai_panel_prep.py" <folder> --names "Brand,Other Name" --domains example.com --country CA --language en
   ```
   - `--country` is the two-letter ISO code the answers are asked from and `--language` the language of the questions (default `US` and `en`). Any market DataForSEO supports works: the script looks the country up through DataForSEO's free list endpoints and names any engine that doesn't cover it, so that engine can be left out with `--engines` when the panel runs.
   - The market is fixed once set. Changing it later would break comparisons with earlier runs, so the script keeps the existing one and says so.
   - The dry run shows the plan. Competitor names it had to guess from homepages are marked; answers are matched on names as whole words, case-sensitively.
   - Write any corrected names into competitors.txt as `domain  # Name`, then rerun with `--write`. It keeps dated backups, merges into an existing brand.json and never rewords a question.
   - It also prints the panel cost: about $0.95 a run for 20 questions on the five default engines.

## Rules

- **Secrets:** read only from the environment, `~/.env` and the claude-seo config, inside scripts. Never echo them.
- **Paid calls:** go through the budget check. Anything that needs approval waits for the user's yes.
- **Live changes** to a site (an IndexNow key file, robots.txt, tags) and **account changes** (adding or removing users, enabling APIs, importing sites) are proposed, not done.
- **Facts:** every claim in a report comes from a script result or a page you opened. Write "not checked" rather than guessing.

## Handoff

End with:
- **Status:** one line per tool (connected or missing, with proof).
- **Files:** what was written, with paths.
- **Who does what next.** Usually the user or the client:
  - grant access
  - turn on the Analytics Admin API
  - import the site into Bing
  - review a stray user
- **What's ready:** when Search Console is connected and prompts.csv, keywords.csv, competitors.txt and brand.json exist, the site is ready for the full analysis (`references/full-analysis.md`). Its setup gate re-checks all of this before it audits anything.
