"""Read-only process discovery and local status snapshots."""

import json
import logging
import os
import shutil
import subprocess
from pathlib import Path


def helper():
    root = Path(os.getenv("CODEX_HOME") or Path.home() / ".codex") / "packages"
    for package in ("app-server-daemon", "standalone"):
        current = root / package / "current"
        for folder in (current / "bin", current):
            found = shutil.which(str(folder / "codex"))
            if found:
                return found
    return shutil.which("codex")


def read_report(program, *arguments):
    if program is None:
        return None
    try:
        raw = subprocess.check_output(
            (program, *arguments),
            stdin=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=6,
        )
        return json.loads(raw)
    except (subprocess.SubprocessError, OSError, ValueError) as error:
        logging.getLogger(__name__).debug(
            "Status check failed (%s)", type(error).__name__
        )
        return None


def daemon_report():
    cli = helper()
    data = read_report(cli, "app-server", "daemon", "version")
    if isinstance(data, dict) and isinstance(data.get("status"), str):
        return data
    return {"status": "unknown" if cli else "missing_cli"}


def busy_turns():
    data = read_report(shutil.which("syshold"), "sessions", "-json")
    if not isinstance(data, list):
        return [], "Cannot check sessions. Verify syshold is available."
    turns = []
    for item in data:
        if (
            not isinstance(item, dict)
            or not isinstance(item.get("agent"), str)
            or not item["agent"].strip()
        ):
            return [], "Incomplete session report"
        if item["agent"].strip().casefold() != "codex":
            continue
        state = item.get("state")
        if not isinstance(state, str) or not state.strip():
            return [], "Unknown session state"
        if state.strip().casefold() in (
            "completed",
            "idle",
            "inactive",
            "ended",
            "done",
            "closed",
            "stopped",
        ):
            continue
        fields = ("session_id", "repo", "cwd", "state")
        if any(
            item.get(k) is not None and not isinstance(item[k], str) for k in fields
        ):
            return [], "Invalid session metadata"
        turns.append({k: item.get(k) for k in fields})
    return turns, None
