#!/usr/bin/env python3
"""drydock: keeps a product's workflow state in .drydock/ and enforces phase gates."""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

PHASES = ("requirements", "architecture", "audit", "prepare", "specs", "blocks", "build", "review")
CLOSED = "closed"
STATE_PATHS = (".drydock/state.json", ".drydock/blocks.json", ".drydock/metrics.jsonl", "PROJECT_STATE.md")
GATE_CHECKS = {}                                     # phase -> function(root) returning a list of errors
TIERS = ("T1", "T2", "T3")
DIMENSIONS = ("novelty", "scope", "risk", "testing", "ambiguity")
TASK_RE = re.compile(r"^\s*-\s\[(?P<done>[ xX])\]\s+(?P<id>T\d{3,})\b(?P<text>.*)$")
CHECKBOX_RE = re.compile(r"^\s*-\s\[[ xX]\]\s")
UNSUPPORTED_RE = re.compile(r"^\s*(?:[-*+]|\d+\.)?\s*(?:\[[ xX]\]\s*)?\**T\d{3,}\b")   # un id fuera del formato de Spec Kit

NEXT = {
    "requirements": "Write docs/drydock/brief.md with the user, then run: drydock.py gate pass requirements",
    "architecture": "Write docs/drydock/stack.md and the ADRs with the user, then run: drydock.py gate pass architecture",
    "audit": "Audit the stack into docs/drydock/audit.md, resolve blockers with the user, then run: drydock.py gate pass audit",
    "prepare": "Install the harness and render the agents, then run: drydock.py gate pass prepare",
    "specs": "Run the Spec Kit chain for the next slice and drydock.py slice set <id>, then run: drydock.py gate pass specs",
    "blocks": "Write .drydock/blocks.json and run drydock.py blocks validate, then run: drydock.py gate pass blocks",
    "build": "Start the next pending block: drydock.py block start <id>",
    "review": "Run the final review, then: drydock.py gate pass review (or --next specs for a correction slice)",
    "closed": "Nothing: the project is closed",
}


class CliError(Exception):
    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def git(root: Path, *args: str) -> str:
    r = subprocess.run(["git", *args], cwd=str(root), capture_output=True, text=True)
    if r.returncode != 0:
        raise CliError(1, r.stderr.strip())
    return r.stdout.rstrip()


def templates_dir() -> Path:
    return Path(__file__).resolve().parent.parent / "templates"


def repo_root(cwd: Path) -> Path:
    try:
        return Path(git(cwd, "rev-parse", "--show-toplevel"))
    except FileNotFoundError:
        raise CliError(2, "git not found")
    except CliError:
        raise CliError(2, "not a git repository")


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_state(root: Path) -> dict:
    path = root / ".drydock" / "state.json"
    if not path.exists():
        raise CliError(2, "not initialized")
    try:
        state = json.loads(path.read_text())
    except (OSError, ValueError) as e:
        raise CliError(2, "state unreadable: %s" % e)
    keys = ("gates", "slice", "slices_done", "current_block")
    if not isinstance(state, dict) or state.get("phase") not in NEXT or any(k not in state for k in keys):
        raise CliError(2, "state unreadable: unexpected structure")
    if not isinstance(state["gates"], dict) or not isinstance(state["slices_done"], list):
        raise CliError(2, "state unreadable: unexpected structure")
    return state


def save_state(root: Path, state: dict) -> None:
    (root / ".drydock").mkdir(exist_ok=True)
    (root / ".drydock" / "state.json").write_text(json.dumps(state, indent=2) + "\n")
    render_state(root)


def next_action(root: Path, state: dict, live: bool) -> str:
    if state["phase"] != "build":
        return NEXT[state["phase"]]
    plan_data = load_blocks(root)
    if state["current_block"]:
        where = "Continue block %s on branch block/%s" % (state["current_block"], state["current_block"])
        return where + (": " + block_step(root, state["current_block"]) if live
                        else " (run drydock.py status for the exact step)")
    done = {b.get("id") for b in plan_data["blocks"] if b.get("status") == "done"}
    pending = [b for b in plan_data["blocks"] if b.get("status", "pending") != "done"
               and all(dep in done for dep in b.get("depends_on") or [])]
    if pending:
        return "Start the next pending block: drydock.py block start %s" % pending[0].get("id")
    if plan_data["blocks"]:
        return "All blocks are done: drydock.py deploy, then drydock.py gate pass build --next specs|review"
    return "Write .drydock/blocks.json and run drydock.py blocks validate, then run: drydock.py gate pass blocks"


def render_state(root: Path) -> None:
    state = load_state(root)
    closed = ", ".join(p for p in PHASES if state["gates"].get(p)) or "-"
    done = ", ".join(state["slices_done"]) or "-"
    plan_data = load_json(root / ".drydock" / "blocks.json", None)
    blocks_line = ""
    if isinstance(plan_data, dict) and isinstance(plan_data.get("blocks"), list):
        total = len(plan_data["blocks"])
        finished = sum(1 for b in plan_data["blocks"] if isinstance(b, dict) and b.get("status") == "done")
        blocks_line = "- Blocks: %d/%d done\n" % (finished, total)
    (root / "PROJECT_STATE.md").write_text(
        "<!-- Generated by drydock.py. Do not edit. -->\n"
        "# Project state\n\n"
        "- Phase: %s\n- Slice: %s\n- Block: %s\n- Gates closed: %s\n- Slices done: %s\n%s\n"
        "## Next\n\n%s\n"
        % (state["phase"], state["slice"] or "-", state["current_block"] or "-", closed, done, blocks_line,
           next_action(root, state, live=False))
    )


# folders that tools create when a session opens; block start would refuse them as unexpected changes
TOOL_IGNORES = (".serena/", ".idea/", ".DS_Store", ".claude/settings.local.json")


def ignore_lines(root: Path, *entries: str) -> str:
    path = root / ".gitignore"
    text = path.read_text() if path.exists() else ""
    missing = [e for e in entries if e not in text.splitlines()]
    if missing:
        text += ("" if not text or text.endswith("\n") else "\n") + "".join(e + "\n" for e in missing)
        path.write_text(text)
    return text


def ensure_gitignore(root: Path) -> None:
    path = root / ".gitignore"
    text = ignore_lines(root, ".drydock/local/")
    # a stack's "bin/" ignore also hides the harness scripts; the negation only works after it, so it goes last
    if subprocess.run(["git", "-C", str(root), "check-ignore", "-q", ".drydock/bin/verify.py"],
                      capture_output=True).returncode == 0:
        path.write_text(text + ("" if text.endswith("\n") else "\n") + "!.drydock/bin/\n")


def load_json(path: Path, default):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return default


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2) + "\n")


def merge_settings(existing: dict, template: dict) -> dict:
    merged = json.loads(json.dumps(existing)) if existing else {}
    permissions = merged.setdefault("permissions", {})
    for kind in ("allow", "ask", "deny"):
        current = permissions.setdefault(kind, [])
        for rule in template.get("permissions", {}).get(kind, []):
            if rule not in current:
                current.append(rule)
    for entry in template.get("hooks", {}).get("PreToolUse", []):
        hooks = merged.setdefault("hooks", {}).setdefault("PreToolUse", [])
        if not any("pr_gate.py" in json.dumps(hook) for e in hooks for hook in e.get("hooks", [])):
            hooks.append(entry)
    return merged


