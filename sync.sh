#!/usr/bin/env bash
# Keep every computer's skills the same as this repo.
#
#   ./sync.sh             pull, record new third-party skills, commit your changes, push, re-link
#   ./sync.sh pull        pull and re-link only (nothing is committed)
#   ./sync.sh add NAME    move skill NAME from ~/.claude/skills or ~/.agents/skills into the repo, then sync
#   ./sync.sh status      show what would be committed
#
# Edits to your own skills need no step of their own: the skill folders are links into this clone, so
# whatever an agent changed is already here and `./sync.sh` pushes it.
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$REPO"

pull() {
  git pull --rebase --autostash --quiet
  "$REPO/install.sh" --own
}

# Add a line to third-party.txt for each skill installed with `npx skills add -g` that it lacks.
record_third_party() {
  local lock="$HOME/.agents/.skill-lock.json"
  [ -f "$lock" ] || return 0
  command -v node >/dev/null 2>&1 || return 0
  node -e '
    const fs = require("fs");
    const [lockPath, listPath, ownDir] = process.argv.slice(1);
    const own = new Set(fs.readdirSync(ownDir));
    const text = fs.readFileSync(listPath, "utf8");
    const known = new Set(text.split("\n").filter(l => l.trim() && !l.startsWith("#")).map(l => l.trim().split(/\s+/)[1]));
    const skills = JSON.parse(fs.readFileSync(lockPath, "utf8")).skills || {};
    const added = Object.entries(skills)
      .filter(([name, s]) => !known.has(name) && !own.has(name) && s.source)
      .map(([name, s]) => `${s.source} ${name}`);
    if (added.length) {
      const header = text.split("\n").filter(l => l.startsWith("#"));
      const rows = text.split("\n").filter(l => l.trim() && !l.startsWith("#")).concat(added).sort();
      fs.writeFileSync(listPath, header.concat(rows).join("\n") + "\n");
      added.forEach(r => console.log("listed   " + r));
    }
  ' "$lock" "$REPO/third-party.txt" "$REPO/skills"
}

push() {
  git pull --rebase --autostash --quiet
  record_third_party
  git add -A
  if git diff --cached --quiet; then
    echo "nothing to push"
  else
    local changed
    changed="$(git diff --cached --name-only | awk -F/ '$1 == "skills" {print $2; next} {print $1}' | sort -u | paste -sd, -)"
    git commit --quiet -m "Sync from $(hostname): $changed"
    git push --quiet
    echo "pushed   $changed"
  fi
  "$REPO/install.sh" --own
}

add() {
  local name="${1:?usage: ./sync.sh add NAME}" src="" dir
  [ -e "$REPO/skills/$name" ] && { echo "$name is already in the repo" >&2; exit 1; }
  for dir in "$HOME/.claude/skills" "$HOME/.agents/skills"; do
    if [ -d "$dir/$name" ]; then src="$(readlink -f "$dir/$name")"; break; fi
  done
  [ -n "$src" ] || { echo "no skill named $name in ~/.claude/skills or ~/.agents/skills" >&2; exit 1; }
  [ -f "$src/SKILL.md" ] || { echo "$src has no SKILL.md" >&2; exit 1; }
  mv "$src" "$REPO/skills/$name"
  find "$REPO/skills/$name" -name __pycache__ -type d -prune -exec rm -rf {} +
  echo "moved    $src -> skills/$name"
  push
}

case "${1:-}" in
  "") push ;;
  pull) pull ;;
  add) add "${2:-}" ;;
  status) git pull --rebase --autostash --quiet; git status --short ;;
  -h|--help) sed -n '2,11p' "$0" ;;
  *) echo "unknown command: $1 (see ./sync.sh --help)" >&2; exit 2 ;;
esac
