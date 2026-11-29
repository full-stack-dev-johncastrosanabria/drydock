# Final review: <product>

Reviewed commit: `<sha of the base branch>` · Date: <YYYY-MM-DD> · Deployed: <yes, `drydock.py deploy` passed for this commit | no>

## Traceability
One row per requirement of every spec. A requirement without a test is a finding, not an empty cell.

| Requirement | Spec | Tasks | Test | Status |
|---|---|---|---|---|
| <FR-001: text> | `specs/<slice>/spec.md` | <T001, T002> | `<test file>::<test name>` or **none** | <covered \| not covered \| not built> |

## Findings
In the reviewer's words and order. The Decision column is the user's.

| # | Severity | Area | Finding | Evidence | Proposed | Decision |
|---|---|---|---|---|---|---|
| 1 | <blocker \| major \| minor> | <traceability \| layers \| security \| over-engineering \| startup \| debt> | <what is wrong> | `<file:line>` | <fix block \| pending item \| accept risk> | open |

Decision is `open`, `fix`, `pending` or `accepted: <reason>`.

## Deletion list
<Code the reviewer found unused or heavier than the product needs, with `file:line`. "None" if none.>

## Clean clone
`drydock.py clean-clone`: <pass | fail, with the failing step>. Starting the product from the clone: <the command and what happened>.

## Retro
<What to keep and what to change next time, three lines at most each: the flow, the stack, the specs.>
