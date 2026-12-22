import unittest
from unittest.mock import patch

from console import cli, engine, legacy, navigation, panels


class InteractionTests(unittest.TestCase):
    def test_sort_retains_identity(self):
        rows, _ = cli.sample()
        for order, expected in [(300, [3, 1, 2, 4]), (10080, [3, 2, 1, 4])]:
            ordered = navigation.visible(rows, None, order)
            self.assertEqual([r["number"] for r in ordered], expected)
            self.assertEqual(ordered[navigation.locate(ordered, 1)]["alias"], "Studio")
            self.assertIsNone(navigation.locate(ordered, 8))

    def test_panel_limits(self):
        rows = [{"repo": str(i), "state": "working"} for i in range(50)]
        for page in ["help", "sessions"]:
            for w, h in [(39, 11), (55, 18), (80, 24), (140, 40)]:
                frame, _ = panels.panel(page, (rows, None), w, h, 100, False, False)
                self.assertLessEqual(len(frame.splitlines()), h)
                self.assertLess(max(map(len, frame.splitlines())), w)

    def test_ambiguous_selector(self):
        rows = [
            {"number": n, "account_key": str(n), "email": "shared@example.invalid"}
            for n in (1, 2)
        ]
        with self.assertRaises(engine.EngineError):
            legacy.select(rows, "1", True)
        rows[1]["alias"] = "unique"
        self.assertEqual(legacy.select(rows, "2", True)[1], "unique")

    @patch("console.engine.switch")
    @patch("console.diagnostics.supports", return_value=False)
    def test_unsupported_launch_never_switches(self, supports, switch):
        args, _ = cli.parse_args(["--open", "studio"])
        with self.assertRaises(engine.EngineError):
            cli.apply_selection(engine, "studio", False, args)
        switch.assert_not_called()

    @patch("console.sessions.get_daemon_info", return_value={"status": "running"})
    @patch("console.diagnostics.supports", return_value=False)
    @patch(
        "console.sessions.get_active_codex_sessions",
        return_value=([{"state": "working"}], None),
    )
    @patch("console.engine.switch")
    @patch("sys.stdin.isatty", return_value=False)
    def test_busy_cancel_before_write(self, isatty, switch, active, supports, info):
        args, _ = cli.parse_args(["studio"])
        self.assertEqual(cli.apply_selection(engine, "studio", False, args), 1)
        switch.assert_not_called()

    def test_modes_match_capabilities(self):
        from console import modes

        self.assertEqual(modes.options("running", 2, True, False), ["n", "o", "w", "x"])
        self.assertEqual(modes.options("running", None, False, False), ["n"])
        self.assertEqual(modes.options("running", 0, True, False), ["a", "n", "o", "w"])
        self.assertNotIn("x", modes.options("running", 2, True, True))
        for state in [("running", 2, True, False), ("running", 0, True, True)]:
            output = modes.frame(
                {"alias": "Studio"},
                state,
                modes.options(*state),
                0,
                39,
                11,
                False,
                False,
            )
            self.assertLessEqual(len(output.splitlines()), 11)
            self.assertLess(max(map(len, output.splitlines())), 39)

    @patch("console.sessions.restart_daemon")
    @patch("console.sessions.get_daemon_info", return_value={"status": "running"})
    @patch("console.sessions.get_active_codex_sessions")
    def test_confirmation_bound_to_sessions(self, active, info, restart):
        from console import sessions

        original = [{"session_id": "first"}]
        active.return_value = (original, None)
        with patch("console.sessions.menu", return_value="cancel"):
            self.assertIsNone(sessions.confirm_interruption())
        with patch("console.sessions.menu", return_value="restart"):
            approved = sessions.confirm_interruption()
        active.return_value = (original + [{"session_id": "second"}], None)
        self.assertEqual(
            sessions.coordinate("running", False, False, confirmed=approved), 1
        )
        restart.assert_not_called()
        active.return_value = (original, None)
        self.assertEqual(
            sessions.coordinate("running", False, False, confirmed=approved), 0
        )
        restart.assert_called_once()

    @patch("console.engine.switch")
    @patch("console.sessions.wait_until_idle", return_value=False)
    def test_wait_failure(self, wait, switch):
        args, _ = cli.parse_args(["--wait", "studio"])
        self.assertEqual(cli.apply_selection(engine, "studio", False, args), 1)
        switch.assert_not_called()

    @patch("console.terminal.shutil.get_terminal_size", return_value=(60, 16))
    @patch("console.terminal.keypress")
    @patch("sys.stdout")
    def test_restart_menu_default_and_confirm(self, output, read, size):
        from console import terminal

        items = [("cancel", "Cancel"), ("restart", "Restart now")]
        for keys, expected in [
            (["\r"], "cancel"),
            (["down", "\r"], "restart"),
            (["left"], None),
        ]:
            read.side_effect = keys
            self.assertEqual(terminal.select_item("Restart?", items), expected)
