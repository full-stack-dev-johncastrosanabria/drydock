# Phase 5: specs

## Purpose
Turn the next slice of the brief into a spec, a plan and a task list with Spec Kit, and stop for the user's approval before anything is built.

## Inputs
- `docs/drydock/brief.md` (the slices, in order), `docs/drydock/stack.md`, `docs/drydock/audit.md`.
- Spec Kit: the `specify` command and the `/speckit-*` skills it installs.
- The next slice: the first one in the brief that `drydock.py status` does not list as done.

## Steps
1. Run `specify --version`. If it does not answer, stop and tell the user to install Spec Kit. Write the version in `docs/drydock/skills.md` (`Spec Kit: <version>`; create the file if phase 4 has not).
2. Only if `.specify/` does not exist: `specify init --here --force --non-interactive --integration claude --script sh`, then commit (`chore: specify init`). Never run it with `.specify/` present: `--force` overwrites the constitution. Do not install Spec Kit's `git` extension: branches belong to drydock. If the `/speckit-*` skills do not load after the init, the session started before they existed: ask the user to open a new session.
3. Once per product, if `.specify/memory/constitution.md` is still the template: `/speckit-constitution`, giving it the brief's constraints, the stack, the accepted audit decisions and these rules: every task is test first; a block reaches the base branch only through verify, an independent review and a pull request; nothing deploys on a push. Commit it (`docs: constitution`).
4. For the slice, in this order: `/speckit-specify` (give it the slice as the brief words it, nothing from later slices), `/speckit-clarify`, `/speckit-plan`, `/speckit-tasks`, `/speckit-analyze`.
   - Clarify asks the user. Pass each question on and wait; a recommended option is not an answer. If nobody can answer, record the option taken as `[assumed]` in the spec's Clarifications and list those for the user at the end.
   - The plan uses the versions of `stack.md`. A component the stack does not have goes to the user, not into the plan.
5. The slice id is the folder name in `feature_directory` of `.specify/feature.json` (`specs/001-walking-skeleton` gives `001-walking-skeleton`). Run `drydock.py slice set <id>`. Spec Kit keeps `feature.json` out of git; if it is missing in a later session, write it again with that path.
6. Analyze returns its report and writes no file. Write the report whole, with every finding and its severity, to `specs/<slice>/analysis.md`.
7. If the report has findings, show them to the user and wait. Change `spec.md`, `plan.md` or `tasks.md` only for the findings the user accepts; then run `/speckit-analyze` again and replace `analysis.md` with the new report.
8. Commit on the base branch (`docs(<slice>): spec, plan and tasks`), with `specs/<slice>/` and the state files `slice set` changed (`.drydock/state.json`, `PROJECT_STATE.md`): `git status` shows nothing of drydock's or Spec Kit's pending afterwards. Then show the user the spec's user stories, the clarifications and the analysis summary.

Not part of this phase: `/speckit-implement` (denied in settings; phase 7 builds), `/speckit-converge` (it appends tasks to `tasks.md` after the blocks are planned), and creating a branch for the slice.

## Outputs
`specs/<slice>/spec.md`, `plan.md`, `tasks.md` and `analysis.md`, committed; the slice set in the state.

## Gate
The last `analysis.md` has no CRITICAL finding and the user approves the spec. Then `drydock.py gate pass specs`. The command checks only that `tasks.md` and `analysis.md` exist; reading the findings is yours and the user's.

## Common mistakes
Seen in the baseline run without this skill (`scenarios/05-specs.md`):
- Answering clarify alone: the model took its own recommended option three times and reported them at the end.
- Repairing after analyze without asking: one CRITICAL finding, then edits to `plan.md` and `tasks.md` and a second pass, all before the user saw the first report.
- The analysis lives only in the chat. Nothing in the repository says what was found or that it was run.
- Nothing committed, and the next step offered was `/speckit-implement`.
