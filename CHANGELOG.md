# Changelog

Versions follow the tags on GitHub. The version in `.claude-plugin/plugin.json` is the one Claude Code's plugin system installs.

## 1.1.1 (2026-12-10)

The setup check now mentions the one setting it used to skip.

- "Check my SEO setup" says when `sender_name` or `agency_name` in your agency file is empty or still the example's. They sign the access email each new client gets, and the agency name goes on reports. It is optional and never blocks the setup.
- A new client's access email is never signed with the example file's stand-ins ("Your Name", "Acme SEO"). An unfilled signature is left as a blank to fill in by hand.

## 1.1.0 (2026-12-10)

Closes the gaps found by checking the kit against everything a search engagement needs, says plainly what happens outside it, and was run end to end from an empty client folder before release.

### New
- **`search-research`, an optional eighth skill for the question that comes back every week: what to build next.** Keyword research from Search Console, prompt research (the questions people ask and the searches ChatGPT runs by itself) and source research (the exact pages the AI engines cite), as one ranked list. Each finding says what to build and with which skill; chosen ones become tracker rows. Free, and remembered from run to run.
- **`site-migration`, a seventh skill:** a baseline of every URL worth protecting, a redirect map checked for gaps, chains and loops, every redirect tested on staging and at launch (one permanent hop to an indexable page), and a watch on the weeks after. The map check needs no network and no packages, so it runs anywhere, the day before a launch included.
- **The README shows the whole flow,** with a diagram: what you do once, the six steps for each client, and the loop that repeats every week, month and quarter.
- **[Outside the repo](docs/outside-the-repo.md):** every job that moves SEO, AEO or GEO and can't be done from a repo (links, mentions, lists, reviews, listings, forum answers, videos, account settings): who does it, what the kit prepares and measures, which of the three it helps, and the evidence, each quote and figure checked at its source.
- **[Capabilities](docs/capabilities.md):** every kind of search work mapped to the skill or person that does it, where skills overlap, and what is not built. **[Demo](docs/demo.md):** two recorded sessions on a made-up client.
- **Site speed for real visitors** in monthly and quarterly reports: Core Web Vitals from Chrome's public data, usable as targets (`cwv_lcp_ms`, `cwv_inp_ms`, `cwv_cls`).
- **Local search and store numbers in reports:** Business Profile numbers entered by hand, the map pack on the tracked questions, and revenue and purchases from GA4.
- **The weekly check** also watches GA4 visits and key events (an alert when conversions stop), Bing clicks, and `noindex` and no-snippet tags on the homepage and top pages. The due list raises a monthly look at the Search Console screens that have no API.
- **House rules in every client folder,** so the kit's positions (nothing unmeasured, no AI score, no paid links, no fake or gated reviews, no promotional footers) hold whichever skill is loaded.
- `tracker.py add` puts a row in the plan between audits. `monitor.py due --folder` lists one client. `report.py --answers` prints stored answers in full.
- Three more skills from marketingskills: `referrals` (review requests and replies), `analytics`, `cro`.

### Changed
- **A first audit costs about $1.50 to $2.50, not the $4 to $5 the docs said.** The end-to-end run measured $1.35.
- **The AI panel stops before spending** when its estimate is over `--max-usd` ($3 unless raised).
- The panel's review file now includes answers to the branded questions, where wrong facts about a business turn up most, with longer excerpts. Every panel summary states its market and its limits.
- The README is a short front page; the manual moved to `docs/` (install, setup, workflow, reference, troubleshooting), with no words lost.
- Every script declares its Python version and packages inline, so one short command (`uv run --quiet <script>`) runs it from any folder. This fixes scripts failing, and leaving a `.venv` behind, when run inside a client's own Python project.
- The access email asks for Business Profile access, the Search generative AI features setting and review sites, and the onboarding skill now finishes it for the client's own stack. The full analysis checks images, snippet controls and hreflang, and lists what only a signed-in person can read.
- Evals: seventeen routing cases and three behavior cases, which check what Claude does with the scripts on a made-up client. All three behavior cases run the kit's real scripts inside the eval sandbox.
- CI runs on macOS as well as Linux, and a second job runs the whole installer weekly. Native Windows stops with instructions for WSL.

