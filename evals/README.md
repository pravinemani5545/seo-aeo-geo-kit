# Routing evals

Fourteen cases in Claude Code's [plugin eval format](https://code.claude.com/docs/en/plugin-evals.md). Each one sends a request a real operator would type and checks which skill Claude loads: twelve that should load one of the kit's skills, and two that should load none.

They test the skill descriptions, which is the part of a skill no unit test can reach. The scripts are covered by `tests/test_kit.py` and `tests/smoke.sh`, which need no model and run in CI.

## Running them

```bash
claude plugin eval . --ablation none                      # every case
claude plugin eval . --ablation none --case monthly-report
```

- Needs Claude Code 2.1.269 or later, signed in. Every run is a real model session on your own plan: this suite is 14 cases of 2 runs each, 3 turns at most.
- `--ablation none` matters. In the default two-arm mode a "which skill loaded" check is shown as an indicator and left out of the score.
- The cases grant only `Skill`, `Read`, `Glob` and `Grep`, so a run can load a skill and read its files but can't run a script, spend on an API or change anything.
- Results are written to `evals/results/`, which is gitignored.

Run them after changing any skill's `description`. They are not part of CI, because they need a signed-in session and cost model usage.

## Adding a case

A folder with `prompt.md` (the request, with the same frontmatter as the others) and `graders/<name>.md`. Use a request in the words a user would type, never the skill's name. For "should load nothing", copy `not-a-search-task`.
