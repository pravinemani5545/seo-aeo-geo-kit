# seo-aeo-geo-kit

[![smoke](https://github.com/pravinemani5545/seo-aeo-geo-kit/actions/workflows/smoke.yml/badge.svg)](https://github.com/pravinemani5545/seo-aeo-geo-kit/actions/workflows/smoke.yml)
[![install](https://github.com/pravinemani5545/seo-aeo-geo-kit/actions/workflows/install.yml/badge.svg)](https://github.com/pravinemani5545/seo-aeo-geo-kit/actions/workflows/install.yml)

A Claude Code kit that runs a whole search engagement for a website: set the client up, audit the site, act on the audit, watch for problems, and report to the client.

- **SEO:** ranking on Google and Bing.
- **AEO:** being the answer in Google's AI Overviews and answer boxes.
- **GEO:** being named and cited by ChatGPT, Perplexity, Gemini, Claude and Google AI Mode.

Claude does the analysis and the drafting. You and the client make the account changes and approve every fix. The kit was built from real client work, and every cost in its docs was measured on real runs or taken from the provider's own pricing page.

## Install

```bash
git clone https://github.com/pravinemani5545/seo-aeo-geo-kit.git
cd seo-aeo-geo-kit
./install.sh
```

Then restart Claude Code and say **"check my SEO setup"**. It creates your config files and lists what is left to do, in order.

Two other routes install the same eight skills:

| Route | Command |
|---|---|
| Claude Code plugin | `/plugin install seo-aeo-geo-kit --marketplace pravinemani5545/seo-aeo-geo-kit` |
| Skills CLI | `npx skills add pravinemani5545/seo-aeo-geo-kit --skill '*' -g -a claude-code -y` |

[docs/install.md](docs/install.md) compares the three, and covers updating and removing.

![Page 1 of the sample monthly report](docs/sample/report-page-1.png)

*Page 1 of the [sample report](docs/sample/report.pdf), built from made-up data by `tests/make_sample.py`.*

## What you get

Eight skills of the kit's own, which Claude Code loads on its own when a request matches:

| Skill | What it does |
|---|---|
| `client-onboarding` | Researches a client's website and public listings and writes their context files. Holds the client folder template |
| `seo-client-setup` | Checks your shared setup, connects a client's Search Console, GA4 and Bing, drafts the buyer questions, tracked keywords and competitor list, and runs the full analysis |
| `ai-visibility` | Asks every buyer question to the AI engines, stores each answer with its sources, and scores whether the brand is named, cited and recommended, with 95% intervals |
| `action-plan` | Turns an audit's plan into a live tracker and works through it: the right skill for each row, your approval, a live re-check, a work log |
| `search-monitoring` | A free weekly check (Google clicks, Google's AI features, tracked keywords, index status, crawler access), the monthly AI panel inside a spending cap, AI crawler hits from server logs, alerts, and a list of what's due across clients |
| `search-reporting` | Targets, the monthly client report and the quarterly business review, as a PDF with charts. Includes Google's own count of clicks and impressions from its AI features, and site speed for real visitors |
| `search-research` | Optional. Finds what to build next: keyword research from Search Console, the questions people ask, and the exact pages the AI engines cite, as one ranked list that says what to build for each line. Free, and made to be run every week |
| `site-migration` | Keeps search traffic through a redesign, a platform change or a domain move: a baseline of every URL worth protecting, a checked redirect map, every redirect tested on staging and at launch, and a watch on the weeks after |

Plus:
- `install.sh`, which installs the kit and the three open-source skill packs it builds on, at pinned versions: [claude-seo](https://github.com/AgriciDaniel/claude-seo) (the audit passes and Google tooling), [claude-blog](https://github.com/AgriciDaniel/claude-blog) (writing) and 16 skills from [marketingskills](https://github.com/coreyhaines31/marketingskills). Details in [THIRD_PARTY.md](THIRD_PARTY.md).
- A client folder template, config examples, [the playbook](docs/playbook.md), a test suite and evals.
- A plugin manifest, so the eight skills also install through Claude Code's plugin system or `npx skills add`.

What the kit measures, and where each number comes from:

| Question | Source | Cost |
|---|---|---|
| Do we rank, and for what? | Search Console: clicks, queries by position, tracked keywords | Free |
| Does Google's AI show us? | Search Console's own count of clicks and impressions in AI Overviews and AI Mode, for every search | Free |
| Do AI assistants name, cite and recommend us, and who instead? | The AI panel: tracked buyer questions asked to ChatGPT, Google AI Mode, Perplexity, Gemini and Google's AI Overviews, with 95% intervals | About $0.95 a run |
| Do AI answers send people? | GA4: visits from AI assistants and the pages they land on | Free |
| Can the engines fetch the site, and do they? | The weekly crawler check, and AI crawler hits from server logs | Free |
| Is the site fast for real visitors? | Core Web Vitals from Chrome's public data, in every report | Free |
| Did it turn into business? | GA4 key events and revenue from organic search and AI assistants; leads you enter | Free |
| Did the work get done? | The tracker and the work log | Free |

## How it works

![How the kit runs a search engagement: set up once, six steps for each new client, then a weekly loop of check, pick, build and verify, with monthly and quarterly work on top](docs/flow.png)

*The source is [docs/flow.excalidraw](docs/flow.excalidraw); open it at excalidraw.com to change it.*

There are three parts: what you do once, what you do once for each client, and the loop that repeats. Every step is a plain request to Claude; the skill that handles it loads by itself.

### Once, then once for each client

| # | Step | You say | You get |
|---|---|---|---|
| 0 | Set up (once, about an hour) | "check my SEO setup" | Your keys, the Google service account and the skill packs, each checked live |
| 1 | Onboard | "onboard https://client.com as a client" | A client folder, context files, an access-request email |
| 2 | Access | (you send the email) | The client grants Search Console, GA4, their CMS |
| 3 | Connect | "client.com sent access" | Each connection proved with real data |
| 4 | Baseline inputs | "draft buyer questions, keywords and competitors" | The questions and searches every later run is compared on |
| 5 | Full analysis | "run the full analysis for client.com" | Audit report, first AI panel, an action plan with owners |
| 6 | Targets | "set targets for client.com" | Measured baselines and agreed targets |

### The loop that repeats

This is where the results come from. One small, reviewable change at a time, each one approved by you, checked live and logged.

**Every week** (about three hours of a person's time):

| When | You say | What happens | Skill |
|---|---|---|---|
| Monday | "what's due?" | The weekly check has run (by itself, if you scheduled it). You read its alerts and the list of what each client needs next. An alert that is real becomes a row in the plan | `search-monitoring` |
| Monday | "what should we build this week?" | Three candidates with their evidence: one thing to build, one thing to fix, one action off the site. They come from the plan's next rows, or from research into what people search and what the AI engines cite | `action-plan`, `search-research` (optional) |
| During the week | "work on the action plan" | Each chosen row goes to the skill that does that kind of work. You see the diff or the draft before anything ships. Outreach stays a draft until you say send | `action-plan` and the skills it routes to |
| When it's live | "mark 4 done" | The row is marked done with its proof, checked live, sent for indexing and written to the work log. The page is then left alone for 28 days, so the next report can tell what the change did | `action-plan` |

**Every month:**

| What | You say | Cost |
|---|---|---|
| The AI panel runs again on the same questions, and says whether any change is real | (it runs inside the weekly job once a client is enabled) or "run the AI panel" | About $0.95 |
| Research is refreshed, so the list of what to build reflects the new answers | "refresh the research" (optional) | Free |
| The client report: results against targets, what was done, what is next, what you need from them | "the November report for client.com" | Free |
| Someone signed in reads the Search Console screens that have no API | (the due list raises it) | Free |

**Every quarter:** "re-audit client.com", then "the Q4 review for client.com": what was fixed, what is still open, what is new, and next quarter's targets.

**When the site itself changes** (a redesign, a new platform, a new domain): "we're relaunching the site", and `site-migration` keeps the traffic through it.

### What runs by itself, and what is optional

- **By itself:** nothing, until you ask. "Schedule the checks" installs one weekly job that runs the free check for every enabled client and the monthly panel inside each client's cap. Everything else is raised by "what's due?" and waits for you.
- **Optional:** research, the schedule, the monthly panel, the site-move skill. The kit doesn't force a way of working. The one fixed thing is that work goes through the plan (`tracker.csv`), because that is what makes the reports and the next audit true. A plan you write by hand works exactly like one the audit wrote.
- **Never automatic:** publishing, deploying, sending, and any change in an account.

[docs/workflow.md](docs/workflow.md) describes every step: what happens, what you approve, what is written, what it costs, plus a worked 90-day example. Some of what moves search results happens off the site and can't be done from a repo; that is in [docs/outside-the-repo.md](docs/outside-the-repo.md).

## Quick start

1. **Install**, as above.
2. **Set up once** (plan for about an hour, mostly creating accounts): fill in `~/.config/seo-aeo-geo-kit/agency.json`, add your keys, and create the Google service account. [docs/setup.md](docs/setup.md#one-time-setup) walks through each one.
3. **Restart Claude Code** and say "check my SEO setup". It checks everything live and lists what's left to do, in order. Fix whatever it lists under next steps.
4. **First client:** say "onboard https://client.com as a client". Send the access email it writes. When the client has granted access: "client.com sent access", then "run the full analysis for client.com".
5. **After the audit:** "set targets", "work on the action plan", "monitor this client", and in the first week of each month "the monthly report".

## What it costs

| Item | Cost |
|---|---|
| A Claude plan with Claude Code | From $20 a month; weekly client work fits the $100 plan better |
| DataForSEO, for the AI panel and Google results | Pay as you go, $50 minimum top-up. A first audit is about $1.50 to $2.50; a typical month after that is about $1.50 a client |
| Google Search Console, GA4, PageSpeed and Bing APIs | Free |
| Everything else (weekly checks, reports, the tracker) | Free |

Every paid step prints an estimate first and stops at a cap. [The full cost table](docs/setup.md#what-you-pay-for) has each step, measured.

## What you need, and the limits

- **macOS or Linux**, with `git`, [uv](https://docs.astral.sh/uv/getting-started/installation/), [Claude Code](https://code.claude.com/docs/en/setup) and Node.js. Both are tested on every change. On Windows, run everything inside WSL.
- **From each client:** Search Console access. GA4, Bing, their CMS and a Business Profile each unlock more.
- **Google and Bing only** for search data, **GA4** for visits (other analytics are entered by hand), and report labels in English.
- **AI answers are measured without an account or history, from one country.** Real users' answers differ, and every report says so.
- **Nothing is published or changed without a person.** Deploys, publishing, account settings and outreach are drafted and wait for approval.

[All requirements and limits](docs/setup.md#requirements-and-limits).

## What happens outside the kit

Some of the work that moves SEO, AEO and GEO can't live in a repo: earning links, collecting reviews, claiming listings, getting quoted by other sites, recording videos. [docs/outside-the-repo.md](docs/outside-the-repo.md) lists every such job, who does it, what the kit prepares for it, and which of SEO, AEO and GEO it helps, with the evidence. [docs/capabilities.md](docs/capabilities.md) maps every kind of search work to the skill that does it.

## Documentation

| Page | What is in it |
|---|---|
| [Install, update and remove](docs/install.md) | The three install routes, updating, removing |
| [Setup](docs/setup.md) | Requirements and limits, costs, the one-time setup (agency file, keys, Google service account, Bing), what is set up per client |
| [The workflow](docs/workflow.md) | The ten steps in detail, a worked 90-day example, what to say to Claude |
| [Reference](docs/reference.md) | Reading the numbers, every file and format, every command and flag, customizing |
| [Troubleshooting](docs/troubleshooting.md) | Known problems and fixes; what the kit does with keys and data |
| [The 90-day playbook](docs/playbook.md) | What to do with a client week by week, the skill stack ranked, setup questions answered |
| [Outside the repo](docs/outside-the-repo.md) | The off-site and account work the kit can't do for you, and what each piece helps |
| [How the research is done](skills/search-research/references/method.md) | Keyword, prompt and source research: where each finding comes from, which come first, and what to build for each |
| [Capabilities](docs/capabilities.md) | Every kind of SEO, AEO and GEO work, and the skill or person that does it |
| [References](docs/references.md) | Every repo, standard and primary source behind the kit; what was taken and what was refused |
| [Coverage](docs/coverage.md) | The kit checked against a public list of AEO and SEO tools |
| [Third-party packs](THIRD_PARTY.md) | What is installed from other repos, at which versions, and why |
| [Changelog](CHANGELOG.md), [Contributing](CONTRIBUTING.md), [Security](SECURITY.md), [Working on the kit](AGENTS.md) | For people who change or vet the kit |

## References and credits

The kit stands on other people's work. [docs/references.md](docs/references.md) lists every repo, standard and primary source it was built from or checked against: the three skill packs it installs, the Agent Skills specification and Claude Code's plugin docs it is packaged to, the twelve SEO, AEO and GEO skill repos reviewed (with what was taken from each and what was left out), the sources for every fact the scripts encode, and the practices the kit refuses with the evidence for refusing them.

## License

MIT for this repo. The third-party packs keep their own licenses; see [THIRD_PARTY.md](THIRD_PARTY.md).