### Fixed
- Found by running the kit from zero on a real site: the results-page check dropped every AI Overview source; the connect step printed no GA4 channels and didn't say when GA4 data covered only part of the period; the crawler check in onboarding read a redirect as a block; audit passes could end without writing their findings; the score rule could not be applied when a check was blocked; a firewall page was read as "not this business"; client-owned plan rows never showed as waiting on the client.
- 16 findings from a final review of the code new in this release, each with a regression test. Among them: the weekly check read a firewall's challenge page as a `noindex` tag; a Bing or GA4 timeout discarded the whole weekly check; the site-move watch counted a merged page's clicks once for every old URL; a research run limited to one kind forgot the history of the others; a failed request was kept forever as a page's baseline reading.
- 37 findings from a second, uncapped code review, each with a regression test. Among them: a monitoring run on a folder that was never enabled could start a paid panel; a client folder with a similar name could be written to; a secret-looking value in a path was hidden where a real key was not.
- claude-seo's runtime was reported broken when a script was started through uv, because a different Python came first on the path.

## 1.0.1 (2026-12-09)

Checked from a clean home folder, the way a new user meets it, and tidied where that showed rough edges.

- **All three install routes run end to end from an empty home folder:** the full installer (every pack, 86 skills, under a minute on a warm cache), the plugin from GitHub, and `npx skills add`. `AGENTS.md` now lists these as release checks.
- The setup check's to-do list names each missing thing once, says where to get each key, and gives the exact command for the third-party packs when they are missing.
- The installer no longer prints git's harmless "is not a commit" note when it fetches a pinned tag.
- A plugin icon, `CONTRIBUTING.md` and `SECURITY.md`. Private vulnerability reporting is switched on for the repo.

## 1.0.0 (2026-12-09)

The first tagged release. Everything below is new since the untagged first version of November 2026.

### Install it three ways
- **As a Claude Code plugin:** `/plugin install seo-aeo-geo-kit --marketplace pravinemani5545/seo-aeo-geo-kit`. The repo is its own marketplace.
- **With the skills CLI:** `npx skills add pravinemani5545/seo-aeo-geo-kit -g -a claude-code`.
- **With `install.sh`,** as before. New flag `--third-party-only` installs just the pinned packs, for when the kit's own skills came one of the other ways.
- The skills no longer assume where they are installed: script paths use `${CLAUDE_SKILL_DIR}`, scripts find sibling skills and claude-seo on their own, and the scheduled job runs through a small launcher that finds the kit's current folder each time.
- Your private setup notes moved out of the skill folder to `~/.config/seo-aeo-geo-kit/setup-facts.md`, where no update can replace them. `install.sh` carries an existing file over. `setup_check.py --init` creates the config files on a fresh install.
- Skills follow the Agent Skills specification (frontmatter, name, description length), and each description now says what the skill is not for.

### Google's own AI numbers
- Reports, targets, the weekly check and the connect step read **clicks and impressions from Google's AI features** (AI Overviews and AI Mode) straight from Search Console, for every search. New metrics `google_ai_clicks` and `google_ai_impressions`; the impressions chart shows them as a second line; reports list the pages the AI features link to most.
- The weekly check alerts when those impressions drop to zero, and names any Google ranking update that overlaps a click drop.
- Bing's AI Performance report and ChatGPT's Business Hub have no API: `metrics.md` says how to enter their numbers by hand.

### The AI answer panel
- Google AI Overviews as a tracked engine (`aio`), and Claude as an opt-in engine.
- A 95% interval on every rate, a tested verdict on every change between two runs ("likely real" or "within noise"), and the sample size needed for a tighter reading.
- Answer position, sources by type, the threads and videos cited, ChatGPT's own searches, and a review step that separates "recommended" from "mentioned".
- Any country and language DataForSEO supports. Costs measured per engine; spend logged.

### Reports and monitoring
- A Rankings section (queries by position, tracked keywords from `keywords.csv`), pages that AI assistants send visits to, AI crawler hits from server logs (`crawler_hits.py`), numbers entered by hand (`manual:` metrics), Letter or A4.
- Partial periods are marked and never compared; a quarter is judged on its last month.
- Tracked keywords in the weekly check, with alerts for priority 1.

### Setup
- `query_evidence.py`: the Search Console searches that read like questions and the buying searches, as evidence for the tracked questions and keywords.
- Keys are read from the environment first, then `~/.env`.
- The audit report leads with verified issues by severity; its checklist score is described as a rough index, not a result.
- Rules for client work written into the action-plan skill: leave a changed page alone for 28 days, no paid followed links, no promised lift.

### Third-party packs
- marketingskills moved to release v2.14.53. claude-seo stays at v2.6.2 and claude-blog at v2.3.2; newer versions and the reasons are in `THIRD_PARTY.md`.

### For maintainers
- 35 unit tests, a smoke test that also exercises the plugin layout, 14 routing evals, `claude plugin validate --strict` clean, and an independent code review whose ten findings are fixed and covered by tests.
- `docs/references.md`: every repo, standard and primary source the kit was built from, with what was taken and what was left out. `docs/coverage.md`, `AGENTS.md`, and a sample report built from made-up data.
