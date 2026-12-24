import base64
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from console import cli, engine, providers, sessions, view

FAKE = """#!/bin/sh
echo "$*" >> "$HOME/calls"
case "$*" in
  'app-server daemon version') echo '{"status":"running","appServerVersion":"0.179.0"}';;
  'app-server daemon reload-auth'*)
    case "$SIM" in
      legacy) echo "unrecognized subcommand" >&2; exit 2;;
      deferred) echo "skipped the auth reload";;
      failure) echo "operation failed" >&2; exit 1;;
      *) echo "reloaded";;
    esac;;
  'app-server daemon restart') echo restarted;;
  'sessions -json') echo '[]';;
  '--no-daemon --help'|'--no-daemon') echo standalone;;
  *) exit 1;;
esac
"""


def install_fakes(root, home):
    for executable in ("codex", "syshold"):
        path = root / executable
        path.write_text(FAKE)
        path.chmod(0o700)
    endpoint = home / "app-server-control" / "app-server-control.sock"
    endpoint.parent.mkdir()
    endpoint.touch()


def verify_daemon(test, root, env, invoke):
    calls = root / "calls"
    for mode, outcome in [
        ("legacy", "running"),
        ("modern", "reloaded"),
        ("deferred", "deferred"),
        ("failure", "reload_failed"),
    ]:
        env["SIM"] = mode
        calls.write_text("")
        output = invoke("research")
        test.assertIn(outcome, output)
        commands = calls.read_text().splitlines()
        test.assertEqual(
            commands.count("app-server daemon restart"), int(mode == "legacy")
        )
    env["SIM"] = "legacy"
    calls.write_text("")
    test.assertIn("standalone", invoke("--open", "studio"))
    commands = calls.read_text().splitlines()
    test.assertIn("--no-daemon", commands)
    test.assertNotIn("app-server daemon restart", commands)


