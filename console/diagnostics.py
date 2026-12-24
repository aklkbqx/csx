"""Read-only environment checks. No account commands or lifecycle changes."""

import os
import shutil
import subprocess
import sys

from . import engine, sessions
from .providers import COMPAT
from .terminal import menu
from .view import clean


def supports(executable, *args):
    if not executable:
        return None
    try:
        result = subprocess.run(
            [executable, *args, "--help"], capture_output=True, timeout=5, check=False
        )
    except (OSError, subprocess.TimeoutExpired):
        print("  Could not confirm CLI capability.", file=sys.stderr)
        return None
    if result.returncode == 0:
        return True
    if (
        b"unrecognized subcommand" in result.stderr
        or b"unexpected argument" in result.stderr
    ):
        return False
    return None


def inspect():
    cli = shutil.which("codex")
    info = sessions.get_daemon_info()
    daemon = info.get("status", "unknown")
    reloadable = supports(sessions.helper(), "app-server", "daemon", "reload-auth")
    standalone = supports(cli, "--no-daemon")
    active, warning = sessions.get_active_codex_sessions()
    version = engine.registry_version()
    ready = os.access(COMPAT if version == 3 else engine.ENGINE, os.X_OK)
    print("  ◆ CSX  Doctor\n")
    print("  Provider   ", "ready" if ready else "install required")
    print("  Registry   ", version or "new")
    print(
        "  CLI        ",
        clean(info.get("cliVersion")) or ("available" if cli else "missing"),
    )
    print("  Daemon     ", clean(daemon), clean(info.get("appServerVersion")))
    labels = {True: "supported", False: "unavailable", None: "unknown"}
    print("  Reload CLI ", labels[reloadable])
    print("  Standalone ", labels[standalone])
    print("  Sessions   ", "unknown" if warning else f"{len(active)} busy")
    if version == 3:
        from .legacy import binary

        binary()
        print("  Compatibility mode · codex-auth 0.2.10 · no migration needed")
    elif version == 2:
        print("  Legacy registry. Keep a secure backup before upgrading.")
    if daemon == "running" and reloadable is False:
        print("  Shared daemon needs a restart to apply a switch.")
        if standalone:
            print("  Press o to switch and launch a separate CLI without a restart.")
    elif daemon == "running" and reloadable:
        print("  Try an in-place reload. Busy turns may defer it.")
    elif daemon == "not_running":
        print("  No restart needed.")
    else:
        print("  Daemon state or capability unconfirmed. Avoid automatic restart.")
    return 0 if ready and cli and version in (None, 3, 4) else 1


def before_switch():
    info = sessions.get_daemon_info()
    if info.get("status") != "running":
        return "continue"
    if supports(sessions.helper(), "app-server", "daemon", "reload-auth") is True:
        return "continue"
    rows, warning = sessions.get_active_codex_sessions()
    if not rows and not warning:
        return "continue"
    print(
        "  " + (warning or f"{len(rows)} busy sessions · restart may interrupt work.")
    )
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        return "cancel"
    items = [("cancel", "Cancel")]
    if supports(shutil.which("codex"), "--no-daemon"):
        items.append(("open", "Switch and open separate CLI"))
    items.append(("save", "Save without restart"))
    if not warning:
        items.append(("wait", "Wait until idle"))
    choice = menu(
        "Sessions unknown" if warning else f"{len(rows)} active sessions",
        items,
        sessions.affected(rows),
    )
    if choice == "wait":
        return "continue" if sessions.wait_until_idle() else "cancel"
    return choice or "cancel"
