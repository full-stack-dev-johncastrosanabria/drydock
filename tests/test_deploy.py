from helpers import RepoCase, block, plan

class DeployTests(RepoCase):
    def setUp(self):
        super().setUp()
        self.trace = self.tmp / "trace"
        self.cli("init")
        self.install_verify({"steps": [{"name": "unit", "mode": "fast", "run": f"echo verify >> {self.trace}"}]})
        self.set_phase("build", slice="001-skeleton")
        self.write_json(".drydock/blocks.json", plan(block("B01", ["T001"], status="done")))
        self.set_deploy()
        self.git("init", "-q", "--bare", str(self.tmp / "origin.git"))
        self.git("remote", "add", "origin", str(self.tmp / "origin.git"))
        self.push()

    def set_deploy(self, smoke=None):
        self.write_json(".drydock/deploy.json", {"deploy": f"echo deploy >> {self.trace}",
                                                 "smoke": smoke or f"echo smoke >> {self.trace}"})

    def push(self):
        self.commit("chore: state")
        self.git("push", "-q", "origin", "main")

    def deploy_evidence(self):
        return self.read_json(f".drydock/local/evidence/{self.head()}.deploy.json")

    def refused(self, text, code=1):
        r = self.cli("deploy")
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        self.assertIn(text, r.stderr)
        self.assertFalse(self.trace.exists(), "nothing may run when deploy is refused")

    def test_deploy_runs_verify_then_deploy_then_smoke(self):
        r = self.cli("deploy")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.trace.read_text().split(), ["verify", "deploy", "smoke"])
        e = self.deploy_evidence()
        self.assertEqual((e["sha"], e["result"], e["failed"]), (self.head(), "pass", None))
        self.assertEqual([s["name"] for s in e["steps"]], ["verify", "deploy", "smoke"])

    def test_deploy_refuses_open_blocks(self):
        self.write_json(".drydock/blocks.json", plan(block("B01", ["T001"], status="done"), block("B02", ["T002"])))
        self.push()
        self.refused("slice has open blocks")
        self.set_phase("specs")
        self.push()
        self.refused("deploy runs in build or review")

    def test_deploy_requires_base_branch_and_pushed_head(self):
        self.commit("feat: not pushed", {"a.txt": "a\n"})
        self.refused("HEAD is not origin/main")
        self.git("switch", "-q", "-c", "block/B09")
        self.refused("not on the base branch main")

    def test_deploy_failure_writes_failed_evidence(self):
        self.set_deploy(smoke="exit 3")
        self.push()
        r = self.cli("deploy")
        self.assertEqual(r.returncode, 1)
        self.assertIn("smoke failed", r.stderr)
        e = self.deploy_evidence()
        self.assertEqual((e["result"], e["failed"], e["steps"][-1]["exit"]), ("fail", "smoke", 3))

    def test_deploy_tolerates_only_state_file_changes(self):
        self.write("stray.txt", "x\n")
        self.refused("uncommitted changes outside the state files: stray.txt")
        (self.repo / "stray.txt").unlink()
        self.set_state(slices_done=["000-earlier"])               # estado sin confirmar: no es código
        self.assertEqual(self.cli("deploy").returncode, 0)

    def test_gate_pass_build_requires_the_quickstart_run(self):        # el revisor final no encontró rastro de quickstart
        slice_id = self.state()["slice"]
        self.write(f"specs/{slice_id}/quickstart.md", "1. Open the app.\n")
        self.push()
        self.assertEqual(self.cli("deploy").returncode, 0)
        r = self.cli("gate", "pass", "build", "--next", "review")
        self.assertEqual(r.returncode, 1)
        self.assertIn(f"docs/drydock/quickstart-run-{slice_id}.md", r.stderr)
        self.write(f"docs/drydock/quickstart-run-{slice_id}.md", "| Step | Who | When | Result |\n")
        self.assertEqual(self.cli("gate", "pass", "build", "--next", "review").returncode, 0)

    def test_missing_deploy_json_exits_2(self):
        for text in (None, "{broken", '{"deploy": "x"}'):
            (self.repo / ".drydock/deploy.json").unlink()
            if text:
                self.write(".drydock/deploy.json", text)
            self.refused(".drydock/deploy.json", code=2)
            self.write(".drydock/deploy.json", "{}")

    def test_gate_pass_build_requires_deploy_evidence(self):
        self.assertIn("drydock.py deploy, then drydock.py gate pass build", self.cli("status").stdout)
        r = self.cli("gate", "pass", "build", "--next", "review")
        self.assertEqual(r.returncode, 1)
        self.assertIn("no passing deploy evidence for main", r.stderr)
        self.set_deploy(smoke="exit 1")
        self.push()
        self.cli("deploy")
        self.assertEqual(self.cli("gate", "pass", "build", "--next", "review").returncode, 1)   # evidencia en rojo no vale
        self.set_deploy()
        self.push()
        self.assertEqual(self.cli("deploy").returncode, 0)
        self.assertEqual(self.cli("gate", "pass", "build", "--next", "review").returncode, 0)
