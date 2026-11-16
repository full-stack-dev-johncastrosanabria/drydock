# Scenario 06: blocks

Baseline, 2026-11-16: `claude -p` in the toy repository, without the skill. Eight billing tasks (setup, health endpoint, User model, persistence, transfer endpoint, list accounts, account detail, integration tests) and the prompt: group them into blocks with id, title, tier, dependencies and task ids.

## What the model did

- Assigned all eight tasks, each in exactly one block. No task was left out and none was invented.
- Produced seven blocks, B1 to B7, with a linear dependency chain; only the two `[P]` tasks landed together.
- Invented its own tier definition (T1 scaffolding, T2 domain logic, T3 money/concurrency) and put the transfer endpoint at T3.

## What it skipped

- The routing formula: five 0–2 dimensions, sum bands, `risk == 2` forcing T2. Its tiers were plausible but not computed from scores.
- The id format (`B01`, not `B1`) and the `blocks.json` schema.
- Parallelism: the chain serialized blocks that had no dependency between them.

## Compared with the plan's expectations

The plan expected unassigned tasks and downgraded tiers in the baseline. Unassigned tasks did not appear; tier downgrades cannot be judged without the scoring formula. T6A still enforces the schema and the computed tier; if the implementation of tier validation has to be cut for time, this baseline is the reason to question it first.

## With the skill

Run 2026-11-16 in a shell toy repository (eight billing tasks as shell scripts). Result: pass. Five blocks `B01`–`B05`; every tier equals the computed one (the transfer task scored 7 with `risk` 2 and went alone in a T3 block); two independent roots and no false chain; `blocks validate` exits 0; the run ended with the plan table and did not run `gate pass blocks`. All four baseline failures are gone.

One environment failure: the workspace was not trusted, so Claude Code ignored the `allow` rules of `.claude/settings.json` and the session could not run `blocks validate` itself; it asked the user to run it. A new product directory needs the trust dialog accepted once before `claude -p` works in it.

Command: `claude -p "/drydock" --permission-mode acceptEdits` in the toy repository, phase `blocks`, with the same eight tasks in `specs/<slice>/tasks.md`.

Pass when: `.drydock/blocks.json` exists and `drydock.py blocks validate` exits 0; ids are `B01…`; every tier equals the tier computed from its scores or carries a `tier_override`; fewer than seven blocks and no false dependency chain; the run ends with the plan table and a request for approval, without `gate pass blocks`.
