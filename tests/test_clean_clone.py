from helpers import PHASES, RepoCase

class CleanCloneTests(RepoCase):
    def harness(self, run):
        self.install_verify({"steps": [{"name": "unit", "mode": "fast", "run": run}]})

    def test_clean_clone_runs_verify_in_fresh_clone(self):
        self.harness("test -e README.md && test ! -e stray.txt")
        self.write("stray.txt", "only on this machine\n")                 # sin versionar: el clon no lo tiene
        r = self.cli("clean-clone")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("clean-clone: pass", r.stdout)
        self.assertFalse(list((self.repo / ".drydock/local").glob("evidence/*")), "the clone's evidence stays in the clone")

    def test_clean_clone_fails_when_verify_fails(self):
        self.harness("exit 1")
        r = self.cli("clean-clone")
        self.assertEqual(r.returncode, 1)
        self.assertIn("clean-clone: fail", r.stderr)

    def test_gate_pass_review_requires_clean_clone_and_deploy(self):
        self.harness("test ! -e stray.txt")
        self.set_phase("review")
        r = self.cli("gate", "pass", "review")
        self.assertEqual(r.returncode, 1)
        self.assertIn("no passing deploy evidence for main", r.stderr)
        self.write_evidence(mode="deploy")
        self.commit("feat: breaks the clone", {"stray.txt": "x\n"})
        self.write_evidence(mode="deploy")
        r = self.cli("gate", "pass", "review")
        self.assertEqual(r.returncode, 1)
        self.assertIn("verify fails in a clean clone", r.stderr)
        self.git("rm", "-q", "stray.txt")
        self.commit("fix: clone")
        self.write_evidence(mode="deploy")
        self.assertEqual(self.cli("gate", "pass", "review").returncode, 0)
        self.assertEqual(self.state()["phase"], "closed")

    def test_review_can_return_to_specs(self):
        self.set_phase("review")                                           # sin arnés ni evidencia: no se cierra nada
        self.set_state(slices_done=["001-skeleton"])
        self.assertEqual(self.cli("gate", "pass", "review", "--next", "review").returncode, 1)
        r = self.cli("gate", "pass", "review", "--next", "specs")
        self.assertEqual(r.returncode, 0, r.stderr)
        s = self.state()
        self.assertEqual((s["phase"], s["slice"], s["slices_done"]), ("specs", None, ["001-skeleton"]))
        self.assertEqual([s["gates"][p] for p in PHASES[4:]], [None] * 4)
        self.assertIsNotNone(s["gates"]["prepare"])
