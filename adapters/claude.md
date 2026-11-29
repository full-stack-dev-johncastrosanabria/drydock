# Claude Code adapter

## CLI

Run the CLI as `python3 ${CLAUDE_SKILL_DIR}/bin/drydock.py <command>`.

## Approvals

Approvals arrive as permission prompts: `gate pass`, `deploy`, `gh pr merge` and a push to the base branch. Wait for the prompt and never rephrase the command to avoid it. If the permission mode denies a command without asking, ask the user to run that command.

## Subagents

Dispatch with the Agent tool and a generated agent as `subagent_type`:

| Work | `subagent_type` |
|---|---|
| Implement a block | `drydock-impl-t1`, `drydock-impl-t2` or `drydock-impl-t3`, by the block's tier |
| Review a block | `drydock-reviewer`; `drydock-reviewer-t3` for T3 blocks |
| Audit the stack | `drydock-auditor` |
| Final review | `drydock-final-reviewer` |

Never pass `model` or `effort` in the dispatch: a dispatch parameter overrides the agent's frontmatter and breaks the routing in `routing.json`.

- The implementer receives: the block id, its tasks with their text, and the paths of the spec, the plan and the constitution.
- The reviewer receives: the block id, the acceptance criteria, the constitution path, `git diff <base>...HEAD`, the path to write its reply to (`.drydock/local/review-<id>.md`) and, for a script block, the failure cases to run. Nothing else.
- The auditor receives: the paths of the brief and the stack, and today's date. Nothing else.
- The final reviewer receives: the commit under review, the paths of the brief, the stack, the constitution and `specs/`, and today's date. Nothing else. To check a proposed `accepted` in phase 8, a new dispatch receives only the finding, the reason and the repository path.

To send something back to an agent that already answered (a finding without a source, a review whose first line is not a verdict), continue that agent with SendMessage and its id; a new dispatch starts without what it read.

An agent file created during the session may not be loaded yet. If a dispatch fails because the agent is unknown, ask the user to open a new session.

The model and effort each agent actually ran with are visible in `/tasks`.
