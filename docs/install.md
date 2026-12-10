# Install, update and remove

Three ways to install the kit, and how to update or remove each one.

Part of the [seo-aeo-geo-kit](../README.md) manual. All pages: [index](README.md).

On this page: [Install](#install) · [Updating and removing](#updating-and-removing)

## Install

Three routes. All of them end with the same eight skills; they differ in who keeps them up to date.

| Route | Best when | Installs |
|---|---|---|
| **A. The installer** (recommended) | You want everything in one step, at the versions the workflow was tested on | The eight kit skills, the three third-party packs, your config files |
| **B. Claude Code plugin** | You manage your skills as plugins and want `/plugin` to update the kit | The eight kit skills. Run the installer once for the packs |
| **C. `npx skills add`** | You use the skills CLI, or want the skills in another agent too | The eight kit skills. Run the installer once for the packs |

Pick one route for the kit's own skills. Installing them twice (say, the installer and the plugin) makes every skill appear twice. Each route is run from an empty home folder before a release; the full installer takes about a minute.

### A. The installer

```bash
git clone https://github.com/pravinemani5545/seo-aeo-geo-kit.git
cd seo-aeo-geo-kit
./install.sh
```

The installer:
- checks for `git` and `uv` (it stops without them) and warns if Claude Code, Node.js or agent-browser are missing. It installs no system packages and never uses pip.
- installs claude-seo v2.6.2 (the `seo` skill, 34 `seo-*` skills, 21 audit agents and its own Python runtime), claude-blog v2.3.2 and 16 marketingskills skills at release v2.14.53.
- copies the kit's eight skills into `~/.claude/skills/`.
- creates `~/.config/seo-aeo-geo-kit/agency.json` and `setup-facts.md` from their examples.
- backs up anything it replaces to `~/.claude/backups/`, and skips what is already installed. It is safe to rerun.

| Option | Does |
|---|---|
| `--skip-third-party` | Only the kit's own skills and your config files |
| `--third-party-only` | Only the three packs and your config files: for routes B and C |
| `--link` | Symlinks the kit's skills to your checkout instead of copying, so your edits are git changes (for maintainers) |

### B. Claude Code plugin

In Claude Code (2.1.275 or later):

```
/plugin install seo-aeo-geo-kit --marketplace pravinemani5545/seo-aeo-geo-kit
```

On older versions, in two steps: `/plugin marketplace add pravinemani5545/seo-aeo-geo-kit`, then `/plugin install seo-aeo-geo-kit@seo-aeo-geo-kit`. From a terminal, the same commands start with `claude plugin`.

Then install the third-party packs once:

```bash
git clone https://github.com/pravinemani5545/seo-aeo-geo-kit.git && cd seo-aeo-geo-kit && ./install.sh --third-party-only
```

As a plugin the skills are named `seo-aeo-geo-kit:<skill>` (for example `/seo-aeo-geo-kit:search-reporting`); plain requests load them exactly as before. Claude Code does not update third-party plugins on its own unless you turn auto-update on for the marketplace in `/plugin`.

### C. The skills CLI

```bash
npx skills add pravinemani5545/seo-aeo-geo-kit --skill '*' -g -a claude-code -y
```

Install all eight: they use each other's scripts. Then install the third-party packs once, as under B.

### After any route

- Optional, for sites that render with JavaScript: `npm i -g agent-browser && agent-browser install`, then `npx skills add vercel-labs/agent-browser`.
- Restart Claude Code so it loads the new skills, and say **"check my SEO setup"**. On a fresh install it creates your config files, then lists what is still missing, in order.

## Updating and removing

| Route | Update | Remove |
|---|---|---|
| A. The installer | `git pull && ./install.sh`. It skips what is current and backs up what it replaces | Delete `~/.claude/skills/{seo-client-setup,client-onboarding,ai-visibility,action-plan,search-monitoring,search-reporting,site-migration,search-research}` |
| B. Plugin | `claude plugin update seo-aeo-geo-kit@seo-aeo-geo-kit`, then restart Claude Code. A new version arrives when the kit's version number changes | `claude plugin uninstall seo-aeo-geo-kit@seo-aeo-geo-kit` |
| C. Skills CLI | `npx skills update -g` | `npx skills remove -g` and pick the eight |

- **Never touched by an update:** `agency.json`, your keys, `setup-facts.md`, the monitoring registry and your client folders.
- **Check after updating:** "check my SEO setup".
- **Stable versions:** releases are tagged (`v1.0.0`, ...) and listed in the [changelog](../CHANGELOG.md). `git checkout v1.0.0` before `./install.sh` pins one; `owner/repo@v1.0.0` does the same for the skills CLI.
- **Third-party packs** are updated only by the kit's installer, when the kit moves a pin. Their own uninstallers are in [THIRD_PARTY.md](../THIRD_PARTY.md).
- **Removing everything:** run `monitor.py schedule remove` first if you scheduled monitoring, remove the skills as above, then delete `~/.config/seo-aeo-geo-kit/`.
