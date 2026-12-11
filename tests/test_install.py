"""Tests for install.sh. HOME is always a temp folder, never the real home."""
import os, shutil, subprocess, tempfile, unittest
from pathlib import Path

from _util import ROOT

REPO = ROOT.resolve()
SKILL = REPO / "skill"
CLI = SKILL / "scripts" / "tickets"
MARK = "<!-- written by tickets-at-a-glance/install.sh -->"


@unittest.skipIf(os.name == "nt" or not shutil.which("bash"), "install.sh needs bash on a POSIX system")
class Install(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.home = Path(d.name).resolve()
        self.bin = self.home / ".local" / "bin" / "tickets"
        self.claude = self.home / ".claude" / "skills" / "tickets"
        self.codex = self.home / ".codex" / "skills" / "tickets"
        self.kiro = self.home / ".kiro" / "steering" / "tickets.md"

    def sh(self, *args, path="/usr/bin:/bin"):
        env = {"HOME": str(self.home), "PATH": path, "LC_ALL": "C"}
        return subprocess.run(["bash", str(REPO / "install.sh"), *args], env=env,
                              capture_output=True, text=True, timeout=30)

    def agents(self, *names):
        for n in names:
            (self.home / n).mkdir()

    def assertLink(self, p, target):
        self.assertTrue(p.is_symlink(), p)
        self.assertEqual(os.readlink(p), str(target))

    def test_fresh_install_without_agent_dirs(self):
        r = self.sh()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertLink(self.bin, CLI)
        for n in ("Claude Code (no ~/.claude)", "Codex (no ~/.codex)", "Kiro (no ~/.kiro)"):
            self.assertIn(f"skip    {n}", r.stdout)
        for n in (".claude", ".codex", ".kiro"):
            self.assertFalse((self.home / n).exists(), n)
        self.assertIn("is not on PATH", r.stderr)

    def test_no_path_warning_when_bin_on_path(self):
        r = self.sh(path=f"{self.home}/.local/bin:/usr/bin:/bin")
        self.assertNotIn("not on PATH", r.stderr)

    def test_install_with_agent_dirs(self):
        self.agents(".claude", ".codex", ".kiro")
        r = self.sh()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertLink(self.claude, SKILL)
        self.assertLink(self.codex, SKILL)
        text = self.kiro.read_text()
        self.assertIn(MARK, text)
        self.assertIn(f"follow {SKILL}/SKILL.md", text)
        self.assertTrue(text.startswith("---\ninclusion: always\n---\n"))

    def test_only_some_agent_dirs(self):
        self.agents(".codex")
        self.assertEqual(self.sh().returncode, 0)
        self.assertLink(self.codex, SKILL)
        self.assertFalse((self.home / ".claude").exists())
        self.assertFalse((self.home / ".kiro").exists())

    def test_second_run_is_idempotent(self):
        self.agents(".claude", ".codex", ".kiro")
        self.sh()
        kiro = self.kiro.read_text()
        r = self.sh(path=f"{self.home}/.local/bin:/usr/bin:/bin")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(f"ok      {self.bin} -> {CLI}", r.stdout)
        self.assertIn(f"ok      {self.claude} -> {SKILL}", r.stdout)
        self.assertIn(f"ok      {self.codex} -> {SKILL}", r.stdout)
        self.assertEqual(r.stderr, "")
        self.assertLink(self.bin, CLI)
        self.assertEqual(self.kiro.read_text(), kiro)

    def test_old_link_into_repo_is_updated(self):
        self.bin.parent.mkdir(parents=True)
        self.bin.symlink_to(REPO / "old" / "tickets")
        r = self.sh()
        self.assertIn(f"updated {self.bin}", r.stdout)
        self.assertLink(self.bin, CLI)

    def test_real_file_is_not_overwritten(self):
        self.bin.parent.mkdir(parents=True)
        self.bin.write_text("mine")
        self.agents(".kiro")
        self.kiro.parent.mkdir(parents=True)
        self.kiro.write_text("my steering")
        r = self.sh()
        self.assertEqual(r.returncode, 0)  # warns and goes on
        self.assertIn(f"{self.bin} exists and is not a symlink; skipped", r.stderr)
        self.assertIn(f"{self.kiro} exists and was not written by this script; skipped", r.stderr)
        self.assertFalse(self.bin.is_symlink())
        self.assertEqual(self.bin.read_text(), "mine")
        self.assertEqual(self.kiro.read_text(), "my steering")

    def test_foreign_symlink_is_not_overwritten(self):
        self.agents(".claude")
        self.claude.parent.mkdir(parents=True)
        self.claude.symlink_to("/somewhere/else")
        r = self.sh()
        self.assertEqual(r.returncode, 0)
        self.assertIn(f"{self.claude} is a symlink to /somewhere/else (not this repo); skipped", r.stderr)
        self.assertLink(self.claude, "/somewhere/else")

    def test_uninstall_removes_only_own_files(self):
        self.agents(".claude", ".codex", ".kiro")
        self.sh()
        self.codex.unlink()
        self.codex.symlink_to("/somewhere/else")  # foreign link
        mine = self.home / ".local" / "bin" / "other"
        mine.write_text("keep")
        r = self.sh("--uninstall")
        self.assertEqual(r.returncode, 0, r.stderr)
        for p in (self.bin, self.claude, self.kiro):
            self.assertFalse(p.exists() or p.is_symlink(), p)
            self.assertIn(f"removed {p}", r.stdout)
        self.assertLink(self.codex, "/somewhere/else")
        self.assertIn(f"{self.codex} points outside this repo; left alone", r.stderr)
        self.assertEqual(mine.read_text(), "keep")
        self.assertTrue((self.home / ".claude" / "skills").is_dir())

    def test_uninstall_keeps_foreign_kiro_file_and_real_files(self):
        self.agents(".kiro")
        self.kiro.parent.mkdir(parents=True)
        self.kiro.write_text("my steering")
        self.bin.parent.mkdir(parents=True)
        self.bin.write_text("mine")
        r = self.sh("uninstall")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.kiro.read_text(), "my steering")
        self.assertEqual(self.bin.read_text(), "mine")
        self.assertEqual(r.stdout, "")

    def test_uninstall_when_nothing_installed(self):
        r = self.sh("--uninstall")
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))

    def test_unknown_argument(self):
        r = self.sh("--bogus")
        self.assertEqual(r.returncode, 2)
        self.assertIn("usage:", r.stdout)
        self.assertFalse(self.bin.exists())


if __name__ == "__main__":
    unittest.main()
