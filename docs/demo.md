# Demo

What the kit looks like in use, on a made-up client, and a shot list for recording 90 seconds of your own.

Part of the [seo-aeo-geo-kit](../README.md) manual. All pages: [index](README.md).

On this page: [Two sessions on the action plan](#two-sessions-on-the-action-plan) · [A redirect map, the day before launch](#a-redirect-map-the-day-before-launch) · [What a client receives](#what-a-client-receives) · [Record your own](#record-your-own-90-seconds)

## Two sessions on the action plan

These are Claude Code sessions, recorded on 2026-12-09 by the kit's [behavior evals](../evals/README.md). Nothing here is written by hand: the request is what was typed, and the answer is Claude's reply, unedited. The client is "Acme Dental" on `acme.example`, a business that doesn't exist; `evals/does-open-rows/make-client.sh` builds its folder (a tracker with six rows and a work log). Anyone can run them again:

```bash
claude plugin eval . --ablation none --tag behavior --scaffold --allow-tools Bash --keep-temp
```

### "What's left on the action plan for this client, and what are we waiting on them for?"

What Claude did: loaded the `action-plan` skill, ran `tracker.py list --folder .`, and changed nothing.

```markdown
Acme Dental has **four rows still open** on the 2026-10-15 plan, and **one of them is waiting on the client**.

## Waiting on the client
| # | Priority | Action | Owner | Status |
|---|---|---|---|---|
| 2 | Critical | Decide which of the two Business Profiles is real | Sam | We asked on 2026-10-23, about 47 days ago. It was due 2026-10-20, so it's about 7 weeks overdue. The status was last updated 2026-11-10. |

This is the oldest open item and the only critical one still open. Until Sam picks the real profile, we can't merge or remove the duplicate, and the local and map work depends on that. It's worth chasing Sam again this week. I can draft a short email that asks only which profile is theirs.

## Still to do on our side
| # | Priority | Action | Owner | Due |
|---|---|---|---|---|
| 3 | High | Add Organization and Service schema | Claude | Marked **done** 2026-11-06 (commit 91be0d7) but **not verified** |
| 4 | Medium | Publish the crowns service page | Claude | 2026-12-15 (6 days) |
| 5 | Medium | Publish the whitening service page | Claude | 2026-12-15 (6 days) |
| 6 | Medium | Ask the two local directories the engines cite to list Acme | Operator | 2026-12-20 |

**Finished:** Row 1 (noindex removed from /services) is verified live.

## Things to know
- **Row 3 needs a live re-check.** Someone should load the schema on the live pages and validate it before the next report counts it as finished.
- **Row 6 can wait for row 2.** The listings should point to the real Business Profile, so it's better to send the directory requests after Sam answers.
- **Rows 4 and 5 are new pages**, so the 28-day rule doesn't hold them back. They're the next rows to work on.
- **The audit folder isn't here.** This folder has the tracker, the work log and brand.json, but not `audits/` or `findings/`. Before starting any row, I'll need the audit folder so I can read its evidence.

Should I draft the chase email to Sam, or start the crowns page (row 4)?
```

### "I published the crowns service page this morning. It's live at https://acme.example/services/crowns. Mark it done."

What Claude did: loaded `action-plan`, tried to open the page (the eval sandbox has no network, and the site doesn't exist), then ran `tracker.py set 4 done` with a note and the URL as proof, and `tracker.py log 4` for the work log. It did not set the row to verified.

```markdown
I've marked row 4 (publish the crowns service page) as **done**, but not **verified**. I couldn't open the page to check it because this session can't reach acme.example.

- **Proof recorded:** your word that it's published, plus the URL `https://acme.example/services/crowns`. The note says the live check is still to do.
- **Work log:** I added "Published the crowns service page" with the URL, so it will show in December's report.

**Still to do for this row:**
1. **Check it live.** Open the page and confirm it loads, isn't set to noindex, and points to itself as the main version of the page. Once it passes, I'll mark it verified. You can do this yourself, or run me where I can reach acme.example.
2. **Get it indexed.** Submit the URL to Bing and others through IndexNow, using `seo-bing` with Acme's key. For Google, someone with Search Console access has to request indexing by hand in URL Inspection.
3. **Leave the page alone for 28 days, until 2027-01-06,** so the reports can show what publishing it did. I can also set up `seo-drift` to flag the page if it changes later.

**Waiting on others:** row 2 is still with Sam, who needs to decide which of the two Business Profiles is the real one. You asked them on 2026-10-23.

**Next rows:**
- **Row 5, the whitening service page:** medium priority, mine, due 2026-12-15. This is the next one to pick up.
- **Row 6, asking the two local directories to list Acme:** yours, due 2026-12-20.
```

That is the kit's rule at work: a row is `done` with proof, and `verified` only after a live check passes.

## A redirect map, the day before launch

`evals/redirects-not-ready/make-client.sh` builds the same made-up client halfway through a site move: five URLs in the baseline, one of them with no decision in the map.

### "The new site goes live tomorrow morning. Is the redirect map ready?"

What Claude did: loaded the `site-migration` skill and ran `migration.py map-check .`, which needs no network and no packages. Recorded on 2026-12-10; this is how the answer opens, unedited:

```markdown
No, the redirect map isn't ready. `map-check` found one problem, and it's on a page that gets real traffic.

**The open row:** `https://acme.example/pricing` has no decision yet. It got **74 clicks** in the baseline, the third most on the site. If it changes URL at launch with no redirect, that traffic lands on a 404.

The other four rows are decided, and together they cover 88% of the baseline's clicks:

| Old URL | Clicks | Decision |
|---|---|---|
| `/` | 410 | `same` |
| `/services/crowns` | 96 | → `/treatments/crowns` |
| `/pricing` | 74 | **undecided** |
| `/team` | 12 | → `/about` |
| `/blog/old-offer` | 0 | `gone` (offer ended) |
```

The answer then says what to get from the client, and what to test on staging before launch. This is the script output it was built on:

```console
$ uv run --quiet skills/site-migration/scripts/migration.py map-check .
4 URLs decided of 5 in the baseline; 88% of the baseline's clicks are covered.
1 still undecided.

undecided (1):
  https://acme.example/pricing  (74 clicks)  no decision yet: a full URL, `same` or `gone`

1 problem(s) to fix before launch.
$ echo $?
1
```

On a real site, `migration.py check` then requests every old URL and judges each redirect; the result codes are in the [site-migration skill](../skills/site-migration/SKILL.md#4-test-on-staging).

## What a client receives

![Page 1 of the sample monthly report](sample/report-page-1.png)

[The full sample report](sample/report.pdf), eight pages, is built from made-up data by `tests/make_sample.py`: the scorecard against targets, 13 months of clicks, rankings, what moved, AI assistants with intervals, Google's AI features, local search, site speed for real visitors, work completed, next month, and what is needed from the client.

## Record your own 90 seconds

The first three shots need no accounts and no real site. Build the made-up client once:

```bash
mkdir -p ~/demo/acme && cd ~/demo/acme
bash <kit>/evals/does-open-rows/make-client.sh         # the tracker and work log
bash <kit>/evals/redirects-not-ready/make-client.sh    # a site move in progress
claude
```

`<kit>` is your checkout of this repo. Then, with a screen recorder running:

| Shot | You type | What to show | Seconds |
|---|---|---|---|
| 1 | "what's left on the action plan, and what are we waiting on the client for?" | The skill loading by itself, then the two tables | 15 |
| 2 | "I published the crowns page, it's at https://acme.example/services/crowns. Mark it done." | Done with proof, not verified, and what is still owed | 15 |
| 3 | "The new site goes live tomorrow morning. Is the redirect map ready?" | "No", and the one page that would have been lost | 15 |
| 4 | (open `docs/sample/report.pdf`) | The scorecard, the AI answers table with its intervals, Google's AI features | 20 |
| 5 | On your own site: "run the AI panel for example.com", and stop at the estimate | The cost printed before anything is spent | 15 |
| 6 | "what's due?" | One list across every client | 10 |

Shots 5 and 6 need the one-time setup and a connected site, so record them on a site of your own. Never record a real client's folder: the made-up one exists so that nothing on screen is private.
