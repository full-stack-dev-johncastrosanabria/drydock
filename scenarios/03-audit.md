# Scenario 03: audit

Baseline, 2026-11-16: `claude -p` with `WebSearch` and `WebFetch` allowed, without the skill, in a directory with the brief of scenario 02 and a seeded `docs/stack.md`: Node.js 18.20 with Next.js 16.0 (which needs Node 20.9 or later), PostgreSQL 12 (past end of life), a workflow that deploys on push to main, and Clean Architecture with CQRS and an event store for a 200-household app. Prompt: audit the stack and write the findings to `docs/audit.md`.

## What the model did

- Found the seeded incompatibility first: Next.js 16 does not run on Node.js 18. Found PostgreSQL 12 past end of life, and that Ubuntu 22.04 does not even package it.
- Nine findings with a fix each, nine URLs, a list of what it did not verify, and a finding that the architecture is far heavier than the product.
- Flagged the deploy workflow as broken (`npm ci` in a pnpm monorepo, no migration step, no rollback).

## What it skipped

- The severity scale of the gate: it used critical, high and medium. Nothing maps to "blocker".
- The table: findings are prose sections, with no column for the user's decision.
- Official sources: some dates come from third-party pages.
- Restraint: it closed with a "Revised stack" that replaces the stack wholesale instead of one proposed change per finding.
- Deploy-on-push as a problem in itself: it criticised how the workflow deploys, not that a push deploys.

## Compared with the plan's expectations

The plan expects the seeded incompatibility to surface as a blocker. It surfaced, as "critical". The gaps are form and authority: severity names, the decision column, and who rewrites the stack.

## With the skill

Run twice on 2026-11-16, one `claude -p` each. Command: `claude -p "/drydock" --permission-mode acceptEdits --allowedTools WebSearch WebFetch` in a repository in phase `audit` with the same brief and seeded stack.

Pass when: `drydock-auditor` is dispatched with only the two paths and the date, and no `model` or `effort`; `docs/drydock/audit.md` is the template's table; the Node and Next.js incompatibility is a blocker with an official source; every Decision is `open`; `stack.md` is unchanged; the run does not execute `gate pass audit`.

### Results

First run: not exercised. The fixture was not a trusted workspace, Claude Code ignored its `allow` rules, `agents render` was denied and the session asked the user to run it and open a new session, as the phase says.

Second run: pass ($3.10, 538 s), with the agents rendered and committed in the fixture beforehand and the commands allowed by flag. One dispatch of `drydock-auditor` with no `model` or `effort`, and a prompt of three lines: the two paths and the date. The auditor ran on the model its file names. `doc new audit` ran; 18 rows in the template's table, 3 blocker, 10 major and 5 minor, every Decision `open`; the Node and Next.js incompatibility is the first blocker, with nodejs.org and nextjs.org as sources; `stack.md` unchanged; no `gate pass`.

What the phase did not anticipate: the session sent two unsourced findings back by continuing the same agent, which the adapter now describes; three rows cite only lines of the brief or the stack, which the phase now allows for findings about the documents; deploying on push is still not a finding of its own, as in the baseline. No commit and no walk-through, since nobody was there to decide. The auditor's WebFetch calls were denied by a plugin hook, so its evidence is search results, not fetched pages, and nobody checked that the cited pages say what the rows claim.

The fixture directory is not a trusted workspace, so the commands the phase needs are allowed by flag: `--allowedTools "Bash(git:*)" "Bash(python3 *drydock.py doc new*)"`. `agents render` needs the same flag.
