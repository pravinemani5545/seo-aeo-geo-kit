# Changelog

Versions follow the tags on GitHub. The version in `.claude-plugin/plugin.json` is the one Claude Code's plugin system installs.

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
