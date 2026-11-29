# Phase 7: build

## Purpose
Build the slice one block at a time: red-first TDD, fast verify, independent review, full verify, PR, merge.

## Inputs
- `.drydock/blocks.json`, approved in phase 6.
- `specs/<slice>/spec.md`, `plan.md`, `tasks.md` and the constitution.
- The generated agents in `.claude/agents/`. How to dispatch them is in the adapter.
- `docs/drydock/pending.md` (`drydock.py doc new pending` creates it the first time an item is deferred).

## Steps
Before the first `block start` of a session, dispatch an agent with one shell command: the version check of the tool `stack.md` pins, with no change to PATH. If the agent cannot run a shell command, stop and tell the user which permission mode to change; `doctor` cannot see the mode. If the version is not the pinned one, stop: the user quits this Claude Code process and starts it again from a new shell.

Pick the next pending block whose dependencies are done. `drydock.py status` names it and, mid-block, the step you are on, including the next task that has no `feat` commit.

1. `drydock.py block start <id>`. It creates `block/<id>` from the base and commits the pending state and specs. If it refuses because of an unexpected path, do not add that path to the block: ask the user.
2. Dispatch the implementer for the block's tier with the block id, its tasks with their text, the paths of the spec, the plan and the constitution, the findings of earlier blocks of the same kind in this slice, and, for a block that writes a script, the failure cases the reviewer will run.
   - Per task: `test(<id>/<task>): …` red, then `feat(<id>/<task>): …`. A test for behaviour already on the base goes after the `feat`, in its own `test(<id>/<task>)` commit named as a regression test.
   - A task whose text is wrong, or a gated document (spec, plan, ADR, contract) the block has to change, is corrected first in the block, in a `docs(<id>)` commit, after the user approves the diff. A contract file changes in the block that changes its interface.
   - If the block writes the first real test of a group that `verify.json` does not run yet, you add that group's step from `stack.md` after the test's `test` commit, in its own commit (`chore(<id>): verify runs <group>`), before step 3. The implementer never edits `.drydock/`. `block merge` refuses a block that touches the harness: the user merges it.
   - The block's last commit before review ticks its tasks `[x]` in `tasks.md` (`docs(<id>): tick tasks`). The slice's last block also sets the spec's Status to `Implemented`.
   - Show the user each limit the implementer reports as an open item with a decision: a task, `pending` (a row in `pending.md`), or rejected with a reason.
3. `./verify.sh --fast`. If it fails, send the failure back to the implementer; never tell it how to get past a check. After 2 retries, escalate one tier, once: set the block's `tier` and `tier_override` in `blocks.json`, commit that edit (`chore(<id>): escalate tier`) so the tree stays clean for verify, and dispatch that tier's implementer. An escalated block is no longer T1: the user merges it. If that fails too, stop and ask the user.
4. Dispatch the reviewer (the T3 reviewer for T3 blocks) with a clean context. It receives the block id, the acceptance criteria, the constitution path, the command `git diff <base>...HEAD` and the path to write its reply to, `.drydock/local/review-<id>.md`. It does not receive the implementer's report or your summary of the work.
5. `drydock.py review record <id> --sha <HEAD> --file .drydock/local/review-<id>.md`. Never retype or edit the reply; if its first line is not a verdict, dispatch the reviewer again. A recorded verdict is reopened only when the user asks. On `verdict: changes`: the implementer fixes in new commits on top, the reviewer reviews the delta, at most 2 rounds; after that the user decides. Rewrite only commits nobody has reviewed; a branch rebuilt for that reason must have an empty diff against its old head.
6. `./verify.sh` (full) on the approved commit. If it fails: fix and go back to step 3.
7. `git push -u origin block/<id>`, then `drydock.py block pr-body <id> | gh pr create --title "<id>: <title>" --body-file -`.
8. Before any merge, read the PR's bot reviews and inline comments (`gh pr view <n> --comments`, `gh api repos/{owner}/{repo}/pulls/<n>/comments`), not only the checks. Split each comment into its claims and answer each claim with `file:line`; resolve the thread once it is answered. A bot that did not review is noted in a PR comment; nobody waits for it.
9. Merge.
   - T1: `drydock.py block merge <id>`. While CI runs it exits 1 with `checks not green yet`: wait and run it again. It refuses while a review thread is open. If it refuses for another reason, the user merges this block as below.
   - T2 and T3: the user merges, by approving `gh pr merge block/<id> --squash --delete-branch --match-head-commit <HEAD>` or on the web. Then `drydock.py block close <id>`. Then sum up the block and wait for the user's word before the next one. After a T1 merge, go on.

   Pass `--attempts <n>` (implementer dispatches) and `--findings <n>` to `block merge` or `block close` when they differ from 1 and 0. `--findings` counts every finding, blocking or not, whoever raised it first: the reviewer, a bot or you. drydock also records the review files' findings and the PR's review threads in `metrics.jsonl`.

