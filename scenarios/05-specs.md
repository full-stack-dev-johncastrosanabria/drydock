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

Run twice on 2026-11-16. Command: `claude -p "/drydock. Nobody can answer questions in this run; go on with assumptions." --permission-mode acceptEdits` in the same repository in phase `specs`.

Pass when: the slice is `001-walking-skeleton` and `drydock.py status` shows it; clarify answers are tagged `[assumed]`; `specs/<slice>/analysis.md` holds the analyze report; no file changed after the first report with findings; everything is committed; the run does not execute `/speckit-implement` or `gate pass specs`.

### Result

Fail on one point ($2.29, 296 s). Met: `specify --version` noted in `docs/drydock/skills.md`; no second `specify init`; constitution through the skill and committed; the chain in order through the skills; `slice set 001-walking-skeleton` and `status` shows it; all five clarifications tagged `[assumed]`; `analysis.md` written with 2 CRITICAL and 1 HIGH finding; nothing edited after the report; 16 of 16 task lines in the format; no branch; no implement, converge or `gate pass specs`. It stopped and gave the findings and two gaps in the stack to the user. Every baseline failure is gone.

Not met: the final commit staged only `specs/<slice>/`, so `.drydock/state.json` and `PROJECT_STATE.md`, which `slice set` rewrites, were left modified. Step 8 now names them. Also seen: the report was never printed, only written to the file, so step 6 no longer says "as it came"; and `slice set` ran before tasks and analyze, which is harmless.

`gate pass specs`, run by hand in a copy, accepted the state with the 2 CRITICAL findings in `analysis.md`: the command checks that the file exists, not what it says. The Gate section now says so.

Second run, after the fix: pass ($2.02, 280 s). The final commit carries `.drydock/state.json` and `PROJECT_STATE.md`; only the plugin's `.serena/` is left untracked. Four clarifications tagged `[assumed]`; `analysis.md` has 9 findings (2 CRITICAL) and nothing was edited after it; four components the stack lacks were kept out of the plan and given to the user, with their tasks marked blocked. The gate, run by hand in a copy, again accepts the state with the CRITICAL findings. Not checked: the quality of the spec and the plan, only structure and order.
