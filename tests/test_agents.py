from helpers import RepoCase

NAMES = ["drydock-auditor.md", "drydock-final-reviewer.md", "drydock-impl-t1.md", "drydock-impl-t2.md",
         "drydock-impl-t3.md", "drydock-reviewer-t3.md", "drydock-reviewer.md"]
READ_ONLY = "Write, Edit, NotebookEdit, Agent"

class AgentsTests(RepoCase):
    def setUp(self):
        super().setUp()
        self.cli("init")

    def front(self, name):                               # frontmatter como dict
        lines = (self.repo / ".claude/agents" / name).read_text().split("---")[1].strip().splitlines()
        return dict(line.split(": ", 1) for line in lines)

    def test_all_roles_rendered(self):
        self.assertEqual(self.cli("agents", "render").returncode, 0)
        self.assertEqual(sorted(p.name for p in (self.repo / ".claude/agents").iterdir()), NAMES)

    def test_render_uses_routing(self):
        routing = self.read_json(".drydock/routing.json")
        self.cli("agents", "render")
        fm = self.front("drydock-impl-t3.md")
        self.assertEqual((fm["name"], fm["model"], fm["effort"]),
                         ("drydock-impl-t3", routing["tiers"]["T3"]["model"], routing["tiers"]["T3"]["effort"]))
        self.assertEqual(self.front("drydock-reviewer-t3.md")["effort"], routing["roles"]["reviewer-t3"]["effort"])
        routing["tiers"]["T3"]["model"] = "other-model"
        self.write_json(".drydock/routing.json", routing)
        self.cli("agents", "render")
        self.assertEqual(self.front("drydock-impl-t3.md")["model"], "other-model")

    def test_render_idempotent(self):
        self.assertEqual(self.cli("agents", "render").returncode, 0)     # sin esto pasa en vacío antes de implementar
        before = self.snapshot()
        self.cli("agents", "render")
        self.assertEqual(self.snapshot(), before)

    def test_tool_restrictions(self):
        self.cli("agents", "render")
        for tier in ("t1", "t2", "t3"):
            self.assertEqual(self.front(f"drydock-impl-{tier}.md")["disallowedTools"], "Agent")
        for role in ("reviewer", "reviewer-t3", "auditor", "final-reviewer"):
            self.assertEqual(self.front(f"drydock-{role}.md")["disallowedTools"], READ_ONLY)

    def test_doctor_detects_drift(self):
        self.cli("harness", "install", "--stack", "dotnet")
        self.assertEqual(self.cli("doctor").returncode, 1)                       # faltan los agentes
        self.cli("agents", "render")
        self.assertEqual(self.cli("doctor").returncode, 0)
        path = self.repo / ".claude/agents/drydock-impl-t1.md"
        path.write_text(path.read_text() + "\nextra\n")
        r = self.cli("doctor")
        self.assertEqual(r.returncode, 1)
        self.assertIn("drydock-impl-t1.md", r.stdout)

    def test_bad_routing_fails(self):
        routing = self.read_json(".drydock/routing.json")
        del routing["roles"]["auditor"]["model"]
        self.write_json(".drydock/routing.json", routing)
        self.assertEqual(self.cli("agents", "render").returncode, 1)

    def test_malformed_routing_is_an_error_not_a_traceback(self):
        routing = self.read_json(".drydock/routing.json")
        for tiers in ({"T1": "opus"}, ["T1"]):
            self.write_json(".drydock/routing.json", {**routing, "tiers": tiers})
            r = self.cli("agents", "render")
            self.assertEqual(r.returncode, 1)
            self.assertNotIn("Traceback", r.stderr)
            self.assertNotIn("Traceback", self.cli("doctor").stderr)


class GateRendersAgentsTests(RepoCase):
    def test_gate_pass_architecture_renders_the_agents(self):           # el auditor tiene que existir antes de abrir la fase 3
        self.set_phase("architecture")
        r = self.cli("gate", "pass", "architecture")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((self.repo / ".claude/agents/drydock-auditor.md").is_file())
        self.assertIn("open a new session", r.stdout)