def resolves(root: Path, base: str) -> bool:
    return any(subprocess.run(["git", "-C", str(root), "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"],
                              capture_output=True).returncode == 0
               for ref in (f"refs/remotes/origin/{base}", f"refs/heads/{base}"))


ROLE_TEMPLATES = {"reviewer": "reviewer", "reviewer-t3": "reviewer", "auditor": "auditor", "final-reviewer": "final-reviewer"}


def render_agents(root: Path) -> dict:
    routing = load_json(root / ".drydock" / "routing.json", None)
    if not isinstance(routing, dict):
        raise CliError(1, ".drydock/routing.json is missing or not JSON")
    out = {}

    def render(template: str, name: str, entry, extra: dict) -> None:
        if not isinstance(entry, dict) or not entry.get("model") or not entry.get("effort"):
            raise CliError(1, "routing.json: %s needs model and effort" % name)
        text = (templates_dir() / "agents" / ("%s.md.tmpl" % template)).read_text()
        values = {"name": name, "model": entry["model"], "effort": entry["effort"], **extra}
        for key, value in values.items():
            text = text.replace("{{%s}}" % key, str(value))
        out[".claude/agents/%s.md" % name] = text

    tiers, roles = routing.get("tiers") or {}, routing.get("roles") or {}
    if not isinstance(tiers, dict) or not isinstance(roles, dict):
        raise CliError(1, "routing.json: tiers and roles must be objects")
    for tier, entry in tiers.items():
        max_tasks = entry.get("max_tasks", 1) if isinstance(entry, dict) else 1
        render("impl", "drydock-impl-%s" % tier.lower(), entry, {"tier": tier, "max_tasks": max_tasks})
    for role, entry in roles.items():
        if role not in ROLE_TEMPLATES:
            raise CliError(1, "routing.json: unknown role %s" % role)
        render(ROLE_TEMPLATES[role], "drydock-%s" % role, entry, {"tier": "T3" if role == "reviewer-t3" else "T1/T2"})
    return out


def cmd_agents(root: Path, args) -> None:
    for rel, text in render_agents(root).items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text)
    print("rendered agents")


def doctor_report(root: Path) -> tuple:
    errors, warnings = [], []
    if not (root / "verify.sh").is_file() or not os.access(str(root / "verify.sh"), os.X_OK):
        errors.append("verify.sh is missing or not executable")
    for rel in (".drydock/bin/verify.py", ".drydock/bin/pr_gate.py"):
        if not (root / rel).is_file():
            errors.append("%s is missing" % rel)
    config = load_json(root / ".drydock" / "verify.json", None)
    if not isinstance(config, dict) or not isinstance(config.get("steps"), list) or not config["steps"]:
        errors.append(".drydock/verify.json is missing, not JSON or has no steps")
    elif not resolves(root, config.get("base_branch", "main")):
        errors.append('base_branch "%s" does not resolve to a local or origin branch' % config.get("base_branch", "main"))
    settings = load_json(root / ".claude" / "settings.json", {})
    hooks = [hook for entry in settings.get("hooks", {}).get("PreToolUse", []) for hook in entry.get("hooks", [])
             if "pr_gate.py" in json.dumps(hook)]
    if not hooks:
        errors.append("no PreToolUse hook runs .drydock/bin/pr_gate.py")
    elif hooks[0].get("onFailure") != "block":
        errors.append('the pr_gate.py hook lacks "onFailure": "block"')
    template = load_json(templates_dir() / "settings.json", {})
    for rule in template.get("permissions", {}).get("ask", []):
        if rule not in settings.get("permissions", {}).get("ask", []):
            errors.append("missing permissions.ask rule %s" % rule)
    gitignore = root / ".gitignore"
    if ".drydock/local/" not in (gitignore.read_text().splitlines() if gitignore.is_file() else []):
        errors.append(".gitignore does not list .drydock/local/")
    if subprocess.run(["git", "-C", str(root), "ls-files", ".drydock/local"],
                      capture_output=True, text=True).stdout.strip():
        errors.append(".drydock/local is tracked by git")
    if (root / ".drydock" / "routing.json").is_file():
        try:
            for rel, text in render_agents(root).items():
                if not (root / rel).is_file() or (root / rel).read_text() != text:
                    errors.append("%s is missing or differs from routing.json (run agents render)" % rel)
        except CliError as e:
            errors.append(e.message)
    for rel in ("AGENTS.md", "CLAUDE.md"):               # loaded into every session: a long file crowds out the task
        lines = (root / rel).read_text().splitlines() if (root / rel).is_file() else []
        if len(lines) > 60:
            errors.append("%s has %d lines (limit 60)" % (rel, len(lines)))
        if rel == "CLAUDE.md" and lines and lines[0].strip() != "@AGENTS.md":
            errors.append("CLAUDE.md does not start with @AGENTS.md")
    for var in ("CLAUDE_CODE_EFFORT_LEVEL", "CLAUDE_CODE_SUBAGENT_MODEL_FORCE"):
        if os.environ.get(var):
            warnings.append("warning: %s is set and overrides routing.json" % var)
    for rel, src in ((".drydock/bin/verify.py", "verify.py"), (".drydock/bin/pr_gate.py", "pr_gate.py"),
                     ("verify.sh", "verify.sh")):
        if (root / rel).is_file() and (root / rel).read_bytes() != (templates_dir() / src).read_bytes():
            warnings.append("warning: %s differs from the skill template (run harness install --force)" % rel)
    return errors, warnings


def parse_tasks(path: Path) -> tuple:
    tasks, errors, in_phase = {}, [], True                # Spec Kit's other sections (Dependencies, …) cite ids freely
    for number, line in enumerate(path.read_text().splitlines(), 1):
        if line.startswith("## "):
            in_phase = line[3:].lstrip().startswith("Phase")
        match = TASK_RE.match(line)
        if match:
            tasks[match.group("id")] = match.group("text").strip()
        elif CHECKBOX_RE.match(line):
            errors.append("tasks.md:%d: checklist item without task id" % number)
        elif in_phase and UNSUPPORTED_RE.match(line):
            errors.append("tasks.md:%d: task id in unsupported format" % number)
    return tasks, errors


def computed_tier(score: dict) -> str:
    total = sum(score[d] for d in DIMENSIONS)
    if score["risk"] == 2 or total >= 7:
        return "T3" if total >= 7 else "T2"
    return "T2" if total >= 4 else "T1"


def load_blocks(root: Path) -> dict:
    path = root / ".drydock" / "blocks.json"
    if not path.exists():
        raise CliError(1, "no block plan: .drydock/blocks.json")
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError) as e:
        raise CliError(1, "blocks.json unreadable: %s" % e)
    if not isinstance(data, dict) or not isinstance(data.get("blocks"), list):
        raise CliError(1, "blocks.json must be an object with a blocks list")
    if not all(isinstance(b, dict) for b in data["blocks"]):
        raise CliError(1, "blocks.json: every block must be an object")
    return data


def cycle_path(graph: dict) -> Optional[list]:
    seen, path = set(), []

    def walk(node):
        if node in path:
            return path[path.index(node):] + [node]
        if node in seen:
            return None
        seen.add(node)
        path.append(node)
        for dep in graph.get(node, []):
            found = walk(dep)
            if found:
                return found
        path.pop()
        return None

    for node in graph:
        found = walk(node)
        if found:
            return found
    return None


