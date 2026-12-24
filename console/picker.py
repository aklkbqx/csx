import os
import shutil
import subprocess
import sys
import termios
import threading
import time
import tty

from . import modes, navigation, panels, sessions
from .engine import EngineError
from .terminal import draw, keypress, menu
from .view import render

SPINNER = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"


class Refresh(threading.Thread):
    """Fetch live quota while the cached list stays usable."""

    def __init__(self, load):
        super().__init__(daemon=True)
        self.load, self.result = load, None
        self.start()

    def run(self):
        try:
            self.result = self.load(True)
        except (EngineError, OSError, subprocess.SubprocessError, ValueError, KeyError):
            self.result = None


def panel_loop(page, demo, color):
    offset = 0
    if demo:
        data = (
            [
                {"repo": "studio", "state": "working"},
                {"repo": "research", "state": "waiting_approval"},
            ],
            None,
        )
    elif page == "sessions":
        data = sessions.get_active_codex_sessions()
    else:
        data = None
    while True:
        frame, offset = panels.panel(
            page, data, *shutil.get_terminal_size(), offset, color, demo
        )
        draw(frame)
        key = keypress()
        if not key or key in ("q", "\x04"):
            return False
        if key in ("escape", "left", "\t", "?"):
            return True
        if key in ("down", "j", "up", "k"):
            offset += 1 if key in ("down", "j") else -1
        if key == "r" and page == "sessions" and not demo:
            data = sessions.get_active_codex_sessions()


def relocate(accounts, search, order, previous):
    """Follow the same account after its quota or position changes."""
    rows = navigation.visible(accounts, search, order)
    pos = navigation.locate(rows, previous)
    if pos is None and search is not None:
        search = None
        rows = navigation.visible(accounts, search, order)
        pos = navigation.locate(rows, previous)
    if pos is None:
        raise EngineError("Profile disappeared. Reopen the picker.")
    return rows, pos, search


def interact(load, demo, color, preset, live):
    search, order = None, 0
    accounts, status = load(False)
    rows = navigation.visible(accounts, search, order)
    pos = navigation.locate(rows, None)
    note = "" if demo else "Cached quota"
    job = Refresh(load) if live else None
    while True:
        if job and not job.is_alive():
            if job.result:
                previous = navigation.key(rows[pos]) if rows else None
                accounts, status = job.result
                rows, pos, search = relocate(accounts, search, order, previous)
                note = time.strftime("Updated %H:%M")
            else:
                note = "Refresh failed · cached"
            job = None
        if job:
            note = SPINNER[int(time.monotonic() * 10) % len(SPINNER)] + " Updating"
        width, height = shutil.get_terminal_size()
        suffix = {0: "", 300: "  ·  5h ↓", 10080: "  ·  7d ↓"}[order]
        draw(
            render(
                rows,
                pos,
                width,
                height,
                status + suffix,
                color,
                demo,
                search,
                preset,
                note,
            )
        )
        key = keypress(tick=job is not None)
        if key in ("tick", "resize"):
            continue
        if key == "right" and search is None:
            key = menu(
                "Account tools",
                [
                    ("r", "Refresh quota"),
                    ("s", "Change quota order"),
                    ("\t", "View active sessions"),
                    ("?", "Keyboard shortcuts"),
                    ("q", "Quit"),
                ],
                embedded=True,
            )
            if key is None:
                continue
        if not key or key == "\x04":
            return None
        if search is not None and key not in ("up", "down", "\r", "\n"):
            if key in ("escape", "left"):
                search = None
            elif key in ("\x7f", "\b"):
                search = search[:-1]
            elif len(key) == 1 and key.isprintable():
                search += key
            rows = navigation.visible(accounts, search, order)
            pos = 0
        elif key in ("q", "escape", "left"):
            return None
        elif key in ("?", "\t"):
            if not panel_loop("help" if key == "?" else "sessions", demo, color):
                return None
        elif key == "/":
            search, pos = "", 0
        elif key == "r" and live:
            job = job or Refresh(load)
        elif key in ("r", "s"):
            previous = navigation.key(rows[pos]) if rows else None
            if key == "s":
                order = {0: 300, 300: 10080, 10080: 0}[order]
            else:
                accounts, status = load(True)
            rows, pos, search = relocate(accounts, search, order, previous)
        elif key in ("up", "down", "j", "k") and rows:
            pos = (pos + (1 if key in ("down", "j") else -1)) % len(rows)
        elif (
            key in ("\r", "\n", "o", "n", "w") and rows and width >= 39 and height >= 11
        ):
            if preset and key not in ("\r", "\n"):
                continue
            mode = preset or (
                key
                if key in ("o", "n", "w")
                else modes.choose(rows[pos], demo, color, keypress)
            )
            if mode == "quit":
                return None
            if mode:
                if job:
                    # Both the refresh and the switch write the registry.
                    draw("  ◆ CSX  Finishing quota update…")
                    job.join()
                return rows[pos], mode


def choose(load, demo, color, preset=None, live=False):
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd)
        print("\033[?1049h\033[?25l", end="")
        draw("  ◆ CSX  Loading…")
        return interact(load, demo, color, preset, live)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)
        print("\033[?25h\033[?1049l", end="", flush=True)


def colors():
    return (
        sys.stdout.isatty()
        and "NO_COLOR" not in os.environ
        and os.getenv("TERM") != "dumb"
    )
