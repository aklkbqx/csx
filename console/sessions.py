"""Restart decisions use two observations and a bounded set of approved turns."""

import subprocess
import time
from collections import Counter
from pathlib import Path

from .runtime import busy_turns as get_active_codex_sessions
from .runtime import daemon_report as get_daemon_info
from .runtime import helper
from .style import clean
from .terminal import menu

MESSAGES = {
    "running": "Saved. The shared daemon may still use the previous profile.",
    "deferred": "Reload deferred until the active turn finishes. Check /status.",
    "reloaded": "Live profile refreshed.",
    "not_running": "Ready for the next launch.",
    "restarted": "Check /status in your client.",
}


def affected(rows):
    summary = Counter()
    for item in rows:
        project = item.get("repo") or Path(item.get("cwd") or ".").name
        summary[clean(project or "Other"), clean(item.get("state"))] += 1
    return [f"{n} × {name}  /  {state}" for (name, state), n in summary.most_common()]


def wait_until_idle():
    print("  Waiting for all turns to finish. Ctrl+C cancels.", flush=True)
    while True:
        active, problem = get_active_codex_sessions()
        if problem or not active:
            if problem:
                print("  " + problem)
            return not problem
        time.sleep(5)


def fingerprint(turn):
    return tuple(turn.get(field) for field in ("session_id", "repo", "cwd", "state"))


def allow_restart(action, original):
    if action == "force":
        return True
    latest, problem = get_active_codex_sessions()
    if problem:
        print("  " + problem)
        return False
    if not latest:
        return True
    if action == "wait":
        return wait_until_idle()
    if action != "restart" or any(not t.get("session_id") for t in latest):
        return False
    return Counter(map(fingerprint, latest)) <= Counter(map(fingerprint, original))


def confirm_interruption():
    active, problem = get_active_codex_sessions()
    if problem or any(not t.get("session_id") for t in active):
        print("  Cannot identify every turn. Please wait for idle.")
        return None
    decision = menu(
        "Restart now and interrupt these turns?",
        [("cancel", "Keep working"), ("restart", "Switch and restart now")],
        affected(active),
    )
    return active if decision == "restart" else None


def restart_daemon():
    cli = helper()
    if not cli:
        return False
    try:
        subprocess.check_call((cli, "app-server", "daemon", "restart"), timeout=120)
    except subprocess.CalledProcessError:
        print("  Restart failed. Check csx --doctor.")
        return False
    running = get_daemon_info().get("status") == "running"
    print(
        "  Check /status to confirm the active account."
        if running
        else "  Could not confirm restart."
    )
    return running


def approval(force, confirmed):
    if confirmed is not None:
        return "restart", confirmed
    if force:
        return "force", []
    active, problem = get_active_codex_sessions()
    if problem:
        print("  " + problem)
        return None, []
    if not active:
        return "idle", []
    choices = [("skip", "Keep current daemon"), ("wait", "Wait for idle")]
    if all(turn.get("session_id") for turn in active):
        choices.append(("restart", "Interrupt listed turns"))
    return menu("Shared daemon in use", choices, affected(active)), active


def coordinate(outcome, no_restart, force, explicit=False, confirmed=None):
    if not explicit and (outcome != "running" or no_restart):
        message = MESSAGES.get(outcome, "Check /status before retrying.")
        print(f"  {clean(outcome)}  ·  {message}")
        return 0
    print("  Checking running daemon and active turns…")
    if get_daemon_info().get("status") == "running":
        action, snapshot = approval(force, confirmed)
        if (
            action in ("idle", "wait", "restart", "force")
            and allow_restart(action, snapshot)
            and get_daemon_info().get("status") == "running"
        ):
            return int(not restart_daemon())
    print("  Restart skipped. Check csx --doctor before retrying.")
    return 1