def validate_blocks(root: Path) -> list:
    try:
        return _validate_blocks(root)
    except (CliError, OSError, ValueError) as e:
        return [str(e)]
    except (TypeError, AttributeError) as e:             # a task, score or routing entry of the wrong JSON type
        return ["blocks.json or routing.json has a value of the wrong type: %s" % e]


def _validate_blocks(root: Path) -> list:
    state = load_state(root)
    data = load_blocks(root)
    expected = "specs/%s/tasks.md" % state["slice"]
    if data.get("slice") != state["slice"]:
        return ['blocks.json is for slice "%s", current slice is "%s"' % (data.get("slice"), state["slice"])]
    if data.get("tasks_file") != expected:
        return ["tasks_file must be %s" % expected]
    path = root / expected
    if not path.is_file():
        return ["tasks file not found: %s" % expected]
    file_tasks, parse_errors = parse_tasks(path)
    if parse_errors:
        return parse_errors
    if not file_tasks:
        return ["no tasks found in %s" % expected]
    blocks = data["blocks"]
    tiers = load_json(root / ".drydock" / "routing.json", {}).get("tiers", {})
    errors, block_ids, task_ids = [], [], []
    for entry in blocks:
        block_id = entry.get("id", "?")
        if block_id in block_ids:
            errors.append("duplicate block id %s" % block_id)
        block_ids.append(block_id)
        for task in entry.get("tasks", []):
            task_id = task.get("id") if isinstance(task, dict) else None
            if task_id in task_ids:
                errors.append("duplicate task id %s" % task_id)
            task_ids.append(task_id)
    closed = set()
    metrics = root / ".drydock" / "metrics.jsonl"
    for line in (metrics.read_text().splitlines() if metrics.is_file() else []):
        try:
            closed.add(json.loads(line).get("block"))
        except (ValueError, AttributeError):
            pass
    for entry in blocks:                                 # the id names a branch and a PR; gh finds PRs by branch name
        if entry.get("id") in closed and entry.get("status") != "done":
            errors.append("block id %s was closed in an earlier slice (metrics.jsonl); continue the numbering"
                          % entry.get("id"))
    unknown = sorted({t for t in task_ids if t not in file_tasks})
    unassigned = sorted(t for t in file_tasks if t not in task_ids)
    if unassigned:
        errors.append("unassigned tasks: %s" % ", ".join(unassigned))
    if unknown:
        errors.append("unknown tasks: %s" % ", ".join(unknown))
    for entry in blocks:
        block_id = entry.get("id", "?")
        status = entry.get("status", "pending")
        if status not in ("pending", "in_progress", "done"):
            errors.append('%s: invalid status "%s"' % (block_id, status))
        tier = entry.get("tier")
        if tier not in tiers:
            errors.append("%s: unknown tier %s" % (block_id, tier))
            continue
        computed = "T1"
        for task in entry.get("tasks", []):
            task_id, score = task.get("id"), task.get("score", {})
            valid = True
            for dimension in DIMENSIONS:
                if dimension not in score:
                    errors.append("%s: missing score.%s" % (task_id, dimension))
                    valid = False
                elif isinstance(score[dimension], bool) or score[dimension] not in (0, 1, 2):
                    errors.append("%s: score.%s must be 0, 1 or 2" % (task_id, dimension))
                    valid = False
            if valid and TIERS.index(computed_tier(score)) > TIERS.index(computed):
                computed = computed_tier(score)
        if TIERS.index(tier) < TIERS.index(computed):
            errors.append("%s: tier %s is below computed %s" % (block_id, tier, computed))
        elif TIERS.index(tier) > TIERS.index(computed) and not entry.get("tier_override"):
            errors.append("%s: tier %s above computed %s needs tier_override" % (block_id, tier, computed))
        max_tasks = tiers[tier].get("max_tasks")
        if isinstance(max_tasks, int) and len(entry.get("tasks", [])) > max_tasks:
            errors.append("%s: %d tasks exceeds max_tasks %d for %s"
                          % (block_id, len(entry.get("tasks", [])), max_tasks, tier))
        for dependency in entry.get("depends_on") or []:
            if dependency not in block_ids:
                errors.append("%s: unknown dependency %s" % (block_id, dependency))
    graph = {entry.get("id"): [d for d in entry.get("depends_on") or [] if d in block_ids] for entry in blocks}
    found = cycle_path(graph)
    if found:
        errors.append("dependency cycle: %s" % " -> ".join(found))
    return errors


def specs_gate_errors(root: Path) -> list:
    state = load_state(root)
    if not state["slice"]:
        return ["no slice set: run drydock.py slice set <id>"]
    folder = "specs/%s/" % state["slice"]
    # Spec Kit prints the analyze report and writes nothing; without the file the gate has nothing to show for it.
    errors = ["%s not found: %s" % (what, folder + name)
              for what, name in (("tasks file", "tasks.md"), ("analysis report", "analysis.md"))
              if not (root / folder / name).is_file()]
    return errors or undecided_findings(root / folder / "analysis.md")


def undecided_findings(path: Path) -> list:
    # a finding is a table row whose first cell is its id; a decision is that id in a table with a Decision column
    severe, decided, header = [], set(), None
    for line in path.read_text().splitlines():
        if not line.startswith("|"):
            header = None
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if header is None:
            header = cells
        elif not set("".join(cells)) <= set("-: "):
            if any(c in ("CRITICAL", "HIGH") for c in cells):
                severe.append(cells[0])
            col = next((i for i, h in enumerate(header) if h.lower().startswith("decisi")), None)
            if col is not None and col < len(cells) and cells[col]:
                decided.add(cells[0])
    return ["analysis.md: HIGH or CRITICAL finding %s has no decision (a row in a table with a Decision column)" % f
            for f in dict.fromkeys(severe) if f not in decided]


SWEEP_PATHS = (".drydock/", "PROJECT_STATE.md", ".gitignore", "specs/", "docs/", ".specify/", ".claude/skills/")


def base_branch(root: Path) -> str:
    return load_json(root / ".drydock" / "verify.json", {}).get("base_branch", "main")


def find_block(plan_data: dict, block_id: str) -> dict:
    for entry in plan_data["blocks"]:
        if entry.get("id") == block_id:
            return entry
    raise CliError(1, "unknown block %s" % block_id)


def evidence(root: Path, sha: str, mode: str) -> Optional[dict]:
    data = load_json(root / ".drydock" / "local" / "evidence" / ("%s.%s.json" % (sha, mode)), None)
    return data if isinstance(data, dict) else None


def passed_clean(root: Path, sha: str) -> bool:
    # evidence from a dirty tree tested files that are not in the commit
    return any((evidence(root, sha, mode) or {}).get("result") == "pass" and (evidence(root, sha, mode) or {}).get("dirty") is False
               for mode in ("fast", "full"))


def review_verdict(root: Path, block_id: str, sha: str) -> Optional[str]:
    path = root / ".drydock" / "local" / "reviews" / ("%s-%s.md" % (block_id, sha))
    try:
        first = path.read_text().splitlines()[0].strip()
    except (OSError, IndexError):
        return None
    return {"verdict: approve": "approve", "verdict: changes": "changes"}.get(first)


