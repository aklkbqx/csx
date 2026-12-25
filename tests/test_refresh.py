import re
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from console import __version__, cli, engine, legacy, modes, panels, picker, view
from console.style import cells


class RefreshTests(unittest.TestCase):
    def drive(self, load, read, live=True):
        """Run the picker without a terminal and return its frames and result."""
        frames = []
        with (
            patch("console.picker.draw", side_effect=frames.append),
            patch("console.picker.keypress", side_effect=read),
            patch("console.picker.shutil.get_terminal_size", return_value=(100, 24)),
        ):
            result = picker.interact(load, False, False, None, live)
        return frames, result

    def test_version_has_release_notes(self):
        changelog = Path(__file__).parent.parent / "CHANGELOG.md"
        version, dev, _ = __version__.partition("-dev")
        date = "Unreleased\n" if dev else r"\d{4}-\d\d-\d\d\n"
        self.assertRegex(changelog.read_text(), rf"\n## {re.escape(version)} - {date}")

    def test_opening_updates_without_a_key(self):
        fresh = threading.Event()

        def load(refresh):
            rows, _ = cli.sample()
            if refresh:
                fresh.wait(5)
                rows[0]["usage"]["primary"]["used_percent"] = 89
            return rows, "Live" if refresh else "Local"

        def read(tick):
            fresh.set()
            return "tick" if tick else "q"

        frames, result = self.drive(load, read)
        self.assertIsNone(result)
        self.assertIn("84%", frames[0])
        self.assertIn("Updating", frames[0])
        self.assertIn("11%", frames[-1])
        self.assertIn("Updated", frames[-1])

    def test_failure_keeps_cached_rows(self):
        def load(refresh):
            if refresh:
                raise engine.EngineError("offline")
            return cli.sample()

        frames, _ = self.drive(load, lambda tick: "tick" if tick else "q")
        self.assertIn("84%", frames[-1])
        self.assertIn("Refresh failed", frames[-1])

    def test_no_profiles(self):
        frames, _ = self.drive(
            lambda refresh: ([], "Local"), lambda tick: "tick" if tick else "q"
        )
        self.assertIn("No profiles", frames[-1])

    def test_switch_waits_for_refresh(self):
        release, done = threading.Event(), []

        def load(refresh):
            if refresh:
                release.wait(5)
                done.append(True)
            return cli.sample()

        def read(tick):
            threading.Timer(0.1, release.set).start()
            return "n"

        _, (row, mode) = self.drive(load, read)
        self.assertEqual((row["alias"], mode, done), ("Studio", "n", [True]))

    def test_offline_never_refreshes(self):
        calls = []

        def load(refresh):
            calls.append(refresh)
            return cli.sample()

        self.drive(load, lambda tick: "q", live=False)
        self.assertEqual(calls, [False])

    def test_demo_simulates_a_refresh(self):
        with (
            patch("sys.stdin.isatty", return_value=True),
            patch("sys.stdout.isatty", return_value=True),
            patch("console.cli.time.sleep") as sleep,
            patch("console.cli.snapshot") as real,
            patch("console.picker.choose", return_value=None) as choose,
        ):
            cli.run(["--demo"])
            load = choose.call_args.args[0]
            used = [
                load(fresh)[0][0]["usage"]["primary"]["used_percent"]
                for fresh in (False, True)
            ]
        self.assertEqual(used, [16, 82])
        sleep.assert_called_once()
        real.assert_not_called()

    def test_cli_controls_live_refresh(self):
        with (
            patch("sys.stdin.isatty", return_value=True),
            patch("sys.stdout.isatty", return_value=True),
            patch("console.engine.registry_version", return_value=3),
            patch("console.picker.choose", return_value=None) as choose,
        ):
            for argv, live in [([], True), (["--no-api"], False), (["--demo"], True)]:
                cli.run(argv)
                self.assertEqual(choose.call_args.kwargs["live"], live)

    @patch("console.sessions.get_daemon_info", return_value={"status": "running"})
    @patch("console.sessions.get_active_codex_sessions", return_value=([], None))
    def test_first_frame_is_offline(self, active, info):
        with patch.object(legacy, "accounts", return_value=[]) as accounts:
            self.assertTrue(cli.snapshot(True, legacy)[1].endswith("Local"))
            self.assertTrue(cli.snapshot(False, legacy)[1].endswith("Live"))
        self.assertEqual([c.args for c in accounts.call_args_list], [(True,), (False,)])


class LayoutTests(unittest.TestCase):
    def test_borders_align(self):
        rows, status = cli.sample()
        rows[1]["alias"] = "บัญชีงาน 日本語"
        state = ("running", 2, True, True)
        for w in range(39, 141):
            for h in (11, 16, 24, 40):
                for frame in (
                    view.render(rows * 9, 1, w, h, status, False, note="Updated 10:00"),
                    modes.frame(
                        rows[1], state, modes.options(*state), 0, w, h, False, False
                    ),
                    panels.panel("help", None, w, h, 0, False, False)[0],
                ):
                    lines = frame.splitlines()
                    self.assertLessEqual(len(lines), h)
                    framed = {sum(map(cells, x)) for x in lines if x[0] in "╭│╰"}
                    self.assertEqual(len(framed), 1, frame)
                    self.assertLess(max(sum(map(cells, x)) for x in lines), w)


if __name__ == "__main__":
    unittest.main()