class ConsoleTests(unittest.TestCase):
    def test_layout(self):
        rows, status = cli.sample()
        for width in (39, 48, 60, 70, 80, 120):
            frame = view.render(rows, 1, width, 24, status, False, True)
            self.assertLess(max(map(len, frame.splitlines())), width)
            self.assertIn("84%", frame)
            self.assertIn("—", frame)
            self.assertIn("›", frame)
            self.assertNotIn("\x1b", frame)
        self.assertEqual(view.window(rows[-1], 300), {})
        self.assertNotIn("private", view.identity({"email": "private@example.org"}))

    def test_weekly_only_plan(self):
        week = {"window_minutes": 10080, "used_percent": 40}
        row = {"number": 1, "alias": "Solo", "plan": "pro", "usage": {"primary": week}}
        self.assertEqual(view.window(row, 300), {})
        self.assertEqual(view.window(row, 10080), week)
        line = view.table([row], 0, 80, 1, lambda text, _: text)[-1]
        self.assertRegex(line, r"—.*60%")

    def test_bundled_providers_come_first(self):
        code = "from console import providers; print(providers.ROOT)"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            shutil.copytree("console", root / "console")
            env = {"HOME": str(root)}
            for expected in (root / ".local/share/csx/providers", root / "providers"):
                found = subprocess.check_output(
                    [sys.executable, "-c", code], cwd=root, env=env, text=True
                )
                self.assertEqual(found.strip(), str(expected))
                (root / "providers").mkdir(exist_ok=True)

    @patch("console.sessions.restart_daemon")
    @patch("console.sessions.get_daemon_info", return_value={"status": "running"})
    @patch("console.sessions.get_active_codex_sessions")
    def test_guard(self, check, info, restart):
        for state in (
            "reloaded",
            "deferred",
            "unknown",
            "timed_out",
            "reload_failed",
            "not_running",
        ):
            sessions.coordinate(state, False, False)
        sessions.coordinate("running", True, False)
        check.assert_not_called()
        check.return_value = ([], "unverified")
        self.assertEqual(sessions.coordinate("running", False, False), 1)
        check.side_effect = [([], None), ([{"session_id": "new"}], None)]
        self.assertEqual(sessions.coordinate("running", False, False), 1)
        restart.assert_not_called()
        check.side_effect = [([], None), ([], None)]
        self.assertEqual(sessions.coordinate("running", False, False), 0)
        restart.assert_called_once()

    @patch("console.engine.request", side_effect=AssertionError)
    def test_dry_run(self, request):
        self.assertEqual(cli.run(["-d", "work"]), 0)
        self.assertEqual(cli.run(["-dr"]), 0)

    def test_external_providers(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            home = root / ".codex"
            home.mkdir()
            env = {"HOME": tmp, "CODEX_HOME": str(home), "PATH": tmp}
            for alias in ("studio", "research"):
                claims = {
                    "email": alias + "@example.invalid",
                    "https://api.openai.com/auth": {
                        "chatgpt_account_id": alias,
                        "chatgpt_user_id": "user-" + alias,
                        "chatgpt_plan_type": "plus",
                    },
                }
                payload = (
                    base64.urlsafe_b64encode(json.dumps(claims).encode())
                    .decode()
                    .rstrip("=")
                )
                token = "e30." + payload + ".fixture"
                fixture = root / (alias + ".json")
                fixture.write_text(
                    json.dumps(
                        {
                            "tokens": {
                                "id_token": token,
                                "access_token": token,
                                "account_id": alias,
                            }
                        }
                    )
                )
                subprocess.run(
                    [engine.ENGINE, "import", fixture, "--alias", alias],
                    env=env,
                    check=True,
                )

            def invoke(*args):
                proc = subprocess.run(
                    [sys.executable, "csx", *args],
                    env=env,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertNotIn("fixture", proc.stdout)
                return proc.stdout

            registry = home / "accounts" / "registry.json"
            data = json.loads(registry.read_text())
            data["schema_version"] = 3
            registry.write_text(json.dumps(data))
            install_fakes(root, home)
            private = root / ".local/share/csx"
            private.mkdir(parents=True)
            (private / "providers").symlink_to(providers.ROOT)
            env["SIM"] = "legacy"
            self.assertIn("studio", invoke("--no-api", "-s"))
            self.assertIn("research", invoke("research", "-n"))
            self.assertEqual(json.loads(registry.read_text())["schema_version"], 3)
            self.assertIn("studio", invoke("--migrate", "-s", "--no-api"))
            self.assertEqual(json.loads(registry.read_text())["schema_version"], 4)
            self.assertIn("studio", invoke("-s", "--no-api"))
            for query, name in [
                ("studio", "studio"),
                ("research", "research"),
                ("-", "studio"),
            ]:
                self.assertIn(name, invoke(query, "-n"))
                self.assertEqual(
                    json.loads((home / "auth.json").read_text())["tokens"][
                        "account_id"
                    ],
                    name,
                )

            verify_daemon(self, root, env, invoke)

    def test_terminal_navigation(self):
        import os
        import pty
        import select
        import termios

        master, slave = pty.openpty()
        try:
            termios.tcsetwinsize(slave, (24, 90))
            for keys, expected in [
                (b"\x1b[C\r\x1b[B\r\x1b[B\r", b"Personal selected"),
                (b"\r\x1b[D\x1b[B\r\r", b"Personal selected"),
                (b"\x1b[C\x1b[B\x1b[B\r\x1b[D\r\r", b"Studio selected"),
                (b"\x1b[B\rn", b"Personal selected"),
                (b"/rese\ro", b"Research selected"),
                (b"\x1b[Bsr\rw", b"Personal selected"),
                (b"\t\r\t?\r?o", b"Studio selected"),
                (b"\rj\r", b"Save without restart"),
                (b"\rbj\ra", b"Personal selected"),
                (b"\rq", b"\x1b[?1049l"),
                (b"q", b"\x1b[?1049l"),
            ]:
                with subprocess.Popen(
                    [sys.executable, "csx", "--demo"],
                    stdin=slave,
                    stdout=slave,
                    stderr=slave,
                ) as proc:
                    try:
                        data = b""
                        while b"Preview  " not in data:
                            self.assertTrue(select.select([master], [], [], 3)[0], data)
                            data += os.read(master, 8192)
                        os.write(master, keys)
                        while b"\x1b[?1049l" not in data:
                            self.assertTrue(select.select([master], [], [], 3)[0], data)
                            data += os.read(master, 8192)
                        self.assertEqual(proc.wait(timeout=3), 0)
                        while select.select([master], [], [], 0)[0]:
                            data += os.read(master, 8192)
                        self.assertIn(expected, data)
                    finally:
                        if proc.poll() is None:
                            proc.terminate()
        finally:
            os.close(slave)
            os.close(master)

    def test_legacy_registry(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.dict("os.environ", {"CODEX_HOME": tmp}),
        ):
            path = Path(tmp) / "accounts" / "registry.json"
            path.parent.mkdir()
            path.write_text('{"schema_version":3}')
            with self.assertRaises(engine.EngineError):
                cli.run(["-s", "--no-api"])
            self.assertEqual(path.read_text(), '{"schema_version":3}')
            engine.check_registry(True)
            path.write_text('{"schema_version":5}')
            with self.assertRaises(engine.EngineError):
                engine.check_registry(True)
