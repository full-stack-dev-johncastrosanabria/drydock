import json, os, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLI = ROOT / "bin" / "drydock.py"
TEMPLATES = ROOT / "templates"
FIXTURES = ROOT / "tests" / "fixtures"
PHASES = ["requirements", "architecture", "audit", "prepare", "specs", "blocks", "build", "review"]
TS = r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$"

def run(cmd, cwd, stdin=None, env=None):
    env = {**os.environ, **(env or {}), "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull,
           "XDG_CONFIG_HOME": os.devnull}            # sin el ~/.config/git/ignore del usuario
    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        env.pop(name, None)
    return subprocess.run([str(c) for c in cmd], cwd=str(cwd), input=stdin or "", capture_output=True, text=True, env=env)

class RepoCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()          # macOS: /var es un enlace a /private/var
        self.repo = self.tmp / "repo"
        self.repo.mkdir()
        self.git("init", "-q", "-b", "main")
        for key, value in (("user.email", "t@example.invalid"), ("user.name", "T"), ("commit.gpgsign", "false")):
            self.git("config", key, value)
        self.commit("chore: seed", {"README.md": "seed\n"})

    def git(self, *args):
        r = run(["git", *args], self.repo)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.strip()

    def cli(self, *args, stdin=None, env=None):
        return run([sys.executable, CLI, *args], self.repo, stdin, env)

    def write(self, rel, text):
        path = self.repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def write_json(self, rel, obj): return self.write(rel, json.dumps(obj, indent=2) + "\n")
    def read_json(self, rel): return json.loads((self.repo / rel).read_text())
    def head(self): return self.git("rev-parse", "HEAD")
    def state(self): return self.read_json(".drydock/state.json")
    def set_state(self, **changes): self.write_json(".drydock/state.json", {**self.state(), **changes})

    def commit(self, message, files=None):
        for rel, text in (files or {}).items():
            self.write(rel, text)
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", message)
        return self.head()

    def install_verify(self, config):                # copia los dos archivos, escribe verify.json y .gitignore, hace commit
        for src, dst in ((TEMPLATES / "verify.py", ".drydock/bin/verify.py"), (TEMPLATES / "verify.sh", "verify.sh")):
            (self.repo / dst).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(src, self.repo / dst)
        os.chmod(self.repo / "verify.sh", 0o755)
        self.write(".gitignore", ".drydock/local/\n")
        self.write_json(".drydock/verify.json", config)
        return self.commit("chore: harness")

    def set_verify(self, **changes):                 # mezcla claves en verify.json y hace commit
        self.write_json(".drydock/verify.json", {**self.read_json(".drydock/verify.json"), **changes})
        return self.commit("chore: verify config")

    def write_evidence(self, mode="full", result="pass", dirty=False, sha=None, tdd_exempt=()):
        sha = sha or self.head()
        return self.write_json(f".drydock/local/evidence/{sha}.{mode}.json",
                               {"sha": sha, "mode": mode, "result": result, "dirty": dirty, "steps": [],
                                "tdd_exempt": list(tdd_exempt), "finished_at": "2026-01-01T00:00:00Z"})

    def write_review(self, block, verdict="approve", sha=None):
        return self.write(f".drydock/local/reviews/{block}-{sha or self.head()}.md", f"verdict: {verdict}\n\nok\n")

    def set_phase(self, phase, slice=None):          # salta a una fase: init si hace falta, gates anteriores cerrados
        if not (self.repo / ".drydock/state.json").exists():
            self.cli("init")
        closed = {"passed_at": "2026-01-01T00:00:00Z", "note": None}
        gates = {p: (dict(closed) if PHASES.index(p) < PHASES.index(phase) else None) for p in PHASES}
        self.set_state(phase=phase, gates=gates, slice=slice)

    def snapshot(self):                              # {ruta relativa: bytes} de todo lo que no es .git
        files = (p for p in sorted(self.repo.rglob("*")) if p.is_file())
        return {str(p.relative_to(self.repo)): p.read_bytes() for p in files if ".git" not in p.relative_to(self.repo).parts}


LOW = {"novelty": 0, "scope": 0, "risk": 0, "testing": 0, "ambiguity": 0}

def task(task_id, **score):
    return {"id": task_id, "score": {**LOW, **score}}

def block(block_id, tasks, tier="T1", **extra):
    return {"id": block_id, "title": f"Block {block_id}", "tier": tier, "tier_override": None, "depends_on": [],
            "status": "pending", "tasks": [task(t) if isinstance(t, str) else t for t in tasks], **extra}

def plan(*blocks):
    return {"version": 1, "slice": "001-skeleton", "tasks_file": "specs/001-skeleton/tasks.md", "blocks": list(blocks)}

def valid_plan():                                    # cubre tasks-a.md
    return plan(block("B01", ["T001", "T002", "T003"]),
                block("B02", ["T004"], depends_on=["B01"]),
                block("B03", [task("T005", risk=2, novelty=1)], tier="T2", depends_on=["B02"]))

class BlocksCase(RepoCase):
    def setUp(self):
        super().setUp()
        self.set_phase("blocks", slice="001-skeleton")
        self.commit("chore: init drydock")         # lo que deja init (settings, routing) ya está en la base, como en un producto real
        self.write("specs/001-skeleton/tasks.md", (FIXTURES / "tasks-a.md").read_text())

    def validate(self, plan_obj):
        self.write_json(".drydock/blocks.json", plan_obj)
        return self.cli("blocks", "validate")

    def block_of(self, block_id):
        return next(b for b in self.read_json(".drydock/blocks.json")["blocks"] if b["id"] == block_id)


class FakeGh:
    def __init__(self, case, pr, checks="pass"):
        self.dir = case.tmp / "gh"
        self.dir.mkdir()
        (case.tmp / "bin").mkdir()
        shutil.copy(ROOT / "tests" / "fake_gh.py", case.tmp / "bin" / "gh")
        os.chmod(case.tmp / "bin" / "gh", 0o755)
        self.env = {"PATH": f"{case.tmp / 'bin'}{os.pathsep}{os.environ['PATH']}", "FAKE_GH_DIR": str(self.dir)}
        self.set(pr=pr, checks=checks)

    def set(self, pr=None, checks=None):
        if pr is not None:
            (self.dir / "pr.json").write_text(json.dumps(pr))
        if checks is not None:
            (self.dir / "checks").write_text(checks)

    def calls(self):
        log = self.dir / "calls.log"
        return log.read_text().splitlines() if log.exists() else []
