"""Per-switch decisions. Rendering and probing never change the saved profile."""

import shutil

from . import diagnostics, sessions
from .view import DIM, FOCUS, INK, clean, fit, identity

LABELS = {
    "a": ("Apply to shared daemon", "Reload or restart if idle"),
    "o": ("Open separate CLI", "Start CLI without shared daemon"),
    "n": ("Save without restart", "A live reload may still occur"),
    "x": ("Switch + restart now", "May interrupt work · confirm next"),
    "w": ("Wait until idle", "Wait before saving · Ctrl+C stops"),
}


def options(status, busy, can_open, can_reload):
    result = []
    if status == "running" and (busy == 0 or can_reload):
        result.append("a")
    result.append("n")
    if can_open:
        result.append("o")
    if busy is not None:
        result.append("w")
    if status == "running" and busy and can_reload is False:
        result.append("x")
    return result


def probe(demo):
    if demo:
        return "running", 2, True, True
    status = sessions.get_daemon_info().get("status", "unknown")
    rows, warning = sessions.get_active_codex_sessions()
    standalone = diagnostics.supports(shutil.which("codex"), "--no-daemon")
    reloadable = status == "running" and diagnostics.supports(
        sessions.helper(), "app-server", "daemon", "reload-auth"
    )
    return status, None if warning else len(rows), standalone, reloadable


def frame(row, state, choices, pos, width, height, color, demo):
    w = min(86, max(1, width - 1))
    if w < 38 or height < 11:
        return "Resize to 39 × 11 or larger."[:w]

    def line(text, tone=""):
        value = fit("  " + text, w)
        return f"\033[{tone}m{value}\033[0m" if color and tone else value.rstrip()

    daemon, busy, _, _ = state
    turns = "sessions unknown" if busy is None else f"{busy} busy"
    bar = line("─" * (w - 4), DIM)
    heading = "CSX   ◆   PREVIEW" if demo else "CSX   ◆   SWITCH"
    lines = [
        line(heading + "   ·   " + identity(row), INK),
        line(f"Daemon {clean(daemon)} · {turns}", DIM),
        bar,
    ]
    for i, key in enumerate(choices):
        title = LABELS[key][0]
        lines.append(
            line(
                ("› " if i == pos else "  ") + f"[{key}]  {title}",
                FOCUS if i == pos else "",
            )
        )
    lines.extend(
        [
            bar,
            line(LABELS[choices[pos]][1], INK),
            line(
                "Demo only · no changes"
                if demo
                else "All modes save the default account",
                DIM,
            ),
            line("↑↓ Move   ↵ Choose   ← Back", INK),
        ]
    )
    return "\n".join(lines)


def choose(row, demo, color, read):
    print("\033[H\033[2J  Checking available modes…", end="", flush=True)
    state = probe(demo)
    choices = options(*state)
    pos = (
        choices.index("o") if state[1] and "o" in choices and "a" not in choices else 0
    )
    while True:
        width, height = shutil.get_terminal_size()
        print(
            "\033[H\033[2J"
            + frame(row, state, choices, pos, width, height, color, demo),
            end="",
            flush=True,
        )
        key = read()
        if not key or key in ("q", "\x04"):
            return "quit"
        if key in ("escape", "left", "b", "\x7f"):
            return None
        if width < 39 or height < 11:
            continue
        if key in ("up", "down", "j", "k"):
            pos = (pos + (1 if key in ("down", "j") else -1)) % len(choices)
        elif key in ("\r", "\n"):
            return choices[pos]
        elif key in choices:
            return key
