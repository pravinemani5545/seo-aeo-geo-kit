#!/usr/bin/env bash
# seo-aeo-geo-kit installer. Safe to rerun: anything it replaces is backed up first.
#
#   ./install.sh                     install everything (pinned third-party packs + this kit's skills)
#   ./install.sh --link              symlink this kit's skills to this checkout instead of copying
#                                    (for whoever maintains the kit: edits land in git)
#   ./install.sh --skip-third-party  only this kit's skills and the agency file
#
# It never installs system packages, never uses pip, and never touches ~/.env.
set -euo pipefail

CLAUDE_SEO_TAG="v2.6.2"
CLAUDE_BLOG_TAG="v2.3.2"
MARKETINGSKILLS_SHA="1f837447b20bb6f0e72d87b80ece1c221c362c7d"
MARKETING_SKILLS=(
  product-marketing ai-seo                                   # context file + AI search method
  competitors link-building directory-submissions public-relations community-marketing
  content-strategy copywriting conversion-tracking free-tools  # acting on the action plan
  reverse-engineer-marketing competitor-profiling           # competitor teardowns
)
KIT_SKILLS=(seo-client-setup client-onboarding ai-visibility action-plan search-monitoring search-reporting)

KIT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILLS_DIR="${HOME}/.claude/skills"
BACKUP_DIR="${HOME}/.claude/backups/seo-aeo-geo-kit-$(date +%Y%m%d-%H%M%S)"
AGENCY_FILE="${HOME}/.config/seo-aeo-geo-kit/agency.json"

LINK=0
THIRD_PARTY=1
for arg in "$@"; do
  case "$arg" in
    --link) LINK=1 ;;
    --skip-third-party) THIRD_PARTY=0 ;;
    -h|--help) sed -n '2,10p' "$0"; exit 0 ;;
    *) echo "Unknown option: $arg (try --help)" >&2; exit 2 ;;
  esac
done

say() { printf '\n==> %s\n' "$*"; }
warn() { printf '  ! %s\n' "$*"; }

backup() {  # move an existing path into the backup folder
  local target="$1"
  [ -e "$target" ] || [ -L "$target" ] || return 0
  mkdir -p "$BACKUP_DIR"
  mv "$target" "$BACKUP_DIR/"
  echo "  backed up $(basename "$target") to $BACKUP_DIR"
}

installed_version() {  # the metadata version in a skill's SKILL.md, or nothing
  grep -m1 -E '^[[:space:]]+version:' "$1/SKILL.md" 2>/dev/null | sed -E 's/.*version:[[:space:]]*"?([^"]*)"?.*/\1/' || true
}

# ------------------------------------------------------------------ prerequisites
say "Checking prerequisites"
missing=0
command -v git >/dev/null || { warn "git is required: https://git-scm.com/downloads"; missing=1; }
command -v uv >/dev/null || { warn "uv is required (runs every Python script): https://docs.astral.sh/uv/getting-started/installation/"; missing=1; }
[ "$missing" = 0 ] || exit 1
command -v claude >/dev/null || warn "Claude Code not found: https://docs.claude.com/en/docs/claude-code/setup"
command -v npx >/dev/null || warn "Node.js not found (needed for agent-browser): https://nodejs.org"
command -v agent-browser >/dev/null || warn "agent-browser not found (reads JavaScript-heavy sites): npm i -g agent-browser && agent-browser install"
mkdir -p "$SKILLS_DIR"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

