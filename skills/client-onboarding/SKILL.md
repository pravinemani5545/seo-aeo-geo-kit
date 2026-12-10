---
name: client-onboarding
description: Sets up a client's context files for SEO, AEO and GEO work. Creates the client's folder from the template if needed, asks the user only for what it can't find (the website is the one required input), researches the website and public listings, and writes the client's CLAUDE.md and .agents/product-marketing.md with sources and a list of open questions for the client. Use this whenever the user is onboarding or signing a new client, hands over a company's website to set it up as a client, or asks to fill out, draft, refresh or update a client's CLAUDE.md or product-marketing file, even if they don't name the files. Not for the user's own products or codebases (use product-marketing), and not for connecting Search Console, GA4 or Bing (use seo-client-setup).
license: MIT
compatibility: Built for Claude Code on macOS or Linux (Windows through WSL). Runs its script with uv and needs network access. Reads sites that render with JavaScript through agent-browser when it is installed. Uses the product-marketing skill from marketingskills.
metadata:
  version: "1.1.1"
  source: https://github.com/pravinemani5545/seo-aeo-geo-kit
---

# Client onboarding

One pass that turns a client's website, plus whatever the user already knows, into the two files every later session relies on:

- **`CLAUDE.md`**: how we work with this client. Claude Code loads it automatically when a session starts in the client folder, so keep it short, factual and operational.
- **`.agents/product-marketing.md`**: product, buyers, positioning, competitors, voice and proof. Every marketing skill (copywriting, competitors, ai-seo, ads, emails and others) reads it before doing anything, so it has to follow the product-marketing skill's structure exactly.

"We" in these files is the user's agency; the client is the company being onboarded.

## Paths

