#!/usr/bin/env bash
# Optional: install the tools the skills and the sync rely on. Each tool is skipped when already present.
#
#   ./setup-tools.sh                    ask about each tool
#   ./setup-tools.sh all                install every tool without asking
#   ./setup-tools.sh git gh node        install only the named tools
#
# Tools:
#   git     needed to clone and sync this repo
#   gh      GitHub CLI; `gh auth login` gives git access to this private repo
#   node    Node.js + npx; needed for the third-party skills (`npx skills add`)
#   python  Python 3 + pip + venv + pipx; some skills run Python scripts
#   docker  Docker Engine + Compose; needed by the audit skills that run the app locally
#
# Supports Debian/Ubuntu (apt), Fedora (dnf), Arch (pacman) and macOS (Homebrew). On Windows, use WSL.
set -euo pipefail

TOOLS=(git gh node python docker)

have() { command -v "$1" >/dev/null 2>&1; }

pm() {
  if [ "$(uname)" = Darwin ]; then echo brew
  elif have apt-get; then echo apt
  elif have dnf; then echo dnf
  elif have pacman; then echo pacman
  else echo unknown; fi
}

SUDO=""; [ "$(id -u)" -ne 0 ] && have sudo && SUDO="sudo"
PM="$(pm)"
APT_UPDATED=""

pkg() {
  case "$PM" in
    brew) brew install "$@" ;;
    apt) [ -n "$APT_UPDATED" ] || { $SUDO apt-get update -qq; APT_UPDATED=1; }; $SUDO apt-get install -y "$@" ;;
    dnf) $SUDO dnf install -y "$@" ;;
    pacman) $SUDO pacman -S --needed --noconfirm "$@" ;;
    *) echo "no supported package manager; install manually: $*" >&2; return 1 ;;
  esac
}

install_git() { have git || pkg git; }

install_gh() {
  have gh && return 0
  case "$PM" in
    brew) pkg gh ;;
    dnf) pkg gh ;;
    pacman) pkg github-cli ;;
    apt)
      # GitHub's own apt repository (Ubuntu's own package is often far behind).
      $SUDO mkdir -p -m 755 /etc/apt/keyrings
      curl -fsSL https://cli.github.com/packages/githubcli-archive-keyring.gpg \
        | $SUDO tee /etc/apt/keyrings/githubcli-archive-keyring.gpg >/dev/null
      $SUDO chmod go+r /etc/apt/keyrings/githubcli-archive-keyring.gpg
      echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main" \
        | $SUDO tee /etc/apt/sources.list.d/github-cli.list >/dev/null
      APT_UPDATED=""; pkg gh ;;
    *) pkg gh ;;
  esac
  echo "next: gh auth login   (then: gh auth setup-git)"
}

install_node() {
  if have node && [ "$(node -p 'process.versions.node.split(".")[0]')" -ge 18 ]; then return 0; fi
  case "$PM" in
    brew) pkg node ;;
    pacman) pkg nodejs npm ;;
    dnf) pkg nodejs npm ;;
    apt) pkg nodejs npm ;;
    *) pkg nodejs npm ;;
  esac
  if [ "$(node -p 'process.versions.node.split(".")[0]')" -lt 18 ]; then
    echo "Node $(node -v) is too old for 'npx skills' (needs 18+). Install a current one with nvm: https://github.com/nvm-sh/nvm" >&2
  fi
}

install_python() {
  case "$PM" in
    brew) have python3 || pkg python; have pipx || pkg pipx ;;
    apt) pkg python3 python3-pip python3-venv pipx ;;
    dnf) pkg python3 python3-pip pipx ;;
    pacman) pkg python python-pip python-pipx ;;
    *) pkg python3 ;;
  esac
}

install_docker() {
  have docker && return 0
  case "$PM" in
    brew) brew install --cask docker; echo "next: open Docker Desktop once to finish setup" ;;
    pacman) pkg docker docker-compose; $SUDO systemctl enable --now docker ;;
    apt|dnf)
      # Docker's official install script (Docker Engine + Compose plugin), downloaded first, then run.
      local script; script="$(mktemp)"
      curl -fsSL https://get.docker.com -o "$script"
      $SUDO sh "$script"; rm -f "$script"
      $SUDO systemctl enable --now docker ;;
    *) echo "install Docker manually: https://docs.docker.com/engine/install/" >&2; return 1 ;;
  esac
  if [ "$(uname)" != Darwin ] && [ -n "$SUDO" ]; then
    $SUDO usermod -aG docker "$USER"
    echo "added $USER to the docker group: log out and back in to use docker without sudo"
  fi
}

ask() { local reply; read -r -p "Install $1? [y/N] " reply; [[ "$reply" =~ ^[Yy] ]]; }

if [ $# -eq 0 ]; then
  selected=(); for t in "${TOOLS[@]}"; do ask "$t" && selected+=("$t"); done
elif [ "$1" = all ]; then
  selected=("${TOOLS[@]}")
elif [ "$1" = -h ] || [ "$1" = --help ]; then
  sed -n '2,16p' "$0"; exit 0
else
  selected=("$@")
fi

for t in "${selected[@]}"; do
  case "$t" in
    git|gh|node|python|docker) echo "== $t"; "install_$t" ;;
    *) echo "unknown tool: $t (choose from: ${TOOLS[*]})" >&2; exit 2 ;;
  esac
done
echo "done"
