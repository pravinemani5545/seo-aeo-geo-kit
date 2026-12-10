# Evals

Twenty cases in Claude Code's [plugin eval format](https://code.claude.com/docs/en/plugin-evals.md), of two kinds:

- **Seventeen routing cases.** Each sends a request a real operator would type and checks which skill Claude loads: fifteen that should load one of the kit's skills, and two that should load none. They test the skill descriptions, which is the part of a skill no unit test can reach.
- **Three behavior cases** (tagged `behavior`). Each builds a made-up client folder, asks for something, and checks what Claude then does with the kit's scripts: that it runs the tracker instead of guessing (`does-open-rows`), marks a row done with proof and never verified without a live check (`mark-done-needs-proof`), and runs the map check and refuses to call a redirect map ready while a page with clicks has no decision (`redirects-not-ready`).

The scripts themselves are covered by `tests/test_kit.py` and `tests/smoke.sh`, which need no model and run in CI.

## Running them

```bash
claude plugin eval . --ablation none --tag routing                               # the seventeen routing cases
claude plugin eval . --ablation none --case monthly-report                       # one case
claude plugin eval . --ablation none --tag behavior --scaffold --allow-tools Bash   # the three behavior cases
```

- Needs Claude Code 2.1.269 or later, signed in. Every run is a real model session on your own plan: each case is 2 runs, a routing case 3 turns at most, a behavior case up to 12.
- `--ablation none` matters. In the default two-arm mode a "which skill loaded" check is shown as an indicator and left out of the score.
- Routing cases grant only `Skill`, `Read`, `Glob` and `Grep`, so a run can load a skill and read its files but can't run a script, spend on an API or change anything.
- Behavior cases need two more flags. `--scaffold` lets the case's `make-client.sh` build its made-up client folder in the run's empty workspace. `--allow-tools Bash` lets Claude run the kit's scripts there. A narrower grant such as `"Bash(uv run *)"` looks safer and fails half the time, because Claude often chains a `cat` or sets a variable in the same command, and the whole command is then refused. Each case has a grader that fails a run where the script was refused, so a missing flag shows up as a failure and not as a pass.
- The eval sandbox is cut off from the network. The made-up client is on `acme.example`, so no run can reach a real site, and a script that needs packages from PyPI can't start. So a behavior case can only exercise a script that declares no packages: `tracker.py` and `migration.py map-check` are written that way on purpose. Anything that needs Search Console or a live site is covered by the unit tests and by running it for real.
- Pick cases with `--tag routing` or `--tag behavior`. `--case` takes one name or glob; give it twice and only the last counts. Without a filter all twenty run, and the behavior cases fail unless their two flags are there.
- Results are written to `evals/results/`, which is gitignored. `--keep-temp` keeps each run's workspace and trace for a closer look.

Run the routing cases after changing any skill's `description`, and the behavior cases after changing what a skill tells Claude to do. They are not part of CI, because they need a signed-in session and cost model usage.

## Adding a case

**Routing:** a folder with `prompt.md` (the request, with the same frontmatter as the others) and `graders/<name>.md`. Use a request in the words a user would type, never the skill's name. For "should load nothing", copy `not-a-search-task`.

**Behavior:** copy `does-open-rows`: a `case.yaml` (with `context.scaffold_script`), a `prompt.md` holding only the request, a `make-client.sh` that writes the client folder, and graders. Grade what was run (`tool_used` on `Bash`, with a pattern on the command) and what the answer says (`regex` on the last message). Give a case at least one grader that fails when Claude does the wrong thing, such as changing a row on a question that only asked for status.

[docs/demo.md](../docs/demo.md) shows what the behavior cases' sessions look like.
