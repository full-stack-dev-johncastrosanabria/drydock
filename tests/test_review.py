from helpers import BlocksCase, valid_plan

class ReviewTests(BlocksCase):
    def setUp(self):
        super().setUp()
        self.write_json(".drydock/blocks.json", valid_plan())
        self.set_phase("build", slice="001-skeleton")
        self.cli("block", "start", "B01")
        self.commit("feat(B01/T001): x", {"src/x.txt": "x\n"})

    def record(self, text, sha=None, block_id="B01"):
        return self.cli("review", "record", block_id, "--sha", sha or self.head(), stdin=text)

    def test_requires_head_sha(self):
        self.write_evidence(mode="fast")
        self.assertEqual(self.record("verdict: approve\n", sha=self.git("rev-parse", "HEAD~1")).returncode, 1)

    def test_requires_passing_verify_evidence(self):
        r = self.record("verdict: approve\n")
        self.assertEqual(r.returncode, 1)
        self.assertIn("./verify.sh --fast", r.stderr)
        self.write_evidence(mode="fast", result="fail")
        self.assertEqual(self.record("verdict: approve\n").returncode, 1)

    def test_writes_review_verbatim(self):
        self.write_evidence(mode="fast")
        text = "verdict: changes\n\n- src/x.txt:1 missing validation\n"
        self.assertEqual(self.record(text).returncode, 0)
        self.assertEqual((self.repo / f".drydock/local/reviews/B01-{self.head()}.md").read_text(), text)
        self.assertEqual(self.record("verdict: approve\n", sha=self.head()[:12]).returncode, 0)      # prefijo de 7 o más

    def test_rejects_missing_verdict_line(self):
        self.write_evidence(mode="fast")
        for text in ("looks good\n", "verdict: maybe\n", ""):
            self.assertEqual(self.record(text).returncode, 1, text)

    def test_rejects_other_block(self):
        self.write_evidence(mode="fast")
        self.assertEqual(self.record("verdict: approve\n", block_id="B02").returncode, 1)

    def test_pr_body(self):
        self.write_evidence(mode="fast")
        self.assertEqual(self.cli("block", "pr-body", "B01").returncode, 1)      # falta verify completo y veredicto
        self.write_evidence(mode="full", tdd_exempt=[{"sha": self.head(), "reason": "pure rename"}])
        self.record("verdict: approve\n\nLGTM\n")
        r = self.cli("block", "pr-body", "B01")
        self.assertEqual(r.returncode, 0, r.stderr)
        for needle in ("B01", "Tier: T1", "T001 Create solution structure", "verdict: approve", "LGTM", "pure rename", self.head()[:7]):
            self.assertIn(needle, r.stdout)
        self.assertEqual(self.cli("block", "pr-body", "B01").stdout, r.stdout)
