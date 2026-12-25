import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

from console import __version__, cli, runtime, sessions, view


CSX = Path(__file__).parent.parent / "csx"
OLD_PYTHON = Path("/usr/bin/python3")


def is_old(python):
    check = "import sys; sys.exit(sys.version_info >= (3, 11))"
    return python.exists() and not subprocess.run([python, "-c", check]).returncode


@unittest.skipUnless(is_old(OLD_PYTHON), "needs a system Python older than 3.11")
class LauncherTests(unittest.TestCase):
    def launch(self, setup=""):
        code = (
            "import runpy, shutil, sys\n"
            f"sys.argv = [{str(CSX)!r}, '--demo']\n{setup}\n"
            "runpy.run_path(sys.argv[0], run_name='__main__')"
        )
        return subprocess.run([OLD_PYTHON, "-c", code], capture_output=True, text=True)

    def test_old_python_hands_over_to_a_newer_one(self):
        result = self.launch()
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        self.assertIn("Research", result.stdout)

    def test_no_newer_python_gives_a_clear_message(self):
        result = self.launch("shutil.which = lambda *a, **k: None")
        self.assertEqual(result.returncode, 1)
        self.assertIn("needs Python 3.11 or newer", result.stderr)
        self.assertNotIn("Traceback", result.stderr)


class SnapshotTests(unittest.TestCase):
    @patch("console.runtime.read_report")
    def test_unknown_is_not_idle(self, read):
        read.return_value = [
            {"agent": "codex", "state": "starting", "extra": "omit"},
            {"agent": "codex", "state": "idle"},
        ]
        active, warning = runtime.busy_turns()
        self.assertIsNone(warning)
        self.assertEqual(len(active), 1)
        self.assertNotIn("extra", active[0])

    @patch("console.runtime.read_report")
    def test_malformed_data_blocks_automatic_restart(self, read):
        for report in [None, {}, [None], [{"agent": "codex", "state": False}]]:
            read.return_value = report
            self.assertFalse(sessions.allow_restart("idle", []))

    @patch("console.sessions.get_active_codex_sessions")
    def test_new_state_needs_fresh_confirmation(self, probe):
        row = {"session_id": "s", "state": "waiting_approval"}
        probe.return_value = ([{**row, "state": "working"}], None)
        self.assertFalse(sessions.allow_restart("restart", [row]))

    def test_version_and_credits_show_when_they_fit(self):
        rows, status = cli.sample()
        for width, version, credit in (
            (111, True, "by aklkbqx · uses codex-auth"),
            (80, True, "by aklkbqx"),
            (39, False, ""),
        ):
            page = view.render(rows, 0, width, 24, status, False, note="Updated 15:04")
            lines = page.splitlines()
            self.assertEqual(f"CSX {__version__}" in lines[0], version)
            self.assertTrue(lines[-1].endswith(credit))
            self.assertEqual("aklkbqx" in page, bool(credit))
            self.assertLess(max(map(len, lines)), width)

    def test_focus_view_tracks_selection(self):
        rows, status = cli.sample()
        for width in (77, 87, 110):
            page = view.render(rows * 8, 26, width, 16, status, False, True)
            self.assertIn("╭─ Research ", page)
            self.assertIn("96%", page)
            self.assertLessEqual(len(page.splitlines()), 16)
            self.assertLess(max(map(len, page.splitlines())), width)
