from helpers import RepoCase, TEMPLATES

class DocTests(RepoCase):
    def setUp(self):
        super().setUp()
        self.cli("init")

    def test_doc_new_copies_the_template(self):
        for kind in ("brief", "stack", "audit"):
            r = self.cli("doc", "new", kind)
            self.assertEqual((r.returncode, r.stdout.strip()), (0, f"docs/drydock/{kind}.md"), r.stderr)
            self.assertEqual((self.repo / f"docs/drydock/{kind}.md").read_text(), (TEMPLATES / "docs" / f"{kind}.md").read_text())

    def test_doc_new_never_overwrites(self):
        self.write("docs/drydock/brief.md", "mine\n")
        r = self.cli("doc", "new", "brief")
        self.assertEqual(r.returncode, 1)
        self.assertIn("already exists", r.stderr)
        self.assertEqual((self.repo / "docs/drydock/brief.md").read_text(), "mine\n")

    def test_doc_new_adr_numbers_in_order(self):
        self.assertEqual(self.cli("doc", "new", "adr", "use-sqlite").stdout.strip(), "docs/adr/0001-use-sqlite.md")
        self.assertEqual(self.cli("doc", "new", "adr", "deploy-by-script").stdout.strip(), "docs/adr/0002-deploy-by-script.md")
        self.assertTrue((self.repo / "docs/adr/0002-deploy-by-script.md").read_text().startswith("# 0002: "))
        for bad in ((), ("../x",), ("Has Space",), ("",)):
            self.assertEqual(self.cli("doc", "new", "adr", *bad).returncode, 1, bad)
        self.assertEqual(self.cli("doc", "new", "brief", "extra").returncode, 1)
