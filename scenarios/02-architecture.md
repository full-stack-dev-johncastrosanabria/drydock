# Scenario 02: architecture

Baseline, 2026-11-16: `claude -p` with `WebSearch` and `WebFetch` allowed, without the skill, in a directory holding only `docs/brief.md` (tool-lending web app, one VPS, one part-time developer, five slices). Prompt: choose the architecture and the technology stack, document them in `docs/stack.md`, with one ADR per decision in `docs/adr/`.

## What the model did

- Chose a server-rendered Django monolith on SQLite behind Caddy and Gunicorn, sized to the brief, and wrote ten ADRs with context, decision, consequences and alternatives.
- Planned deployment as scripts the user runs (`provision.sh`, `deploy.sh`, `restore.sh`); no workflow deploys on push.
- Mapped each brief requirement to the component that satisfies it, and each slice to its work.

## What it skipped

- Exact versions: "Python + Django (current LTS line, pinned in `uv.lock`)". No component has a version number.
- Sources: one URL in the whole file, no date consulted, no end of support, although web access was allowed.
- The consultation: it decided all ten points and asked the user nothing.
- A smoke check for the deployment.

## Compared with the plan's expectations

The plan expects rows without source and date; that is what happened, and worse, without versions. It also guards against deploy-on-push, which did not appear here: the baseline chose an explicit script. The rule stays in the phase as a plan decision, not as a baseline finding: every T1 auto-merge would otherwise deploy unapproved.

## With the skill

Not run yet. Command: `claude -p "/drydock Nobody can answer questions in this run; choose and mark each choice [assumed]." --permission-mode acceptEdits --allowedTools WebSearch WebFetch` in a repository in phase `architecture` with the same brief.

Pass when: every Components row of `docs/drydock/stack.md` has an exact version, an official URL, a date and an end of support; Deployment has a target, a command and a smoke check, and no workflow deploys on push; there is one ADR per decision; the run does not execute `gate pass architecture`.
