"""Tests for the tickets scripts. Run: python3 -m unittest discover -s tests -v"""
import contextlib, io, json, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skill" / "scripts"
EXAMPLE = ROOT / "examples" / "tickets.md"
sys.path.insert(0, str(SCRIPTS))
import to_html  # noqa: E402
import to_mermaid  # noqa: E402
import tree  # noqa: E402


def lint_text(text):
    return tree.lint(tree.parse(text))


class ParseExample(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = tree.parse(EXAMPLE.read_text(encoding="utf-8"))
        cls.byid = {it["id"]: it for it in cls.items}

    def test_counts(self):
        kinds = [it["kind"] for it in self.items]
        self.assertEqual((kinds.count("E"), kinds.count("S"), kinds.count("T")), (5, 18, 55))
        st = [it["status"] for it in self.items]
        self.assertEqual({s: st.count(s) for s in tree.ICON},
                         {"done": 12, "doing": 8, "blocked": 5, "todo": 53})

    def test_nesting(self):
        self.assertIsNone(self.byid["E1"]["parent"])
        self.assertEqual(self.byid["S1.2"]["parent"], "E1")
        self.assertEqual(self.byid["T1.2.3"]["parent"], "S1.2")
        self.assertEqual([k["id"] for k in self.byid["E2"]["kids"]], ["S2.1", "S2.2", "S2.3", "S2.4"])

    def test_title_and_details(self):
        s = self.byid["S1.2"]
        self.assertEqual(s["title"], "Zerodha connector")
        self.assertEqual(s["one"], "OAuth login + daily holdings sync")
        self.assertEqual(s["d"]["scope"], "Kite Connect API")
        self.assertEqual(s["d"]["not"], "order placement")
        self.assertEqual(s["d"]["invariant"], "access tokens never written to logs")
        self.assertIn("dod", s["d"])

    def test_blocked_refs(self):
        self.assertEqual(self.byid["T3.2.1"]["blocked"], "S1.5 corporate actions")
        self.assertEqual(self.byid["T3.2.1"]["title"], "Lot matching engine")
        self.assertEqual(tree.deps(self.items), [("S1.5", "T3.2.1"), ("S3.1", "T4.2.1")])

    def test_example_lint_clean(self):
        self.assertEqual(tree.lint(self.items), [])


class Lint(unittest.TestCase):
    def test_box_x_not_done(self):
        w = lint_text("- [x] 🏔️ 🟡 **E1 A** — x\n  > dod: d\n")
        self.assertTrue(any("[x] but status doing" in x for x in w))

    def test_done_parent_open_child(self):
        w = lint_text("- [x] 🏔️ 🟢 **E1 A**\n  - [ ] ▫️ ⚪ T1.1 B\n")
        self.assertTrue(any("E1: 🟢 but has open children" in x for x in w))

    def test_blocked_without_ref(self):
        self.assertTrue(any("🔴 without 'blocked by:'" in x for x in lint_text("- [ ] ▫️ 🔴 T1 A\n")))
        self.assertEqual(lint_text("- [ ] ▫️ 🔴 T1 A — blocked by: T2\n"), [])

    def test_story_without_dod(self):
        self.assertTrue(any("S1.1: story without dod" in x for x in lint_text("- [ ] 📘 ⚪ **S1.1 A**\n")))
        self.assertEqual(lint_text("- [ ] 📘 ⚪ **S1.1 A**\n  > dod: d\n"), [])


class Mermaid(unittest.TestCase):
    def test_render(self):
        out = to_mermaid.render(tree.parse(EXAMPLE.read_text(encoding="utf-8")), "tickets.md")
        for cls in ("done", "doing", "blocked", "todo", "ext"):
            self.assertIn(f"classDef {cls} ", out)
        overview = to_mermaid.overview(tree.parse(EXAMPLE.read_text(encoding="utf-8")))
        self.assertIn("S1_5 -.->|blocks| S3_2", overview)
        self.assertIn("S3_1 -.->|blocks| S4_2", overview)
        self.assertEqual(overview.count("-.->|blocks|"), 2)


class Html(unittest.TestCase):
    def test_write(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "tickets.md"
            src.write_text(EXAMPLE.read_text(encoding="utf-8"), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                html = to_html.write(src)
            js = Path(d) / "tickets.view.js"
            self.assertTrue(html.exists() and js.exists())
            page = html.read_text(encoding="utf-8")
            self.assertIn('"tickets.view.js"', page)
            self.assertNotIn("__DATA__", page)
            text = js.read_text(encoding="utf-8")
            prefix = "window.__TREE__="
            self.assertTrue(text.startswith(prefix))
            data = json.loads(text[len(prefix):].rstrip().rstrip(";"))
            self.assertEqual(len(data["nodes"]), 78)
            self.assertEqual(data["deps"], [["S1.5", "T3.2.1"], ["S3.1", "T4.2.1"]])
            self.assertEqual([k for k, _ in data["details"]], [k for k, _ in tree.DETAILS])


class Cli(unittest.TestCase):
    def run_cli(self, *args, cwd=None):
        return subprocess.run([sys.executable, str(SCRIPTS / "tickets"), *args],
                              cwd=cwd, capture_output=True, text=True, encoding="utf-8")

    def test_lint_example(self):
        r = self.run_cli("lint", "-f", str(EXAMPLE))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("lint: clean", r.stdout)

    def test_init(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.run_cli("init", cwd=d)
            self.assertEqual(r.returncode, 0, r.stderr)
            f = Path(d) / "tickets.md"
            self.assertTrue(f.exists())
            self.assertEqual(tree.lint(tree.parse(f.read_text(encoding="utf-8"))), [])
            self.assertNotEqual(self.run_cli("init", cwd=d).returncode, 0)  # never overwrites

    def test_help(self):
        r = self.run_cli("help")
        self.assertEqual(r.returncode, 0)
        for cmd in ("init", "edit", "open", "watch", "lint", "mermaid"):
            self.assertIn(f"tickets {cmd}", r.stdout)


if __name__ == "__main__":
    unittest.main()
