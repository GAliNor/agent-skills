#!/usr/bin/env bash
# Install every skill on this computer. Safe to run again at any time.
#
#   ./install.sh                  own skills + third-party skills
#   ./install.sh --own            only link the skills in ./skills
#   ./install.sh --third-party    only install the skills listed in third-party.txt
#   ./install.sh --tools          first run ./setup-tools.sh (asks per tool), then install everything
#
# Own skills (./skills/*) are LINKED, not copied, into each folder of SKILL_DIRS, so an edit made by any
# agent lands in this git clone and ./sync.sh can push it. A real folder already in the way is moved to
# ~/.skills-backup/<date>/ first.
#
# Environment:
#   SKILL_DIRS    folders that receive the links  (default: ~/.claude/skills ~/.agents/skills)
#   SKILL_AGENTS  agents for third-party installs (default: claude-code codex; see `npx skills add --help`)
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIRS="${SKILL_DIRS:-$HOME/.claude/skills $HOME/.agents/skills}"
SKILL_AGENTS="${SKILL_AGENTS:-claude-code codex}"
BACKUP="$HOME/.skills-backup/$(date +%Y%m%d-%H%M%S)"

link_own() {
  local dir skill name target
  for dir in $SKILL_DIRS; do
    mkdir -p "$dir"
    # Drop links to skills that were removed from the repo.
    for target in "$dir"/*; do
      if [ -L "$target" ] && [[ "$(readlink "$target")" == "$REPO/skills/"* ]] && [ ! -e "$target" ]; then
        rm "$target"
        echo "removed  $target (no longer in the repo)"
      fi
    done
    for skill in "$REPO"/skills/*/; do
      skill="${skill%/}"
      name="$(basename "$skill")"
      target="$dir/$name"
      if [ -L "$target" ] && [ "$(readlink "$target")" = "$skill" ]; then
        continue
      fi
      if [ -L "$target" ]; then
        rm "$target"
      elif [ -e "$target" ]; then
        mkdir -p "$BACKUP/$(basename "$(dirname "$dir")")"
        mv "$target" "$BACKUP/$(basename "$(dirname "$dir")")/$name"
        echo "backup   $target -> $BACKUP/"
      fi
      ln -s "$skill" "$target"
      echo "linked   $target"
    done
  done
}

install_third_party() {
  if ! command -v npx >/dev/null 2>&1; then
    echo "npx not found: run ./setup-tools.sh node, then ./install.sh --third-party" >&2
    return 1
  fi
  local source skills
  for source in $(grep -vE '^[[:space:]]*(#|$)' "$REPO/third-party.txt" | awk '{print $1}' | sort -u); do
    skills="$(awk -v s="$source" '$1 == s {print $2}' "$REPO/third-party.txt" | tr '\n' ' ')"
    echo "install  $source: $skills"
    # shellcheck disable=SC2086  # word splitting of the agent and skill lists is intended
    npx -y skills add "$source" -g -y -a $SKILL_AGENTS -s $skills
  done
}

case "${1:-}" in
  --own) link_own ;;
  --third-party) install_third_party ;;
  --tools) "$REPO/setup-tools.sh"; link_own; install_third_party ;;
  "") link_own; install_third_party ;;
  -h|--help) sed -n '2,17p' "$0" ;;
  *) echo "unknown option: $1 (see ./install.sh --help)" >&2; exit 2 ;;
esac