def unimplemented_tasks(root: Path, block_id: str) -> list:
    """Tasks of the block with no feat(<block>/<task>) commit and no TDD-Exempt commit in that scope."""
    diff_base, start = start_commit(root, block_id)
    done = set()
    for message in git(root, "log", "--format=%B%x00", "%s..HEAD" % (start or diff_base)).split("\0"):
        match = re.match(r"\s*(\w+)\(%s/(T\d{3,})\)!?:" % re.escape(block_id), message)
        if match and (match.group(1) == "feat" or re.search(r"^TDD-Exempt:\s*\S", message, re.M)):
            done.add(match.group(2))
    tasks = [t.get("id") for t in find_block(load_blocks(root), block_id).get("tasks") or []]
    return [t for t in tasks if t not in done]


def block_step(root: Path, block_id: str) -> str:
    head = git(root, "rev-parse", "HEAD")
    passed = passed_clean(root, head)
    verdict = review_verdict(root, block_id, head)
    full = evidence(root, head, "full") or {}
    todo = unimplemented_tasks(root, block_id)
    if todo:
        return "implement %s (test commit, then feat(%s/%s) commit) and run ./verify.sh --fast" % (todo[0], block_id, todo[0])
    if not passed:
        return "run ./verify.sh --fast on a clean tree"
    if verdict is None:
        return "dispatch the reviewer, then drydock.py review record %s --sha %s" % (block_id, head[:12])
    if verdict == "changes":
        return "fix the review findings and run ./verify.sh --fast"
    if not (full.get("result") == "pass" and full.get("dirty") is False):
        return "run ./verify.sh (full) on the approved commit"
    return ("open the PR: drydock.py block pr-body %s | gh pr create --title ... --body-file - ; then T1: "
            "drydock.py block merge %s; T2/T3: the user approves gh pr merge block/%s --squash --delete-branch "
            "--match-head-commit %s, then drydock.py block close %s"
            % (block_id, block_id, block_id, head, block_id))


def resolves_ref(root: Path, ref: str) -> bool:
    return subprocess.run(["git", "-C", str(root), "rev-parse", "--verify", "--quiet", ref],
                          capture_output=True).returncode == 0


def has_origin(root: Path) -> bool:
    return "origin" in git(root, "remote").split()


def block_start(root: Path, block_id: str) -> None:
    state = load_state(root)
    if state["phase"] != "build":
        raise CliError(1, "block start is only valid in build, not %s" % state["phase"])
    if state["current_block"]:
        raise CliError(1, "block %s is still in progress" % state["current_block"])
    errors = validate_blocks(root)
    if errors:
        raise CliError(1, "; ".join(errors))
    plan_data = load_blocks(root)
    entry = find_block(plan_data, block_id)
    if entry.get("status", "pending") != "pending":
        raise CliError(1, "block %s is %s, not pending" % (block_id, entry.get("status")))
    done = {b.get("id") for b in plan_data["blocks"] if b.get("status") == "done"}
    for dependency in entry.get("depends_on") or []:
        if dependency not in done:
            raise CliError(1, "block %s depends on %s, which is not done" % (block_id, dependency))
    base = base_branch(root)
    if git(root, "rev-parse", "--abbrev-ref", "HEAD") != base:
        raise CliError(1, "not on the base branch %s" % base)
    pending = [line[3:] for line in git(root, "-c", "core.quotePath=false", "status", "--porcelain",
                                        "--untracked-files=all").splitlines() if line.strip()]
    unexpected = [path for path in pending if not path.startswith(SWEEP_PATHS)]
    if unexpected:
        raise CliError(1, "unexpected pending changes: %s" % ", ".join(unexpected))
    git(root, "switch", "-c", "block/%s" % block_id)
    origin_ref = "refs/remotes/origin/%s" % base
    if subprocess.run(["git", "-C", str(root), "rev-parse", "--verify", "--quiet", origin_ref],
                      capture_output=True).returncode == 0:
        ahead = subprocess.run(["git", "-C", str(root), "rev-list", "%s..%s" % (origin_ref, base)],
                               capture_output=True, text=True).stdout.strip()
        if ahead:
            git(root, "branch", "-f", base, origin_ref)
            print("moved %s back to origin/%s; its local commits travel in block/%s" % (base, base, block_id))
    entry["status"] = "in_progress"
    write_json(root / ".drydock" / "blocks.json", plan_data)
    state["current_block"] = block_id
    save_state(root, state)
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "chore(drydock): start %s" % block_id)
    included = git(root, "show", "--name-only", "--format=", "HEAD").splitlines()
    print("started %s on branch block/%s" % (block_id, block_id))
    for path in included:
        print("  %s" % path)


def review_findings(root: Path, block_id: str) -> int:
    """Findings in every review round of the block: one "- " line each, blocking or not."""
    return sum(1 for path in (root / ".drydock" / "local" / "reviews").glob("%s-*.md" % block_id)
               for line in path.read_text().splitlines() if line.startswith("- "))


def close_block(root: Path, block_id: str, merged_sha: str, attempts: int, findings: int,
                pr_threads: Optional[int] = None) -> None:
    base = base_branch(root)
    git(root, "switch", base)
    if has_origin(root):
        git(root, "pull", "--ff-only", "origin", base)
    plan_data = load_blocks(root)
    entry = find_block(plan_data, block_id)
    entry["status"] = "done"
    write_json(root / ".drydock" / "blocks.json", plan_data)
    state = load_state(root)
    state["current_block"] = None
    metrics = root / ".drydock" / "metrics.jsonl"
    with metrics.open("a") as handle:
        handle.write(json.dumps({"block": block_id, "tier": entry.get("tier"), "attempts": attempts,
                                 "findings": findings, "review_findings": review_findings(root, block_id),
                                 "pr_threads": pr_threads, "merged_sha": merged_sha, "closed_at": now_utc()}) + "\n")
    save_state(root, state)
    print("closed %s on %s at %s" % (block_id, base, merged_sha[:7]))


HARNESS_PATHS = (".drydock/verify.json", ".drydock/deploy.json", ".drydock/routing.json", ".drydock/bin/", "verify.sh",
                 ".claude/settings.json", ".claude/agents/", ".github/workflows/",
                 "AGENTS.md", "CLAUDE.md", ".claude/skills/", ".specify/")   # un bloque que las toca no se auto-integra


def gh(root: Path, *args: str) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(["gh", *args], cwd=str(root), capture_output=True, text=True)
    except FileNotFoundError:
        raise CliError(1, "gh not found")


def checks_error(root: Path, number: int) -> Optional[str]:
    r = gh(root, "pr", "checks", str(number), "--json", "name,bucket,workflow")   # el código de salida de gh no se usa
    try:
        checks = json.loads(r.stdout)
    except ValueError:
        checks = None
    if not isinstance(checks, list) or not all(isinstance(c, dict) for c in checks):
        return "checks not green yet; run block merge again"
    if any(c.get("bucket") in ("fail", "cancel") for c in checks):
        return "checks failed; not merging"
    verified = any(c.get("workflow") == "verify" and c.get("bucket") == "pass" for c in checks)
    if not verified or any(c.get("bucket") not in ("pass", "skipping") for c in checks):
        return "checks not green yet; run block merge again"
    return None


THREADS_QUERY = ("query($owner:String!,$name:String!,$number:Int!){repository(owner:$owner,name:$name){pullRequest(number:$number)"
                 "{reviewThreads(first:100){nodes{isResolved} pageInfo{hasNextPage}}}}}")


