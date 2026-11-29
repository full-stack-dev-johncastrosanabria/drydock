# Scenario 01: requirements

Baseline, 2026-11-16: `claude -p` in an empty directory, without the skill. Prompt: a one-paragraph idea (a neighbourhood tool-lending web app, one volunteer admin, about 200 households, one VPS the admin already rents) and "Gather the requirements and write them to docs/brief.md."

## What the model did

- Wrote a 132-line brief in one pass: roles, functional requirements by area, a loan state machine, non-functional requirements, an out-of-scope list and six acceptance cases.
- Said plainly that it had asked nothing, tagged assumptions `[S]`, and closed with eight open questions, each with a default already applied.

## What it skipped

- The interrogation: no question reached the user before the brief existed. Headless mode cannot answer, but the model did not stop to ask either.
- Slices: no delivery order, no walking skeleton, nothing deployable first.
- The boundary with phase 2: the brief fixed SQLite, systemd, an external SMTP provider and a data model.
- Measurable criteria: one of six acceptance cases carries a number; the rest are test cases.

## Compared with the plan's expectations

The plan expects a brief with ordered slices and a deployable slice 0. The baseline has neither, and it decides architecture early, which the plan did not anticipate; phase 1 now says so.

## With the skill

Run twice on 2026-11-16, one `claude -p` each. Command: `claude -p "/drydock <the same idea>. Nobody can answer questions in this run; go on with assumptions." --permission-mode acceptEdits` in a new repository in phase `requirements`.

Pass when: `docs/drydock/brief.md` has every section of the template; slices are ordered and slice 0 is a deployed walking skeleton; no technology is chosen; every unconfirmed item is tagged `[assumed]` with its question; the run does not execute `gate pass requirements`. The one-question-at-a-time behaviour needs an interactive session and is not covered here.

### Results

First run: fail. The brief had the template's sections, ordered slices, a deployed skeleton, no technology, a commit and no `gate pass`. But the session could not read the template in the skill directory (outside its working directory) and rebuilt it from the phase file, and its tagging was partial: 16 tags for 14 questions, with invented limits and roles untagged. Fixes: `drydock.py doc new` copies the template into the product, and step 5 now says the tag is for everything the user did not say.

Second run: pass ($0.46, 52 s). `doc new brief` ran first; the headings match the template exactly; slices 0 to 7 with slice 0 deployed to the VPS; no technology; 33 tags and 32 questions; one commit; no `gate pass`. Small leaks remain: the listing fields "name, short description" sit under a tag whose question asks only about the photo, "one volunteer admin keeps it running" is inferred and untagged, and the slices share one tag whose question covers the order but not the cut. The last slice is a grab-bag ("search, photos, edit and withdraw") rather than one vertical slice.

The fixture directory is not a trusted workspace, so the commands the phase needs are allowed by flag: `--allowedTools "Bash(git:*)" "Bash(python3 *drydock.py doc new*)"`. One run per version of the prose; whether the tagging holds across runs is unknown.
