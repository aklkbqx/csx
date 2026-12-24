"""Per-switch decisions. Rendering and probing never change the saved profile."""

import shutil

from . import diagnostics, sessions
from .style import DIM, INK, box, clean, fit, header, highlight, keys, painter
from .terminal import draw
from .view import identity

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
    paint = painter(color)
    w = min(100, max(1, width - 1))
    if w < 38 or height < 11:
        return "Resize to 39 × 11 or larger."[:w]
    daemon, busy, _, _ = state
    turns = "sessions unknown" if busy is None else f"{busy} busy"
    wide = w >= 72
    body = []
    for i, key in enumerate(choices):
        title, hint = LABELS[key]
        line = (
            paint(" › " if i == pos else "   ", INK)
            + paint(key + "  ", INK)
            + fit(title, 26 if wide else w - 8)
            + (paint(fit(hint, w - 34), DIM) if wide else "")
        )
        body.append(highlight(line, paint) if i == pos else line)
    lines = [
        header("Sandbox" if demo else "Switch account", "", w, paint),
        paint(fit(f"  Daemon {clean(daemon)}  ·  {turns}", w).rstrip(), DIM),
        *box("Switch to " + identity(row), body, w, paint),
    ]
    if not wide:
        lines.append("  " + fit(LABELS[choices[pos]][1], w - 2).rstrip())
    footnote = (
        "Demo only · No changes saved" if demo else "All modes save the default account"
    )
    lines.append(paint("  " + footnote, DIM))
    lines.append(keys([("↑↓", "Move"), ("↵", "Choose"), ("←", "Back")], w, paint))
    return "\n".join(lines)


def choose(row, demo, color, read):
    draw("  ◆ CSX  Checking available modes…")
    state = probe(demo)
    choices = options(*state)
    pos = (
        choices.index("o") if state[1] and "o" in choices and "a" not in choices else 0
    )
    while True:
        width, height = shutil.get_terminal_size()
        draw(frame(row, state, choices, pos, width, height, color, demo))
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
