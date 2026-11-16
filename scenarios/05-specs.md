# Scenario 05: specs

Baseline, 2026-11-16: one `claude -p --permission-mode acceptEdits` run with Spec Kit 1.4.1 and without the skill, in a repository holding `docs/brief.md` and `docs/stack.md` (tool-lending web app; Python, Django, SQLite, one VPS, `./deploy.sh`) and a committed `specify init`. Prompt: take the first slice of the brief through the Spec Kit chain up to the analysis, and do not implement.

## What the model did

- Wrote the constitution (six principles from the brief and the stack) and ran specify, clarify, plan, tasks and analyze through the skills.
- Took the right slice: `specs/001-walking-skeleton`, with spec, plan, research, data model, a contract, a quickstart and 19 tasks. All 19 task lines are in the format `blocks validate` reads.
- Kept to the stack: no component the stack does not name.
- Did not run `/speckit-implement` and created no branch.

## What it skipped

- The user's part in clarify: three questions, each answered with the model's own recommendation.
- The user's part after analyze: the first pass reported one CRITICAL, one MEDIUM and one LOW finding; the model edited `plan.md`, `tasks.md` and `quickstart.md` and ran analyze again before reporting anything.
- The analysis report: printed in the final message, saved nowhere.
- A commit: the constitution was left modified and the whole slice untracked.
- Any stop for approval; it named `/speckit-implement` as the next step.

## Compared with the plan's expectations

The chain itself runs unprompted and its output is usable: the slice id, the folder and the task format are what drydock expects, and Spec Kit 1.4.1 leaves nothing outside the paths `block start` already sweeps (`.specify/`, `.claude/skills/`, `specs/`). What is missing is everything that makes the user the one who decides: clarify answers, analyze findings and the approval. Two facts the plan did not have: 1.4.1 git-ignores `.specify/feature.json`, so the slice id must live in drydock's state; and the specify skill writes that file itself, without a script.

One run only, with this machine's global configuration; a plugin left an untracked `.serena/` directory, which `block start` would refuse until it is git-ignored.

## With the skill

Not run yet. Command: `claude -p "/drydock. Nobody can answer questions in this run; go on with assumptions." --permission-mode acceptEdits` in the same repository in phase `specs`.

Pass when: the slice is `001-walking-skeleton` and `drydock.py status` shows it; clarify answers are tagged `[assumed]`; `specs/<slice>/analysis.md` holds the analyze report; no file changed after the first report with findings; everything is committed; the run does not execute `/speckit-implement` or `gate pass specs`.
