# Phase 8: review

## Purpose
Have a reviewer with a clean context examine the whole product, let the user decide each finding, and close the project on what is deployed.

## Inputs
- The base branch, deployed: `drydock.py deploy` passed for its head when the last slice closed.
- Every `specs/<slice>/spec.md` and `tasks.md`, `docs/drydock/brief.md`, `docs/drydock/stack.md`, the constitution.
- The `drydock-final-reviewer` agent. How to dispatch it is in the adapter.

## Steps
1. From the base branch, level with `origin`: `git switch -c chore/close`. Everything this phase writes goes on that branch.
2. Dispatch the final reviewer with the base branch's commit, the paths of the brief, the stack, the constitution and the `specs/` folder, and today's date. Nothing else: not your view of the product, not the history of the blocks, not `pending.md` (step 5 compares it afterwards). You do not review in its place.
3. `drydock.py clean-clone`: verify on what git has, without this machine's files. Then start the product from a fresh `git clone` of this repository in a temporary directory, with the command `AGENTS.md` gives, and note what happened. Reasoning about a fresh start is not a fresh start.
4. `drydock.py doc new final-review` and fill the file it prints, `docs/drydock/final-review-<slice>.md`. Earlier slices' reviews keep their names, because other documents cite them:
   - Traceability: one row per requirement of every spec, with its test or **none**. A requirement without a test is also a finding.
   - Findings: in the reviewer's words and order, with its severity (blocker, major, minor) and `file:line`. A finding without evidence goes back to the reviewer.
   - Deletion list, clean clone, and whether the reviewed commit is the deployed one.
   Commit it on `chore/close` as it is (`docs: final review, decisions open`), so the report survives the session.
5. Compare the report with `docs/drydock/pending.md`. Each open item the report does not cover goes at the end of the findings table, marked «from pending.md», with Decision `open`.
6. Every Decision starts as `open`. Walk the user through the findings, blockers first, one at a time, and record each answer: `fix`, `pending`, or `accepted: <reason>`. A limit the product "can live with" is the user's to accept, not yours and not the reviewer's. Before each answer:
   - A proposed fix that names a code location is checked against the code; say what you found. Reviewers name the wrong place too.
   - A leftover state is followed through the next deploy and the next rollback before anyone calls it harmless.
   - A fix that touches the target's configuration is tried on the target first when that is cheap and reversible, with the before and after recorded.
   - A finding that only needs a check can be closed by running it: record the command, its output, and what it covers and does not cover.
   - Before the user decides `accepted: <reason>`, dispatch the final reviewer again (a new dispatch) with only the finding, the reason and the repository path. It answers whether the reason holds, with `file:line`. Show its answer next to the decision.
7. If any finding is `fix`: commit the decisions, then `drydock.py gate pass review --next specs`. It reopens the flow for a correction slice: its input is the `fix` rows of this review, and phase 5 gives it a new slice id. The fixes are specified, built in blocks and deployed like any slice, and this phase runs again afterwards. Nothing is fixed here.
8. If none is `fix` and no blocker is `open`: write the Retro with the user, commit (`docs: final review`), and `drydock.py gate pass review`. It checks the deploy evidence of the base branch's head and the clean clone. Commit the closed state and open the pull request; the user merges it. It is not deployed again: it changes only documents and state.

## Outputs
`docs/drydock/final-review-<slice>.md` and the closed state, merged through a pull request from `chore/close`. Or a correction slice.

## Gate
No blocker has Decision `open`, no finding is `fix`, the user approves closing. Then `drydock.py gate pass review`, which refuses without a passing deploy for the base branch's head or when verify fails in a clean clone.

## Common mistakes
Seen in the baseline run without this skill (`scenarios/08-review.md`):
- Reviewing in its own session, after reading everything, with no second pair of eyes.
- Deciding for the user: a section of "accepted limits" (anyone can act as the owner, a member can borrow from themselves) and fixes marked "optional".
- A missing test ranked fourth of six and not blocking, below findings nobody asked about.
- "Fails on a fresh clone" shown from an empty directory, never from a clone.
- Nothing about what is deployed or whether it is the commit under review.
- A private severity scale and half the findings without `file:line`.
