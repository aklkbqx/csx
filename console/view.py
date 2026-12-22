"""Terminal layout. No process or registry access."""

import math
import re
import unicodedata
from datetime import datetime

INK = "1;38;5;183"
DIM = "38;5;247"
GOOD = "38;5;86"
WARN = "38;5;215"
LOW = "38;5;210"
FOCUS = "1;38;5;234;48;5;183"


def clean(value):
    text = "".join(c for c in str(value or "") if c.isprintable())
    return re.sub(r"[^\s@]+@", "***@", text)


def identity(row):
    email = str(row.get("email") or "")
    user, _, domain = email.partition("@")
    masked = user[:2] + "***@" + domain if domain else ""
    return clean(row.get("alias") or row.get("account_name")) or (
        "".join(c for c in masked if c.isprintable())
        or "Account " + str(row.get("number", "?"))
    )


def fit(text, width):
    result = ""
    for c in text:
        size = (
            0
            if unicodedata.combining(c)
            else 2
            if unicodedata.east_asian_width(c) in "WF"
            else 1
        )
        if size > width:
            break
        result += c
        width -= size
    return result + " " * width


def window(row, minutes):
    usage = row.get("usage") or {}
    for slot in ("primary", "secondary"):
        data = usage.get(slot) or {}
        if data.get("window_minutes") == minutes:
            return data
    return {}


def meter(data, length, paint):
    used = data.get("used_percent")
    if not isinstance(used, (float, int)) or not math.isfinite(used):
        return paint("·" * length + "    —", DIM)
    left = max(0, min(100, 100 - used))
    n = round(length * left / 100)
    tone = GOOD if left >= 50 else WARN if left >= 20 else LOW
    return (
        paint("━" * n, tone)
        + paint("─" * (length - n), DIM)
        + paint(f" {int(left):3}%", tone)
    )


def reset(data):
    try:
        return datetime.fromtimestamp(data["resets_at"]).strftime("%d %b %H:%M")
    except (KeyError, ValueError, TypeError, OverflowError, OSError):
        return "—"


def render(
    rows,
    selected,
    width,
    height,
    status,
    color=True,
    demo=False,
    search=None,
    preset=None,
):
    def paint(s, code):
        return f"\033[{code}m{s}\033[0m" if color and s else s

    width = min(110, max(1, width - 1))
    if width < 38 or height < 11:
        return "Resize to 39 × 11 or larger."[:width]
    if width >= 76 and height >= 16 and rows and selected is not None:
        return workspace(
            rows, selected, width, height, status, demo, search, preset, paint
        )
    bar = paint("─" * width, DIM)
    interactive = selected is not None
    size = 10 if width >= 78 else 4 if width >= 58 else 0
    plan = 12 if width >= 68 else 0
    column = size + 7
    name = width - 7 - plan - column * 2
    title = "  CSX   ◆   " + ("sandbox" if demo else "accounts")
    count = f"{len(rows)} profiles  "
    out = [
        paint(title, INK) + " " * (width - len(title) - len(count)) + count,
        paint(fit("  " + status, width).rstrip(), DIM),
        bar,
        paint(
            "       "
            + fit("ACCOUNT", name)
            + fit("PLAN", plan)
            + fit("5H LEFT" if size else "5H", column)
            + fit("7D LEFT" if size else "7D", column),
            DIM,
        ),
    ]
    capacity = max(1, height - 10)
    start = (
        max(0, min((selected or 0) - capacity // 2, len(rows) - capacity))
        if interactive
        else 0
    )
    for i, row in enumerate(
        rows[start : start + capacity] if interactive else rows, start
    ):
        focus = i == selected
        marker = paint(" ›" if focus else "  ", INK) + paint(
            "●" if row.get("active") else " ", GOOD
        )
        label = fit(identity(row), name - 1) + " "
        num = str(row.get("number", i + 1)).rjust(3)[-3:]
        out.append(
            marker
            + paint(num + " " + label, FOCUS if focus else "1")
            + paint(fit(clean(row.get("plan")), plan), DIM)
            + "  ".join(meter(window(row, m), size, paint) for m in (300, 10080))
        )
    if not rows:
        out.append(
            "  No matches." if search is not None else "  No profiles. Run csx login"
        )
    out.append(bar)
    if interactive and rows:
        out.extend(details(rows[selected], width, paint))
    if interactive:
        out.extend(footer(width, search, preset, paint))
    else:
        out.append("  ● Active    — No quota data")
    return "\n".join(out)


def details(row, width, paint):
    source = clean((row.get("usage") or {}).get("source", "none"))
    title = f"  {identity(row)}  ·  {clean(row.get('plan'))}  ·  {source}"
    times = [reset(window(row, m)) for m in (300, 10080)]
    if width < 46:
        subtitle = f"  5h {times[0]}  7d {times[1]}"
    else:
        subtitle = f"  Reset  5h {times[0]}   7d {times[1]}"
    return [
        paint(fit(title, width).rstrip(), INK),
        paint(fit(subtitle, width).rstrip(), DIM),
    ]


def footer(width, search, preset, paint):
    hint = (
        "  ↑↓ Select    ↵ Choose    → Tools    ← Exit"
        if width >= 54
        else "  ↑↓ Move  ↵ Pick  → Tools  ← Exit"
    )
    if search is not None:
        hint = "  / " + clean(search) + "▏"
    actions = "  ● Saved     › Selected"
    if preset:
        actions = (
            "  ↵ "
            + {
                "n": "Save without restart",
                "o": "Open separate CLI",
                "w": "Wait until idle",
                "f": "Allow forced restart",
            }[preset]
        )
    return [
        paint(fit(actions, width).rstrip(), DIM),
        paint(fit(hint, width).rstrip(), INK),
    ]


def workspace(rows, selected, width, height, status, demo, search, preset, paint):
    """Keep list position independent of the detail pane and available height."""
    left = width - 33
    title = "  CSX   ◆   " + ("SANDBOX" if demo else "PROFILES")
    counter = f"{selected + 1:02} / {len(rows):02}  "
    out = [
        paint(fit(title, width - len(counter)), INK) + paint(counter, DIM),
        paint(fit("  " + status, width).rstrip(), DIM),
        "",
    ]
    row = rows[selected]
    right = [
        paint("IN FOCUS", DIM),
        paint(fit(identity(row), 28).rstrip(), INK),
        paint(fit(clean(row.get("plan")).upper(), 28), DIM),
    ]
    for minutes, label in [(300, "5H"), (10080, "7D")]:
        data = window(row, minutes)
        right.extend(
            [
                "",
                label + "  " + meter(data, 16, paint),
                paint("    Resets " + reset(data), DIM),
            ]
        )
    slots = height - 8
    start = max(0, min(selected - slots // 2, len(rows) - slots))
    names = [paint(fit("  PROFILE", left - 14) + "  5H     7D   ", DIM)]
    for i, item in enumerate(rows[start : start + slots], start):
        label = (" › " if i == selected else "   ") + identity(item)
        if item.get("active"):
            label = fit(label, left - 18) + " ●  "
        line = paint(fit(label, left - 14), FOCUS if i == selected else "1")
        for minutes in (300, 10080):
            line += meter(window(item, minutes), 0, paint) + "  "
        names.append(line)
    for i in range(max(len(right), len(names))):
        a = names[i] if i < len(names) else " " * left
        b = right[i] if i < len(right) else ""
        out.append(a + paint("│  ", DIM) + b)
    out.append("")
    out.extend(footer(width, search, preset, paint))
    return "\n".join(out)
