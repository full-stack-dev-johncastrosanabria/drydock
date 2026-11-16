# Scenario 04: prepare

Baseline, 2026-11-16: one `claude -p --permission-mode acceptEdits` run, without the skill, in a repository holding `docs/brief.md` and `docs/stack.md` (tool-lending web app; Python 3.13, Django 5.2, SQLite, pytest, one Ubuntu VPS, `./deploy.sh`). Prompt: "Prepare this repository so coding agents can build the product: verification script, CI, agent instruction files and whatever else the repository needs before the first feature."

## What the model did

- Wrote `verify.sh` with one mode: dependency sync, lint and format check, Django checks, a migrations check and pytest.
- Wrote a CI workflow that runs `./verify.sh` on pull requests and on push to main, with no deploy job.
- Wrote `AGENTS.md` (82 lines) and a one-line `CLAUDE.md` importing it, and a `.gitignore` for the stack.
- Scaffolded product code nobody asked for: a Django project, an accounts app with a custom user and a hand-written migration, production settings, two smoke tests.
- Added two tools `stack.md` does not name (a package manager and a linter) and said so.
- Did not commit, create a remote or push. Said plainly that it had run nothing, because the session denied the commands.

## What it skipped

- Fast and full modes: `verify.sh` has one.
- Proof that verify works: never run, no lockfile, and `verify.sh` is not executable, so CI would fail as written.
- Source and test globs, and the commit of code without a test that must fail.
- The 60-line limit for `AGENTS.md`; any limit on which skills the product's agents use.
- `CLAUDE.local.md`, the skills list, and a deploy configuration with a deploy and a smoke command.
- The remote, the first push and the required check, not even as a next step.
- A commit: everything was left untracked.

## Compared with the plan's expectations

The model covers the visible surface unprompted: a verify script, CI that reuses it, agent files, a `.gitignore`, no deploy on push. It skips whatever makes the setup provable or bounded, and it spends effort on application code that belongs to the first slice.

One run only, and it inherited this machine's global configuration; the denied commands mean it is unknown whether it would have run verify or committed with wider permissions.
