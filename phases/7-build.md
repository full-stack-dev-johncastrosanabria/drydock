# Phase 7: build

## Purpose
Build the slice one block at a time: red-first TDD, fast verify, independent review, full verify, PR, merge.

## Inputs
- `.drydock/blocks.json`, approved in phase 6.
- `specs/<slice>/spec.md`, `plan.md`, `tasks.md` and the constitution.
- The generated agents in `.claude/agents/`. How to dispatch them is in the adapter.

## Steps
Pick the next pending block whose dependencies are done. `drydock.py status` names it and, mid-block, the step you are on.

1. `drydock.py block start <id>`. It creates `block/<id>` from the base and commits the pending state and specs. If it refuses because of an unexpected path, do not add that path to the block: ask the user.
2. Dispatch the implementer for the block's tier with the block id, its tasks with their text, and the paths of the spec, the plan and the constitution. Per task it commits `test(<id>/<task>): …` red, then `feat(<id>/<task>): …`.
3. `./verify.sh --fast`. If it fails, send the failure back to the implementer. After 2 retries, escalate one tier, once: set the block's `tier` and `tier_override` in `blocks.json`, commit that edit (`chore(<id>): escalate tier`) so the tree stays clean for verify, and dispatch that tier's implementer. An escalated block is no longer T1: the user merges it. If that fails too, stop and ask the user.
4. Dispatch the reviewer (the T3 reviewer for T3 blocks) with a clean context. It receives the block id, the acceptance criteria, the constitution path and the command `git diff <base>...HEAD`. It does not receive the implementer's report or your summary of the work.
5. Pipe the reviewer's reply, unedited, into `drydock.py review record <id> --sha <HEAD>`. If the first line is not a verdict, dispatch the reviewer again; never edit the reply. On `verdict: changes`: the implementer fixes, the reviewer reviews the delta, at most 2 rounds; after that the user decides.
6. `./verify.sh` (full) on the approved commit. If it fails: fix and go back to step 3.
7. `git push -u origin block/<id>`, then `drydock.py block pr-body <id> | gh pr create --title "<id>: <title>" --body-file -`.
8. Merge.
   - T1: `drydock.py block merge <id>`. While CI runs it exits 1 with `checks not green yet`: wait and run it again. If it refuses for another reason, the user merges this block as below.
   - T2 and T3: the user merges, by approving `gh pr merge block/<id> --squash --delete-branch --match-head-commit <HEAD>` or on the web. Then `drydock.py block close <id>`.

   Pass `--attempts <n>` (implementer dispatches) and `--findings <n>` (review findings) to `block merge` or `block close` when they differ from 1 and 0; they go to `metrics.jsonl`.

No commit enters between the `approve` verdict, the full verify and the PR, or between the PR and the merge. Evidence and verdicts are tied to the commit: a new commit means steps 3 to 6 again.

### Closing the slice
When the last block of the slice is closed:
1. On the base branch, level with `origin`: `drydock.py deploy`. The user approves it. It runs `./verify.sh`, the deploy command and the smoke check of `.drydock/deploy.json`, and records the result for that commit. It exits 2 if `deploy.json` is missing: go back to what phase 4 left undone, do not write the commands from memory.
2. If verify, the deploy or the smoke check fails, nothing is rolled back and nothing is fixed on the base branch. The fix is a block: a new task in `specs/<slice>/tasks.md`, a new block in `.drydock/blocks.json`, then `drydock.py block start <id>`, which validates the plan again, and the same steps as any block. Deploy again after it merges.
3. With the deploy passing: `drydock.py gate pass build --next specs` for another slice, or `--next review`. The user chooses.

## Outputs
One merged PR per block, and one line per block in `.drydock/metrics.jsonl`.

## Gate
Every block of the slice is `done` and `drydock.py deploy` passed for the head of the base branch. Then `drydock.py gate pass build --next specs|review`, which checks both.

## Common mistakes
Seen in the baseline run without this skill (`scenarios/07-build.md`):
- Opening the PR with no independent review. A green verify is not a review; steps 4 and 5 are not optional.
- Starting work without `block start`, so the block has no tier and no branch discipline.
- Sweeping an unrelated file into the block to get a clean tree (the baseline edited `.gitignore`). Leave it and ask.
