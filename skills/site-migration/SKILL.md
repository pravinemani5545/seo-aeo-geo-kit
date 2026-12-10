---
name: site-migration
description: Protects search traffic through a redesign, a platform or CMS change, a URL restructure or a domain move. Records every URL worth keeping with its Search Console clicks before the change, builds and checks the redirect map, tests each redirect live on staging and after launch (one permanent hop to a page that is indexable), and compares old and new URLs in Search Console in the weeks after. Use this whenever the user says they are redesigning or relaunching a site, moving to Shopify, Webflow, WordPress or another platform, changing domain, changing URL structure, merging sites, moving a blog or switching to HTTPS, or asks for a redirect map, to check redirects, for a migration checklist, or why traffic dropped after a relaunch. Also use it before any plan row that changes many URLs at once. Not for one redirect or one broken link (use action-plan), a routine audit (use seo-client-setup) or the weekly watch (use search-monitoring).
license: MIT
compatibility: Built for Claude Code on macOS or Linux (Windows through WSL). Runs its script with uv and needs network access. Search Console access through the kit's Google service account adds click data; without it the script works from the sitemap and lists you give it.
metadata:
  version: "1.1.1"
  source: https://github.com/pravinemani5545/seo-aeo-geo-kit
---

# Site migration

A move is the one piece of search work that can lose years of traffic in a day. It nearly always goes wrong in one of four ways: URLs change with no redirect, redirects point at the wrong page or at the homepage, a staging block (`noindex`, robots.txt) ships to the live site, or nobody looks for a month. This skill closes each one with a file and a check.

Run the script as `uv run --quiet "${CLAUDE_SKILL_DIR}/scripts/migration.py" <command>`. `${CLAUDE_SKILL_DIR}` is this skill's folder. If it appears here as that literal text rather than a path, use the base directory the skill was loaded from.

```bash
migration.py baseline  <folder>                      # before anything changes: every URL worth protecting
migration.py map-check <folder>                      # the redirect map, checked without a request
migration.py check     <folder> --host staging.site  # every redirect tested on staging
migration.py check     <folder>                      # the same on the live site, on launch day
migration.py watch     <folder> --launched 2027-01-12
```

Everything is free and read-only. Files go in `<folder>/migration/`. `map-check` works on the two files alone, with no network, no account and no packages to fetch, so it runs anywhere. The other three request pages or read Search Console; `migration.py` starts a companion script (`migration_net.py`) for them, and you never call that one yourself.

## Which kind of move

| The change | What moves | What it needs |
|---|---|---|
| Redesign or new platform, same URLs | Nothing | Every row `same`. The check proves each page still answers 200, is indexable and names itself as canonical |
| New URL structure, new platform with its own paths, pages merged or dropped | Paths | The full map |
| New domain or subdomain | Everything | The full map, plus a Change of Address in Search Console, which only the owner can file |
| HTTP to HTTPS, or www to bare | The origin | One site-wide rule; the check confirms it is one permanent hop |

## The steps

### 1. Baseline, before anything changes

`baseline` reads the pages Search Console has shown in the last 16 months with their clicks, the sitemap, and any list you add with `--urls` (a crawl or a CMS export). It requests each page and records what it returned. It writes `baseline.csv` and starts `redirects.csv` with one row per URL, most clicks first.

Run it as early as you can. Clicks stay in Search Console for 16 months, but what each old page returned can't be recovered after launch. Running it again later adds new URLs and refreshes the clicks, and keeps each page's first reading (`--refresh` takes them all again, which only makes sense while the old site is still live).

Ask whoever can sign in to Search Console for the Links report's "Top linked pages" export and add it with `--urls`: a page with links and no clicks still needs its redirect. Keep the "Top linking sites" list too, for step 6.

### 2. The map

`redirects.csv` has three columns: `old_url`, `new_url`, `note`. For each old URL, `new_url` is one of:

- a full URL: where it goes, the nearest equivalent page
- `same`: the URL doesn't change
- `gone`: removed on purpose, and it will return 404 or 410

