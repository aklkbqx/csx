import unittest
from unittest.mock import patch

from console import cli, runtime, sessions, view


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

    def test_focus_view_tracks_selection(self):
        rows, status = cli.sample()
        for width in (77, 87, 110):
            page = view.render(rows * 8, 26, width, 16, status, False, True)
            self.assertIn("╭─ Research ", page)
            self.assertIn("96%", page)
            self.assertLessEqual(len(page.splitlines()), 16)
            self.assertLess(max(map(len, page.splitlines())), width)
