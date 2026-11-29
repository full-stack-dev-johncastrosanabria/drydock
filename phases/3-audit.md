# Phase 3: audit

## Purpose
Have an auditor with a clean context challenge the stack before anything is built on it, and let the user decide each finding.

## Inputs
- `docs/drydock/brief.md` and `docs/drydock/stack.md`.
- `drydock.py doc new audit`: writes the findings table to `docs/drydock/audit.md`.
- The `drydock-auditor` agent. How to dispatch it is in the adapter.

## Steps
1. Check that `.claude/agents/drydock-auditor.md` exists; `gate pass architecture` rendered it. If it does not, run `drydock.py agents render`. If the dispatch in step 2 fails because the agent is unknown, the session started before the file existed: ask the user to open a new session and run the skill again.
2. Dispatch the auditor with the paths of the brief and the stack, and today's date. Give it nothing else: not your reasons for the stack, not the conversation that produced it.
3. Run `drydock.py doc new audit` and write in `docs/drydock/audit.md` one row per finding, in the auditor's words and order. Keep its severity (blocker, major, minor) and its evidence; a finding without a source goes back to the auditor (the adapter says how to continue the same agent), not into the table. A finding about the documents themselves cites the file and line.
4. Leave every Decision as `open`. Walk the user through blockers and majors one at a time, blockers first; show the minors as one list the user may decide in one answer. Record each answer: `accepted`, or `rejected: <reason>`. A rejection's reason is checked like a finding: if you cannot confirm it against the stack or a source, say so before you write the decision.
5. For each accepted finding, change `docs/drydock/stack.md` and the ADR it touches, with a new source and date for any version that changed. Do not rewrite the stack beyond the accepted changes.
6. If an accepted change replaces a component, dispatch the auditor again on the new stack and add its findings as new rows.
7. Commit on the base branch (`docs: stack audit`).

## Outputs
`docs/drydock/audit.md`, and the accepted changes in `stack.md` and the ADRs, committed.

## Gate
No blocker has Decision `open`, and every accepted change is in `stack.md`. Then `drydock.py gate pass audit`.

## Common mistakes
Seen in the baseline run without this skill (`scenarios/03-audit.md`):
- A private severity scale (critical, high, medium). The gate counts blockers; use blocker, major, minor.
- Replacing the stack: the baseline ended with a "Revised stack" of its own. The auditor proposes one change per finding and the user decides each.
- Third-party pages as evidence for a version or an end-of-life date. The source is the project's own page.
- No place for the user's decision, so nothing says which findings were accepted.
