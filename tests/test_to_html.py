"""Tests for to_html.py (interactive page + data file)."""
import json, os, tempfile, unittest
from pathlib import Path
from unittest import mock

from _util import EXAMPLE, SCRIPTS, quiet
import to_html
import tree

SRC = """- [ ] 🏔️ 🟡 **E1 Alpha** — the epic
  > dod: d
  - [ ] 📘 🔴 **S1.1 Story** — one liner — blocked by: S1.2
    > scope: in · not: out
    > dod: done
    - [x] ▫️ 🟢 T1.1.1 Task
  - [ ] 📘 ⚪ **S1.2 Other**
    > dod: d
"""
PREFIX = "window.__TREE__="


def read_data(js):
    text = js.read_text(encoding="utf-8")
    assert text.startswith(PREFIX) and text.endswith(";\n"), text[:40]
    return json.loads(text[len(PREFIX):-2])


class TmpTree(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dir = Path(d.name).resolve()
        self.src = self.dir / "t.md"
        self.src.write_text(SRC, encoding="utf-8")
        self.js, self.html = self.dir / "t.view.js", self.dir / "t.view.html"

    def touch(self, text):
        """Write text and move mtime forward so the watcher always sees a change."""
        old = self.src.stat().st_mtime_ns if self.src.exists() else 0
        self.src.write_text(text, encoding="utf-8")
        os.utime(self.src, ns=(old + 2_000_000_000, old + 2_000_000_000))


class Node(unittest.TestCase):
    def test_fields(self):
        items = {i["id"]: i for i in tree.parse(SRC)}
        n = to_html.node(items["S1.1"])
        self.assertEqual(set(n), {"id", "kind", "status", "title", "one", "d", "blocked", "parent", "line",
                                  "short", "long", "tc", "lvl", "icon"})
        self.assertEqual((n["id"], n["kind"], n["status"], n["parent"], n["line"]), ("S1.1", "S", "blocked", "E1", 3))
        self.assertEqual((n["lvl"], n["icon"], n["tc"]), ("📘", "🔴", "1/1 tasks"))
        self.assertEqual(n["short"], "📘 🔴 S1.1 Story")
        self.assertEqual(n["long"], "📘 🔴 S1.1 Story\none liner\n" + "─" * 14
                         + "\n🎯 scope: in\n🚫 not: out\n✅ dod: done\n🔴 blocked by: S1.2")

    def test_plain_node(self):
        n = to_html.node(tree.parse("- [ ] ▫️ ⚪ T1 Just a task\n")[0])
        self.assertEqual(n["long"], n["short"])
        self.assertEqual((n["tc"], n["d"], n["blocked"]), ("", {}, ""))

    def test_wrap(self):
        self.assertEqual(to_html.wrap("aaa bbb ccc", 7), "aaa bbb\nccc")


class Build(TmpTree):
    def test_data_fields(self):
        data = to_html.build(self.src)
        self.assertEqual(set(data), {"src", "summary", "details", "nodes", "deps", "lint", "gen"})
        self.assertEqual(data["src"], "t.md")
        self.assertEqual(data["summary"], tree.summary(tree.parse(SRC)))
        self.assertEqual(data["details"], tree.DETAILS)
        self.assertEqual([n["id"] for n in data["nodes"]], ["E1", "S1.1", "T1.1.1", "S1.2"])
        self.assertEqual(data["deps"], [("S1.2", "S1.1")])
        self.assertEqual(data["lint"], [])
        self.assertRegex(data["gen"], r"^[0-9a-f]{10}$")

    def test_gen_hash(self):
        g1 = to_html.build(self.src)["gen"]
        self.assertEqual(to_html.build(self.src)["gen"], g1)  # stable for the same input
        self.src.write_text(SRC.replace("Alpha", "Alfa"), encoding="utf-8")
        self.assertNotEqual(to_html.build(self.src)["gen"], g1)

    def test_example(self):
        data = to_html.build(EXAMPLE)
        self.assertEqual(len(data["nodes"]), 78)
        self.assertEqual(data["deps"], [("S1.5", "T3.2.1"), ("S3.1", "T4.2.1")])


class Write(TmpTree):
    def test_write(self):
        html, out = quiet(to_html.write, self.src)
        self.assertEqual(html, self.html)
        self.assertIn(f"view: {self.html}", out)
        data = read_data(self.js)
        self.assertEqual(data, json.loads(json.dumps(to_html.build(self.src))))
        page = html.read_text(encoding="utf-8")
        self.assertNotIn("__DATA__", page)
        self.assertNotIn("__TITLE__", page)
        self.assertIn('const DATA = "t.view.js";', page)
        self.assertIn("<title>t.md · tree view</title>", page)
        self.assertEqual(len(page), len((SCRIPTS / "view.html").read_text(encoding="utf-8"))
                         - len("__DATA__") + len("t.view.js") - len("__TITLE__") + len("t.md"))

    def test_non_ascii_kept(self):
        quiet(to_html.write, self.src)
        self.assertIn("🏔️", self.js.read_text(encoding="utf-8"))

    def test_prints_lint(self):
        self.src.write_text("- [ ] 📘 ⚪ **S1 A**\n", encoding="utf-8")
        _, out = quiet(to_html.write, self.src)
        self.assertIn("lint: L1 S1: story without dod", out)
        self.assertEqual(read_data(self.js)["lint"], ["L1 S1: story without dod"])


class Main(TmpTree):
    def setUp(self):
        super().setUp()
        p = mock.patch("webbrowser.open")
        self.browser = p.start()
        self.addCleanup(p.stop)

    def sleeps(self, *actions):
        """Patch time.sleep: each tick runs the next action; after the last, stop like Ctrl-C."""
        todo = list(actions)

        def tick(_):
            if not todo:
                raise KeyboardInterrupt
            todo.pop(0)()
        p = mock.patch.object(to_html.time, "sleep", side_effect=tick)
        p.start()
        self.addCleanup(p.stop)

    def test_no_args(self):
        res, _ = quiet(to_html.main, [])
        self.assertIsInstance(res, SystemExit)
        self.assertIn("Usage:", str(res.code))

    def test_main_writes_without_opening(self):
        quiet(to_html.main, [str(self.src)])
        self.assertTrue(self.html.exists() and self.js.exists())
        self.browser.assert_not_called()

    def test_open(self):
        quiet(to_html.main, [str(self.src), "--open"])
        self.browser.assert_called_once_with(self.html.as_uri())

    def test_watch_regenerates(self):
        self.sleeps(lambda: None, lambda: self.touch(SRC.replace("Alpha", "Changed")), lambda: None)
        _, out = quiet(to_html.main, [str(self.src), "--watch"])
        self.assertIn("watching", out)
        self.assertEqual(out.count("view: "), 2)  # first write + one regeneration
        self.assertIn("🏔️ 🟡 E1 Changed", read_data(self.js)["nodes"][0]["short"])

    def test_watch_survives_empty_and_missing_file(self):
        # Bug fix: an empty save or a file briefly absent (atomic save) stopped the watcher.
        self.sleeps(lambda: self.touch(""), self.src.unlink, lambda: self.touch(SRC.replace("Alpha", "Back")))
        res, out = quiet(to_html.main, [str(self.src), "--watch"])
        self.assertIsNone(res)
        self.assertIn("no tree items found", out)
        self.assertIn("E1 Back", read_data(self.js)["nodes"][0]["short"])


if __name__ == "__main__":
    unittest.main()
