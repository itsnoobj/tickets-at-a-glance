"""Tests for to_mermaid.py (Mermaid view)."""
import tempfile, unittest
from pathlib import Path
from unittest import mock

from _util import EXAMPLE, quiet
import to_mermaid
import tree

# Two epics with dependencies across them in both directions, and one inside E1.
SRC = """# Tickets
- [ ] 🏔️ 🟡 **E1 Alpha "q" <b> & `x`** — first epic
  > dod: d
  - [ ] 📘 🟡 **S1.1 Story one** — the one-liner
    > scope: in · not: out
    > dod: done
    - [x] ▫️ 🟢 T1.1.1 Task done
    - [ ] ▫️ 🔴 T1.1.2 Task blocked — blocked by: T2.1.1, T1.1.1
  - [ ] 📘 ⚪ **S1.2 Story two**
    > dod: d
- [ ] 🏔️ ⚪ **E2 Beta**
  - [ ] 📘 🔴 **S2.1 Story three** — blocked by: S1.2
    > dod: d
    - [ ] ▫️ ⚪ T2.1.1 Task x
"""


def lines(s):
    return [x.strip() for x in s.splitlines()]


class Mermaid(unittest.TestCase):
    def setUp(self):
        self.items = tree.parse(SRC)
        self.byid = {i["id"]: i for i in self.items}

    def test_esc(self):
        self.assertEqual(to_mermaid.esc('a"b<c>d&e`f'), "a#quot;b#lt;c#gt;d#amp;ef")

    def test_escaping_in_labels(self):
        out = to_mermaid.overview(self.items)
        self.assertIn("Alpha #quot;q#quot; #lt;b#gt; #amp; x", out)
        self.assertNotIn('"q"', out)
        self.assertNotIn("`", out)

    def test_wrap_and_nid(self):
        self.assertEqual(to_mermaid.wrap("aaa bbb ccc", 7), "aaa bbb<br/>ccc")
        self.assertEqual(to_mermaid.nid("T1.2.3"), "T1_2_3")

    def test_overview(self):
        out = to_mermaid.overview(self.items)
        ls = lines(out)
        self.assertEqual(ls[0], "flowchart LR")
        self.assertNotIn("T1_1_1", out)  # no tasks in the overview
        self.assertIn("E1 --> S1_1", ls)
        self.assertIn("E2 --> S2_1", ls)
        # task deps move up to their story; T1.1.1 -> T1.1.2 becomes a self-loop and is dropped
        self.assertIn("S2_1 -.->|blocks| S1_1", ls)
        self.assertIn("S1_2 -.->|blocks| S2_1", ls)
        self.assertEqual(out.count("-.->|blocks|"), 2)
        self.assertIn("1/2 tasks · 1 🔴", out)
        self.assertTrue(any(x.startswith('E1(["') and x.endswith(":::doing") for x in ls))
        self.assertTrue(any(x.startswith('S1_2["') and x.endswith(":::todo") for x in ls))
        self.assertIn("classDef ext ", out)

    def test_epic_detail_ghosts_both_directions(self):
        e1 = to_mermaid.epic_detail(self.byid["E1"], self.items, False)
        ls = lines(e1)
        self.assertIn("x_S2_1 -.->|blocks| S1_1", ls)   # into E1 from E2
        self.assertIn("S1_2 -.->|blocks| x_S2_1", ls)   # out of E1 into E2
        self.assertTrue(any(x.startswith('x_S2_1["🔴 S2.1 Story three"]:::ext') for x in ls))
        self.assertNotIn("E2", e1)
        e2 = lines(to_mermaid.epic_detail(self.byid["E2"], self.items, False))
        self.assertIn("S2_1 -.->|blocks| x_S1_1", e2)
        self.assertIn("x_S1_2 -.->|blocks| S2_1", e2)

    def test_epic_detail_labels(self):
        out = to_mermaid.epic_detail(self.byid["E1"], self.items, False)
        self.assertIn("<i>the one-liner</i>", out)
        self.assertIn("─────────", out)
        self.assertIn("<b>🎯 scope:</b> in", out)
        self.assertIn("<b>🚫 not:</b> out", out)
        self.assertIn("1/2 tasks · 1 🔴", out)  # counts shown when tasks are hidden
        self.assertNotIn("T1_1_1", out)

    def test_epic_detail_tasks(self):
        out = to_mermaid.epic_detail(self.byid["E1"], self.items, True)
        ls = lines(out)
        self.assertTrue(any(x.startswith('T1_1_1("') and x.endswith(":::done") for x in ls))
        self.assertIn("S1_1 --> T1_1_2", ls)
        self.assertIn("T1_1_1 -.->|blocks| T1_1_2", ls)    # inside the epic
        self.assertIn("x_T2_1_1 -.->|blocks| T1_1_2", ls)  # ghost task from E2
        self.assertIn("S1_2 -.->|blocks| x_S2_1", ls)
        self.assertIn("🔴 <b>blocked by:</b> T2.1.1, T1.1.1", out)
        self.assertNotIn("tasks · ", out)  # no counts when tasks are drawn

    def test_render(self):
        out = to_mermaid.render(self.items, "x.md")
        self.assertTrue(out.startswith("# View: x.md\n\n" + tree.summary(self.items) + "\n\n## Overview"))
        self.assertIn("**Blocked**", out)
        self.assertIn("- 🔴 **T1.1.2** Task blocked ← T2.1.1, T1.1.1", out)
        self.assertIn("- 🔴 **S2.1** Story three ← S1.2", out)
        self.assertIn("## 🏔️ 🟡 E1 ", out)
        self.assertIn("## 🏔️ ⚪ E2 Beta", out)
        self.assertEqual(out.count("```mermaid"), 3)
        self.assertNotIn("T1_1_1", out)
        self.assertIn("T1_1_1", to_mermaid.render(self.items, "x.md", tasks=True))

    def test_render_without_blocked(self):
        out = to_mermaid.render(tree.parse("- [ ] 🏔️ ⚪ **E1 A**\n"), "x.md")
        self.assertNotIn("**Blocked**", out)

    def test_render_example(self):
        items = tree.parse(EXAMPLE.read_text(encoding="utf-8"))
        out = to_mermaid.render(items, "tickets.md")
        for cls in ("done", "doing", "blocked", "todo", "ext"):
            self.assertIn(f"classDef {cls} ", out)
        overview = to_mermaid.overview(items)
        self.assertIn("S1_5 -.->|blocks| S3_2", overview)
        self.assertIn("S3_1 -.->|blocks| S4_2", overview)
        self.assertEqual(overview.count("-.->|blocks|"), 2)


