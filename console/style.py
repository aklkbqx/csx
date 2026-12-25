"""Shared palette and framed layout primitives. Pure string building."""

import re
import unicodedata

from . import __version__

INK = "1;38;5;183"
DIM = "38;5;247"
LINE = "38;5;240"
GOOD = "38;5;86"
WARN = "38;5;215"
LOW = "38;5;210"
# Explicit foreground keeps the selected row readable on light themes.
FOCUS = "38;5;255;48;5;237"
ANSI = re.compile(r"\033\[[\d;]*m")


def clean(value):
    text = "".join(c for c in str(value or "") if c.isprintable())
    return re.sub(r"[^\s@]+@", "***@", text)


def cells(char):
    if unicodedata.combining(char):
        return 0
    return 2 if unicodedata.east_asian_width(char) in "WF" else 1


def fit(text, width):
    result = ""
    for c in text:
        size = cells(c)
        if size > width:
            break
        result += c
        width -= size
    return result + " " * width


def pad(text, width):
    """Pad a painted string that already fits."""
    return text + " " * max(0, width - sum(map(cells, ANSI.sub("", text))))


def painter(color):
    def paint(text, code):
        return f"\033[{code}m{text}\033[0m" if color and text else text

    return paint


def highlight(text, paint):
    """Apply the selection background beneath text that has its own colors."""
    start = paint(" ", FOCUS).split(" ")[0]
    return paint(text.replace("\033[0m", "\033[0m" + start), FOCUS)


def header(title, note, width, paint):
    left = "  ◆ CSX "
    version = __version__ + "  " if width >= 48 else " "
    used = len(left) + len(version)
    note = note[: max(0, width - used - 12)]
    room = width - used - len(note) - 2
    return (
        paint(left, INK)
        + paint(version, DIM)
        + fit(title, room)
        + "  "
        + paint(note, DIM)
    )


def box(title, lines, width, paint, note=""):
    note = f" {note} " if note else ""
    title = fit(title, min(len(title), width - len(note) - 6)).rstrip()
    rule = "─" * (width - len(note) - 5 - sum(map(cells, title)))
    edge = paint("│", LINE)
    return [
        paint("╭─ ", LINE)
        + paint(title, INK)
        + paint(" " + rule, LINE)
        + paint(note, DIM)
        + paint("╮", LINE),
        *[edge + pad(line, width - 2) + edge for line in lines],
        paint("╰" + "─" * (width - 2) + "╯", LINE),
    ]


def keys(items, width, paint):
    """Key hints. The last one always stays, as it explains how to leave."""
    items = list(items)
    while len(items) > 1 and sum(len(k) + len(v) + 4 for k, v in items) > width:
        items.pop(-2)
    return "  " + "   ".join(paint(k, INK) + " " + paint(v, DIM) for k, v in items)
