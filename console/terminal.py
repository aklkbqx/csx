"""Arrow navigation shared by the picker and one-off prompts."""

import os
import select
import shutil
import sys
import termios
import tty

from .style import INK, box, fit, header, highlight, keys, painter


def draw(frame):
    """Repaint in place. Clearing the whole screen first would flicker."""
    body = frame.replace("\n", "\033[K\n")
    print(f"\033[?2026h\033[H{body}\033[K\033[J\033[?2026l", end="", flush=True)


def keypress(tick=False):
    """Read one key, or report "resize", or "tick" while work is in progress."""
    size = shutil.get_terminal_size()
    while not select.select([sys.stdin], [], [], 0.1 if tick else 0.25)[0]:
        if tick:
            return "tick"
        if shutil.get_terminal_size() != size:
            return "resize"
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
    paint = painter("NO_COLOR" not in os.environ and os.getenv("TERM") != "dumb")
    while True:
        width, height = shutil.get_terminal_size()
        width = min(84, width - 1)
        small = width < 32 or height < len(items) + 5
        if small:
            lines = ["Enlarge terminal · Esc back"[: max(1, width)]]
        else:
            lines = [header(title, "", width, paint)]
            lines.extend(
                fit("  " + note, width).rstrip()
                for note in notes[: max(0, height - len(items) - 5)]
            )
            body = []
            for i, (_, name) in enumerate(items):
                marker = paint(" › " if i == pos else "   ", INK)
                line = marker + fit(name, width - 5)
                body.append(highlight(line, paint) if i == pos else line)
            lines.extend(box("Choose", body, width, paint))
            lines.append(
                keys([("↑↓", "Move"), ("↵", "Choose"), ("←", "Back")], width, paint)
            )
        draw("\n".join(lines))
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
