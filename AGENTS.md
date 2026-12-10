# Working on this repo

For people and coding agents who change the kit. Using the kit is covered by the [README](README.md) and the [manual](docs/README.md).

Install with `./install.sh --link --skip-third-party`: the eight kit skills become symlinks into your checkout, so every edit is a git change.

## Layout

| Path | Holds |
|---|---|
| `skills/<name>/` | One skill each: `SKILL.md`, `scripts/`, `references/`, `assets/`. Everything a skill needs is inside `skills/` |
| `.claude-plugin/` | The plugin and marketplace manifests. The version lives in `plugin.json` only |
| `install.sh` | Installs the pinned third-party packs and the kit's skills, and creates the user's config files |
| `tests/` | `test_kit.py` (unit tests), `smoke.sh` (every script end to end in a throwaway home; CI runs it), `make_sample.py` (builds `docs/sample/`), `fixtures/` |
| `evals/` | Routing cases (which skill a request should load) and behavior cases (what Claude then does with the scripts, on a made-up client) |
| `docs/` | The manual (install, setup, workflow, reference, troubleshooting), the playbook, what happens outside the repo, the capability map, the references, the sample report, the flow diagram (`flow.excalidraw` and the PNG the README shows; re-render the PNG after changing the source) |

## Rules

1. **The repo is public.** No emails, service accounts, project or property IDs, client names, domains of real clients or keys in any tracked file, test fixture or commit message. Examples use Acme and `example` domains. A user's own values live in `~/.config/seo-aeo-geo-kit/` and in client folders.
2. **A skill works wherever it is installed:** `install.sh`, `npx skills add`, or as a plugin, whose folder changes with every version.
   - In `SKILL.md`, script paths are `"${CLAUDE_SKILL_DIR}/scripts/<script>"`.
   - In Python, a sibling skill is found from the script's own location (`Path(__file__).resolve().parents[2] / "<skill>"`), and anything outside the kit through `common.find_skill()`.
   - Never write `~/.claude/skills/<a kit skill>/` anywhere. A test fails if you do.
   - Nothing the user edits may live inside a skill folder.
3. **The Agent Skills spec:** frontmatter keys `name`, `description`, `license`, `compatibility`, `metadata` only; the name equals the folder; the description is one line of 1,024 characters or fewer, in the third person, saying what the skill does, when to use it, and "Not for X (use Y)". No `: ` and no angle brackets in a description. `SKILL.md` stays under 500 lines; detail goes in `references/`.
4. **Numbers are measured or they are not printed.** Every rate carries an interval and every change a verdict. No composite scores, no forecasts, no promised lift. A fact stated in a skill or a doc needs a primary source that someone opened: add it to `skills/ai-visibility/references/evidence.md` or `docs/references.md`. A sentence in quotation marks must be on the page it links to, word for word, and a figure must be on its page too: open the page again whenever you touch `docs/outside-the-repo.md`, because providers reword their pages.
5. **Scripts:** run with `uv` (never pip), standard library plus `requests`, `google-auth` and `markdown`. Every script that is run directly starts with an inline metadata block (PEP 723) giving `requires-python` and its dependencies, so `uv run --quiet <script>` works from any folder, including inside a client's Python project, without touching it. A test checks the block against the imports. Each has a docstring with its usage, `--help`, no interactive prompts, and prints through `common.emit()`, which redacts keys. A script that spends money prints an estimate first, respects a cap and logs the spend.
6. **Nothing changes a client's site or accounts without a person.** Scripts read. Fixes go through the action-plan skill with a diff or a draft.
7. **Writing:** plain words for a business owner, short sentences, no em dashes.
8. **Skill names:** never start a new skill's name with `seo-`. claude-seo's uninstaller deletes every `seo-*` skill.

## Before a commit

```bash
bash tests/smoke.sh                       # unit tests (they also check every link between the docs), every script, the installer, the plugin layout; all without accounts
claude plugin validate --strict .         # the manifests and frontmatter, as Claude Code reads them
claude plugin eval . --ablation none --tag routing   # only after changing a description: costs model usage
                                          # after changing what a skill tells Claude to do, the behavior cases too (evals/README.md)
```

Then search the staged files for anything personal.

## Releasing

1. Set the new version in `.claude-plugin/plugin.json` and in every skill's `metadata.version` (a test checks they match), and add a `CHANGELOG.md` entry for it.
2. Rebuild the sample report if reports changed: `uv run --quiet tests/make_sample.py`.
3. Run the three commands above.
4. Install by every route from an empty home folder, the way a new user would:
   ```bash
   T=$(mktemp -d)
   HOME=$T/a ./install.sh                                    # everything; then: HOME=$T/a uv run ... setup_check.py says "Skills: yes"
   CLAUDE_CONFIG_DIR=$T/b claude plugin install seo-aeo-geo-kit --marketplace "$PWD"
   (mkdir -p $T/c && cd $T/c && HOME=$T/c DISABLE_TELEMETRY=1 npx --yes skills add "$OLDPWD" --skill '*' -g -a claude-code -y)
   ```
   Each must end with the eight kit skills in place and `setup_check.py --init` running from the installed copy.
5. Tag `vX.Y.Z` and publish a GitHub release with the changelog entry. `claude plugin tag` adds the `seo-aeo-geo-kit--vX.Y.Z` tag the plugin system uses for version constraints.

## Moving a third-party pin

Follow "Updating a pin" in [THIRD_PARTY.md](THIRD_PARTY.md), and update its "Upstream status" table.
