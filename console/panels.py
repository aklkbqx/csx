from collections import Counter
from pathlib import Path

from .style import DIM, GOOD, INK, WARN, box, clean, fit, header, keys, painter

HELP = [
    ("↑ ↓ / j k", "Move selection"),
    ("Enter", "Choose how to switch"),
    ("n", "Save without restart"),
    ("w", "Wait before switching"),
    ("o", "Switch and open a separate CLI"),
    ("s", "Sort by 5h, 7d or saved order"),
    ("/", "Find an account · Esc clears"),
    ("r", "Refresh quota now"),
    ("→", "Open account tools"),
    ("Tab", "Show active sessions"),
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
    paint = painter(color)
    w = min(110, max(1, width - 1))
    if w < 38 or height < 11:
        return "Resize to 39 × 11 or larger."[:w], 0
    inner = w - 2
    top = []
    if page == "help":
        title = "Keyboard shortcuts"
        body = [
            paint(fit("  " + key, 13), INK) + fit(label, inner - 13)
            for key, label in HELP
        ]
    else:
        title = "Active sessions"
        rows, warning = data
        size = inner - 26
        top = [paint("  " + fit("PROJECT", size) + "   WORK  REVIEW  OTHER", DIM)]
        body = [
            "  "
            + fit(name, size)
            + paint(f"{work:7}", GOOD if work else DIM)
            + paint(f"{review:8}", WARN if review else DIM)
            + paint(f"{other:7}", DIM)
            for name, work, review, other in projects(rows)
        ]
        if warning or not rows:
            top = []
            body = [fit("  " + (warning or "All clear · No active turns"), inner)]
    capacity = height - len(top) - 4
    offset = max(0, min(offset, len(body) - capacity))
    shown = body[offset : offset + capacity]
    note = (
        f"{offset + 1}-{offset + len(shown)}/{len(body)}"
        if len(body) > capacity
        else ""
    )
    hints = [("↑↓", "Scroll"), ("esc", "Back"), ("q", "Quit")]
    if page == "sessions":
        hints.insert(1, ("r", "Refresh"))
    lines = [
        header("Sandbox" if demo else "Accounts", "", w, paint),
        *box(title, top + shown, w, paint, note),
        keys(hints, w, paint),
    ]
    return "\n".join(lines), offset
