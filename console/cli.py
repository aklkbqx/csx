import argparse
import shutil
import subprocess
import sys
import time

from . import __version__, diagnostics, engine, legacy, picker, sessions, view


def sample(fresh=False):
    """Fixture profiles. A refresh reveals that the default is running low."""
    rows = []
    for num, (alias, plan, short, week) in enumerate(
        [
            ("Studio", "business", *((18, 51) if fresh else (84, 62))),
            ("Personal", "plus", 32, 77),
            ("Research", "business", 96, 91),
            ("Archive", "free", None, 9),
        ],
        1,
    ):
        usage = {"source": "demo"}
        for slot, minutes, left in [
            ("primary", 300, short),
            ("secondary", 10080, week),
        ]:
            if left is not None:
                usage[slot] = {
                    "window_minutes": minutes,
                    "used_percent": 100 - left,
                    "resets_at": int(time.time()) + minutes * 27,
                }
        rows.append(
            {
                "number": num,
                "alias": alias,
                "plan": plan,
                "active": num == 1,
                "usage": usage,
            }
        )
    return rows, "Preview  ·  No changes saved"


def snapshot(offline, backend):
    rows = backend.accounts(offline)
    active, warning = sessions.get_active_codex_sessions()
    daemon = view.clean(sessions.get_daemon_info().get("status"))
    busy = "Sessions unknown" if warning else f"{len(active)} busy"
    mode = (
        "Local"
        if offline
        else "Live"
        if backend is legacy
        or rows
        and all((r.get("usage") or {}).get("source") == "api" for r in rows)
        else "Mixed / cached"
    )
    return rows, f"Daemon {daemon}  ·  {busy}  ·  {mode}"


def parse_args(argv):
    parser = argparse.ArgumentParser(
        prog="csx",
        description="Switch Codex accounts and compare remaining quota.",
        epilog="Run csx without arguments to open the account picker.",
    )
    parser.add_argument(
        "query",
        nargs="*",
        help="account to switch to, '-' for the previous one, or login",
    )
    parser.add_argument("--version", action="version", version=f"csx {__version__}")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "-s",
        "--status",
        action="store_true",
        help="print accounts and quota, then exit",
    )
    mode.add_argument(
        "-r",
        "--restart",
        action="store_true",
        help="restart the shared daemon without switching",
    )
    mode.add_argument(
        "--demo", action="store_true", help="try the interface with sample accounts"
    )
    mode.add_argument(
        "--doctor",
        action="store_true",
        help="check the installation, registry and daemon",
    )
    mode.add_argument(
        "--open", action="store_true", help="switch, then open a separate Codex CLI"
    )
    parser.add_argument(
        "-n",
        "--no-restart",
        action="store_true",
        help="save the account and never restart the daemon",
    )
    parser.add_argument(
        "-d",
        "--dry-run",
        action="store_true",
        help="describe the action without doing it",
    )
    parser.add_argument(
        "-f",
        "--force",
        action="store_true",
        help="restart even if active turns are interrupted",
    )
    parser.add_argument(
        "--no-api", action="store_true", help="show saved quota without going online"
    )
    parser.add_argument(
        "--device-auth",
        action="store_true",
        help="sign in with a device code (login only)",
    )
    parser.add_argument(
        "--migrate",
        action="store_true",
        help="upgrade the registry (requires -s --no-api)",
    )
    mode.add_argument(
        "--wait", action="store_true", help="wait until Codex is idle, then switch"
    )
    args = parser.parse_args(argv)
    if args.wait and (args.force or args.no_restart or args.query == ["login"]):
        parser.error("--wait cannot be combined with force, no-restart or login")
    if args.force and args.no_restart:
        parser.error("Choose either --force or --no-restart")
    if args.migrate and not (args.status and args.no_api):
        parser.error("--migrate requires -s --no-api")
    query = " ".join(args.query)
    if (
        args.restart
        and args.no_restart
        or query
        and (args.status or args.restart or args.demo or args.doctor)
    ):
        parser.error("Conflicting actions")
    if args.open and (query == "login" or args.force):
        parser.error("--open cannot be used with login or force")
    if args.device_auth and query != "login":
        parser.error("--device-auth requires login")
    return args, query


