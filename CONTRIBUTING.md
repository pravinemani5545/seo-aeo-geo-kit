# Contributing

Thanks for helping. This kit is used on real client work, so changes are judged on one thing: does the workflow get more correct or easier for someone setting it up for themselves?

## Reporting a problem

Open an [issue](https://github.com/pravinemani5545/seo-aeo-geo-kit/issues) with:
- what you asked Claude, or the command you ran
- what happened, with the output. Every script redacts keys, but read it before you paste: **never post a key, a service account file, a client's name or a client's data**
- how you installed the kit (installer, plugin or skills CLI), your OS, and `claude --version`

"Check my SEO setup" prints most of what is needed, including where each piece is installed.

Anything that could expose a key or client data goes through [SECURITY.md](SECURITY.md), not a public issue.

Problems inside the third-party packs (the `seo-*` and `blog-*` skills, and the marketing skills) belong to their own repos, listed in [THIRD_PARTY.md](THIRD_PARTY.md). If the kit calls one of them wrongly, that is ours.

## Proposing a change

1. Read [AGENTS.md](AGENTS.md). It has the rules every change follows: nothing personal in the repo, skills that work wherever they are installed, numbers that are measured or not printed, the Agent Skills spec.
2. Keep a pull request to one change, and add a test for it in `tests/test_kit.py`.
3. Run before you push:
   ```bash
   bash tests/smoke.sh
   claude plugin validate --strict .
   ```
   and, if you changed a skill's `description`, `claude plugin eval . --ablation none --tag routing`.
4. Say in the pull request what you tested and how. If a script talks to a paid API, say what the test cost.

## What is wanted

- Fixes for anything in the README or the manual that didn't work as written on your machine. That is the most useful report there is.
- Linux and WSL fixes: the kit is developed on macOS, and CI covers only what runs without accounts.
- The ideas in [docs/references.md](docs/references.md#6-considered-not-built-yet), with the evidence and tests each one says it needs.
- New evidence: a study or a provider's documentation that changes what the kit should measure or refuse. Link the primary source.

## What will be declined

- Composite "AI scores", forecasts, and llms.txt or schema sold as a way to get cited. The reasons are in [docs/references.md](docs/references.md#5-what-the-kit-refuses-and-the-evidence).
- Anything that publishes, posts or changes an account without a person approving it.
- Features that need a hosted service or a paid connector to work at all.