class Main(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.src = Path(d.name).resolve() / "t.md"
        self.src.write_text(SRC, encoding="utf-8")
        self.view = self.src.with_name("t.view.md")
        run = mock.patch.object(to_mermaid.subprocess, "run")
        self.run = run.start()
        self.addCleanup(run.stop)

    def which(self, found):
        p = mock.patch.object(to_mermaid.shutil, "which", side_effect=lambda n: f"/bin/{n}" if n in found else None)
        p.start()
        self.addCleanup(p.stop)

    def test_no_args_prints_usage(self):
        res, _ = quiet(to_mermaid.main, [])
        self.assertIsInstance(res, SystemExit)
        self.assertIn("Usage:", str(res.code))

    def test_writes_view(self):
        _, out = quiet(to_mermaid.main, [str(self.src)])
        self.assertEqual(self.view.read_text(encoding="utf-8"), to_mermaid.render(tree.parse(SRC), "t.md"))
        self.assertIn(f"view: {self.view}", out)
        self.assertNotIn("lint:", out)
        self.run.assert_not_called()

    def test_tasks_flag(self):
        quiet(to_mermaid.main, [str(self.src), "--tasks"])
        self.assertIn("T1_1_1", self.view.read_text(encoding="utf-8"))

    def test_lint_lines(self):
        self.src.write_text("- [ ] 📘 ⚪ **S1 A**\n", encoding="utf-8")
        _, out = quiet(to_mermaid.main, [str(self.src)])
        self.assertIn("lint: L1 S1: story without dod", out)

    def test_term_and_open_missing_tools(self):
        self.which(set())
        _, out = quiet(to_mermaid.main, [str(self.src), "--term", "--open"])
        self.assertIn("termaid not found", out)
        self.assertIn("mo not found", out)
        self.run.assert_not_called()

    def test_term_and_open_with_tools(self):
        self.which({"termaid", "mo"})
        quiet(to_mermaid.main, [str(self.src), "--term", "--open"])
        (t_args, t_kw), (m_args, _) = [c[:2] for c in self.run.call_args_list]
        self.assertEqual(t_args[0][0], "termaid")
        self.assertEqual(t_kw["input"], to_mermaid.overview(tree.parse(SRC)))
        self.assertEqual(m_args[0], ["mo", str(self.view)])


if __name__ == "__main__":
    unittest.main()
