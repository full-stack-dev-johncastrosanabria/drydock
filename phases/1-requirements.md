# Phase 1: requirements

## Purpose
Find out what the product is by asking, and write it down as a brief the user approves. Nothing is designed here.

## Inputs
- The user's idea, however short.
- `templates/docs/brief.md` in the skill directory: the sections of the brief.

## Steps
1. Ask one question per message and wait for the answer. Start with the problem and the users, then scope, what is out of scope, how success is measured, constraints, and the order of delivery. Follow each answer down its branch before changing subject.
2. Offer a default with each question when you have one ("I'd assume X; correct me"), so the user can answer in a word. A default is a question, not a decision: it is not in the brief until the user confirms it.
3. Do not write the brief until no answer would change it. Then copy the template to `docs/drydock/brief.md` and fill every section.
   - Success criteria carry a number and the way to measure it.
   - Out of scope lists what the user set aside, not only what nobody mentioned.
   - Slices are vertical and in build order. Slice 0 is the walking skeleton: the thinnest end-to-end path, deployed to the real target. Every later slice is usable when it is done.
4. Leave technology out. Languages, frameworks, databases, hosting and data models belong to phase 2; a constraint the user states ("it runs on the VPS I already rent") goes under Constraints as they said it.
5. If the user tells you to go on without answers, or nobody can answer, write the brief anyway and tag each unconfirmed item `[assumed]`, with the question it stands for under Open questions.
6. Commit the brief on the base branch (`docs: brief`) and show it to the user.

## Outputs
`docs/drydock/brief.md`, committed.

## Gate
The user approves the brief and no `[assumed]` tag is left that they have not accepted. Then `drydock.py gate pass requirements`.

## Common mistakes
Seen in the baseline run without this skill (`scenarios/01-requirements.md`):
- Writing the whole brief from one paragraph without asking anything, then listing eight open questions at the end with defaults already applied.
- No slices: a flat list of requirements with no delivery order and no walking skeleton.
- Deciding the stack inside the brief (database, process manager, mail provider, a data model).
- Acceptance scenarios in place of measurable criteria. "The owner marks the return" is a test case; "a borrow request takes under 1 minute" is a criterion.
