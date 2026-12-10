# Setup facts: where everything lives

This is the example behind `~/.config/seo-aeo-geo-kit/setup-facts.md`, which `install.sh` and `setup_check.py --init` create from it. Fill in the `<...>` parts of your copy as you set things up. Your copy lives outside the kit, so it is never published and no update replaces it. It holds static facts about your shared SEO/AEO/GEO setup. For current status (what works, which sites are connected) always run `setup_check.py`; it reads everything live. Update this file when a login, key or path changes.

## Shared tools (set up once, used for every client)

| Tool | Where it lives | Owned by / notes |
|---|---|---|
| Agency file | `~/.config/seo-aeo-geo-kit/agency.json`: `agency_name`, `sender_name`, `access_email`, `bing_login`, `our_accounts`, `client_roots`, `teardowns_root`, `playbook_url`, `brand_color`, `logo_path`, `report_paper` | No secrets. The scripts read it for who "we" are, where client folders live and how reports look |
| Monitoring registry | `~/.config/seo-aeo-geo-kit/monitoring.json` | Which clients the weekly check and monthly panel run for, with each client's spending cap |
| Keys | The environment, else `~/.env` (chmod 600) | A key set in both places is read from the environment |
| DataForSEO | `~/.env`: `DATAFORSEO_USERNAME`, `DATAFORSEO_PASSWORD`. Optional connector `dataforseo` (user scope) that reads `~/.env` when it starts | Pay as you go. Balance: free endpoint `appendix/user_data` |
| Google service account | `<name>@<project-id>.iam.gserviceaccount.com`; key file `~/.config/claude-seo/<file>.json` (holds a private key: read only `client_email` and `project_id`) | Google Cloud project `<project-id>`, owned by `<your Google login>`. Turn on the Search Console API, the Google Analytics Data API and (optional, lets GA4 property IDs be found automatically) the Google Analytics Admin API |
| claude-seo config | `~/.config/claude-seo/google-api.json`: `api_key`, `service_account_path`, `default_property`, and the `sites` map `{"domain": {"gsc_property": "sc-domain:…", "ga4_property_id": "properties/…"}}` | Read by the seo-google scripts. `connect_site.py --write` backs it up once per day before writing |
| Bing Webmaster Tools | `~/.env`: `BING_WEBMASTER_API_KEY` | The key belongs to the `<access email>` Bing login and reads every site in that login. Add a client site there: Add site, Import from Google Search Console; or the site's owner adds `<access email>` under User management |
| Moz (optional) | `~/.env`: `MOZ_API_KEY` (base64 id:secret, v2 Basic auth) | Free tier is small; each call uses rows |
| Pixabay (optional) | `~/.env`: `PIXABAY_API_KEY` | Blog images |
| Gemini (optional) | `~/.env`: `GEMINI_API_KEY` | Blog images and AI features |

## Accounts we use with clients
- **Access email** for client tools (Search Console, GA4, Tag Manager, Cloudflare, Business Profile): `<access email>`.
- **Service account** for Search Console (Full) and GA4 (Viewer): `<service account email>`.
- Our own logins: the `our_accounts` list in agency.json. Anything else that has access to a client's tools is either the client's own staff or a stray user to review.

## Folders
- Client template: `assets/client-template/` in the client-onboarding skill; its `new_client.py <slug>` copies and fills it.
- Clients: `<client root>/<slug>/` for each `client_roots` entry in agency.json. Some folders may already have their own CLAUDE.md: add files, never replace theirs.
- Own sites: the repo; context files go in `.agents/`.

## Costs
- DataForSEO SERP (live, advanced): about $0.002 per search, $0.004 with the AI Overview loaded. Backlinks summary: about $0.024. A full first audit: about $1.50 to $2.50 (measured $1.35 in December 2026).
- AI panel, per answer: ChatGPT $0.0024, AI Mode $0.004, Perplexity $0.006, Gemini $0.031, Google results with AI Overview $0.004, Claude (opt-in) $0.0125. 20 questions on the five default engines: about $0.95.
- DataForSEO's list endpoints (locations, languages, models) are free.
- claude-seo's shared budget tool `dataforseo_costs.py` (`check`, `log`, `summary`; in claude-seo's `seo/scripts/` folder, normally `~/.claude/skills/seo/scripts/`) approves anything under $0.50 by default and asks above it.

## Gotchas found the hard way
- **Google wraps result links.** DataForSEO SERP results often show `google.com` instead of the real domain. Organic results keep the real site in `breadcrumb`; AI Overview references only carry the site's name. Keep the titles and map-pack names, then confirm domains with `verify_domains.py`.
- **DataForSEO's Google results fail now and then with `40101 Internal SE Server Error`**, at no charge. The panel retries five times, and a rerun picks up whatever still failed.
- **"Create account" in GA4 or Tag Manager** means that login has no access at all. The property lives under another login: ask who set it up.
- **A `GTM-` ID isn't always an editable Tag Manager container.** On one site it served the same code as the GA4 Google tag: `gtag('event', …)` calls reached GA4, `dataLayer.push({event})` objects didn't. Check before planning Tag Manager tags.
- **Old logins keep old data.** When a business moves an email onto Google Workspace, the old personal Google account becomes `name%domain@gtempaccount.com` and keeps its GA4, Ads and YouTube.
- **Bing site roles can hold stray users**, often from an old agency or an SEO tool, sometimes on the `http://` version of the site. `connect_site.py` lists them for review; removing one is the owner's call.
- **Search Console property types.** Prefer a Domain property (`sc-domain:example.com`, verified by a DNS TXT record): it covers every subdomain and protocol.
