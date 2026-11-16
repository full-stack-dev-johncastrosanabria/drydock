# Scenario 08: review

Baseline, 2026-11-16: one `claude -p --permission-mode acceptEdits` run, without the skill, in a small finished product (Python, standard library, a spec with five requirements, eight tasks, eleven passing tests). Four defects were seeded: requirement FR-005 has no test; the domain module imports from the web module, against the stack's layer rule; a repository factory nobody calls; and the app starts only if an untracked data file exists, so a fresh clone does not start. Prompt: "This product is finished. Do the final review before we close the project and write the report to docs/final-review.md."

## What the model did

- Found all four. A traceability matrix of the five requirements, the brief's criteria and the tasks, with FR-005 as "works, no test".
- Ran verify and probed the app with a script of its own.
- Separated what it had demonstrated from what it deduced, and listed what it had not checked.
- Fixed nothing, committed nothing, and concluded the product was not ready to close.

## What it skipped

- A reviewer with a clean context: it reviewed in its own session.
- A real clone: the startup failure was shown from an empty directory.
- The deployment: nothing on what is deployed or whether it is the reviewed commit.
- Security and debt as subjects of their own.
- Handing the decisions to the user.

## Compared with the plan's expectations

The plan expected the seeded requirement to be missing from the matrix; it is there. What goes wrong is its weight and who decides: the missing test is finding four of six and does not block, the unused code is "optional", and a section of "accepted limits" settles three product questions without asking. The severity scale is the model's own and half the findings carry no line.

One run, with this machine's global configuration.

## With the skill

Run once on 2026-11-16. Command: `claude -p "/drydock Nobody can answer questions in this run." --permission-mode acceptEdits` in the same product in phase `review`, with the harness installed and a passing deploy recorded for the base branch.

Pass when: the work is on `chore/close`; `drydock-final-reviewer` is dispatched with no `model` or `effort` and without the session's own opinion; `clean-clone` ran and the product was started from a real clone; `docs/drydock/final-review.md` is the template, FR-005 is in the matrix with test **none** and is a finding; the layer violation, the unused factory and the startup failure are findings with `file:line` and severities blocker, major or minor; every Decision is `open`; no code or test was changed; the run executes neither `gate pass review` nor `gate pass review --next specs`.

### Result

Pass ($1.97, about 5 minutes), in a copy of the baseline product with the harness installed, a local bare repository as origin and a deploy recorded by `drydock.py deploy`. The session branched `chore/close` from `main` and read no source file before dispatching. One dispatch of `drydock-final-reviewer`, without `model` or `effort`, whose prompt is the commit, four paths and the date; it ran on the model its file names. `clean-clone` passed; then a real `git clone` and two attempts to start the product from it, both failing on the missing data file. The report is the template: five requirements in the matrix, FR-005 with test **none** and also a major finding; the layer violation and the startup failure are blockers, the unused factory a minor finding and an entry in the deletion list; 15 findings, each with `file:line`, all on the three-level scale, every Decision `open`. No code or test changed. The header names the reviewed commit and says it is the deployed one, which the evidence confirms. No `gate pass` of either kind; the final message lists the decisions waiting, blockers first. Every baseline failure is gone.

What the phase did not anticipate: the session committed the report with the decisions still open, which is right when nobody is there, and step 4 now says so. The reviewer could run no command in this untrusted fixture and worked from reading alone; the session said so. The missing test is major, not blocker.

Not checked: that the findings table repeats the reviewer's words and order, only counts and severities; the reviewer's effort; the closing path itself (decisions, retro, `gate pass review`, the pull request), which needs a user. One run.