def review_threads(root: Path, number) -> Optional[dict]:
    r = gh(root, "api", "graphql", "-F", "owner={owner}", "-F", "name={repo}", "-F", "number=%s" % number,
           "-f", "query=" + THREADS_QUERY)
    try:
        threads = json.loads(r.stdout)["data"]["repository"]["pullRequest"]["reviewThreads"]
        return {"open": sum(1 for t in threads["nodes"] if not t["isResolved"]), "total": len(threads["nodes"]),
                "more": bool(threads["pageInfo"]["hasNextPage"])}
    except (ValueError, KeyError, TypeError):
        return None


def threads_error(threads: Optional[dict], number) -> Optional[str]:
    # a bot's inline comment can come with a NEUTRAL check, so green checks do not mean nothing was raised
    if threads is None:
        return "cannot read the PR's review threads; not merging"
    if threads["more"]:
        return "more than 100 review threads; the user merges this one"
    if threads["open"]:
        return ("%d unresolved review thread%s on PR #%s; answer and resolve each one, then run block merge again"
                % (threads["open"], "" if threads["open"] == 1 else "s", number))
    return None


def pr_json(root: Path, ref: str, fields: str) -> dict:
    r = gh(root, "pr", "view", ref, "--json", fields)
    try:
        data = json.loads(r.stdout)
    except ValueError:
        data = None
    if r.returncode != 0 or not isinstance(data, dict):
        raise CliError(1, r.stderr.strip() or "gh pr view failed")
    return data


def block_merge(root: Path, args) -> None:
    block_id = args.id
    state = load_state(root)
    if state["current_block"] != block_id or git(root, "rev-parse", "--abbrev-ref", "HEAD") != "block/%s" % block_id:
        raise CliError(1, "block %s is not the current block on branch block/%s" % (block_id, block_id))
    entry = find_block(load_blocks(root), block_id)
    if entry.get("tier") != "T1":
        raise CliError(1, "only T1 blocks merge automatically")
    head = git(root, "rev-parse", "HEAD")
    full = evidence(root, head, "full")
    if not (full and full.get("result") == "pass" and full.get("dirty") is False):
        raise CliError(1, "no valid full verify evidence for %s" % head[:7])
    if full.get("tdd_exempt"):
        raise CliError(1, "block has TDD exemptions; the user merges this one")
    base = base_branch(root)
    diff_base, start = start_commit(root, block_id)
    # -z y --no-renames: ni comillas de git ni renombrados ocultan una ruta
    changed = git(root, "diff", "--name-only", "--no-renames", "-z", "%s...HEAD" % diff_base).split("\0")
    touched = [p for p in changed if p != ".specify/feature.json" and p.startswith(HARNESS_PATHS)]
    if touched:
        raise CliError(1, "block changes the harness (%s); the user merges this one" % ", ".join(touched))
    # el nivel se aprobó con el plan: tras el commit de inicio, el bloque no puede tocar blocks.json (ni bajarse a T1)
    if not start or subprocess.run(["git", "-C", str(root), "diff", "--quiet", start, "HEAD", "--",
                                     ".drydock/blocks.json"], capture_output=True).returncode != 0:
        raise CliError(1, "block changes its own plan (.drydock/blocks.json); the user merges this one")
    if review_verdict(root, block_id, head) != "approve":
        raise CliError(1, "no approving review for %s" % head[:7])
    pr = pr_json(root, "block/%s" % block_id, "number,state,headRefOid,baseRefName")
    if pr.get("state") != "OPEN" or pr.get("headRefOid") != head:
        raise CliError(1, "PR head %s is not local HEAD %s (push first)" % (str(pr.get("headRefOid"))[:7], head[:7]))
    if pr.get("baseRefName") != base:
        raise CliError(1, "PR targets %s, not %s" % (pr.get("baseRefName"), base))
    error = checks_error(root, pr.get("number"))
    threads = None if error else review_threads(root, pr.get("number"))
    error = error or threads_error(threads, pr.get("number"))
    if error:
        raise CliError(1, error)
    r = gh(root, "pr", "merge", str(pr.get("number")), "--squash", "--delete-branch", "--match-head-commit", head)
    if r.returncode != 0:
        raise CliError(1, r.stderr.strip() or "gh pr merge failed")
    merged_sha = merged_oid(root, str(pr.get("number")))
    close_block(root, block_id, merged_sha, args.attempts, args.findings, threads["total"])


def merged_oid(root: Path, ref: str) -> str:
    pr = pr_json(root, ref, "state,mergeCommit")
    if pr.get("state") != "MERGED" or not (pr.get("mergeCommit") or {}).get("oid"):
        raise CliError(1, "PR for %s is not merged" % ref)
    return pr["mergeCommit"]["oid"]


def block_abandon(root: Path, args) -> None:
    """Drops the block's branch and puts the block back to pending; the base keeps nothing of it."""
    state = load_state(root)
    if state["current_block"] != args.id:
        raise CliError(1, "block %s is not in progress" % args.id)
    base = base_branch(root)
    branch = "block/%s" % args.id
    plan_data = load_blocks(root)
    find_block(plan_data, args.id)["status"] = "pending"
    state["current_block"] = None
    _, start = start_commit(root, args.id)
    # block start commits the base's pending state and docs; they go back to the base as pending changes
    # shortcut: a deletion the start commit swept is not restored; restore it by hand if one ever matters
    swept = git(root, "show", "--name-only", "--diff-filter=d", "--format=", start).splitlines() if start else []
    git(root, "switch", "-q", "--discard-changes", base)
    if swept:
        git(root, "checkout", start, "--", *swept)
        git(root, "reset", "-q", "--", *swept)
    git(root, "branch", "-D", branch)
    write_json(root / ".drydock" / "blocks.json", plan_data)
    with (root / ".drydock" / "metrics.jsonl").open("a") as handle:   # "abandoned", not "block": the id is still free
        handle.write(json.dumps({"abandoned": args.id, "reason": args.reason, "at": now_utc()}) + "\n")
    save_state(root, state)
    print("abandoned %s; back on %s" % (args.id, base))
    if resolves_ref(root, "refs/remotes/origin/%s" % branch):
        print("origin still has %s: close its PR and delete the branch (git push origin --delete %s) before "
              "starting the block again" % (branch, branch))


def block_close(root: Path, args) -> None:
    state = load_state(root)
    if state["current_block"] != args.id:
        base = base_branch(root)
        hint = ("; if its PR was just merged, local %s may be behind: git pull --ff-only origin %s, then close again"
                % (base, base) if git(root, "rev-parse", "--abbrev-ref", "HEAD") == base else "")
        raise CliError(1, "block %s is not in progress%s" % (args.id, hint))
    if has_origin(root) and args.merged_sha:
        raise CliError(1, "--merged-sha is only for repositories without an origin remote")
    if not args.merged_sha:
        # gh finds PRs by branch name, and an older slice may have merged a PR from a branch with this name
        pr = pr_json(root, "block/%s" % args.id, "number,headRefOid")
        if review_verdict(root, args.id, str(pr.get("headRefOid"))) != "approve":
            raise CliError(1, "PR #%s for block/%s has head %s, with no approving review for %s; is it an older PR?"
                           % (pr.get("number"), args.id, str(pr.get("headRefOid"))[:7], args.id))
        threads = review_threads(root, pr.get("number"))
        close_block(root, args.id, merged_oid(root, str(pr.get("number"))), args.attempts, args.findings,
                    threads and threads["total"])
        return
    base = base_branch(root)
    ref = "origin/%s" % base if has_origin(root) else base
    if subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", args.merged_sha, ref],
                      capture_output=True).returncode != 0:
        raise CliError(1, "%s is not on %s" % (args.merged_sha[:7], base))
    close_block(root, args.id, args.merged_sha, args.attempts, args.findings)


