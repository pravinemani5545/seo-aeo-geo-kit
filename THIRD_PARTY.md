# Third-party skills

`install.sh` installs these from their own repositories at pinned versions. Nothing here is vendored: each pack keeps its own license and authors. The pins are the exact versions the workflow was built and tested on (checked file by file on 2026-12-08).

| Pack | Pinned at | License | What it installs | Why the kit needs it |
|---|---|---|---|---|
| [claude-seo](https://github.com/AgriciDaniel/claude-seo) by AgriciDaniel | tag `v2.6.2` | MIT | `seo` plus 34 `seo-*` skills (including `seo-audit`), 21 `seo-*` agents, and an isolated Python runtime (`~/.claude/skills/seo/scripts/claude-seo`) | The audit passes (`seo-technical`, `seo-content`, `seo-schema`, `seo-geo`, `seo-google`, `seo-sxo`, `seo-local` and others), the Search Console and GA4 scripts, the DataForSEO budget tool and the PDF report |
| [claude-blog](https://github.com/AgriciDaniel/claude-blog) by AgriciDaniel | tag `v2.3.2` | MIT | `blog` and 31 `blog-*` skills, 5 `blog-*` agents | Writing and refreshing the posts and pages an action plan calls for. Installed with `CLAUDE_BLOG_SKIP_PIP=1`, so its optional Python extras are skipped |
| [marketingskills](https://github.com/coreyhaines31/marketingskills) by Corey Haines | commit `1f83744` | MIT | 13 of its skills, copied one by one (list below) | The client context file, the AI search method, and the skills that act on an action plan |
| [agent-browser](https://github.com/vercel-labs/agent-browser) by Vercel Labs | not pinned; optional | Apache-2.0 | A headless browser CLI and its skill. Install yourself: `npm i -g agent-browser && agent-browser install`, then `npx skills add vercel-labs/agent-browser` | Reading sites that render with JavaScript during onboarding and audits |

## marketingskills used

| Skill | Role in the workflow |
|---|---|
| `product-marketing` | Owns the format of `.agents/product-marketing.md`, which client-onboarding writes and every marketing skill reads |
| `ai-seo` | The method behind AI visibility work: citations vs recommendations, the prompt portfolio, platform factors |
| `competitors` | "You vs X" and alternatives pages |
| `link-building`, `directory-submissions`, `public-relations` | The Corroborate lever: third-party mentions and links |
| `community-marketing` | Open, disclosed community presence (Reddit, forums) |
| `content-strategy`, `copywriting` | Planning and writing the pages the plan calls for |
| `conversion-tracking` | Tracking audits (duplicate tags, missing or doubled conversions) |
| `free-tools` | Citation assets: calculators and tools that earn links and AI citations |
| `reverse-engineer-marketing`, `competitor-profiling` | Competitor teardowns |

Two marketingskills skills are deliberately left out: its `seo-audit` and `schema` would overwrite claude-seo's skills with the same names.

## Updating a pin

1. Install the new version in a throwaway home: `HOME=$(mktemp -d) ./install.sh` after editing the pin at the top of `install.sh`.
2. Read the pack's changelog for renamed skills or agents. The full analysis (`skills/seo-client-setup/references/full-analysis.md`) names claude-seo's agent types, and `setup_check.py` lists the skills it expects.
3. Run a full analysis on a site you know, compare it with the last one, then commit the new pin.