Fill it with the developer and the client; it is their site and their decision. Draft the obvious rows yourself (a pattern such as `/blog/x` to `/articles/x`) and ask about the rest. Then run `map-check` until it says the map is ready. It finds URLs with clicks and no decision, chains (A to B where B is itself redirected), loops, duplicates, and ten or more pages sent to the homepage. Google: "Don't redirect many old URLs to one irrelevant single URL destination, such as the home page of the new site. This can confuse users and might be treated as a soft 404 error."

### 3. What each new page must carry over

Check a sample by hand, and the top twenty pages by clicks one by one:

- title, meta description, headings and the body text (a redesign that cuts the copy cuts the rankings)
- a canonical that names the new URL
- structured data, and hreflang where the site has languages
- internal links that go straight to the new URLs, not through redirects
- images with their alt text
- the analytics and Tag Manager tags, and the key events firing

### 4. Test on staging

`check --host staging.example.com` requests every URL in the map on the staging host. Each row gets a result:

| Result | Means |
|---|---|
| `ok` | One permanent hop to the mapped page, which returns 200, is indexable, names itself as canonical and isn't blocked by robots.txt |
| `not-redirected`, `broken` | The old URL still answers itself, or returns an error |
| `temporary` | A 302, 303 or 307. Use 301 or 308 |
| `wrong-target` | It ends somewhere other than the mapped URL |
| `chain` | More than one hop. It works; point it straight at the end |
| `client-side-redirect` | A meta refresh. Use a server-side redirect |
| `target-broken`, `target-noindex`, `target-canonical`, `target-blocked` | The redirect is right and the page it lands on has a problem |
| `moved`, `still-there`, `redirects` | A row marked `same` or `gone` doesn't behave that way |

On staging, `target-noindex` and `target-blocked` are expected, because a staging site should be hidden. Write down exactly what hides it, so it can be removed at launch. If the redirects exist only on the live server, skip to step 5 and test the moment it launches.

### 5. Launch day

| Who | Does |
|---|---|
| The developer | Turns on the redirects (server-side, 301 or 308), removes the staging `noindex` and robots.txt block, publishes the new sitemap |
| You | `check <folder>` at once, on the live site. It exits with an error while anything fails. Fix failures the same day, most clicks first |
| Someone signed in to Search Console | Submits the new sitemap. Files a Change of Address if the domain changed (both properties must be verified). Requests indexing for the top pages |
| You | IndexNow for the new URLs (`seo-bing`), and a work log entry so reports mark the date: `tracker.py log - "Site move launched" --type technical` (action-plan) |

### 6. The weeks after

`watch <folder> --launched YYYY-MM-DD` compares the same number of days before and after, for the whole site and for each mapped URL, lists the pages that kept under half their clicks, and inspects the top new URLs' index status. Add `--new-domain` when the domain changed (connect the new domain first). Run it weekly for eight weeks; search-monitoring's weekly check keeps running beside it.

What to tell the client before launch, in Google's words: "Expect temporary fluctuation in site ranking during the move", and "a small to medium-sized website can take a few weeks for most pages to move, and larger sites take longer".

Then, for the long run:
- Keep the redirects. Google: "Keep the redirects for as long as possible, generally at least 1 year."
- After a domain change, the owner keeps paying for the old domain.
- Ask the biggest linking sites to update their links, and update the URL on every listing and profile. Those are outreach rows for action-plan.

### If the move already happened

Run `baseline` now. Search Console still holds the old URLs and their clicks. Build the map from it, and `check` will show which old URLs return errors or land in the wrong place. Fixing those redirects is the recovery; the sooner the better, since Google drops a URL that keeps returning 404.

## Rules

- This skill reads and tests. Redirects, robots.txt and Search Console settings are changed by the developer or the owner, through action-plan, with approval.
- The map is the client's decision. Never mark a page `gone` on your own.
- Never promise the traffic comes back to the same level. A move done well usually recovers; a changed design, changed copy or a new domain can settle higher or lower.
- Don't stack a move on other big changes when it can be avoided. Google: "Split your move into smaller steps, if that makes sense for your site."
- robots.txt rules with wildcards aren't interpreted by the check: read the file yourself if it uses them.

Google's guides: [site moves with URL changes](https://developers.google.com/search/docs/crawling-indexing/site-move-with-url-changes), [redirects](https://developers.google.com/search/docs/crawling-indexing/301-redirects), [the Change of Address tool](https://support.google.com/webmasters/answer/9370220).
