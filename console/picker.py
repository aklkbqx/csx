import os
import shutil
import sys
import termios
import tty

from . import modes, navigation, panels, sessions
from .engine import EngineError
from .terminal import keypress, menu
from .view import render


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
        print("\033[H\033[2J" + frame, end="", flush=True)
        key = keypress()
        if not key or key in ("q", "\x04"):
            return False
        if key in ("escape", "left", "\t", "?"):
            return True
        if key in ("down", "j", "up", "k"):
            offset += 1 if key in ("down", "j") else -1
        if key == "r" and page == "sessions" and not demo:
            data = sessions.get_active_codex_sessions()


def interact(load, demo, color, preset):
    search, order, pos = None, 0, 0
    accounts, status = load(False)
    rows = navigation.visible(accounts, search, order)
    pos = navigation.locate(rows, None)
    while True:
        width, height = shutil.get_terminal_size()
        suffix = {0: "", 300: "  ·  5h ↓", 10080: "  ·  7d ↓"}[order]
        frame = render(
            rows, pos, width, height, status + suffix, color, demo, search, preset
        )
        print("\033[H\033[2J" + frame, end="", flush=True)
        key = keypress()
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
        elif key in ("r", "s"):
            previous = navigation.key(rows[pos]) if rows else None
            if key == "s":
                order = {0: 300, 300: 10080, 10080: 0}[order]
            else:
                print("\033[H\033[2J  csx / Refreshing…", end="", flush=True)
                try:
                    accounts, status = load(True)
                except EngineError:
                    status = "Refresh failed · showing last snapshot"
            rows = navigation.visible(accounts, search, order)
            pos = navigation.locate(rows, previous)
            if pos is None:
                raise EngineError("Profile disappeared. Reopen the picker.")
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
                return rows[pos], mode


def choose(load, demo, color, preset=None):
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd)
        print("\033[?1049h\033[?25l  csx / Loading…", end="", flush=True)
        return interact(load, demo, color, preset)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)
        print("\033[?25h\033[?1049l", end="", flush=True)


def colors():
    return (
        sys.stdout.isatty()
        and "NO_COLOR" not in os.environ
        and os.getenv("TERM") != "dumb"
    )
