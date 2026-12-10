#!/usr/bin/env bash
# seo-aeo-geo-kit installer. Safe to rerun: anything it replaces is backed up first.
#
#   ./install.sh                     install everything (pinned third-party packs + this kit's skills)
#   ./install.sh --link              symlink this kit's skills to this checkout instead of copying
#                                    (for whoever maintains the kit: edits land in git)
#   ./install.sh --skip-third-party  only this kit's skills and your config files
#   ./install.sh --third-party-only  only the pinned third-party packs and your config files
#                                    (when the kit's own skills came as a Claude Code plugin
#                                    or through `npx skills add`)
#
# It never installs system packages, never uses pip, and never touches ~/.env.
set -euo pipefail

CLAUDE_SEO_TAG="v2.6.2"
CLAUDE_BLOG_TAG="v2.3.2"
MARKETINGSKILLS_SHA="96e5a47bc9a68d1ddc556cd653890d62795c9dcd"   # release v2.14.53
MARKETING_SKILLS=(
  product-marketing ai-seo                                   # context file + AI search method
  competitors link-building directory-submissions public-relations community-marketing
  content-strategy copywriting conversion-tracking free-tools  # acting on the action plan
  referrals analytics cro                                    # reviews, analytics setup, page conversion
  reverse-engineer-marketing competitor-profiling           # competitor teardowns
)
KIT_SKILLS=(seo-client-setup client-onboarding ai-visibility action-plan search-monitoring search-reporting site-migration search-research)

KIT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILLS_DIR="${HOME}/.claude/skills"
BACKUP_DIR="${HOME}/.claude/backups/seo-aeo-geo-kit-$(date +%Y%m%d-%H%M%S)"
CONFIG_HOME="${HOME}/.config/seo-aeo-geo-kit"
AGENCY_FILE="${CONFIG_HOME}/agency.json"
FACTS_FILE="${CONFIG_HOME}/setup-facts.md"
EXAMPLES="${KIT_DIR}/skills/seo-client-setup"

LINK=0
THIRD_PARTY=1
KIT=1
for arg in "$@"; do
  case "$arg" in
    --link) LINK=1 ;;
    --skip-third-party) THIRD_PARTY=0 ;;
    --third-party-only) KIT=0 ;;
    -h|--help) sed -n '2,13p' "$0"; exit 0 ;;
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

clone_tag() {  # shallow-clone one tag. Git's "is not a commit" note for annotated tags is noise; real errors are shown
  git -c advice.detachedHead=false clone -q --depth 1 --branch "$1" "$2" "$3" 2>"$TMP/clone.err" \
    || { cat "$TMP/clone.err" >&2; return 1; }
}

installed_version() {  # the metadata version in a skill's SKILL.md, or nothing
  grep -m1 -E '^[[:space:]]+version:' "$1/SKILL.md" 2>/dev/null | sed -E 's/.*version:[[:space:]]*"?([^"]*)"?.*/\1/' || true
}

# ------------------------------------------------------------------ prerequisites
case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*)
    cat >&2 <<'EOF'
This installer needs macOS or Linux. On Windows, use WSL:
  1. In PowerShell:   wsl --install        (then open the Ubuntu app it adds)
  2. Inside Ubuntu:   install git, uv, Node.js and Claude Code, clone this repo there and run ./install.sh
Why: the skill packs it installs ship installers that need a POSIX system (claude-blog's stops on
Windows). Inside WSL everything runs as it does on Linux, which is tested on every change.
EOF
    exit 1 ;;
esac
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
    clone_tag "$CLAUDE_SEO_TAG" https://github.com/AgriciDaniel/claude-seo.git "$TMP/claude-seo"
    (cd "$TMP/claude-seo" && CLAUDE_SEO_TAG="$CLAUDE_SEO_TAG" bash install.sh)
  fi

  say "claude-blog ${CLAUDE_BLOG_TAG} (blog-* skills and agents)"
  if [ "$(installed_version "$SKILLS_DIR/blog")" = "${CLAUDE_BLOG_TAG#v}" ]; then
    echo "  already installed"
  else
    clone_tag "$CLAUDE_BLOG_TAG" https://github.com/AgriciDaniel/claude-blog.git "$TMP/claude-blog"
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

# ------------------------------------------------------------------ your private setup notes
# They used to live inside the seo-client-setup skill folder. They now live with the rest of your
# config, where no reinstall or update can replace them. An existing file is carried over once.
# A config copy that is still the untouched example counts as not there yet.
OLD_FACTS="$SKILLS_DIR/seo-client-setup/references/setup-facts.md"
if [ -f "$OLD_FACTS" ] && { [ ! -f "$FACTS_FILE" ] || cmp -s "$FACTS_FILE" "$EXAMPLES/references/setup-facts.example.md"; }; then
  mkdir -p "$CONFIG_HOME"
  cp "$OLD_FACTS" "$FACTS_FILE"
  chmod 600 "$FACTS_FILE"
  echo "  moved your setup notes to $FACTS_FILE"
fi

# ------------------------------------------------------------------ this kit's skills
[ "$KIT" = 1 ] && say "Kit skills ($([ "$LINK" = 1 ] && echo "symlinked to $KIT_DIR" || echo copied))"
for s in "${KIT_SKILLS[@]}"; do
  [ "$KIT" = 1 ] || break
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
  backup "$dest"
  if [ "$LINK" = 1 ]; then
    ln -s "$src" "$dest"
  else
    mkdir -p "$dest"
    (cd "$src" && tar -cf - --exclude __pycache__ --exclude evals --exclude setup-facts.md --exclude .DS_Store .) | (cd "$dest" && tar -xf -)
  fi
  echo "  $s: done"
done

# ------------------------------------------------------------------ agency file
say "Your config files"
mkdir -p "$CONFIG_HOME"
for pair in "$AGENCY_FILE|$EXAMPLES/assets/agency.example.json" "$FACTS_FILE|$EXAMPLES/references/setup-facts.example.md"; do
  target="${pair%%|*}"; example="${pair#*|}"
  if [ -f "$target" ]; then
    echo "  $target exists; left as is"
  else
    cp "$example" "$target"
    chmod 600 "$target"
    echo "  created $target from the example: fill it in"
  fi
done

say "Next steps"
cat <<EOF
  1. Fill in $AGENCY_FILE (access email, your accounts, client folders).
  2. Add the keys in skills/seo-client-setup/assets/env.example to ~/.env (chmod 600), or export them.
     Paste values into the file, never into a chat.
  3. Set up the Google service account and ~/.config/claude-seo/google-api.json (docs/setup.md, step 3).
  4. Restart Claude Code so it loads the new skills, then say: "check my SEO setup".
  5. Onboard a client: "onboard https://example.com as a client".
EOF