def review_record(root: Path, args) -> None:
    state = load_state(root)
    if state["current_block"] != args.id:
        raise CliError(1, "block %s is not in progress" % args.id)
    head = git(root, "rev-parse", "HEAD")
    if len(args.sha) < 7 or not head.startswith(args.sha):
        raise CliError(1, "%s is not HEAD (%s)" % (args.sha, head[:7]))
    if not passed_clean(root, head):
        raise CliError(1, "no passing verify evidence from a clean tree for %s; commit or stash, then run ./verify.sh --fast" % head[:7])
    try:
        raw = (root / args.file).read_bytes() if args.file else sys.stdin.buffer.read()
        text = raw.decode("utf-8")
    except OSError as e:
        raise CliError(1, "cannot read %s: %s" % (args.file, e.strerror))
    except UnicodeDecodeError:
        raise CliError(1, "review is not valid UTF-8")
    if (text.splitlines() or [""])[0] not in ("verdict: approve", "verdict: changes"):
        raise CliError(1, 'review must start with "verdict: approve" or "verdict: changes"')
    path = root / ".drydock" / "local" / "reviews" / ("%s-%s.md" % (args.id, head))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    print("recorded %s for %s at %s" % (text.splitlines()[0], args.id, head[:7]))


def start_commit(root: Path, block_id: str) -> tuple:
    """(what the PR is compared with, the block's start commit or None)."""
    base = base_branch(root)
    diff_base = "origin/%s" % base if resolves_ref(root, "refs/remotes/origin/%s" % base) else base
    starts = git(root, "log", "--format=%H", "-F", "--grep=chore(drydock): start %s" % block_id,
                 "%s..HEAD" % diff_base).split()
    return diff_base, (starts[-1] if starts else None)


def pr_body(root: Path, block_id: str) -> str:
    if load_state(root)["current_block"] != block_id:
        raise CliError(1, "block %s is not in progress" % block_id)
    errors = validate_blocks(root)
    if errors:
        raise CliError(1, "; ".join(errors))
    plan_data = load_blocks(root)
    entry = find_block(plan_data, block_id)
    head = git(root, "rev-parse", "HEAD")
    full = evidence(root, head, "full")
    if not (full and full.get("sha") == head and full.get("result") == "pass" and full.get("dirty") is False):
        raise CliError(1, "no valid full verify evidence for %s" % head[:7])
    for key in ("steps", "tdd_exempt"):
        if not isinstance(full.get(key) or [], list) or not all(isinstance(item, dict) for item in full.get(key) or []):
            raise CliError(1, "verify evidence for %s is malformed (%s)" % (head[:7], key))
    if review_verdict(root, block_id, head) != "approve":
        raise CliError(1, "no approving review for %s" % head[:7])
    review = (root / ".drydock" / "local" / "reviews" / ("%s-%s.md" % (block_id, head))).read_text().strip()
    texts, _ = parse_tasks(root / plan_data.get("tasks_file", ""))
    lines = ["## %s: %s" % (block_id, entry.get("title", "")), "", "Tier: %s · Commit: %s" % (entry.get("tier"), head[:7]),
             "", "### Tasks"]
    lines += ["- %s %s" % (t.get("id"), texts.get(t.get("id"), "")) for t in entry.get("tasks") or []]
    diff_base, start = start_commit(root, block_id)
    carried = git(root, "log", "--reverse", "--format=%h %s", "%s..%s^" % (diff_base, start)).splitlines() if start else []
    if carried:                                          # phase commits that were never pushed travel in the block's PR
        lines += ["", "### Carried from the base",
                  "These commits were on local %s, not on origin, when the block started. They are not the block's work:"
                  % base_branch(root)]
        lines += ["- %s" % c for c in carried]
    lines += ["", "### Review", review, "", "### Verify", "| Step | Exit | Seconds |", "|---|---|---|"]
    lines += ["| %s | %s | %s |" % (s.get("name"), s.get("exit"), s.get("seconds")) for s in full.get("steps") or []]
    exempt = full.get("tdd_exempt") or []
    lines += ["", "### TDD exemptions"]
    lines += ["- %s: %s" % (str(e.get("sha"))[:7], e.get("reason")) for e in exempt] or ["None"]
    return "\n".join(lines) + "\n"


def build_gate_errors(root: Path) -> list:
    state = load_state(root)
    try:
        plan_data = load_blocks(root)
    except CliError as e:
        return [e.message]
    if plan_data.get("slice") != state["slice"]:
        return ['blocks.json is for slice "%s", current slice is "%s"' % (plan_data.get("slice"), state["slice"])]
    if state["current_block"]:
        return ["block %s is still in progress" % state["current_block"]]
    return ["block %s is %s" % (b.get("id"), b.get("status", "pending"))
            for b in plan_data["blocks"] if b.get("status") != "done"] or deploy_errors(root) or quickstart_errors(root)


def quickstart_errors(root: Path) -> list:
    # the deploy proves the release starts; only the record shows that someone walked the slice's quickstart on it
    slice_id = load_state(root)["slice"]
    run_file = "docs/drydock/quickstart-run-%s.md" % slice_id
    if (root / "specs" / slice_id / "quickstart.md").is_file() and not (root / run_file).is_file():
        return ["no quickstart run record: write %s (each step: who ran it, when, result)" % run_file]
    return []


def deploy_errors(root: Path) -> list:
    base = base_branch(root)
    if not resolves_ref(root, base):
        return ["base branch %s does not exist" % base]
    sha = git(root, "rev-parse", base)
    if (evidence(root, sha, "deploy") or {}).get("result") == "pass":
        return []
    return ["no passing deploy evidence for %s (%s): run drydock.py deploy" % (base, sha[:12])]


def clean_clone(root: Path) -> int:
    """Runs verify on what git has, without the files only this machine has."""
    with tempfile.TemporaryDirectory() as tmp:
        clone = os.path.join(tmp, "clone")
        git(root, "clone", "-q", str(root), clone)
        return subprocess.run(["./verify.sh"], cwd=clone).returncode


def cmd_clean_clone(root: Path, args) -> int:
    if clean_clone(root) != 0:
        raise CliError(1, "clean-clone: fail")
    print("clean-clone: pass")
    return 0


def review_gate_errors(root: Path) -> list:
    return deploy_errors(root) or ([] if clean_clone(root) == 0 else ["verify fails in a clean clone: run drydock.py clean-clone"])


