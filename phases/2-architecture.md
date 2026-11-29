# Phase 2: architecture

## Purpose
Decide with the user how the product is built and where it runs, with every version pinned to a source that can be checked.

## Inputs
- `docs/drydock/brief.md`, approved in phase 1.
- `drydock.py doc new stack` and `drydock.py doc new adr <slug>`: write the stack document and each numbered ADR into the product.

## Steps
1. Consult the user one decision at a time, in this order: development machine; deployment target and mechanism; languages and frameworks; database and migrations; architectural style and modules; testing per layer; CI. For each, propose one option with its reason and the alternative you rejected, and wait for the answer.
2. Size every proposal to the brief: its users, its constraints, its slices. An option the brief does not need is the wrong option.
3. Pin each component to an exact version (`5.2.8`, not "current LTS"). Open the official page that states it now; do not answer from memory. For a package, the version is the one the registry the product installs from offers (PyPI, npm, NuGet): a changelog can name a release that was never published there. For an operating system or a runtime, it is the vendor's own page; for an Ubuntu package, its Launchpad publishing history, not packages.ubuntu.com. A package the operating system patches (a runtime from the distribution's archive, a web server from its vendor's repository) may float on its patch level: record the channel, today's version and how a restart picks up a patch. A licence that is not plain MIT or Apache gets its clause quoted in the row. A site that collects other projects' dates (endoflife.date and the like) helps you find the page and is never the source in the row. Record the URL, today's date and the end-of-support date. Any other claim marked verified in `stack.md` names its evidence (the command and the date), or reads «to verify in slice N» and gets a task there. A row without a source and a date is not finished, and the phase does not close with one. If no official page or registry can be opened from this session, do not write placeholders and do not commit: tell the user which rows could not be verified and why, and stop.
4. Settle deployment here: the target, one explicit command the user runs, and a smoke check that proves the deployed product answers. The target must exist before slice 0 closes; if the user has none yet, the stack names a free stand-in for slice 0 (a local VM). Never a workflow that deploys on a push to the base branch: blocks merge on their own, and each merge would ship without approval.
5. If a decision contradicts the brief, stop: show the user the brief's diff, and commit it only with their yes. CI runs `./verify.sh` and nothing else, and verify must pass from phase 4 on; write the test commands for the fast and the full group in `stack.md` literally, and name in the layout the namespaces whose dependencies a layer test checks.
6. Run `drydock.py doc new stack` and fill `docs/drydock/stack.md`. For each decision run `drydock.py doc new adr <slug>` and fill the file it prints. Keep the sections of both as they come; add none and drop none.
7. Commit once on the base branch (`docs: stack and ADRs`) and show the Components table to the user.

## Outputs
`docs/drydock/stack.md` and `docs/adr/*.md`, committed.

## Gate
Every Components row has version, source, date and end of support; deployment has a target, a command and a smoke check; the user approves the stack. Then `drydock.py gate pass architecture`.

## Common mistakes
Seen in the baseline run without this skill (`scenarios/02-architecture.md`):
- Version ranges in place of versions: "current LTS line, pinned in the lockfile". The lockfile does not exist yet; the decision is made now.
- No sources: ten components, one URL, no date consulted, no end of support.
- A version taken from the project's changelog that the package registry does not have (first run with this skill): the row looked complete and the install would have failed.
- Deciding everything alone. The baseline chose ten things and asked nothing; the ADRs were good and the user had no part in them.
