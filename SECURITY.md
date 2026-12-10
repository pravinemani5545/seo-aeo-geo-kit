# Security

## Reporting a vulnerability

Use GitHub's private reporting: on this repo, open the **Security** tab and choose **Report a vulnerability**. Please don't open a public issue for anything that could expose a key, a service account file or a client's data, or that could make the kit run something its user didn't ask for.

Include what you ran, what happened and how to reproduce it, with keys and client details removed. Fixes are released as a new version and noted in the [changelog](CHANGELOG.md). The latest release is the supported one.

## What the kit does with secrets and data

- **Keys** (DataForSEO, Bing, Moz, Pixabay, Gemini) are read inside the scripts, from your environment or `~/.env`. Scripts print through one function that redacts every known key value. Nothing writes a key to a client folder, a report or a log.
- **The Google service account** key stays in `~/.config/claude-seo/`. The kit asks only for read-only Search Console and Analytics scopes, and the skills are told never to open the key file.
- **Client tokens** (CMS, Cloudflare, IndexNow) live in each client folder's own `.env`, created with mode 600.
- **What leaves your machine:** buyer questions and search queries go to DataForSEO, and through it to the AI engines; read requests go to Google's and Bing's APIs; public pages are fetched from the sites you work on. Client reports, audits and stored answers stay on your disk.
- **No telemetry.** The kit sends nothing to its author or anyone else.
- **Nothing is changed in any account.** Scripts read. Fixes are drafted and wait for a person.
- **The installer** downloads three open-source skill packs from their own GitHub repositories at pinned versions (listed in [THIRD_PARTY.md](THIRD_PARTY.md)), backs up anything it replaces, installs no system packages and never touches `~/.env`.

## Keeping your own setup safe

- Paste keys into `~/.env`, never into a chat: session transcripts are kept on disk. Rotate any key that was ever pasted or printed.
- Don't commit a client folder to a public repository.
- Give the service account access through each client's own Search Console and GA4, so it can be removed there at any time.