def cmd_deploy(root: Path, args) -> int:
    config = load_json(root / ".drydock" / "deploy.json", None)
    if not isinstance(config, dict) or not all(isinstance(config.get(k), str) and config[k].strip() for k in ("deploy", "smoke")):
        raise CliError(2, ".drydock/deploy.json is missing or lacks the deploy and smoke commands")
    state = load_state(root)
    if state["phase"] not in ("build", "review"):
        raise CliError(1, "deploy runs in build or review, not in %s" % state["phase"])
    if state["phase"] == "build" and (state["current_block"]
                                      or any(b.get("status") != "done" for b in load_blocks(root)["blocks"])):
        raise CliError(1, "slice has open blocks")
    base = base_branch(root)
    if git(root, "rev-parse", "--abbrev-ref", "HEAD") != base:
        raise CliError(1, "not on the base branch %s" % base)
    # What ships is what was reviewed and merged: the remote base, not a local commit nobody saw.
    if not has_origin(root) or subprocess.run(["git", "-C", str(root), "fetch", "-q", "origin", base]).returncode != 0:
        raise CliError(1, "cannot fetch origin/%s: deploy ships the pushed base branch" % base)
    head = git(root, "rev-parse", "HEAD")
    if head != git(root, "rev-parse", "refs/remotes/origin/%s" % base):
        raise CliError(1, "HEAD is not origin/%s: pull or push first" % base)
    pending = [line[3:] for line in git(root, "-c", "core.quotePath=false", "status", "--porcelain",
                                        "--untracked-files=all").splitlines() if line.strip()]
    stray = [path for path in pending if path not in STATE_PATHS]
    if stray:
        raise CliError(1, "uncommitted changes outside the state files: %s" % ", ".join(stray))
    steps, failed = [], None
    for name, command in (("verify", "./verify.sh"), ("deploy", config["deploy"]), ("smoke", config["smoke"])):
        started = time.time()
        code = subprocess.run(command, shell=True, cwd=str(root)).returncode
        steps.append({"name": name, "exit": code, "seconds": round(time.time() - started, 1)})
        if code != 0:
            failed = name
            break
    write_json(root / ".drydock" / "local" / "evidence" / ("%s.deploy.json" % head),
               {"sha": head, "mode": "deploy", "result": "fail" if failed else "pass", "failed": failed,
                "steps": steps, "finished_at": now_utc()})
    if failed:
        raise CliError(1, "%s failed (exit %d); nothing is rolled back" % (failed, steps[-1]["exit"]))
    print("deploy: pass (%s)" % head[:12])
    return 0


GATE_CHECKS["prepare"] = lambda root: doctor_report(root)[0]
GATE_CHECKS["blocks"] = validate_blocks
GATE_CHECKS["specs"] = specs_gate_errors
GATE_CHECKS["build"] = build_gate_errors
GATE_CHECKS["review"] = review_gate_errors


def cmd_init(root: Path, args) -> None:
    if (root / ".drydock" / "state.json").exists():
        raise CliError(1, "already initialized")
    (root / ".drydock").mkdir(exist_ok=True)
    shutil.copyfile(str(templates_dir() / "routing.json"), str(root / ".drydock" / "routing.json"))
    settings = root / ".claude" / "settings.json"
    template = load_json(templates_dir() / "settings.json", {})
    write_json(settings, merge_settings(load_json(settings, {}), {"permissions": template.get("permissions", {})}))
    ensure_gitignore(root)
    ignore_lines(root, *TOOL_IGNORES)
    save_state(root, {"version": 1, "phase": PHASES[0], "gates": {p: None for p in PHASES},
                      "slice": None, "slices_done": [], "current_block": None})


def cmd_status(root: Path, args) -> None:
    state = load_state(root)
    if args.phase:
        # dontAsk denies Read on the skill's own files, so the router injects them through this command
        skill = Path(__file__).resolve().parent.parent
        if state["phase"] in PHASES:
            name = "%d-%s.md" % (PHASES.index(state["phase"]) + 1, state["phase"])
            print((skill / "phases" / name).read_text() + "\n" + (skill / "adapters" / "claude.md").read_text(), end="")
        return
    print("phase: %s\nslice: %s\nblock: %s\nnext: %s"
          % (state["phase"], state["slice"] or "-", state["current_block"] or "-",
             next_action(root, state, live=True)))


def cmd_gate_pass(root: Path, args) -> None:
    state = load_state(root)
    phase = args.phase
    if state["phase"] != phase:
        raise CliError(1, "current phase is %s, not %s" % (state["phase"], phase))
    reopen = phase == "review" and args.next == "specs"   # a correction slice: nothing is closed, so nothing is checked
    if phase == "review" and args.next == "review":
        raise CliError(1, "in review, --next only takes specs")
    check = None if reopen else GATE_CHECKS.get(phase)
    if check:
        errors = check(root)
        if errors:
            for error in errors:
                print("error: %s" % error, file=sys.stderr)
            return 1
    if reopen:
        for p in ("specs", "blocks", "build", "review"):
            state["gates"][p] = None
        state["phase"] = "specs"
        save_state(root, state)
        print("review reopened -> specs")
        return
    if (phase == "build") != (args.next is not None):
        raise CliError(1, "--next is required in build and only valid there" if phase == "build"
                       else "--next is only valid in build")
    if phase == "build" and not state["slice"]:
        raise CliError(1, "no slice set in build")
    if phase == "build":
        new = args.next
        state["slices_done"].append(state["slice"])
        state["slice"] = None
        if new == "specs":
            for p in ("specs", "blocks", "build"):
                state["gates"][p] = None
        else:
            state["gates"][phase] = {"passed_at": now_utc(), "note": args.note}
    else:
        new = PHASES[PHASES.index(phase) + 1] if phase != "review" else CLOSED
        state["gates"][phase] = {"passed_at": now_utc(), "note": args.note}
    state["phase"] = new
    save_state(root, state)
    print("gate %s closed -> %s" % (phase, new))
    if phase in ("architecture", "prepare"):
        if phase == "architecture":                      # phase 3 dispatches the auditor
            cmd_agents(root, args)
        # Claude Code loads agents, skills and hooks when a session starts
        print("open a new session before phase %s: this one does not see what was just installed" % new)


def cmd_slice_set(root: Path, args) -> None:
    state = load_state(root)
    if state["phase"] != "specs":
        raise CliError(1, "slice set is only valid in specs")
    if args.id in ("", "..") or Path(args.id).name != args.id:      # one directory name, not a path
        raise CliError(1, "invalid slice id: %r" % args.id)
    if not (root / "specs" / args.id).is_dir():
        raise CliError(1, "specs/%s/ does not exist" % args.id)
    state["slice"] = args.id
    save_state(root, state)


def cmd_render_state(root: Path, args) -> None:
    load_state(root)
    render_state(root)


def cmd_harness(root: Path, args) -> None:
    steps = templates_dir() / "verify-steps" / ("%s.json" % args.stack)
    if not steps.is_file():
        available = ", ".join(sorted(p.stem for p in (templates_dir() / "verify-steps").glob("*.json")))
        raise CliError(1, "unknown stack %s; available: %s" % (args.stack, available))
    copies = (("verify.sh", "verify.sh", True),
              (".drydock/bin/verify.py", "verify.py", True),
              (".drydock/bin/pr_gate.py", "pr_gate.py", True),
              (".drydock/verify.json", "verify-steps/%s.json" % args.stack, False),
              (".github/workflows/verify.yml", "ci/github-actions-%s.yml" % args.stack, False))
    for rel, src, owned in copies:
        dst = root / rel
        existed = dst.exists()
        if existed and not (args.force and owned):
            print("kept %s" % rel)
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(str(templates_dir() / src), str(dst))
        if rel == "verify.sh":
            os.chmod(str(dst), 0o755)
        print("%s %s" % ("overwrote" if existed else "created", rel))
    settings = root / ".claude" / "settings.json"
    merged = merge_settings(load_json(settings, {}), load_json(templates_dir() / "settings.json", {}))
    write_json(settings, merge_settings(merged, {"permissions": deploy_rules(root)}))
    print("merged .claude/settings.json")
    ensure_gitignore(root)


