from collections import Counter
from pathlib import Path

from .view import DIM, GOOD, INK, WARN, clean, fit

HELP = [
    ("↑ ↓ / j k", "Move selection"),
    ("Enter", "Choose switch mode"),
    ("n", "Save without restart"),
    ("w", "Wait before switching"),
    ("o", "Switch + open separate CLI"),
    ("s", "Sort by 5h / 7d / default"),
    ("/", "Find account · Esc clears"),
    ("r", "Refresh snapshot"),
    ("Tab", "Accounts / sessions"),
    ("q", "Quit"),
]


def projects(rows):
    counts = Counter()
    for row in rows:
        name = clean(row.get("repo") or Path(row.get("cwd") or ".").name or "Other")
        state = str(row.get("state") or "").lower()
        kind = (
            0
            if state in ("working", "running")
            else 1
            if state == "waiting_approval"
            else 2
        )
        counts[name, kind] += 1
    return [
        (name, *[counts[name, i] for i in range(3)])
        for name in sorted({k[0] for k in counts})
    ]


def panel(page, data, width, height, offset, color, demo):
    def ink(text, code):
        return f"\033[{code}m{text}\033[0m" if color else text

    w = min(110, max(1, width - 1))
    if w < 38 or height < 11:
        return "Resize to 39 × 11 or larger."[:w], 0
    bar = ink("─" * w, DIM)
    title = "  CSX   ◆   " + page.upper() + ("  ·  demo" if demo else "")
    lines = [ink(title, INK), bar]
    if page == "help":
        body = [
            ink(fit("  " + key, 12), INK) + fit(label, w - 12) for key, label in HELP
        ]
    else:
        rows, warning = data
        size = w - 23
        lines.append(ink("  " + fit("PROJECT", size) + "   WORK  REVIEW OTHER", DIM))
        body = [
            "  "
            + fit(name, size)
            + ink(f"{work:7}", GOOD)
            + ink(f"{review:8}", WARN)
            + f"{other:6}"
            for name, work, review, other in projects(rows)
        ]
        if warning or not rows:
            body = [fit("  " + (warning or "All clear · No active turns"), w)]
    capacity = height - len(lines) - 3
    offset = max(0, min(offset, len(body) - capacity))
    lines.extend(body[offset : offset + capacity])
    lines.extend([bar, ink(fit("  ↑↓ Scroll   Esc Back   q Quit", w).rstrip(), INK)])
    return "\n".join(lines), offset
