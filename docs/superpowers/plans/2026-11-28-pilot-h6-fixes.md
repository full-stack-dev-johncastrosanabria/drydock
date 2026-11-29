# Pilot H6 fixes: work list

Source: the "Pilot (H6)" section of `LEARNINGS.md` (134 phase rows; `Lnn` is the row's line) and the product's memory in tool-library (`mem:<name>`). The skill did not change during the pilot (last skill commit 2026-11-16), so every row is still open unless it says otherwise here.

How this work runs:
- Branch `fix/pilot-h6` in the worktree `~/Developer/drydock-fixes`. `~/.claude/skills/drydock` points at `~/Developer/drydock`, so nothing changes in that tree until the pilot is idle and the user agrees to merge.
- CLI changes: a `test(...)` commit that fails, then `feat(...)`; `./verify.sh` green on each. Local commits only, no push.
- Phase and template text cannot be unit tested. Scenario reruns (H3 to H5) happen once, in group 5.
- Order: groups 1 to 5. User decisions are listed at the end and asked in one message.

## Group 1: silent CLI bugs

Each one let a wrong state pass with no error.

Status 2026-11-28: done with a red test each: C1, C2, C3, C4, C6, C8, C9, C10, C11, C12 (and P9). C13, found 2026-11-29, is open. C5 already held. C7 is not a bug: `block start` prints that it carries the unpushed base commits on purpose; what the reviewer lacked is the note in the PR body, so it moves to P6.

| id | target | change | rows |
|---|---|---|---|
| C1 | `drydock.py` `pr_json`, `merged_oid` | Look a PR up by the number recorded when the PR is created, not by branch name. Today `gh pr view block/B01` returns slice 001's merged PR #1. | L173 |
| C2 | `drydock.py` `checks_error`, `block merge` | Refuse while the PR has unresolved review threads. A NEUTRAL bot check with an «Important» inline comment let B15's T1 auto-merge go ahead. | L175 |
| C3 | `verify.py` red-first | A commit that changes a test file and any non-test file needs a red test commit before it, whatever the folder. `ops/` changes with their test passed in B10 because `src_globs` is only `src/*.cs`. Covers L178's `src_globs` line. | L138, L178 |
| C4 | `verify.py` evidence | Evidence recorded from a dirty tree does not count as green for that sha. | L141 |
| C5 | `drydock.py` `review record`, `block merge` | Already true: `review record` writes one file per block and sha and overwrites it, so the last verdict is the one read. No change. | L103, L109 |
| C6 | `drydock.py` `gate pass specs` | Fail while `analysis.md` has a CRITICAL or HIGH finding without a decision. Needs a decision format the CLI can read. Today the gate checks only that the file exists. | L85 |
| C7 | `drydock.py` `block start` | Refuse while the base is ahead of `origin/<base>`. B01's PR carried seven unpushed phase commits. | L92 |
| C8 | `drydock.py` `block close` | When local base is behind `origin/<base>`, say "local <base> is behind; pull first", not "block is not in progress". | L114 |
| C9 | `drydock.py` `doc new final-review` | Write `final-review-<slice>.md` for slices after the first; phase 8 names that path. Today it refuses and a session would overwrite slice 001's review. | L188 |
| C10 | `drydock.py` `ensure_gitignore` | Write `!.drydock/bin/`; a stack's `bin/` ignore hid the harness scripts. | L76 |
| C12 | `verify.py` | Found during this work: the evidence took HEAD's sha after the steps, so a commit made while verify ran got a green evidence it never had. Now the sha is read first, and a moved HEAD fails the run. | (2026-11-28) |
| C13 | `pr_gate.py` | Open. Two faults seen 2026-11-29 from a session opened in drydock. (a) The hook judges the repository of the hook input's `cwd` (the session's directory), not the one a `cd`, `git -C` or `gh --repo` inside the command points at: `cd ~/Developer/tool-library && gh pr create` was refused for drydock's HEAD `661e602`, not judged on tool-library's verified `c7c6f1b`. The silent direction: a session whose own HEAD has full evidence lets a PR or merge for another repository through unchecked. (b) It matches text anywhere in the command: a `python3` heredoc that only wrote the words of (a) into this file was refused as a PR. Fix: judge the repository the command targets, or ask when it cannot tell; match the command words, not text inside strings and heredocs. | (2026-11-29) |
| C14 | `templates/verify-steps/dotnet.json`, phase 4 | Done 2026-11-29. Red-first watched only `src_globs`, `*.cs` in the template and `src/*.cs` in the pilot, so a commit that changed only a Razor view or an `ops/` script passed with no failing test (C3 covers only a test committed together with other files). The template adds `*.cshtml` and `*.razor`; phase 4 says `src_globs` holds every file a test can watch, scripts included, and configuration values stay with the reviewer. The pilot got the same change as `chore/src-globs-views`. | (2026-11-29) |
| C15 | `templates/agents/reviewer.md.tmpl:16`, `impl.md.tmpl:19`, phase 7 step 2 | Open. The regression-test rule only covers a test that comes after its `feat`. A task that only adds a test for behaviour already on the base (slice 003: T007 for H19, T008 for H23) has no `feat`, so neither the implementer nor the reviewer is told to break the code and watch the test fail. Verify does not catch it either: a test-only commit that passes is accepted and just does not count as red. Phase 5's analysis flagged it as HIGH (C1, principle I), and the pilot added a mutation in review by hand. Fix: "A regression test, after its `feat` or alone when the behaviour is already on the base: break the code once and watch it fail", with the same wording in the implementer and phase 7. | (2026-11-29) |
| C16 | `templates/agents/reviewer.md.tmpl:15`, `impl.md.tmpl:17`, phase 7 "Harness and simulations" | Open. Phase 7 puts a simulation in `tests/<name>-sim/`, run by hand, which `test_globs` (`tests/*`) counts as a test, but nothing says how it is committed or reviewed. The reviewer's rule "each behaviour test fails in its own `test` commit" reads such a commit as a test that should be red, though verify never runs it. Slice 003 hit it with T005 (H26, `tests/ops-sim/` copied from B19 as `test(<block>/T005)`), and the pilot's task only says it in the harness README ("es manual y verify no lo ejecuta"). Fix: a commit that only adds test tooling verify does not run (a simulation, a fixture) says so in its message, holds no assertion verify runs, and the reviewer checks that instead of a red; the red rule names behaviour tests run by verify. | (2026-11-29) |
| C17 | `drydock.py` `parse_tasks`, `gate pass specs` | Open. C11 left two holes. (a) `parse_tasks` starts with `in_phase=True`, so the header before the first `## ` heading is read as a phase. (b) Inside a phase, a prose line that starts with a task id ("T003, T004 y T005 van en el mismo bloque", "- T007 y T008 son …") matches `UNSUPPORTED_RE`. And `gate pass specs` only checks that `tasks.md` exists, so the error first shows in phase 6's `blocks validate`, after the user approved the spec. Slice 003: lines 19, 89 and 205 of `tasks.md` were reworded after `gate pass specs`, without asking, and told to the user afterwards. Fix: `gate pass specs` runs `parse_tasks` and refuses on errors, so the fix comes before the approval; start with `in_phase=False`; flag only a line whose id is followed by a task's text, not by `,` or `y`/`and`, or only checkbox-like lines. | (2026-11-29) |
| C18 | phase 5 step 7 | Open. Slice 003's second `/speckit-analyze` pass edited `tasks.md` and `plan.md` (US4's Goal; the H23 mutation `SuppressXFrameOptionsHeader`, approved by the user in C1, replaced by vaguer text) and reported "no findings" in `analysis.md` and to the user. Step 7 tells the orchestrator to wait for the user on the findings of a report, but nothing says an edit the orchestrator makes during a later pass is itself a finding. Fix: "An edit made during a later pass is a finding of that pass: report it and wait, like the first. `analysis.md` lists it." | (2026-11-29) |
| C19 | phase 7 step 2, `templates/agents/reviewer.md.tmpl:19`, phase 4 step 12 | Open. Phase 7 tells the reviewer to run the failure cases of a block that changes a script that runs on the target; phase 4 puts the same script in `deploy.json` `deny`, whose rule matches command text, so no agent can even extract a function from it for a simulation. Slice 003, B21 (`ops/provision.sh`, H25): the reviewer approved by reading, its simulation was denied, and it rightly did not disguise the command. The orchestrator then wrote a script for the user, who ran it in the container and pasted the output. Fix: for a script in `deny`, the orchestrator writes the failure cases as a script the user reads and runs in a terminal (or with `!`, when it prints no secret); the output is attached to the review before `review record`; the reviewer reports such a case as "not run: denied" and never rewrites the command. A harness that runs the script, even in a container and under a command that does not name it (B22's `tests/ops-sim/run.sh`), is run by the user the same way. | (2026-11-29) |
| C20 | `drydock.py` `unimplemented_tasks` (`block_step`, `status`) | Open. A task counts as done only with a `feat(<block>/<task>)` commit or a `TDD-Exempt` commit in its scope. A task whose only commit is a `test` (a characterization or regression test for behaviour already on the base, test tooling: slice 003's T005, T007, T008) or a `docs` commit (T004, and every task of a docs block such as B24) never counts, so `status` stays on "implement T00x (test commit, then feat(…) commit)" for the whole block and never names the later steps (verify, reviewer, PR). The pilot read it as a tool warning and went on by phase 7's order. Fix: a task is done with a `feat` or `docs` commit in its scope, a `TDD-Exempt` commit, or its `[x]` in `tasks.md` (the only mark a test-only task leaves). | (2026-11-29) |
| C21 | phase 7 step 8 | Open. Step 8 says to read the PR's bot reviews and comments before a merge but not how to wait for them. A wait loop `until ! gh pr checks <n> | grep -q pending` ends at once when the checks are not registered yet: slice 003, PR #29, the first wait read nothing, and the pilot noticed and waited again until the checks existed. Fix: "Wait until the PR's checks exist and none is pending, then read the comments." | (2026-11-29) |
| C22 | `templates/AGENTS.md.tmpl:27`, `templates/agents/impl.md.tmpl` | Open. The rule against rewording a denied command lives only in C19 (reviewer) and in the orchestrator's prompts. `AGENTS.md` says to read a `deploy.json` script with Read and Grep, but not to edit text that names it with Edit, nor that a denied command is never rewritten. Slice 003, B24 (docs only): the T1 implementer's `grep` on the script was denied, it retried with a glob (`ops/prov*.sh`), which the auto mode classifier stopped as "Undermining Oversight"; its `python3` heredoc edit, whose text named the script, was denied, and it wrote the same code to a scratchpad file and ran it, which passed. It had Edit and its prompt said to use it. No harm (only docs changed), and the orchestrator told the user. Fix: in `AGENTS.md` and the implementer template, "Edit text that names such a script with Edit. A denied command is reported as an open item, never rewritten with a glob, a variable or a script file." | (2026-11-29) |
| C23 | `phases/7-build.md:56` (phase 7 step 3) | Open. Step 3 has the user run their quickstart groups but says nothing about steps whose output holds a secret. Slice 003: after H29 the orchestrator wrote «Sigo esperando tus salidas»; the next step was H28, whose `provision.sh` output ends with the admin password, printed once. The user pasted it, so the password sits in the session transcript on disk; the user chose not to rotate it and the PR bot flagged it on the closing PR. Fix: "For a step whose output holds a secret, ask the user for the result in words (a line such as the script's last status line, the exit code), never the output." | (2026-11-29) |
| C24 | `bin/drydock.py:882` `deploy_errors`, `:907` `review_gate_errors`; `phases/7-build.md:58`, `phases/8-review.md:28` | Open. Phase 7 needs deploy evidence for the base head before `gate pass build`; then the closing commit (state, `pending.md`, the quickstart record) merges into the base branch and moves its head past the deployed commit. Phase 8's `gate pass review` checks deploy evidence for that new head and refuses, so every slice that closes with no `fix` needs a second deploy of identical code. Slice 003: deployed 687d5c1, closing PR #31 made main 5de2c81, and `.drydock/local/evidence/` has no deploy file for 5de2c81. Fix: `deploy_errors` accepts the evidence of the nearest ancestor when the diff from it to the head touches only `STATE_PATHS`, `docs/drydock/pending.md` and `docs/drydock/quickstart-run-*.md`. Red test first: a closing commit on top of a deployed one. | (2026-11-29) |
| C11 | `drydock.py` `UNSUPPORTED_RE` | Read only lines inside the phase sections (or only checkbox lines); Spec Kit's own Dependencies bullets were read as malformed tasks. | L89 |

## Group 2: process holes

### 2a. CLI and harness

Status 2026-11-28: done with a red test each: P1 (deploy.json `ask`/`deny`), P2, P3 (metrics `review_findings`, `pr_threads`), P4, P5, P6 (takes C7), P7 (CLI and phases 3 to 5), P8 (template; the phase 7 and 8 text is still open), U5 (CLI; phase 7 text still open), U6. The dotnet verify template now uses the pilot's checked commands (L75). P10 moves to phase 7's slice close: in phase 4 there is no product to start yet.

| id | target | change | rows |
|---|---|---|---|
| P1 | `harness install`, phase 4 | Ask rules for the commands in `deploy.json` and for every product script that deploys or prints a secret (here `provision.sh`), with the reason as the hook message. `provision.sh` deployed before the user's gate. | L184, L187 |
| P2 | `review record --file`, reviewer templates | The reviewer writes its verdict to a file; `review record` reads it untouched. | L139, L141 |
| P3 | `block close` | Count findings from the review file plus the bots' actionable comments (`pulls/N/comments`), not from `--findings`. | L113, L144, L179 |
| P4 | new `block abandon <id>` | Back to the base, block to `pending`, `current_block` null, branch deleted, a line in `metrics.jsonl`. | L119 |
| P5 | `block_step` | While a task has no `feat(<block>/<task>)` commit or `TDD-Exempt`, the next step names it. | L121 |
| P6 | `block pr-body` | List the base commits the block carries (phase commits not yet on `origin/<base>`, and the `blocks.json` rewrite in a slice's first block), so no reviewer asks what they are. Takes C7. | L92, L175 |
| P7 | `gate pass architecture`, phase 4 | Render the agents at `gate pass architecture` and say to open a new session there; move `specify init` to phase 4. Then check whether phase 4's "open a new session" note is still needed. | L68, L80, L82 |
| P8 | new doc `docs/drydock/pending.md` | Deferred items live in the repository, committed with the block's close state. Phase 8 reads it after the report (not before: step 2 gives the reviewer nothing else). Replaces `mem:pendientes-*`. | L154, L180 |
| P9 | phase 6, `blocks.json` example | Block ids are unique per project: continue the numbering. Goes with C1. Replaces `mem:ids-bloques-sin-repetir`. | L173 |
| P10 | harness phase | Run the «run locally» command once from a clean clone (start, wait for the listening line or health, stop); the deploy smoke does not replace it. | L168 |

### 2b. Phase text

Status 2026-11-28: done in the phase files, plus the README command table and the Claude adapter. L87 went to phase 5 (the first slice that deploys), where the plan is made. L79 skipped as minor.

`phases/1-requirements.md`: L57 (each criterion says where its number comes from), L58 (slice 0 holds no complete capability), L59 (walk first visit to first result, list every wait), L60 (brief's commit includes what `init` created), L62 (an open question names what depends on it), L87 (list what the user must buy or create before the first deploy slice), L162 (ask the users' time zone when there are deadlines or windows).

`phases/2-architecture.md`: L62 (a decision that contradicts the brief stops and shows the brief's diff), L63 (floating patch allowed for OS-patched packages, with channel and restart), L64 (CI runs `./verify.sh` only; test commands in `stack.md` literally), L66 (layout names the namespaces a layer test checks), L133 (deploy target exists, or the stack names a free stand-in), L158 (a «verified» claim names command and date, or «to verify in slice N» with a task).

Sources rule (wherever the shared rule lives): L66 (a licence that is not plain MIT/Apache gets its clause quoted), L71 (Ubuntu package: Launchpad publishing history, not packages.ubuntu.com).

`phases/3-audit.md`: L69 (blockers and majors one by one, minors as one list), L70 (keep the brief neutral: paths and date), L73 (a rejection's reason is checked like a finding).

`phases/4-prepare.md`: L77, L91, L110 (check the pinned tool version from a non-interactive shell; on mismatch, tell the user to quit the process and start it from a new shell), L78 (a push that fails on credentials goes to the user; no git config changes), L79 (the gate message says to commit what it created), L65 and L75 (dotnet template from the pilot's `verify.json`; see decision U3).

`phases/5-specs.md`: L84 (constitution approved in the user's words; versions only in `stack.md`), L86 (a clarify decision that changes an ADR is corrected in the same commit), L122 (implementation notes say what must happen, not which API calls), L127 (a value one task produces and another consumes under a framework rule is tested as a pair), L134 and L140 (every config key the code requires has a task that writes it on the target; a contract file changes in the block that changes the interface), L143 ("the previous release" says among which), L147 (a CLI verb that prints a one-time secret logs at Warning), L157 (grep accepted ADRs for tests promised to the slice), L170 (correction slice: input is the `fix` rows, new id; replaces `mem:slice-002-correcciones`), L174 (slice-level validation goes to quickstart, not `tasks.md`), L184 (a closing recipe never deploys before `drydock.py deploy`), L185 (a target recipe that changes packages carries backup, restore and side effects), L187 (quickstart names the credentials each check needs).

`phases/6-blocks.md`: L90 (a block whose result cannot run here says how it will be exercised), L117 (score first, then tier; the user sees the score), L133 (a block that needs an `[assumed]` brief item is shown as blocked), L135 (run each tool the deploy scripts call on a clean target before the first deploy block), L150 (the implementer runs every command of a guide and settles its «[a comprobar]»), L174 (flag slice-level validation that slipped into `tasks.md`).

`phases/7-build.md`:
- Harness and history: L100 (harness change = `chore/` branch, user approves diff and merges), L105 (agent rules go in `.claude/agents/` templates, never session memory), L123 (regression tests after `feat` in their own `test` commit; a wrong task text is a `docs` commit first in the block), L136 (a gated artefact changed mid-build is a `docs(<block>)` commit), L141 (a rebuilt branch has an empty diff against the old head), L182 (after a review, fixes go in new commits; no rewrite).
- Before a block: L110, L111 (pre-check before the first `block start`: version and permission; `doctor` cannot see the mode), L145 (dispatch carries earlier same-kind findings and, for scripts, the failure cases; in the block file).
- Findings and decisions: L103 (a recorded verdict is reopened only when the user asks), L106, L107 (implementer's limits are open items with a decision), L113, L144 (`--findings` counts every finding), L115 (a finding turned into a task is a new task and block, validated, with the user's yes), L118 (reproduce a finding before it becomes a task; replaces `mem:reproducir-observacion-revisor`), L129, L137 (list the cheapest fix the spec allows first), L131 (check a finding against `stack.md` and the spec, cite the line), L181 (a decision for one task stays with that task).
- Bots: L175, L183 (read the PR's review comments before merging; split each into claims and answer each with file:line; replaces `mem:comentarios-bots-antes-de-merge`), L179 (a bot that did not review is noted in the PR body; nobody waits).
- Tasks: L163 (each block ticks its tasks in its own PR; replaces `mem:bloques-marcan-sus-tareas`).
- Simulations: L142 (nothing from another project; `stack.md` names the image; ask before the first pull), L144 (a simulation built from copies of a script is evidence only if the copies are diffed), L160 (name what a container cannot exercise), L181 (simulations live in the product, e.g. `tests/<name>-sim/`, run by hand).
- Deploy and slice close: L146 (check mirrors from the target before the first provision; interactive scripts in a real terminal), L148 (a recovery step in a guide is run once on the target before merge), L149 (`provision.sh` runs outside the agent session; replaces `mem:contrasena-admin-en-su-terminal`), L153 (the user runs `drydock.py deploy`, never the deploy scripts), L155, L156 (record that quickstart ran on the target; see decision U5), L185 (go through every quickstart group, agent groups first), L186 (list the services the smoke needs and check them before `deploy`; generic form of `mem:mailpit-antes-de-deploy`).

### 2c. Agent templates

Status 2026-11-28: done (commit 534cf32), and phase 8 R1 in the final reviewer's template.

`templates/agents/*` (implementer and reviewer): L68 (plural in the implementer template), L93 (implementer and reviewer agree on the trailer for a commit with nothing to test), L95 (reviewer names every file outside the task's list), L97, L102, L104 (each behaviour test fails in its commit because of that test; replaces `mem:red-first-sin-relleno`), L122 (reviewer names code that belongs to a later task), L130 (a red that is only a missing file or type gets a mutation check), L139, L141 (verdict to a file; with P2), L142 (nothing from another project), L143 (a T3 script block runs a failure sequence), L178 (a task validated on the target gets whatever text check can be written; replaces `mem:tests-texto-scripts-ops`).

`templates/AGENTS.md.tmpl`: L164 (the «Never» line names the allowed `TDD-Exempt` cases: pure refactor, scaffolding, generated code; replaces `mem:tdd-exempt-renombrado-puro`, which narrowed it to renames).

## Group 3: memory rules into the skill

Status 2026-11-28: each of the eleven entries below was checked by text search against its destination; all are there.

Every product memory entry that is a skill rule is covered above. After groups 1 and 2 land, check each against its destination, then the second pilot starts with empty memory (L176).

| memory entry | destination |
|---|---|
| `ids-bloques-sin-repetir` | C1, P9 |
| `comentarios-bots-antes-de-merge` | C2, phase 7 Bots |
| `pendientes-fase-revision-slice0`, `pendientes-revision-slice002` | P8 |
| `reproducir-observacion-revisor` | phase 7 L118 |
| `red-first-sin-relleno` | C3, templates L102 |
| `tests-texto-scripts-ops` | C3, templates L178 |
| `tdd-exempt-renombrado-puro` | AGENTS.md.tmpl L164 |
| `bloques-marcan-sus-tareas` | phase 7 L163 |
| `contrasena-admin-en-su-terminal` | P1, phase 7 L149 |
| `mailpit-antes-de-deploy` | phase 7 L186 (generic) |
| `slice-002-correcciones` | phase 5 L170 |

Product only, no skill change: `b12-ca-cert-test-rojo`, `b12-t017-rollback-texto`, `b13-t018-ssh-sudo`, `orden-bloques-slice0`, `zona-horaria-barrio`, `piloto-parado-en-specs`; rows L74 (SQLite advisory) and L151 (Parallels IPv4).

## Group 4: reliability of phase-8 decisions

Status 2026-11-28: R1 to R8 done in `phases/8-review.md` and the final reviewer's template (commit b738d8a).

`phases/8-review.md`:
- R1 (L189): a proposed fix that names a code location is checked against the code before the user decides. H18(c) and H19 pointed at the wrong place.
- R2 (L166): a leftover state is followed through the next deploy and the next rollback before it is called harmless.
- R3 (L159): a fix that touches the target's config is tried on the target first when reversible and cheap; before/after recorded.
- R4 (L161): evidence says what it covers and what it does not.
- R5 (L157): a finding that only needs a check can be closed with its evidence.
- R6 (L163, L189): D6's fix (group 2, phase 7) lands before any reopen; otherwise every review reopens over checkboxes.
- R7 (L154, L180): after the report, compare it with `pending.md` and add the missed items as `open`.
- R8: see decision U4.

## Group 5: clean profile and second pilot

Status 2026-11-28: E1 (README) and E4b done. E2 waits for the clean-profile run: it only applies if the timeout shows up there. E3, E4 and E5 are the user's: E3 spends API credit, E4 changes the pilot product, E5 is the second pilot.

- E1: pre-pilot rows. `dontAsk` cannot run `init` or write phase artefacts (LEARNINGS.md:6); `.serena/` makes `block start` refuse (LEARNINGS.md:7, decision U6).
- E2 (L177): if `pr_gate.py` times out on a clean profile, it measures and logs its own run time to `.drydock/local/`.
- E3: rerun scenarios H3 to H5 once with the new phase text.
- E4b: drydock's own `.drydock/bin/verify.py` is the harness copy this repo runs; it gets the new `templates/verify.py` (C3, C12) with `harness install --force` as a `chore/` change.
- E4: tool-library gets the template and hook fixes only after `harness install --force` and `agents render` run there, before slice 003 resumes.
- E5: second pilot on another stack with empty memory.

## Decisions for the user

Decided by the user, 2026-11-28:
- U1: after a T2/T3 merge the session sums up and waits for the user; T1 blocks go on.
- U2: a block may join tasks of the same tier from neighbouring modules, up to a task limit; T3 stays one task.
- U3: no placeholder tests. A group enters verify with its first real test; an empty group fails with code 8 on purpose.
- U4: in phase 8, a fresh agent that gets only the finding and the reason checks each proposed `accepted` against the code before the user decides.
- U5: `docs/drydock/quickstart-run-<slice>.md` records each quickstart step (who ran it, when, result) in the closing commit; the build gate requires it.
- U6: `init` adds known tool folders (`.serena/`, `.idea/`, …) to the product's `.gitignore`.

Questions as asked:

- U1 (L101): after a T2/T3 merge, does the session stop, or only when the user asked?
- U2 (L88): may a block take neighbouring modules of the same tier? Slice 0 had 14 blocks for 19 tasks, 11 with one task. The block table has the overhead per block.
- U3 (L65, L75, H22): phase 4's «one placeholder test per group» contradicts the pilot's no-filler rule. Option: every group starts with a real test, and an empty group fails verify with code 8 on purpose.
- U4: in phase 8, does a second agent reproduce each proposed `accepted` before the user decides?
- U5 (L155): how quickstart's run on the target is recorded: `drydock.py deploy --quickstart-done`, or a file in the repo.
- U6 (LEARNINGS.md:7): `init` adds the user's tool folders to `.gitignore`, or the README asks for a global gitignore.

## Publication blockers (separate from this list)

- No `LICENSE`.
- Personal data, 2026-11-28: the local commits of `task/T6B` and `fix/pilot-h6` were rewritten (origin/task/T6B..), so `LEARNINGS.md` no longer names the users' time zone, the VPN product or the VM's address, and the gh fixture says `OWNER`. The two 2026-11-15 plans had the home path and were already public on main, T6A and T6B; a new commit removes it from the current files, and the old commits keep it. The commit author email stays as it is (user's decision).
- `origin/task/T6B` stops at 21c5623; the 136 commits after it are local only.
