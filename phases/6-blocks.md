# Phase 6: blocks

## Purpose
Turn the slice's task list into blocks: units of work small enough for one implementer and one review, each routed to a tier.

## Inputs
- `specs/<slice>/tasks.md`: the tasks, in Spec Kit checklist format (`- [ ] T001 …`).
- `.drydock/routing.json`: `max_tasks` per tier.
- The constitution: module and layer boundaries.

## Steps
1. Score every task from 0 to 2 on each of five dimensions. Compute the tier from the scores; do not judge it by feel.

   | Dimension | 0 | 1 | 2 |
   |---|---|---|---|
   | `novelty` | pattern already in the repo | variation of a pattern | new design or algorithm |
   | `scope` | one module, one layer | 2–3 modules or layers | cross-cutting |
   | `risk` | reversible, no data | touches data or public contracts | money, auth, concurrency, destructive migrations |
   | `testing` | pure unit | integration | E2E, infrastructure or time |
   | `ambiguity` | closed spec | one assumption to confirm | open design decisions |

   Total 0–3 is T1, 4–6 is T2, 7–10 is T3. `risk` of 2 forces at least T2. A block's tier is the tier of its highest task.
2. Group tasks of the same tier into a block, in dependency order, up to that tier's `max_tasks`: from the same module, or from neighbouring ones (the same layer, or one that calls the other). Each block must end with a green `./verify.sh` and a diff a reviewer can read in one sitting.
   - A task that only validates the whole slice (Spec Kit's Polish checks) belongs in `quickstart.md`: tell the user and send it back to phase 5.
   - A block whose result cannot run on this machine says in its title how it will be exercised (a simulation `stack.md` names, or the target), or waits for the target.
   - Before the first block that deploys, run each tool the deploy scripts call on a clean target or its stand-in; a missing one is added to the provisioning task.
   - A block that writes a guide: its implementer runs every command of the guide on the target and settles every «to check» it can.
3. Give a block a `depends_on` entry only when it needs another block's code. Blocks with no real dependency stay independent.
4. Write `.drydock/blocks.json`:

   ```json
   {"version": 1, "slice": "<slice>", "tasks_file": "specs/<slice>/tasks.md",
    "blocks": [{"id": "B01", "title": "…", "tier": "T1", "tier_override": null, "depends_on": [],
                "status": "pending", "tasks": [{"id": "T001", "score": {"novelty": 0, "scope": 0, "risk": 0, "testing": 0, "ambiguity": 0}}]}]}
   ```

   Ids are `B01`, `B02`, … and never repeat in a project: a later slice continues after the last id in `.drydock/metrics.jsonl`, because the id names the block's branch and PR. Every task in `tasks.md` goes in exactly one block. To raise a block above its computed tier, set `tier` and put the reason in `tier_override`. A tier is never lowered.
5. Run `drydock.py blocks validate` and fix what it reports until it exits 0.
6. Show the plan as a table (block, tier, tasks, each task's scores, reason for the tier) and stop. A block whose tasks need something the brief still marks `[assumed]` or open is shown as blocked, with the question for the user.

## Outputs
`.drydock/blocks.json`, uncommitted: the first `block start` commits it.

## Gate
`blocks validate` exits 0 and the user approves the plan. Then `drydock.py gate pass blocks`.

## Common mistakes
Seen in the baseline run without this skill (`scenarios/06-blocks.md`):
- Inventing tier meanings ("T3 is money code") instead of computing the tier from the five scores.
- One block per task. Same tier and same or neighbouring module belong together, up to `max_tasks`; the pilot's slice 0 had 14 blocks for 19 tasks, each with its own PR, review and CI run.
- Chaining every block to the previous one. A false dependency serializes work that could run in any order.
- Ids like `B1`. The format is `B01`.