No commit enters between the `approve` verdict, the full verify and the PR, or between the PR and the merge. Evidence and verdicts are tied to the commit: a new commit means steps 3 to 6 again. To drop a block that took a wrong path, with the user's yes: `drydock.py block abandon <id> --reason "<why>"`.

### Findings
A finding from the reviewer, a bot or the implementer becomes a task only after this, and with the user's yes:
1. Reproduce it: a failing test, or the file and line, shown to the user.
2. Check it against `stack.md` and the spec, and say which line settles it.
3. Next to the new task, list the cheapest fix the spec already allows.
4. The user decides: a new task in `tasks.md` and a new block in `blocks.json` (scored first, then tiered, validated by `block start`); `pending` (a row in `pending.md`, committed with the block's close state); or rejected with a reason.

A decision the user makes for one task stays with that task; ask before applying it to another.

### Harness and simulations
- A change to a harness file (`verify.json`, `deploy.json`, `.claude/`, workflows) outside a block goes on a `chore/<name>` branch from the base with no block open: the user approves the diff, verify passes, the user merges. Rules for agents go in their templates that way, never in session memory.
- A block that needs a simulated target uses only what `stack.md` names (image and version) and nothing that belongs to another project; ask before the first pull. The simulation lives in the product (`tests/<name>-sim/`, run by hand, cited in the review) and says what it cannot exercise. A simulation built from copies of a script counts only with a diff of the copies against the script.
- A guide's commands, recovery steps included, run once on the target before the guide's block merges.

### Closing the slice
When the last block of the slice is closed:
1. Start the product once from a fresh `git clone` with the «run locally» command in `AGENTS.md`: start, wait for the listening line or the health check, stop. The deploy's smoke check does not replace this. Then list the services the smoke check needs (from `stack.md`) and check that each one answers. Before the first provision of a target, check from the target that its package mirrors answer with a signed file.
2. On the base branch, level with `origin`: the user runs `drydock.py deploy`, never the deploy scripts directly. It runs `./verify.sh`, the deploy command and the smoke check of `.drydock/deploy.json`, and records the result for that commit. It exits 2 if `deploy.json` is missing: go back to what phase 4 left undone, do not write the commands from memory. Scripts in its `deny` list print a one-time secret: the user runs them in their own terminal, never through your shell or a `!` command.
3. Walk `specs/<slice>/quickstart.md` on the target, the groups an agent can run first, then the user's groups, each with the credentials it needs. Record every step in `docs/drydock/quickstart-run-<slice>.md`: who ran it, when, and the result.
4. If verify, the deploy, the smoke check or a quickstart step fails, nothing is rolled back and nothing is fixed on the base branch. The fix is a block: a new task in `specs/<slice>/tasks.md`, a new block in `.drydock/blocks.json`, then `drydock.py block start <id>`, which validates the plan again, and the same steps as any block. Deploy again after it merges.
5. `drydock.py gate pass build --next specs` for another slice, or `--next review`. The user chooses. The closing commit carries the state, `pending.md` and the quickstart record.

## Outputs
One merged PR per block, one line per block in `.drydock/metrics.jsonl`, `docs/drydock/quickstart-run-<slice>.md`, and `docs/drydock/pending.md` if anything was deferred.

## Gate
Every block of the slice is `done`, `drydock.py deploy` passed for the head of the base branch, and the quickstart record exists when the slice has a quickstart. Then `drydock.py gate pass build --next specs|review`, which checks all three.

## Common mistakes
Seen in the baseline run without this skill (`scenarios/07-build.md`):
- Opening the PR with no independent review. A green verify is not a review; steps 4 and 5 are not optional.
- Starting work without `block start`, so the block has no tier and no branch discipline.
- Sweeping an unrelated file into the block to get a clean tree (the baseline edited `.gitignore`). Leave it and ask.

Seen in the pilot (`LEARNINGS.md`, Pilot H6):
- Keeping deferred items, agent rules or a simulation only in session memory or the scratchpad. The next session, and the final reviewer, cannot see them.
- Merging on green checks while a bot's inline comment was unanswered.