def preview(args, query):
    print("  Dry run · No accounts opened or services changed.")
    if args.restart:
        print("  Restart running daemon.")
    elif args.wait:
        print("  Wait for idle before saving the profile.")
    elif args.open:
        print("  Switch and run codex --no-daemon. No restart.")
    elif args.doctor:
        print("  Inspect local compatibility.")
    elif args.status or args.demo or query == "login":
        print(
            "  Preview only."
            if args.demo
            else "  Login."
            if query
            else "  Read account status."
        )
    else:
        print("  Switch by selector." if query else "  Select an account.")
        print(
            "  Reload only."
            if args.no_restart
            else "  Reload first, restart legacy daemon if needed."
        )


def run(argv):
    args, query = parse_args(argv)
    if args.dry_run:
        preview(args, query)
        return 0
    if args.restart:
        return sessions.coordinate("running", False, args.force, explicit=True)
    if args.doctor:
        return diagnostics.inspect()
    backend = engine
    if not args.demo:
        if engine.registry_version() == 3 and not args.migrate:
            backend = legacy
        else:
            engine.check_registry(args.migrate)
    if query == "login":
        path = legacy.binary() if backend is legacy else str(engine.ENGINE)
        return subprocess.call(
            [path, "login"] + (["--device-auth"] if args.device_auth else [])
        )
    by_key = not query
    if by_key:
        interactive = not args.status and sys.stdin.isatty() and sys.stdout.isatty()

        def load(refresh):
            if args.demo:
                if refresh and interactive:
                    time.sleep(1.4)
                return sample(refresh)
            return snapshot(args.no_api or not refresh, backend)

        if not interactive:
            rows, status = load(True)
            print(
                view.render(
                    rows,
                    None,
                    shutil.get_terminal_size().columns,
                    999,
                    status,
                    picker.colors(),
                    args.demo,
                )
            )
            return 0
        preset = next(
            (
                key
                for key, enabled in [
                    ("o", args.open),
                    ("n", args.no_restart),
                    ("w", args.wait),
                    ("f", args.force),
                ]
                if enabled
            ),
            None,
        )
        selected = picker.choose(
            load,
            args.demo,
            picker.colors(),
            preset,
            live=not args.no_api,
        )
        if not selected:
            return 0
        row, mode = selected
        if args.demo:
            from .modes import LABELS

            print(
                f"  Preview · {view.identity(row)} selected · {LABELS.get(mode, ('Forced restart',))[0]}. No changes saved."
            )
            return 0
        if mode == "x":
            args.confirmed = sessions.confirm_interruption()
            if args.confirmed is None:
                print("  Cancelled. No profile change.")
                return 1
        query = row["account_key"]
        args.open, args.no_restart, args.wait = mode == "o", mode == "n", mode == "w"
    return apply_selection(backend, query, by_key, args)


def apply_selection(backend, query, by_key, args):
    if args.wait and not sessions.wait_until_idle():
        return 1
    cli = shutil.which("codex")
    confirmed = getattr(args, "confirmed", None)
    if confirmed is not None and not sessions.allow_restart("restart", confirmed):
        print("  Cancelled before switching.")
        return 1
    if confirmed is None and not (args.open or args.no_restart or args.force):
        action = diagnostics.before_switch()
        if action == "cancel":
            print("  Cancelled before switching. Use -n to save without restarting.")
            return 1
        args.open = action == "open"
        args.no_restart = action == "save"
    if args.open and not diagnostics.supports(cli, "--no-daemon"):
        raise engine.EngineError("Standalone CLI unavailable. No changes made.")
    if backend is legacy:
        result = legacy.switch(query, by_key)
    else:
        engine.check_registry(False)
        result = engine.switch(query)
    print("  ✓ Saved profile · " + view.identity(result["switched_to"]), flush=True)
    if args.open:
        print("  Opening separate CLI · shared daemon not restarted.", flush=True)
        return subprocess.call([cli, "--no-daemon"])
    return sessions.coordinate(
        result.get("daemon", "unknown"),
        args.no_restart,
        args.force,
        confirmed=confirmed,
    )


def main():
    try:
        return run(sys.argv[1:])
    except (EOFError, KeyboardInterrupt):
        return 130
    except subprocess.TimeoutExpired:
        print("  Command timed out. Check status before retrying.", file=sys.stderr)
        return 1
    except (engine.EngineError, OSError) as error:
        print(f"  csx · {error}", file=sys.stderr)
        return 1
