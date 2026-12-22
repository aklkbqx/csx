"""Arrow navigation shared by the picker and one-off prompts."""

import os
import select
import shutil
import sys
import termios
import tty

from .view import FOCUS, INK, fit


def keypress():
    char = os.read(sys.stdin.fileno(), 1).decode("latin1")
    if char == "\x1b":
        seq = ""
        while len(seq) < 2 and select.select([sys.stdin], [], [], 0.06)[0]:
            seq += os.read(sys.stdin.fileno(), 1).decode("latin1")
        return {"[A": "up", "[B": "down", "[C": "right", "[D": "left"}.get(
            seq, "escape"
        )
    if ord(char or " ") >= 128:
        import codecs

        decoder = codecs.getincrementaldecoder("utf-8")("replace")
        char = decoder.decode(char.encode("latin1"))
        while not char:
            chunk = os.read(sys.stdin.fileno(), 1)
            char = decoder.decode(chunk, final=not chunk)
    return char


def select_item(title, items, notes=()):
    pos = 0
    color = "NO_COLOR" not in os.environ and os.getenv("TERM") != "dumb"
    while True:
        width, height = shutil.get_terminal_size()
        width = min(84, width - 1)

        def line(text, tone="", width=width):
            label = fit("  " + text, width).rstrip()
            return f"\033[{tone}m{label}\033[0m" if color and tone else label

        small = width < 32 or height < len(items) + 5
        if small:
            lines = ["Enlarge terminal · Esc back"[: max(1, width)]]
        else:
            lines = [line(title, INK)]
            lines.extend(
                line(note) for note in notes[: max(0, height - len(items) - 5)]
            )
            lines.append("")
            lines.extend(
                line(("› " if i == pos else "  ") + name, FOCUS if i == pos else "")
                for i, (_, name) in enumerate(items)
            )
            lines.extend(["", line("↑↓ Move   ↵ Choose   ← Back", INK)])
        print("\033[H\033[2J" + "\n".join(lines), end="", flush=True)
        key = keypress()
        if not key or key in ("escape", "left", "q", "\x04"):
            return None
        if small:
            continue
        if key in ("up", "down", "j", "k"):
            pos = (pos + (1 if key in ("down", "j") else -1)) % len(items)
        elif key in ("\r", "\n"):
            return items[pos][0]


def menu(title, items, notes=(), embedded=False):
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        return None
    if embedded:
        return select_item(title, items, notes)
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd)
        print("\033[?1049h\033[?25l", end="")
        return select_item(title, items, notes)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)
        print("\033[?25h\033[?1049l", end="", flush=True)