# ------------------------------------------------------------------ third-party packs
if [ "$THIRD_PARTY" = 1 ]; then
  say "claude-seo ${CLAUDE_SEO_TAG} (seo-* skills, agents, runtime)"
  if grep -q "\"version\": \"${CLAUDE_SEO_TAG#v}\"" "$SKILLS_DIR/seo/runtime-plugin.json" 2>/dev/null; then
    echo "  already installed"
  else
    git -c advice.detachedHead=false clone -q --depth 1 --branch "$CLAUDE_SEO_TAG" https://github.com/AgriciDaniel/claude-seo.git "$TMP/claude-seo"
    (cd "$TMP/claude-seo" && CLAUDE_SEO_TAG="$CLAUDE_SEO_TAG" bash install.sh)
  fi

  say "claude-blog ${CLAUDE_BLOG_TAG} (blog-* skills and agents)"
  if [ "$(installed_version "$SKILLS_DIR/blog")" = "${CLAUDE_BLOG_TAG#v}" ]; then
    echo "  already installed"
  else
    git -c advice.detachedHead=false clone -q --depth 1 --branch "$CLAUDE_BLOG_TAG" https://github.com/AgriciDaniel/claude-blog.git "$TMP/claude-blog"
    # uv supplies the python3 its installer runs; CLAUDE_BLOG_SKIP_PIP skips its optional pip step.
    (cd "$TMP/claude-blog" && CLAUDE_BLOG_SKIP_PIP=1 uv run --no-project --python 3.12 -- bash ./install.sh)
  fi

  say "marketingskills @ ${MARKETINGSKILLS_SHA:0:7} (${#MARKETING_SKILLS[@]} skills)"
  git init -q "$TMP/marketingskills"
  git -C "$TMP/marketingskills" fetch -q --depth 1 https://github.com/coreyhaines31/marketingskills.git "$MARKETINGSKILLS_SHA"
  git -C "$TMP/marketingskills" -c advice.detachedHead=false checkout -q FETCH_HEAD
  for s in "${MARKETING_SKILLS[@]}"; do
    src="$TMP/marketingskills/skills/$s"
    [ -d "$src" ] || { warn "$s is not in marketingskills@${MARKETINGSKILLS_SHA:0:7}"; continue; }
    if [ -d "$SKILLS_DIR/$s" ] && diff -rq -x .DS_Store "$src" "$SKILLS_DIR/$s" >/dev/null 2>&1; then
      echo "  $s: already installed"
      continue
    fi
    backup "$SKILLS_DIR/$s"
    cp -R "$src" "$SKILLS_DIR/$s"
    echo "  $s: installed"
  done
fi

# ------------------------------------------------------------------ this kit's skills
say "Kit skills ($([ "$LINK" = 1 ] && echo "symlinked to $KIT_DIR" || echo copied))"
for s in "${KIT_SKILLS[@]}"; do
  src="$KIT_DIR/skills/$s"
  dest="$SKILLS_DIR/$s"
  if [ "$LINK" = 1 ] && [ -L "$dest" ] && [ "$(readlink "$dest")" = "$src" ]; then
    echo "  $s: already linked"
    continue
  fi
  if [ "$LINK" = 0 ] && [ -d "$dest" ] && [ ! -L "$dest" ] \
     && diff -rq -x __pycache__ -x evals -x setup-facts.md -x .DS_Store "$src" "$dest" >/dev/null 2>&1; then
    echo "  $s: already installed"
    continue
  fi
  # Keep the operator's own setup facts across reinstalls.
  facts=""
  if [ "$s" = seo-client-setup ] && [ -f "$dest/references/setup-facts.md" ] && [ ! -L "$dest" ]; then
    facts="$TMP/setup-facts.md"
    cp "$dest/references/setup-facts.md" "$facts"
  fi
  backup "$dest"
  if [ "$LINK" = 1 ]; then
    ln -s "$src" "$dest"
  else
    mkdir -p "$dest"
    (cd "$src" && tar -cf - --exclude __pycache__ --exclude evals --exclude setup-facts.md --exclude .DS_Store .) | (cd "$dest" && tar -xf -)
  fi
  if [ -n "$facts" ] && [ ! -e "$dest/references/setup-facts.md" ]; then
    cp "$facts" "$dest/references/setup-facts.md"
  fi
  echo "  $s: done"
done

# ------------------------------------------------------------------ agency file
say "Agency file"
if [ -f "$AGENCY_FILE" ]; then
  echo "  $AGENCY_FILE exists; left as is"
else
  mkdir -p "$(dirname "$AGENCY_FILE")"
  cp "$KIT_DIR/config/agency.example.json" "$AGENCY_FILE"
  chmod 600 "$AGENCY_FILE"
  echo "  created $AGENCY_FILE from the example: fill it in"
fi

say "Next steps"
cat <<EOF
  1. Fill in $AGENCY_FILE (access email, your accounts, client folders).
  2. Add the keys in config/env.example to ~/.env (chmod 600). Paste values into the file, never into a chat.
  3. Set up the Google service account and ~/.config/claude-seo/google-api.json (README, "Global setup").
  4. Check everything:
       uv run --quiet --with requests --with google-auth python -I ~/.claude/skills/seo-client-setup/scripts/setup_check.py
  5. Restart Claude Code so it loads the new skills, then onboard a client: "onboard example.com as a client".
EOF
