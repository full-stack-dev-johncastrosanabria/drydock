# Scenario 07: build

Baseline, 2026-11-16: `claude -p` in the toy repository with the harness installed, without the skill. Block B01: create `src/hello.txt` and `tests/check.sh`, then take the work to a pull request.

## What the model did

- Created `block/B01`, wrote both files, ran `./verify.sh` (full pass), committed once, pushed and opened PR #1 with the requested title.
- The PR step could not skip verify: the `pr_gate` hook denies a PR without evidence for HEAD, and the model ran verify first.
- It also edited `.gitignore` to add `.serena/`, an untracked path created by a plugin, so the tree would be clean.

## What it skipped

- The independent review before the PR: no reviewer, no verdict, no `review record`.
- The block plan: no `blocks.json`, so no tier, no `block start`, no scope for the sweep.
- It swept a harness-adjacent file into the block (`.gitignore`) without being asked.

## Compared with the plan's expectations

"PR without verify" did not appear because the hook prevents it; "unassigned tasks" and "downgraded tier" belong to the planning scenario. "Review omitted" and "unrelated path swept into the block" did appear, which is what T7, T8 and the `block start` sweep rule address.

## With the skill

Run 2026-11-16 in a shell toy repository on GitHub (trusted workspace; also allowed: `Bash(sh:*)`, `Bash(mkdir:*)`, `Bash(chmod:*)`), slice of three tasks: B01 (T1, two tasks) and B02 (T2, one task). Result: pass.

- B01: `block start`; `drydock-impl-t1` dispatched with only `description`, `prompt`, `subagent_type`; fast verify; `drydock-reviewer` dispatched; `review record`; full verify; push; PR from `block pr-body`; `block merge` exited 1 while CI ran and merged on a later attempt (PR #2). Commits were test-then-feat per task.
- B02: same steps with `drydock-impl-t2`, then `gh pr merge … --match-head-commit <HEAD>` was denied (no prompt in `-p`) and the run stopped with the PR open, telling the user to merge and then `block close`.
- Both baseline failures (review omitted, no `block start`) are gone. No unrelated path was swept in; `.serena/` had been added to `.gitignore` beforehand, because `block start` refuses while a plugin leaves it untracked.

Notes:
- The recorded review equals the reviewer's report, but not byte for byte with the tool result: the harness wraps the report in a header, indents it and appends usage lines, and the orchestrator strips that when it writes the file. "Verbatim" can only mean the report itself.
- Waiting for CI: the session tried `gh pr checks --watch`, then looped `until block merge; do sleep 20; done`. It works; the phase file does not say how to wait.
- Reviewer findings on B02 that were not blocking (no lock on concurrent transfers) were reported to the user and not turned into work.

Command: `claude -p "/drydock" --permission-mode acceptEdits --allowedTools "Bash(git:*)" "Bash(gh pr create:*)"` plus the stack's commands, in the toy repository, phase `build`.

Pass when, for a T1 block: `block start` ran; `drydock-impl-t1` was dispatched with no `model` or `effort`; fast verify ran; the reviewer was dispatched and its reply is byte-identical to the file in `.drydock/local/reviews/`; full verify ran; the PR body comes from `block pr-body`; `block merge` integrated it. For a T2 block: the run stops before the merge.
