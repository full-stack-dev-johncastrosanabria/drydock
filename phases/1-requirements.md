# Phase 1: requirements

## Purpose
Find out what the product is by asking, and write it down as a brief the user approves. Nothing is designed here.

## Inputs
- The user's idea, however short.
- `drydock.py doc new brief`: writes the brief's sections to `docs/drydock/brief.md`.

## Steps
1. Ask one question per message and wait for the answer. Start with the problem and the users, then scope, what is out of scope, how success is measured, constraints, and the order of delivery. When the product has deadlines, reminders or maintenance windows, ask for the users' time zone. Follow each answer down its branch before changing subject.
2. Offer a default with each question when you have one ("I'd assume X; correct me"), so the user can answer in a word. A default is a question, not a decision: it is not in the brief until the user confirms it.
3. Do not write the brief until no answer would change it. Then run `drydock.py doc new brief` and fill every section of `docs/drydock/brief.md`, in the order it gives; add none and drop none.
   - Success criteria carry a number and the way to measure it, and say where the number comes from (a log, a timer, a count in the database).
   - Out of scope lists what the user set aside, not only what nobody mentioned.
   - Slices are vertical and in build order. Slice 0 is the walking skeleton: the thinnest end-to-end path through every layer, deployed to the real target. It holds no complete capability of the scope. Every later slice is usable when it is done.
   - Walk each kind of user from their first visit to their first result and list every moment someone waits for someone else (an approval, an email, a pickup). Each one gets a notice in a slice or a line in Out of scope.
   - An open question names what depends on its answer.
4. Leave technology out. Languages, frameworks, databases, hosting and data models belong to phase 2; a constraint the user states ("it runs on the VPS I already rent") goes under Constraints as they said it.
5. If the user tells you to go on without answers, or nobody can answer, write the brief anyway. Everything the user did not say is unconfirmed, and that includes what you filled in to make the brief complete: a number, a limit, a role, a rule, the order of the slices. Tag each such item `[assumed]` where it appears, and give each tag its question under Open questions. Before committing, read the brief against the user's words; a line with neither a source in what they said nor a tag is a mistake.
6. Commit the brief on the base branch (`docs: brief`), with what `drydock.py init` created (`.drydock/`, `.claude/settings.json`, `.gitignore`, `PROJECT_STATE.md`), and show it to the user.

## Outputs
`docs/drydock/brief.md`, committed.

## Gate
The user approves the brief and no `[assumed]` tag is left that they have not accepted. Then `drydock.py gate pass requirements`.

## Common mistakes
Seen in the baseline run without this skill (`scenarios/01-requirements.md`):
- Writing the whole brief from one paragraph without asking anything, then listing eight open questions at the end with defaults already applied.
- No slices: a flat list of requirements with no delivery order and no walking skeleton.
- Deciding the stack inside the brief (database, process manager, mail provider, a data model).
- Acceptance scenarios in place of measurable criteria. "The owner marks the return" is a test case; "a borrow request takes under 1 minute, from the request's timestamp to the owner's answer in the database" is a criterion.

Seen in the first run with this skill:
- Tagging the answers to the questions it would have asked and leaving its own inventions (thresholds, limits, roles) untagged. The tag is for anything the user did not say, asked or not.