- Agency settings: `~/.config/seo-aeo-geo-kit/agency.json` (no secrets). `client_roots` lists where client folders live, the first being the default for new clients; `teardowns_root` holds earlier competitor and site research; `access_email` is the login clients add to their tools.
- Clients root: the `client_roots` entries. A root can hold folders that already have their own CLAUDE.md (a team's client or ad-creative rules): the client context goes in as a `## Client context` section and the template files are added next to theirs, never over them.
- Template: `assets/client-template/` in this skill (its `CLAUDE.md` defines the section order). `scripts/new_client.py` copies it and fills in the access email, the service account email and today's date.
- Shared setup facts (keys, logins, the service account, Bing): `~/.config/seo-aeo-geo-kit/setup-facts.md`. If it doesn't exist yet, the seo-client-setup skill's `setup_check.py --init` creates it from the example.
- Structure and versioning for product-marketing.md: Step 3 and Step 4 of the `product-marketing` skill (from marketingskills; normally `~/.claude/skills/product-marketing/SKILL.md`). Read them each run rather than working from memory: that skill owns the format, and the other marketing skills misread a file that drifts from it.
- Service account email for the Access section: `new_client.py` fills it in. To see it again, run the seo-client-setup skill's `setup_check.py`, which prints it as "Google service account". Never open the key file or `~/.config/claude-seo/` yourself: the key file holds a private key.

## Step 1: Find the folder and what's already known

1. Work out the client name and a slug (lowercase with hyphens: `acme`, `kr-real-estate`).
2. If no folder for the slug exists under any client root, create it from the template:
   `uv run --quiet "${CLAUDE_SKILL_DIR}/scripts/new_client.py" <slug> [--root <client root>]`
   `${CLAUDE_SKILL_DIR}` is this skill's folder. If it appears here as that literal text rather than a path, use the base directory the skill was loaded from.
   It refuses to touch an existing folder and creates `.env` with chmod 600. If it says a value wasn't filled, fix agency.json or the claude-seo config, then edit the placeholder in the files.
3. If it exists, read what's there before asking anything:
   - `CLAUDE.md` and `.agents/product-marketing.md`. A file that still holds only template labels and placeholders counts as empty. A file with real content gets updated, not replaced (Step 5).
   - Some client folders are build projects with their own developer `CLAUDE.md` (a Next.js or Astro repo, for example). Never overwrite those instructions: add the client context as a `## Client context` section at the end and leave everything else untouched.
   - Earlier research: `<teardowns_root>/<domain>/` (on-site and off-site audit data), the folder's `audits/`, and anything in the current conversation. Facts found there don't need to be asked for or fetched again.

## Step 2: Ask once for what's missing

The website is the only input you can't work without; everything else can be researched or left as an open question. So ask in a single message, not a drip of questions, because the user is usually between client calls. List only the items you don't already have, and say any can be skipped:

1. Website (required), and the company name if it isn't obvious from the site
2. What we're doing for them, and what counts as a win (demos, sales, sign-ups), with any 90-day targets
3. The buyer they most want more of
4. Markets and languages
5. Competitors they already worry about
6. Pricing: public, or private but known to us
7. Brand or copy rules, and compliance limits (health, finance, legal or other regulated claims)
8. Who approves content and how fast; who ships website changes (in-house or an outside developer)
9. Anything from calls or documents: decks, brand guides, call notes, private numbers or case studies (paths or links)

If you don't have the website, stop and wait for it. If the user says to just research it, go ahead with the website alone.

## Step 3: Research

Go deep on the pages that define positioning instead of crawling everything; around 15 to 25 fetches is usually enough. Fetch with curl or whatever fetch tool you have. If a page comes back nearly empty because the site renders with JavaScript, open it in a real browser (agent-browser in its own named session, closed when done).

On the site:
- `robots.txt` and the sitemap: page types and counts, and which pages to read
- Homepage, about or story, product, features or solutions, pricing, customers or case studies, FAQ, contact, careers (team size), and legal pages (registered name, address)
- Testimonials and case-study numbers, copied exactly, with the page they're on
- The stack, from response headers and page source: platform (Webflow, WordPress, Shopify, Next.js, Framer, Wix, Squarespace), CDN (Cloudflare), analytics and tag manager, forms, booking, chat, other subdomains. This decides who can make which fix later, so it's worth getting right.
- AI crawler access, layer by layer, because each fix goes to whoever controls the layer that blocks:
  - Name servers (`dig +short NS <domain>`): Cloudflare's end in `ns.cloudflare.com`, GoDaddy's in `domaincontrol.com`.
  - Who answers (`curl -sI https://<domain>/`): `server: cloudflare` plus a `cf-ray` header means a Cloudflare proxy. Webflow and Shopify run on Cloudflare internally, so read it together with the name servers. Cloudflare name servers with another server name (`server: Vercel`, for example) mean Cloudflare only runs DNS, and its bot settings don't apply.
  - The live `/robots.txt`: lines between `# BEGIN Cloudflare Managed content` and `# END Cloudflare Managed Content` come from Cloudflare; the rest comes from the site or platform.
  - The homepage requested as GPTBot, OAI-SearchBot, ClaudeBot, Claude-SearchBot, PerplexityBot and Googlebot (`curl -s -o /dev/null -D - -L -A '<agent>' https://<domain>/`): `-L` follows redirects, so a bare domain that sends everyone to `www` doesn't read as a block. Note the last status and `server` header for each. A 403 from `server: cloudflare` is Cloudflare; any other server means the host or the site's code answered. Real crawlers come from their companies' own IP addresses, so this is a strong hint, not proof.
  Record who controls each layer under Website and stack. Ask for Cloudflare access only when Cloudflare proxies the site; otherwise the crawler settings live with the host or platform.

Off the site (web search, then open the pages you take facts from):
- Review profiles (G2, Capterra, Trustpilot, Google, app stores): rating, count, and verbatim customer phrases
- LinkedIn, Crunchbase and press: founding year, size, funding, headquarters
- Competitors: who shows up for the category's main searches and in "best X" roundups, plus any comparison pages on the client's own site
- Reddit and forums: how buyers describe the problem in their own words

If subagents are available and the site is large (more than about 200 URLs in its sitemap), run on-site and off-site research as two parallel agents; otherwise do it inline. Listings, review sites and forums often refuse automated requests: note what could not be opened instead of guessing what it says. Keep working notes (quotes with URLs, stack signals, page list) in `audits/<YYYY-MM-DD>-context/notes.md` in the client folder so every fact can be checked later.

## Step 4: Write the two files

These rules matter because both files feed every later piece of work, much of it published:

- **Facts only.** Every number, customer name, quote and claim comes from a source you opened or from the user. Anything reasoned rather than read is marked "(inferred)". Wrong context is worse than missing context, because downstream skills will repeat it in public copy.
- **Verbatim means verbatim.** Customer language and testimonials are real quotes with who said them and where. If you found none, leave a note to collect them on sales calls rather than writing plausible-sounding ones.
- **Unknowns become open questions.** Write "Unknown (see Open questions)" in the field and add a question to the Open questions list. That list doubles as the agenda for the next client call.
- **No secrets.** Tokens and passwords belong in the client's `.env` only; these two files may be shared.
- Dates in ISO form (YYYY-MM-DD).

**`CLAUDE.md`**: fill in the file `new_client.py` created, keeping its section order (Business, Website and stack, Rules, House rules, People, Access, Working files, Open questions, Log). Leave the House rules section exactly as it is. Keep what you add short, about 40 lines; positioning detail belongs in product-marketing.md, so point there instead of repeating it. Put the service account email in Access. Add a Log line: `<date>: context drafted from website research and intake (client-onboarding).`

**`.agents/product-marketing.md`**: use the structure from Step 3 of the product-marketing skill exactly (its headings, fields, Document version, Last updated and the Changelog). The structure is that skill's; the wording is yours, in plain sentences with no em dashes. Also:
- Include Personas only if they sell to businesses, and Paid Ads only if they run ads (ad pixels on the site, or the user says so).
- Build Brand Voice from the client's own copy, using real lines from their site as the examples.
- Add two sections the template doesn't have, just before Learnings: `## Open questions` and `## Sources` (each page, listing or document used, with the date read).
- For a new file: `Document version: v1` and one changelog entry in the product-marketing skill's own format (its Step 4), reading "Initial context drafted from website research and client intake."

## Step 5: Updating a client that already has files

Keep what's there, fill the empty fields, and change existing content only when a newer source contradicts it (say which source). If an existing `CLAUDE.md` follows an older version of the template, move its content into the current sections. For product-marketing.md, follow Step 4 of the product-marketing skill: bump the version and add a changelog line at the top naming the sections changed and why. Add a Log line to `CLAUDE.md`.

## Step 6: Finish the access email

`access-request-email.md` is a template until you finish it. Now that the stack is known:

- Put the main contact's first name in the greeting, or "Hi there" if nobody has been named.
- Item 4, the website: keep the one line that fits. Webflow: a site invite. WordPress: an Editor account. Shopify: collaborator access. A coded site (Next.js, Astro and the like): read access to its repository, or the name of whoever deploys changes.
- Delete the Cloudflare item unless Cloudflare proxies the site, and the Business Profile item unless they serve customers at a place or in an area. Renumber.
- The signature comes from `sender_name` and `agency_name` in agency.json. If either came out empty, say so in the hand-off so the user fills it in once.

The email is a draft for the user to send; never send it yourself.

## Step 7: Hand off

Reply briefly:
- Where the two files are
- What came from the site, from the user and from third parties (a line each)
- The open questions, most important first; these are for the client
- Next steps: send `access-request-email.md`. Once the client grants access, run the seo-client-setup skill: its connect step proves and records Search Console, GA4 and Bing access, and its baseline-inputs step drafts `prompts.csv`, `keywords.csv`, `competitors.txt` and `brand.json` from real search data. Then the full analysis (seo-client-setup, `references/full-analysis.md`), which re-checks the setup before auditing.

Ask what needs correcting. Later positioning changes can go through the product-marketing skill, which edits the same file.
