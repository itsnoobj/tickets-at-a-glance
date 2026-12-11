"""Tests for the `tickets` CLI (skill/scripts/tickets)."""
import contextlib, io, os, subprocess, sys, tempfile, time, unittest
from pathlib import Path
from unittest import mock

from _util import EXAMPLE, SCRIPTS, load_cli
import to_html
import tree

cli = load_cli()
CLI = str(SCRIPTS / "tickets")
CLEAN = "- [ ] 🏔️ ⚪ **E1 A** — x\n  - [ ] 📘 ⚪ **S1.1 B**\n    > dod: d\n"
DIRTY = "- [ ] 📘 ⚪ **S1.1 B**\n"


class Base(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dir = Path(d.name).resolve()
        self.src = self.dir / "tickets.md"
        p = mock.patch("webbrowser.open")
        self.browser = p.start()
        self.addCleanup(p.stop)

    def run_main(self, *args, cwd=None, env=None):
        """Run cli.main() in-process; return (exit code, stdout). Exit messages count as code."""
        out, old = io.StringIO(), os.getcwd()
        os.chdir(cwd or self.dir)
        try:
            with mock.patch.object(sys, "argv", ["tickets", *args]), \
                 mock.patch.dict(os.environ, env or {}), contextlib.redirect_stdout(out):
                try:
                    cli.main()
                    code = 0
                except SystemExit as e:
                    code = e.code if e.code is not None else 0
        finally:
            os.chdir(old)
        return code, out.getvalue()


class Help(Base):
    def test_help_variants(self):
        for arg in ("help", "-h", "--help"):
            code, out = self.run_main(arg)
            self.assertEqual(code, 0)
            for cmd in ("init", "edit", "open", "watch", "lint", "mermaid", "help"):
                self.assertIn(f"tickets {cmd}", out)

    def test_unknown_command(self):
        self.src.write_text(CLEAN, encoding="utf-8")
        code, _ = self.run_main("frobnicate")
        self.assertIsInstance(code, str)
        self.assertIn("tickets init", code)  # exits with the usage text (status 1)


class Init(Base):
    def test_creates_and_refuses_overwrite(self):
        code, out = self.run_main("init")
        self.assertEqual(code, 0)
        self.assertIn(f"created: {self.src}", out)
        text = self.src.read_text(encoding="utf-8")
        self.assertTrue(text.startswith(f"# Tickets: {self.dir.name}\n"))
        self.assertEqual(tree.lint(tree.parse(text)), [])
        self.src.write_text("mine", encoding="utf-8")
        code, _ = self.run_main("init")
        self.assertEqual(code, f"exists: {self.src}")
        self.assertEqual(self.src.read_text(encoding="utf-8"), "mine")

    def test_init_with_f(self):
        code, _ = self.run_main("init", "-f", "other.md")
        self.assertEqual(code, 0)
        self.assertTrue((self.dir / "other.md").exists())
        self.assertFalse(self.src.exists())


class Commands(Base):
    def setUp(self):
        super().setUp()
        self.src.write_text(CLEAN, encoding="utf-8")
        self.html = self.dir / "tickets.view.html"

    def test_missing_file(self):
        self.src.unlink()
        if any((p / "tickets.md").exists() for p in self.dir.parents):
            self.skipTest("a parent of the temp folder has a tickets.md")
        for cmd in ("lint", "open", "edit", "watch", "mermaid"):
            code, _ = self.run_main(cmd)
            self.assertEqual(code, f"no tickets.md at {self.src} or in parent folders. Run: tickets init")
        self.browser.assert_not_called()

    def test_open_and_no_args(self):
        for args in (("open",), ()):
            self.browser.reset_mock()
            code, out = self.run_main(*args)
            self.assertEqual(code, 0)
            self.assertIn(f"view: {self.html}", out)
            self.browser.assert_called_once_with(self.html.as_uri())
            self.assertTrue((self.dir / "tickets.view.js").exists())

    def test_edit_uses_editor(self):
        with mock.patch.object(cli.subprocess, "run") as run:
            self.run_main("edit", env={"EDITOR": "vim -u NONE"})
            run.assert_called_once_with(["vim", "-u", "NONE", str(self.src)])
            run.reset_mock()
            with mock.patch.dict(os.environ):
                os.environ.pop("EDITOR", None)
                self.run_main("edit")
            run.assert_called_once_with(["code", str(self.src)])

    @unittest.skipIf(os.name == "nt", "needs the `true` command")
    def test_edit_real_noop_editor(self):
        code, _ = self.run_main("edit", env={"EDITOR": "true"})
        self.assertEqual(code, 0)

    def test_watch_in_process(self):
        with mock.patch.object(to_html.time, "sleep", side_effect=KeyboardInterrupt):
            code, out = self.run_main("watch")
        self.assertEqual(code, 0)
        self.assertIn("watching", out)
        self.assertTrue(self.html.exists())
        self.browser.assert_not_called()

    def test_lint(self):
        code, out = self.run_main("lint")
        self.assertEqual((code, out), (0, "lint: clean\n"))
        self.src.write_text(DIRTY, encoding="utf-8")
        code, out = self.run_main("lint")
        self.assertEqual((code, out), (1, "lint: L1 S1.1: story without dod\n"))

    def test_mermaid_without_mo(self):
        with mock.patch("shutil.which", return_value=None), \
             mock.patch("subprocess.run") as run:
            code, out = self.run_main("mermaid")
        self.assertEqual(code, 0)
        self.assertIn("mo not found", out)
        run.assert_not_called()
        self.assertTrue((self.dir / "tickets.view.md").exists())

    def test_f_path(self):
        sub = self.dir / "sub"
        sub.mkdir()
        (sub / "x.md").write_text(DIRTY, encoding="utf-8")
        self.assertEqual(self.run_main("lint", "-f", str(sub / "x.md"))[0], 1)
        self.assertEqual(self.run_main("-f", "sub/x.md", "lint")[0], 1)  # relative, any position
        self.assertEqual(self.run_main("lint", "-f")[0], "-f needs a path")

    def test_upward_search(self):
        deep = self.dir / "a" / "b"
        deep.mkdir(parents=True)
        code, out = self.run_main("lint", cwd=deep)
        self.assertEqual((code, out), (0, "lint: clean\n"))
        (deep / "tickets.md").write_text(DIRTY, encoding="utf-8")  # the nearest file wins
        self.assertEqual(self.run_main("lint", cwd=deep)[0], 1)


class Subprocess(unittest.TestCase):
    """End-to-end runs of the real script (no browser, no mo)."""

    def run_cli(self, *args, cwd=None, env=None):
        return subprocess.run([sys.executable, CLI, *args], cwd=cwd, capture_output=True, text=True,
                              encoding="utf-8", env=env, timeout=30)

    def test_lint_example(self):
        r = self.run_cli("lint", "-f", str(EXAMPLE))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("lint: clean", r.stdout)

    def test_lint_warnings_exit_1(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "tickets.md").write_text(DIRTY, encoding="utf-8")
            r = self.run_cli("lint", cwd=d)
            self.assertEqual(r.returncode, 1)
            self.assertIn("story without dod", r.stdout)

    def test_init(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.run_cli("init", cwd=d)
            self.assertEqual(r.returncode, 0, r.stderr)
            f = Path(d) / "tickets.md"
            self.assertTrue(f.exists())
            self.assertEqual(tree.lint(tree.parse(f.read_text(encoding="utf-8"))), [])
            r = self.run_cli("init", cwd=d)
            self.assertEqual(r.returncode, 1)  # never overwrites
            self.assertIn("exists:", r.stderr)

    def test_help(self):
        r = self.run_cli("help")
        self.assertEqual(r.returncode, 0)
        for cmd in ("init", "edit", "open", "watch", "lint", "mermaid"):
            self.assertIn(f"tickets {cmd}", r.stdout)

    def test_unknown_command_exit_1(self):
        r = self.run_cli("nope", "-f", str(EXAMPLE))
        self.assertEqual(r.returncode, 1)
        self.assertIn("tickets init", r.stderr)

    def test_mermaid_without_mo_on_path(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "tickets.md").write_text(CLEAN, encoding="utf-8")
            empty = Path(d) / "emptybin"
            empty.mkdir()
            r = self.run_cli("mermaid", cwd=d, env={**os.environ, "PATH": str(empty)})
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("mo not found", r.stdout)
            self.assertTrue((Path(d) / "tickets.view.md").exists())

    def test_watch_regenerates(self):
        with tempfile.TemporaryDirectory() as d:
            src, js = Path(d) / "tickets.md", Path(d) / "tickets.view.js"
            src.write_text(CLEAN, encoding="utf-8")
            p = subprocess.Popen([sys.executable, CLI, "watch"], cwd=d, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL)
            try:
                self.assertTrue(self.wait(lambda: js.exists()), "first write")
                src.write_text(CLEAN.replace("E1 A", "E1 Renamed"), encoding="utf-8")
                t = time.time() + 5
                os.utime(src, (t, t))
                self.assertTrue(self.wait(lambda: "E1 Renamed" in js.read_text(encoding="utf-8")),
                                "regenerated after the edit")
            finally:
                p.terminate()
                try:
                    p.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.wait()

    @staticmethod
    def wait(cond, timeout=8.0):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            if cond():
                return True
            time.sleep(0.05)
        return False


if __name__ == "__main__":
    unittest.main()