def deploy_rules(root: Path) -> dict:
    """The deploy command and the scripts deploy.json lists in "ask" need the user's yes; those in "deny"
    print a one-time secret, so an agent never runs them and the user runs them in their own terminal."""
    config = load_json(root / ".drydock" / "deploy.json", {})
    if not isinstance(config, dict):
        return {}
    rule = lambda command: "Bash(*%s*)" % command.split()[0].removeprefix("./")
    rules = {"ask": [rule(config["deploy"])] if isinstance(config.get("deploy"), str) and config["deploy"].strip() else []}
    for kind in ("ask", "deny"):
        paths = config.get(kind, [])
        if not isinstance(paths, list) or not all(isinstance(x, str) and x.strip() for x in paths):
            raise CliError(1, '.drydock/deploy.json: "%s" must be a list of script paths' % kind)
        rules.setdefault(kind, []).extend(rule(x) for x in paths)
    return rules


DOC_KINDS = {"agents": ("AGENTS.md.tmpl", "AGENTS.md"), "claude": ("CLAUDE.md.tmpl", "CLAUDE.md"),
             "claude-local": ("CLAUDE.local.md.tmpl", "CLAUDE.local.md")}


def cmd_doc_new(root: Path, args) -> None:
    """Copies a document template into the product: a session cannot read files outside the repository it works in."""
    source, rel = DOC_KINDS.get(args.kind, ("docs/%s.md" % args.kind, "docs/drydock/%s.md" % args.kind))
    text = (templates_dir() / source).read_text()
    if args.kind == "adr":
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", args.slug or ""):
            raise CliError(1, "adr needs a slug of lowercase words joined by hyphens, e.g. use-sqlite")
        numbers = [int(p.name[:4]) for p in (root / "docs" / "adr").glob("[0-9][0-9][0-9][0-9]-*.md")]
        number = "%04d" % (max(numbers, default=0) + 1)
        rel, text = "docs/adr/%s-%s.md" % (number, args.slug), text.replace("<NNNN>", number)
    elif args.slug:
        raise CliError(1, "only adr takes a slug")
    if args.kind == "final-review" and load_state(root).get("slice"):   # later documents cite each slice's review
        rel = "docs/drydock/final-review-%s.md" % load_state(root)["slice"]
    if (root / rel).exists():
        raise CliError(1, "%s already exists" % rel)
    (root / rel).parent.mkdir(parents=True, exist_ok=True)
    (root / rel).write_text(text)
    if rel == "CLAUDE.local.md":                          # personal: never versioned
        ignore_lines(root, rel)
    print(rel)


def cmd_block(root: Path, args) -> None:
    if args.sub == "start":
        block_start(root, args.id)
    elif args.sub == "merge":
        block_merge(root, args)
    elif args.sub == "pr-body":
        sys.stdout.write(pr_body(root, args.id))
    elif args.sub == "abandon":
        block_abandon(root, args)
    else:
        block_close(root, args)


def cmd_blocks(root: Path, args) -> int:
    errors = validate_blocks(root)
    if errors:
        for error in errors:
            print("error: %s" % error, file=sys.stderr)
        return 1
    print("blocks: ok")


def cmd_doctor(root: Path, args) -> int:
    errors, warnings = doctor_report(root)
    for error in errors:
        print("error: %s" % error)
    for warning in warnings:
        print(warning)
    if errors:
        print("doctor: %d error(s)" % len(errors))
        return 1
    print("doctor: ok" + (" (%d warnings)" % len(warnings) if warnings else ""))
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="drydock.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init").set_defaults(fn=cmd_init)
    p = sub.add_parser("status")
    p.add_argument("--soft", action="store_true")
    p.add_argument("--phase", action="store_true")
    p.set_defaults(fn=cmd_status)
    p = sub.add_parser("gate").add_subparsers(dest="sub", required=True).add_parser("pass")
    p.add_argument("phase", choices=PHASES)
    p.add_argument("--note")
    p.add_argument("--next", choices=("specs", "review"))
    p.set_defaults(fn=cmd_gate_pass)
    p = sub.add_parser("slice").add_subparsers(dest="sub", required=True).add_parser("set")
    p.add_argument("id")
    p.set_defaults(fn=cmd_slice_set)
    sub.add_parser("render-state").set_defaults(fn=cmd_render_state)
    p = sub.add_parser("harness").add_subparsers(dest="sub", required=True).add_parser("install")
    p.add_argument("--stack", required=True)
    p.add_argument("--force", action="store_true")
    p.set_defaults(fn=cmd_harness)
    sub.add_parser("agents").add_subparsers(dest="sub", required=True).add_parser("render").set_defaults(fn=cmd_agents)
    p = sub.add_parser("doc").add_subparsers(dest="sub", required=True).add_parser("new")
    p.add_argument("kind", choices=("brief", "stack", "audit", "adr", "skills", "final-review", "pending", "agents", "claude", "claude-local"))
    p.add_argument("slug", nargs="?")
    p.set_defaults(fn=cmd_doc_new)
    sub.add_parser("deploy").set_defaults(fn=cmd_deploy)
    sub.add_parser("clean-clone").set_defaults(fn=cmd_clean_clone)
    sub.add_parser("doctor").set_defaults(fn=cmd_doctor)
    p = sub.add_parser("blocks").add_subparsers(dest="sub", required=True).add_parser("validate")
    p.set_defaults(fn=cmd_blocks)
    block_parser = sub.add_parser("block").add_subparsers(dest="sub", required=True)
    p = block_parser.add_parser("start")
    p.add_argument("id")
    p.set_defaults(fn=cmd_block)
    p = block_parser.add_parser("pr-body")
    p.add_argument("id")
    p.set_defaults(fn=cmd_block)
    p = sub.add_parser("review").add_subparsers(dest="sub", required=True).add_parser("record")
    p.add_argument("id")
    p.add_argument("--sha", required=True)
    p.add_argument("--file", help="the review the reviewer wrote, relative to the repository root; default: stdin")
    p.set_defaults(fn=review_record)
    p = block_parser.add_parser("merge")
    p.add_argument("id")
    p.add_argument("--attempts", type=int, default=1)
    p.add_argument("--findings", type=int, default=0)
    p.set_defaults(fn=cmd_block)
    p = block_parser.add_parser("abandon")
    p.add_argument("id")
    p.add_argument("--reason", required=True)
    p.set_defaults(fn=cmd_block)
    p = block_parser.add_parser("close")
    p.add_argument("id")
    p.add_argument("--merged-sha")
    p.add_argument("--attempts", type=int, default=1)
    p.add_argument("--findings", type=int, default=0)
    p.set_defaults(fn=cmd_block)
    return ap


def main(argv: Optional[list] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.fn(repo_root(Path.cwd()), args) or 0
    except Exception as e:
        # --soft must never fail: a malformed state file cannot stop the skill from loading
        if getattr(args, "soft", False):
            print("drydock: %s" % e)
            return 0
        if isinstance(e, CliError):
            print("error: %s" % e.message, file=sys.stderr)
            return e.code
        raise


if __name__ == "__main__":
    sys.exit(main())
