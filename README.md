# agent-skills

My agent skills (Claude Code, Codex and any agent that reads `SKILL.md` folders), and the list of
third-party skills I use, so any computer can be set up from this URL and kept in sync.

## For an agent given this URL

Set up this computer with these skills:

1. Make sure `git` works and can reach this private repo. If `gh` is installed, `gh auth status`
   must show a login; otherwise ask the user to run `gh auth login` (then `gh auth setup-git`).
   Without git or gh, ask the user before running `./setup-tools.sh git gh` after cloning, or
   install them the usual way for this OS.
2. Clone to `~/agent-skills` (the path the scripts and the user expect):
   `gh repo clone REPO_SLUG ~/agent-skills` or `git clone REPO_SSH_URL ~/agent-skills`.
3. Run `~/agent-skills/install.sh`. It links the user's own skills into `~/.claude/skills` and
   `~/.agents/skills`, and installs the third-party ones with `npx skills add` (needs Node 18+;
   `./setup-tools.sh node` installs it).
4. Report which skills were linked or installed and anything that failed. Do not run
   `./setup-tools.sh` without asking: it installs system packages with sudo.

If the computer already has a clone, run `~/agent-skills/sync.sh pull` instead.

## Daily use

| You want to | Run |
| --- | --- |
| Get the latest skills from other computers | `~/agent-skills/sync.sh pull` |
| Push changes made to your skills on this computer | `~/agent-skills/sync.sh` |
| Put a skill you just created into the repo | `~/agent-skills/sync.sh add <name>` |
| See what would be pushed | `~/agent-skills/sync.sh status` |
| Update the third-party skills from their source | `npx skills update -g` |

Your own skill folders in `~/.claude/skills` and `~/.agents/skills` are links into this clone, so when
an agent improves a skill during a session, the change is already in the repo. `./sync.sh` commits
it with the computer's name and the changed skill names, pushes it, and pulls what other computers
pushed. A skill you install with `npx skills add -g` is added to `third-party.txt` by the next
`./sync.sh`.

## Optional tools

`./setup-tools.sh` installs, after asking about each one: **git**, **gh** (GitHub CLI), **node**
(Node.js + npx), **python** (Python 3, pip, venv, pipx) and **docker** (Docker Engine + Compose).
`./setup-tools.sh all` installs everything; `./setup-tools.sh git docker` installs the named ones.
It works with apt, dnf, pacman and Homebrew. On Windows, use WSL.

`./install.sh --tools` runs it before installing the skills.

## My skills (in `skills/`)

| Skill | What it does |
| --- | --- |
| `audit-review` | Reviews a security-audit, perf-audit or scalability-review handover against the staged diff, verifies the findings and finishes the accepted low-risk fixes |
| `behavior-tests` | Writes unit tests that protect intended business behavior (pytest, vitest) |
| `fastapi-backend-style` | My FastAPI backend conventions: layout, layers, refusal codes, uv |
| `perf-audit` | Measures and improves performance across Vue, FastAPI, Postgres, Redis, Celery and nginx/object storage |
| `scalability-review` | Reviews capacity and 10× headroom with bounded local load tests |
| `security-audit` | Audits a Vue + FastAPI app, its data stores and deployment config |
| `ub-mode` | The reduced principles: make it work, make it right, follow practice |
| `vue-frontend-style` | My Vue 3 frontend conventions: components, stores, services, modules |

## Third-party skills I use

Listed in [`third-party.txt`](third-party.txt) and installed from their source by `./install.sh`:

- **mattpocock/skills**: ask-matt, chief-of-staff, claude-handoff, code-review, codebase-design,
  diagnosing-bugs, domain-modeling, git-guardrails-claude-code, grill-me, grill-with-docs, grilling,
  handoff, implement, implement-spec, improve-codebase-architecture, loop-me, migrate-to-shoehorn,
  pr, prototype, research, retro, scaffold-exercises, setup-matt-pocock-skills, setup-pre-commit,
  setup-ts-deep-modules, tdd, teach, to-questionnaire, to-spec, to-tickets, triage, wait-what,
  wayfinder, wizard, writing-beats, writing-for-agents, writing-fragments, writing-shape
- **jakubkrehel/skills**: afk, better-accessibility, better-colors, better-interface, better-layout,
  better-motion, better-typography, better-ui, better-writing, break, build-design,
  explain-interface, interface-review, state-machine, upskill, variant
- **pbakaus/impeccable**: impeccable
- **wheresryan22/anatomy**: anatomy
- **Teddarific/skills**: anatomy-asset

## Files

| File | Purpose |
| --- | --- |
| `skills/` | My own skills, one folder each with its `SKILL.md` |
| `third-party.txt` | Third-party skills: `<source> <skill-name>` per line |
| `install.sh` | Links my skills and installs the third-party ones; safe to re-run |
| `sync.sh` | Pull, commit, push and re-link |
| `setup-tools.sh` | Optional git, gh, node, python and docker install |
