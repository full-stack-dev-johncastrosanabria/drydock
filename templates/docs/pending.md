# Pending items

Observations the user chose not to turn into a task during the build: a reviewer's or a bot's finding, an implementer's reported limit, a check that waits for the target. Each row is committed with the close state of the block that raised it. Phase 8 reads this file after the final review report, never before: the final reviewer gets nothing but the commit, the paths and the date.

| # | Raised in | By | Item | Evidence | Fix if it is done | Status |
|---|---|---|---|---|---|---|
| 1 | <B07 · PR #9> | <reviewer \| bot \| implementer \| user> | <what is wrong or unchecked> | `<file:line>` or the command | <the cheapest fix the spec allows> | open |

Status is `open`, or the final review finding that took it (`H17`), or `done: <commit>`.
