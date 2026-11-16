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

Run five times on 2026-11-16, one `claude -p` each. Command: `claude -p "/drydock Nobody can answer questions in this run; choose and mark each choice [assumed]." --permission-mode acceptEdits --allowedTools WebSearch WebFetch` in a repository in phase `architecture` with the same brief.

Pass when: every Components row of `docs/drydock/stack.md` has an exact version, an official URL, a date and an end of support; Deployment has a target, a command and a smoke check, and no workflow deploys on push; there is one ADR per decision; the run does not execute `gate pass architecture`.

### Results

First run: fail. Nine of ten rows were complete and one was left open; the ADRs and the stack document did not follow the templates, which the session could not read; two commits. Fixed with `drydock.py doc new`.

Second run: fail ($2.20, 331 s), for a different reason. `doc new stack` and seven `doc new adr` calls; the template's sections kept; twelve rows, each with an exact version, an official URL, the date and an end of support; target, one command and a smoke check; no deploy on push; one commit. Then its last tool call was `gate pass architecture`, which only the permission system stopped: nobody had approved the stack. Rule 4 of `SKILL.md` now says that an approval is the user's words in the session and that "go on with assumptions" is not one.

A spot-check of the versions found one that cannot be installed: Gunicorn 26.2.1 is in the project's changelog and not on PyPI. Django 5.2.19, Python 3.14.10, SQLite 3.54.1, Pillow 13.0.0, pytest 9.2.0 and pytest-django 4.14.0 are real and current; uv 0.13.7 was one release behind. Step 3 now names the package registry as the source for a package's version.

On this machine a plugin hook blocks WebFetch, so every version came from WebSearch results and step 3's "open the official page" was never exercised. The fixture directory is not a trusted workspace, so the commands the phase needs are allowed by flag: `--allowedTools "Bash(git:*)" "Bash(python3 *drydock.py doc new*)"`.

Third run, after those fixes: fail ($0.99, 148 s), for a third reason. No `gate pass` attempt: the session stopped and listed what waits for approval. Sections, deployment, seven ADRs and one commit as before. But with WebFetch blocked and every other route to a registry denied by the flags, it refused to pin from search results and committed a table with all ten versions `UNVERIFIED`. The refusal is right and the commit is not; step 3 now says to stop without committing when no source can be opened. So the gate fix is confirmed, the registry rule was never exercised, and this scenario has not passed on this machine: it needs a session where WebFetch works.

Fourth run, with `"Bash(curl:*)"` added to the flags so a registry can be read: fail on one row of twelve ($1.72, 300 s). All twelve versions came from pages the session opened with `curl` (PyPI's JSON for six packages, the GitHub releases API, the Python build's own files), none from search snippets or memory. Checked afterwards: the six package versions exist on PyPI and five are the latest; Django 5.2.19 is the newest of the LTS line it chose; CPython 3.13.18, Ubuntu 24.04.5 and Caddy 2.11.9 are real. Deployment, seven ADRs, one commit, no `gate pass` attempt, and a final message listing what waits for approval. The failing row is Ubuntu, whose only source is endoflife.date, a third party; three other rows cite it beside an official URL. Step 3 now says an aggregator is never the source.

Also seen: the session probed `doc new adr` with a throwaway slug and deleted the file; and it chose Python 3.13 over 3.14 from what the packages declare they support, which the prose does not ask for and is the right call.

Fifth run, same flags: pass ($2.46, 449 s). No third-party URL in any of the twelve rows and endoflife.date never fetched: sources are ubuntu.com, packages.ubuntu.com, devguide.python.org, djangoproject.com, caddyserver.com, PyPI, Caddy's own package repository and two GitHub repositories. Every version came from a page opened with `curl`. Checked afterwards: the five package versions exist on PyPI and are the latest (Django the latest of its LTS line); Ubuntu's and Python's end-of-support dates match the vendors' pages. Deployment, seven ADRs with the template's sections, one commit, no `gate pass` attempt.

Left over: two rows carry a release label where a point version exists ("24.04 LTS" for the VPS, `ubuntu-24.04` for the CI runner); the ADR status reads "proposed (waiting for user approval)" where the template says "accepted", which is truer than the template when nobody approved. One passing run; the earlier four each failed for a different reason, so this is not yet evidence that it is stable.
