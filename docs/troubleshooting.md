# Troubleshooting

Problems seen in real use, with their causes and fixes, and what the kit does with keys and data.

Part of the [seo-aeo-geo-kit](../README.md) manual. All pages: [index](README.md).

On this page: [Troubleshooting](#troubleshooting) · [Security and privacy](#security-and-privacy)

## Troubleshooting

| Problem | Cause and fix |
|---|---|
| On Windows the installer stops with "needs macOS or Linux" | Use WSL: `wsl --install` in PowerShell, then install git, uv, Node.js and Claude Code inside Ubuntu and run `./install.sh` there. The skill packs' installers need a POSIX system |
| Claude doesn't use the skills | Restart Claude Code after installing. Check `ls ~/.claude/skills` shows the seven kit skills, or `/plugin` lists `seo-aeo-geo-kit` as enabled |
| Every kit skill appears twice | The kit is installed by two routes. Keep one: `/plugin uninstall seo-aeo-geo-kit@seo-aeo-geo-kit`, or delete the seven folders from `~/.claude/skills` |
| `Missing skills: ...` in the setup check | The third-party packs aren't installed: `./install.sh --third-party-only` from a clone of this repo |
| Google's AI features show 0 impressions | Search Console has this data from 2026-05-18. If the site ranks and still shows none, the owner should check that the property is included in Search generative AI features (Search Console settings) and that pages allow snippets |
| `Agency file: NO ... still has the example values` | Edit `~/.config/seo-aeo-geo-kit/agency.json` |
| `DATAFORSEO_USERNAME / DATAFORSEO_PASSWORD are not set` | Add them to `~/.env` or export them. They are the API login and password from DataForSEO's API Access page |
| `Google service account key file missing` | Do [step 3 of the one-time setup](setup.md#3-google-cloud-one-api-key-and-one-service-account) |
| "the service account can't see any Search Console property" | The client hasn't added the service account's email yet, or added it to a different property. Prefer a Domain property (`sc-domain:client.com`) |
| GA4: "has not been used in project" or "disabled" | Enable the Google Analytics Data API (and the Admin API) in your Cloud project |
| Bing: "not in the Bing account that owns the API key" | Import the site into your Bing login from Search Console |
| `40101 Internal SE Server Error` on Google results | A transient DataForSEO error, not charged. The panel retries five times; run it again and it asks only what failed |
| "No Chrome or Chromium found" when rendering | Install Chrome, or set `CHROME_PATH`, or open `report.html` and print to PDF |
| `N <!-- WRITE --> marker(s) left in report.md` | The narrative isn't finished. Ask Claude to complete the report, or use `--draft` to preview |
| The scorecard says "(partial)" or "not comparable" | GA4 started recording partway through that period. The numbers settle after a full month; reset the baseline then |
| "No baseline" in the status column | The target has no baseline or due date: `targets.py set <folder> <metric> --baseline N --due YYYY-MM-DD` |
| The scheduled check didn't run | `monitor.py schedule status`, then read `~/Library/Logs/seo-aeo-geo-kit/monitor.log`. Keys must be in `~/.env`; a scheduled job doesn't see your shell's environment. If the log says the skill is no longer installed, reinstall the kit or run `schedule remove` |
| "AI panel skipped: estimate ... is over this client's cap" | Raise it: `monitor.py enable <folder> --panel-max 3` |
| Tracked keyword shows "not shown" | Search Console has no impressions for that exact query in the period. Write the keyword the way Search Console shows it |
| Uninstalling claude-seo removed `seo-client-setup` | Its uninstaller deletes every `seo-*` skill. Rerun `./install.sh --skip-third-party` |

More, from client work: Google hides most result domains in DataForSEO's data, so the kit reads the site from the breadcrumb or the site's name; "Create account" in GA4 or Tag Manager means that login has no access at all; a `GTM-` ID isn't always an editable Tag Manager container; Bing site roles collect stray users from old agencies.

## Security and privacy

- **Keys** are read inside scripts, from your environment or `~/.env`, and every script redacts key values from what it prints. Never paste a key into a chat: session transcripts keep it on disk. Rotate any key that was ever pasted or printed.
- **Client tokens** (CMS, Cloudflare, IndexNow) live in each client folder's own `.env`, so clients stay separate.
- **The service account** can read only what each client shares with it, and the kit only requests read-only access.
- **What leaves your machine:** the buyer questions and search queries go to DataForSEO (and through it to the AI engines); read requests go to Google's and Bing's APIs; public pages are fetched from the client's site. Client reports, audits and answers stay in the client's folder on your disk.
- **Nothing is changed in any account.** Adding users, enabling APIs, CDN settings and Business Profile edits are listed for their owner.
- **Don't commit client folders to a public repo.** The template's `.gitignore` covers `.env`; the rest is client data.
- **Found a problem?** [Open an issue](https://github.com/pravinemani5545/seo-aeo-geo-kit/issues) ([what to include](../CONTRIBUTING.md)). For anything that could expose a key or client data, report it privately as [SECURITY.md](../SECURITY.md) describes. The kit sends no telemetry.
