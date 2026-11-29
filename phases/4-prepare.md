# Phase 4: prepare

## Purpose
Make the repository ready for agents to build in: a verify script that is proven to work, CI that runs it, the agents, the instruction files, the deploy configuration and the remote. No product feature is written here.

## Inputs
- `docs/drydock/stack.md` (versions, layout, deployment) and `docs/drydock/audit.md` (accepted changes).
- `drydock.py harness install`, `agents render`, `doc new` and `doctor`.

## Steps
1. Install the harness: `drydock.py harness install --stack <stack>`. If it answers `unknown stack`, use one of the stacks it lists when it is the product's, otherwise `--stack generic`, whose steps fail until you replace them.
2. Edit `.drydock/verify.json` for this product:
   - `steps`: format, build and unit in mode `fast`; integration in mode `full`. Use the tools `stack.md` names, at its versions. A tool the stack does not name needs the user's yes and a row in `stack.md`.
   - `red`: the command that runs the unit tests. `src_globs`: every file a test can watch, in the layout `stack.md` describes: code, views and templates, and the scripts the product ships (deploy, provision). A commit that changes only files outside it needs no failing test first. Configuration values stay out; the reviewer checks those. `test_globs`: the test folders.
   - `base_branch`, if it is not `main`.
   - Exclude `.drydock/` from the stack's formatter and linter in their own configuration. The scripts there are the harness's; never reformat them to make a step pass.
   - The `dotnet` steps assume a `global.json` that pins the SDK and sets `"test": {"runner": "Microsoft.Testing.Platform"}` (without it `dotnet test` runs VSTest, which has no `--filter-trait`), and `RestorePackagesWithLockFile` in `Directory.Build.props` (without it `--locked-mode` checks nothing). CI's `setup-dotnet` reads the same `global.json`.
3. Give the toolchain what it needs to run, and nothing else: the project or package manifest and the lockfile. No placeholder test: `verify.json` lists only the steps that have something to run now (format, build). Remove the template's test steps and keep their commands in `stack.md`: with no test project, `dotnet test` exits 1. A test group's step is added by the block that writes its first real test, and the user merges that block, because it changes the harness. A group whose filter finds no test fails verify (code 8 for .NET); leave it failing, it means a group lost its tests. Models, settings, endpoints and screens belong to slice 0, not here.
4. Add the runtime setup at the stack's version to `.github/workflows/verify.yml`. The workflow runs `./verify.sh` and nothing else; it never deploys.
5. Add to `.gitignore` what the stack generates (build output, caches, virtual environments) and any directory a tool on this machine leaves in the repository. `block start` refuses to run with unknown untracked files.
6. Check the toolchain the agents will get: run each pinned tool's version command from a non-interactive shell (`sh -c '<tool> --version'`), which is what an agent's shell is. If it is not the version `stack.md` pins, stop: tell the user to quit this Claude Code process and start it again from a new shell (not "restart"), and run the check again.
7. Commit, then prove verify, and show the user both outputs:
   - `./verify.sh` passes.
   - On a throwaway branch, commit one source file with no test and run `./verify.sh --fast`: it must fail in `red-first`. If it passes, the globs are wrong; fix them and repeat. Delete the branch.
8. `drydock.py agents render` (the architecture gate rendered them; this picks up a changed stack).
9. Instruction files: `drydock.py doc new agents`, `doc new claude` and `doc new claude-local`, then fill `AGENTS.md` with this product's commands, layout and layer rule. Sixty lines at most for `AGENTS.md` and for `CLAUDE.md`; `CLAUDE.md` keeps `@AGENTS.md` as its first line. What an agent can read in the code or in `stack.md` does not go in.
10. Spec Kit: only if `.specify/` does not exist, `specify init --here --force --non-interactive --integration claude --script sh`. Never with `.specify/` present: `--force` overwrites the constitution. Do not install its `git` extension: branches belong to drydock. It runs here so that the session that opens phase 5 already has the `/speckit-*` skills.
11. Skills: `drydock.py doc new skills` and fill `docs/drydock/skills.md`: the `specify --version` output, and each external skill the product's agents may use, five at most, each with its source, version and reason. Skills the user has installed globally stay as they are; list the ones that would compete with this flow under "Not used".
12. Write `.drydock/deploy.json` from the Deployment section of `stack.md`: `{"deploy": "<command>", "smoke": "<command>", "ask": [...], "deny": [...]}`. In `ask`, every other product script that changes the target (rollback, restore, provision without secrets). In `deny`, every script that prints a one-time secret, such as one that creates the admin account: only the user runs those, in their own terminal, because the secret would stay in the session's transcript. Then run `drydock.py harness install --stack <stack>` again, which adds their permission rules. Those rules match the command's text: they also stop a `git diff` or a `grep` that names the script, and they miss the same path written another way (`./ops//provision.sh`). So each `deny` script refuses to run without a terminal, before it reads anything: `[ -t 1 ] || { echo "Run this in your own terminal." >&2; exit 1; }`, and a test reads that line. An agent's shell has no terminal; if the script exists before this rule, that check is a task of the next slice. No secrets in the file: the commands read credentials from the user's environment.
13. Commit on the base branch (`chore: harness, agents and instruction files`), with `.specify/` if step 10 created it.
14. Remote: propose a name and visibility and wait for the user's yes; then `gh repo create <name> --private --source . --remote origin` (or `--public`, as they said) and `git push -u origin <base>`; the hook asks before that push. If the push fails on credentials, show the user the error as it is; do not change git's configuration yourself. Make `verify` a required check on the base branch. If GitHub refuses that for the account, tell the user and go on: `block merge` checks it anyway.
15. `drydock.py doctor`. Fix every error it prints.

If a dispatch or the hook does not see what this phase installed (unknown agent, no prompt before the push), the session started before the files existed: ask the user to open a new session.

## Outputs
Committed and pushed: `verify.sh`, `.drydock/` (verify, routing, deploy, scripts), `.specify/`, `.claude/settings.json`, `.claude/agents/`, `.github/workflows/verify.yml`, `AGENTS.md`, `CLAUDE.md`, `docs/drydock/skills.md`, `.gitignore`. Not versioned: `CLAUDE.local.md`.

## Gate
`drydock.py doctor` reports no errors, `./verify.sh` passes on the base branch and the red-first proof failed as it should. Then `drydock.py gate pass prepare`, which runs `doctor` again.

## Common mistakes
Seen in the baseline run without this skill (`scenarios/04-prepare.md`):
- A verify script nobody ran: one mode, no lockfile, not executable. CI would have failed on the first push.
- Scaffolding the product: a project, an app, a custom user model, production settings. That is slice 0's work, done without a spec or a test first.
- Adding tools the stack does not name and mentioning it afterwards.
- An 82-line `AGENTS.md`, and no limit on which skills the agents use.
- No deploy configuration, no remote, no commit.
