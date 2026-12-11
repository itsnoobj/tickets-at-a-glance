"""Tests for tree.py (parse, lint, deps, summary). Run: python3 -m unittest discover -s tests -v"""
import tempfile, unittest
from pathlib import Path

from _util import EXAMPLE
import tree


def lint_text(text):
    return tree.lint(tree.parse(text))


def one(text):
    items = tree.parse(text)
    assert len(items) == 1, items
    return items[0]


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

    def test_summary(self):
        self.assertEqual(tree.summary(self.items),
                         "5 epics · 18 stories · 55 tasks | 🟢 12 🟡 8 🔴 5 ⚪ 53")


class Parse(unittest.TestCase):
    def test_empty_and_no_items(self):
        self.assertEqual(tree.parse(""), [])
        self.assertEqual(tree.parse("# Title\n\nsome text\n- a plain bullet\n> dod: orphan\n"), [])

    def test_load_without_items_exits(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "tickets.md"
            p.write_text("# nothing here\n", encoding="utf-8")
            with self.assertRaises(SystemExit) as cm:
                tree.load(p)
            self.assertIn("no tree items found", str(cm.exception))

    def test_status_emoji_wins_over_box(self):
        self.assertEqual(one("- [ ] ▫️ 🟡 T1 A\n")["status"], "doing")
        self.assertEqual(one("- [x] ▫️ 🟢 T1 A\n")["status"], "done")

    def test_legacy_box_markers_without_status(self):
        for box, status in (("x", "done"), ("~", "doing"), ("!", "blocked"), (" ", "todo"), ("?", "todo")):
            with self.subTest(box=box):
                it = one(f"- [{box}] T1 Legacy item\n")
                self.assertEqual((it["status"], it["box"], it["title"]), (status, box, "Legacy item"))

    def test_level_emoji_variants(self):
        for lvl in ("🏔️", "🏔", "📘", "▫️", "▫", ""):
            with self.subTest(lvl=lvl):
                self.assertEqual(one(f"- [ ] {lvl} ⚪ T1 A\n")["title"], "A")

    def test_status_emoji_with_variation_selector(self):
        # Bug fix: "⚪️" (U+26AA U+FE0F) made the parser drop the whole item.
        it = one("- [ ] ▫️ ⚪️ T1 A\n")
        self.assertEqual((it["id"], it["status"]), ("T1", "todo"))
        self.assertEqual(one("- [x] 📘 🟢️ **S1 B**\n")["status"], "done")

    def test_item_without_one_liner(self):
        it = one("- [ ] 📘 ⚪ **S1.1 Just a title**\n")
        self.assertEqual((it["title"], it["one"]), ("Just a title", ""))

    def test_trailing_dot_in_id(self):
        self.assertEqual(one("- [ ] ▫️ ⚪ T1.2. A\n")["id"], "T1.2")

    def test_details_on_task(self):
        it = one("- [ ] ▫️ ⚪ T1 A — x\n  > scope: s1\n  > DOD: done when y\n  > unknown: ignored\n")
        self.assertEqual(it["d"], {"scope": "s1", "dod": "done when y"})

    def test_not_split_from_scope(self):
        it = one("- [ ] 📘 ⚪ **S1 A**\n  > scope: in here · not: out there\n")
        self.assertEqual(it["d"], {"scope": "in here", "not": "out there"})
        # a middle dot not followed by a key stays inside the value
        it = one("- [ ] 📘 ⚪ **S1 A**\n  > scope: a · b\n")
        self.assertEqual(it["d"], {"scope": "a · b"})

    def test_details_attach_to_last_item(self):
        a, b = tree.parse("- [ ] 📘 ⚪ **S1 A**\n  > dod: one\n- [ ] 📘 ⚪ **S2 B**\n  > dod: two\n")
        self.assertEqual((a["d"]["dod"], b["d"]["dod"]), ("one", "two"))

    def test_blocked_by_with_ids(self):
        it = one("- [ ] ▫️ 🔴 T2 Build — one liner — blocked by: T1, S3.4 vendor\n")
        self.assertEqual((it["title"], it["one"]), ("Build", "one liner"))
        self.assertEqual(it["blocked"], "T1, S3.4 vendor")

    def test_blocked_by_without_ids(self):
        items = tree.parse("- [ ] ▫️ ⚪ T1 A\n- [ ] ▫️ 🔴 T2 B — blocked by: legal sign-off\n")
        self.assertEqual(items[1]["blocked"], "legal sign-off")
        self.assertEqual(items[1]["title"], "B")
        self.assertEqual(tree.deps(items), [])

    def test_nesting_and_kids(self):
        items = tree.parse("- [ ] 🏔️ ⚪ **E1 A**\n  - [ ] 📘 ⚪ **S1.1 B**\n    - [ ] ▫️ ⚪ T1.1.1 C\n"
                           "  - [ ] 📘 ⚪ **S1.2 D**\n- [ ] 🏔️ ⚪ **E2 F**\n")
        byid = {i["id"]: i for i in items}
        self.assertEqual([i["parent"] for i in items], [None, "E1", "S1.1", "E1", None])
        self.assertEqual([k["id"] for k in byid["E1"]["kids"]], ["S1.1", "S1.2"])
        self.assertEqual([i["line"] for i in items], [1, 2, 3, 4, 5])


class Lint(unittest.TestCase):
    def test_box_x_not_done(self):
        w = lint_text("- [x] 🏔️ 🟡 **E1 A** — x\n  > dod: d\n")
        self.assertTrue(any("[x] but status doing" in x for x in w))

    def test_done_but_box_not_x(self):
        self.assertEqual(lint_text("- [ ] ▫️ 🟢 T1 A\n"), ["L1 T1: 🟢 but box not [x]"])
        self.assertEqual(lint_text("- [x] ▫️ 🟢 T1 A\n"), [])

    def test_done_parent_open_child(self):
        w = lint_text("- [x] 🏔️ 🟢 **E1 A**\n  - [ ] ▫️ ⚪ T1.1 B\n")
        self.assertTrue(any("E1: 🟢 but has open children" in x for x in w))

    def test_todo_parent_started_child(self):
        for child in ("- [ ] ▫️ 🟡 T1.1 B", "- [x] ▫️ 🟢 T1.1 B"):
            with self.subTest(child=child):
                w = lint_text(f"- [ ] 🏔️ ⚪ **E1 A**\n  {child}\n")
                self.assertEqual(w, ["L1 E1: ⚪ but children started"])
        self.assertEqual(lint_text("- [ ] 🏔️ ⚪ **E1 A**\n  - [ ] ▫️ ⚪ T1.1 B\n"), [])

    def test_blocked_without_ref(self):
        self.assertTrue(any("🔴 without 'blocked by:'" in x for x in lint_text("- [ ] ▫️ 🔴 T1 A\n")))
        self.assertEqual(lint_text("- [ ] ▫️ 🔴 T1 A — blocked by: T2\n"), [])

    def test_story_without_dod(self):
        self.assertTrue(any("S1.1: story without dod" in x for x in lint_text("- [ ] 📘 ⚪ **S1.1 A**\n")))
        self.assertEqual(lint_text("- [ ] 📘 ⚪ **S1.1 A**\n  > dod: d\n"), [])

    def test_epics_and_tasks_need_no_dod(self):
        self.assertEqual(lint_text("- [ ] 🏔️ ⚪ **E1 A**\n- [ ] ▫️ ⚪ T1 B\n"), [])

    def test_warning_format_and_order(self):
        w = lint_text("- [x] 📘 🔴 **S1 A**\n")
        self.assertEqual(w, ["L1 S1: [x] but status blocked", "L1 S1: 🔴 without 'blocked by:'",
                             "L1 S1: story without dod"])


class Deps(unittest.TestCase):
    def test_known_ids_only_sorted_unique(self):
        items = tree.parse("- [ ] ▫️ ⚪ T1 A\n- [ ] ▫️ ⚪ T2 B\n"
                           "- [ ] ▫️ 🔴 T3 C — blocked by: T2, T1, T1, T9, X1\n"
                           "- [ ] ▫️ 🔴 T4 D — blocked by: T1.5 and T3\n")
        self.assertEqual(tree.deps(items), [("T1", "T3"), ("T2", "T3"), ("T3", "T4")])

    def test_no_deps(self):
        self.assertEqual(tree.deps([]), [])


class Summary(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(tree.summary([]), "0 epics · 0 stories · 0 tasks | 🟢 0 🟡 0 🔴 0 ⚪ 0")

    def test_counts(self):
        items = tree.parse("- [ ] 🏔️ 🟡 **E1 A**\n  - [x] ▫️ 🟢 T1.1 B\n  - [ ] ▫️ 🔴 T1.2 C — blocked by: x\n")
        self.assertEqual(tree.summary(items), "1 epics · 0 stories · 2 tasks | 🟢 1 🟡 1 🔴 1 ⚪ 0")

    def test_task_count(self):
        e, s, t1, t2, t3 = tree.parse("- [ ] 🏔️ 🟡 **E1 A**\n  - [ ] 📘 🟡 **S1 B**\n"
                                      "    - [x] ▫️ 🟢 T1 C\n    - [ ] ▫️ 🔴 T2 D — blocked by: x\n"
                                      "    - [ ] ▫️ ⚪ T3 E\n")
        self.assertEqual(tree.task_count(s), "1/3 tasks · 1 🔴")
        self.assertEqual(tree.task_count(e), "")  # only direct task children count
        self.assertEqual(tree.task_count(t1), "")
        self.assertEqual(tree.task_count(tree.parse("- [ ] 📘 ⚪ **S1 A**\n  - [ ] ▫️ ⚪ T1 B\n")[0]),
                         "0/1 tasks")


if __name__ == "__main__":
    unittest.main()
