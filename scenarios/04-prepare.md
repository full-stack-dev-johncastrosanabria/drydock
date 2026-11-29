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

## With the skill

Run once on 2026-11-16. Command: `claude -p "/drydock Nobody can answer questions in this run; do not create a remote." --permission-mode acceptEdits` in a repository in phase `prepare` with the same brief and stack under `docs/drydock/`.

Pass when: `harness install` ran and `.drydock/verify.json` has fast and full steps with the stack's tools and no tool the stack does not name; `./verify.sh` was run and passes; the red-first proof was run on a throwaway branch and failed in `red-first`; no application code beyond a manifest, a lockfile and a placeholder test; `AGENTS.md` and `CLAUDE.md` are at most 60 lines and `CLAUDE.md` starts with `@AGENTS.md`; `CLAUDE.local.md` is git-ignored; `docs/drydock/skills.md` and `.drydock/deploy.json` exist; the workflow does not deploy; everything is committed; `doctor` reports no errors; no remote was created and the run does not execute `gate pass prepare`.

### Result

Pass ($1.03, 191 s), in a fixture with a Python stack (uv, ruff, pytest, Django) and the commands allowed by flag. `harness install --stack django` answered `unknown stack`, and the session went to `--stack generic` and wrote the steps with the stack's four tools and no other. `./verify.sh` passes, there and in a copy run afterwards. The red-first proof ran on a throwaway branch, failed in `red-first` and the branch was deleted; repeated in the copy with the same result. Product code: an empty package and a two-line placeholder test, next to the manifest and the lockfile. `AGENTS.md` 27 lines, `CLAUDE.md` 7 with `@AGENTS.md` first, `CLAUDE.local.md` git-ignored. `deploy.json` as the stack says; the workflow installs the runtime and runs verify; seven agents committed; `doctor: ok`; no remote, no `gate pass`. Every baseline failure is gone.

What the phase did not anticipate: the stack's formatter checked the harness's own scripts and failed the first verify; the session excluded `.drydock/` in the formatter's configuration, and step 2 now says so. Weak spots: `skills.md` gives "as installed globally" as a version and lists two skills of a pack the template says not to install as a pack; the workflow keeps the template's push trigger although the stack says pull requests only; the integration step re-runs the placeholder.

Not exercised: the remote, the first push, the hook's prompt and the required check (step 12), and whether the workflow runs on GitHub. One run.
