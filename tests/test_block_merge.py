import json, shutil

from helpers import BlocksCase, FakeGh, run, valid_plan

class BlockMergeTests(BlocksCase):
    def setUp(self):
        super().setUp()
        self.write_json(".drydock/blocks.json", valid_plan())
        self.set_phase("build", slice="001-skeleton")
        self.cli("block", "start", "B01")
        self.commit("feat(B01/T001): x", {"src/x.txt": "x\n"})
        self.write_evidence()
        self.write_review("B01")
        self.gh = FakeGh(self, self.open_pr())

    def open_pr(self, **changes):
        return {"number": 7, "state": "OPEN", "headRefOid": self.head(), "headRefName": "block/B01", "baseRefName": "main", **changes}

    def merge(self, *extra):
        return self.cli("block", "merge", "B01", *extra, env=self.gh.env)

    def refused(self, needle):
        r = self.merge()
        self.assertEqual(r.returncode, 1)
        self.assertIn(needle, r.stderr)
        self.assertFalse(any(c.startswith("pr merge") for c in self.gh.calls()))
        self.assertEqual(self.block_of("B01")["status"], "in_progress")

    def test_t1_happy_path(self):
        head = self.head()
        r = self.merge("--attempts", "1", "--findings", "0")
        self.assertEqual(r.returncode, 0, r.stderr)
        calls = self.gh.calls()
        self.assertEqual([c.split()[:2] for c in calls], [["pr", "view"], ["pr", "checks"], ["api", "graphql"], ["pr", "merge"], ["pr", "view"]])
        self.assertIn(f"--squash --delete-branch --match-head-commit {head}", calls[3])
        self.assertEqual(self.git("rev-parse", "--abbrev-ref", "HEAD"), "main")
        self.assertEqual((self.block_of("B01")["status"], self.state()["current_block"]), ("done", None))
        line = json.loads((self.repo / ".drydock/metrics.jsonl").read_text().splitlines()[-1])
        self.assertEqual(line["merged_sha"], self.head())

    def test_refuses_non_t1(self):
        p = self.read_json(".drydock/blocks.json")
        p["blocks"][0].update(tier="T2", tier_override="escalated")
        self.write_json(".drydock/blocks.json", p)
        self.commit("chore: raise tier")
        self.write_evidence()
        self.write_review("B01")
        self.refused("only T1 blocks merge automatically")

    def test_refuses_tdd_exemptions(self):
        self.write_evidence(tdd_exempt=[{"sha": self.head(), "reason": "scaffolding"}])
        self.refused("TDD exemptions")

    def test_refuses_without_evidence_or_review(self):
        shutil.rmtree(self.repo / ".drydock/local/reviews")
        self.refused("approving review")
        self.write_review("B01")
        shutil.rmtree(self.repo / ".drydock/local/evidence")
        self.refused("verify evidence")

    def test_refuses_when_pr_head_differs(self):
        self.gh.set(pr=self.open_pr(headRefOid="0" * 40))
        self.refused("PR head")
        self.gh.set(pr=self.open_pr(baseRefName="other"))
        self.refused("PR targets other")

    def test_refuses_until_verify_check_is_green(self):
        for checks in ("none", "pending", "other", "impostor"):
            self.gh.set(checks=checks)
            self.refused("checks not green yet")
        self.gh.set(checks="skipped")
        self.assertEqual(self.merge().returncode, 0)                  # un job omitido no bloquea

    def test_refuses_harness_changes(self):
        self.commit("docs: relax agent rules", {"AGENTS.md": "x\n"})
        self.write_evidence()
        self.write_review("B01")
        self.refused("block changes the harness (AGENTS.md)")
        self.commit("chore: loosen verify", {".drydock/verify.json": "{}\n", ".specify/feature.json": "{}\n"})
        self.write_evidence()
        self.write_review("B01")
        self.refused("block changes the harness (.drydock/verify.json, AGENTS.md)")      # feature.json no cuenta

    def test_block_close_rejects_merged_sha_when_origin_exists(self):
        self.git("remote", "add", "origin", str(self.tmp / "nowhere.git"))
        r = self.cli("block", "close", "B01", "--merged-sha", self.git("rev-parse", "main"), env=self.gh.env)
        self.assertEqual(r.returncode, 1)
        self.assertIn("--merged-sha", r.stderr)
        self.assertEqual(self.block_of("B01")["status"], "in_progress")

    def test_metrics_count_the_findings_drydock_can_see(self):        # --findings lo teclea la sesión; esto lo cuenta drydock
        self.write(f".drydock/local/reviews/B01-{'0' * 40}.md", "verdict: changes\n\n- src/x.txt:1 a\n- src/x.txt:2 b\n")
        self.write(f".drydock/local/reviews/B01-{self.head()}.md", "verdict: approve\n\n- src/x.txt:3 minor, not blocking\n")
        (self.gh.dir / "threads").write_text(json.dumps([True, True]))
        self.assertEqual(self.merge("--findings", "1").returncode, 0)
        line = json.loads((self.repo / ".drydock/metrics.jsonl").read_text().splitlines()[-1])
        self.assertEqual((line["findings"], line["review_findings"], line["pr_threads"]), (1, 3, 2))

    def test_stops_when_checks_fail(self):
        self.gh.set(checks="fail")
        self.refused("checks failed")

    def test_refuses_while_review_threads_are_unresolved(self):        # un bot deja un comentario y su check sale NEUTRAL
        (self.gh.dir / "threads").write_text(json.dumps([True, False]))
        self.refused("1 unresolved review thread")
        (self.gh.dir / "threads").write_text(json.dumps([True, True]))
        self.assertEqual(self.merge().returncode, 0)

    def test_block_close_reads_merge_from_gh(self):
        self.assertEqual(self.cli("block", "close", "B01", env=self.gh.env).returncode, 1)   # el PR sigue abierto
        reviewed = self.head()
        self.git("switch", "-q", "main")
        self.git("merge", "-q", "--squash", "block/B01")
        sha = self.commit("block/B01 (#7)")
        self.gh.set(pr=self.open_pr(state="MERGED", mergeCommit={"oid": sha}, headRefOid=reviewed))
        r = self.cli("block", "close", "B01", env=self.gh.env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.block_of("B01")["status"], "done")

    def test_block_close_refuses_a_pr_whose_head_was_not_reviewed_for_the_block(self):   # un PR viejo con la misma rama
        self.gh.set(pr=self.open_pr(number=1, state="MERGED", mergeCommit={"oid": self.head()}, headRefOid="1" * 40))
        r = self.cli("block", "close", "B01", env=self.gh.env)
        self.assertEqual(r.returncode, 1)
        self.assertIn("no approving review", r.stderr)
        self.assertEqual(self.block_of("B01")["status"], "in_progress")

    def reviewed(self, message, files=None):
        self.commit(message, files)
        self.write_evidence()
        self.write_review("B01")
        self.gh.set(pr=self.open_pr())

    def test_refuses_renamed_harness_file(self):
        self.git("mv", ".drydock/routing.json", "notes.json")
        self.reviewed("chore: move routing")
        self.refused("block changes the harness (.drydock/routing.json)")

    def test_refuses_harness_path_git_would_quote(self):
        self.reviewed("ci: add workflow", {'.github/workflows/pw"n.yml': "x\n"})
        self.refused('block changes the harness (.github/workflows/pw"n.yml)')

    def test_refuses_harness_change_merged_from_local_base(self):
        remote = self.tmp / "remote.git"
        run(["git", "init", "-q", "--bare", "-b", "main", remote], self.tmp)
        self.git("remote", "add", "origin", str(remote))
        self.git("push", "-q", "origin", "main")
        self.git("switch", "-q", "main")
        self.commit("docs: local only", {"CLAUDE.md": "x\n"})
        self.git("switch", "-q", "block/B01")
        self.git("merge", "-q", "--no-edit", "main")
        self.reviewed("chore: after merge")
        self.refused("block changes the harness (CLAUDE.md)")

    def test_refuses_block_that_edits_its_own_plan(self):               # p. ej. un T2 que se baja a T1
        p = self.read_json(".drydock/blocks.json")
        p["blocks"][0]["title"] = "edited"
        self.write_json(".drydock/blocks.json", p)
        self.reviewed("chore: edit plan")
        self.refused("block changes its own plan")
