"""Account list layout. No process or registry access."""

import math
import time
from datetime import datetime

from .style import (
    ANSI,
    DIM,
    GOOD,
    INK,
    LINE,
    LOW,
    WARN,
    box,
    clean,
    fit,
    header,
    highlight,
    keys,
    pad,
    painter,
)

PRESETS = {
    "n": "Save without restart",
    "o": "Open separate CLI",
    "w": "Wait until idle",
    "f": "Allow forced restart",
}
LIMITS = ((300, "5-hour"), (10080, "Weekly"))
SIDE = 35
CREDITS = ("by aklkbqx · uses codex-auth", "by aklkbqx")


def identity(row):
    email = str(row.get("email") or "")
    user, _, domain = email.partition("@")
    masked = user[:2] + "***@" + domain if domain else ""
    return clean(row.get("alias") or row.get("account_name")) or (
        "".join(c for c in masked if c.isprintable())
        or "Account " + str(row.get("number", "?"))
    )


def window(row, minutes):
    usage = row.get("usage") or {}
    for slot in ("primary", "secondary"):
        data = usage.get(slot) or {}
        if data.get("window_minutes") == minutes:
            return data
    return {}


def remaining(data):
    used = data.get("used_percent")
    if not isinstance(used, (float, int)) or not math.isfinite(used):
        return None, DIM
    left = max(0, min(100, 100 - used))
    return left, GOOD if left >= 50 else WARN if left >= 20 else LOW


def bar(data, length, paint):
    left, tone = remaining(data)
    if left is None:
        return paint("·" * length, LINE)
    n = round(length * left / 100)
    return paint("━" * n, tone) + paint("─" * (length - n), LINE)


def meter(data, length, paint):
    left, tone = remaining(data)
    label = "    —" if left is None else f" {int(left):3}%"
    return bar(data, length, paint) + paint(label, tone)


def reset(data, now=None):
    now = time.time() if now is None else now
    try:
        seconds = data["resets_at"] - now
        moment = datetime.fromtimestamp(data["resets_at"])
    except (KeyError, ValueError, TypeError, OverflowError, OSError):
        return "—"
    if seconds <= 0:
        return moment.strftime("passed %d %b %H:%M")
    minutes = math.ceil(seconds / 60)
    days, hours, minutes = minutes // 1440, minutes // 60 % 24, minutes % 60
    if days:
        return f"{days}d {hours}h · " + moment.strftime("%d %b %H:%M")
    return (f"{hours}h " if hours else "") + f"{minutes}m · " + moment.strftime("%H:%M")


def table(rows, selected, width, capacity, paint):
    size = 8 if width >= 64 else 4 if width >= 52 else 0
    plan = 10 if width >= 48 else 0
    column = size + 5
    name = width - 8 - plan - 2 * (column + 2)
    out = [
        paint(
            " " * 8
            + fit("ACCOUNT", name)
            + fit("PLAN", plan)
            + "5H".rjust(column)
            + "  "
            + "7D".rjust(column)
            + "  ",
            DIM,
        )
    ]
    start = 0
    if selected is not None:
        start = max(0, min(selected - capacity // 2, len(rows) - capacity))
    for i, row in enumerate(rows[start : start + capacity], start):
        focus = i == selected
        line = (
            paint(" ›" if focus else "  ", INK)
            + paint(str(row.get("number", i + 1)).rjust(3)[-3:] + " ", DIM)
            + paint("● " if row.get("active") else "  ", GOOD)
            + paint(fit(identity(row), name - 1) + " ", "1")
            + paint(fit(clean(row.get("plan")), plan), DIM)
            + "".join(meter(window(row, m), size, paint) + "  " for m, _ in LIMITS)
        )
        out.append(highlight(line, paint) if focus else line)
    return out


def details(row, paint):
    """Side pane for the highlighted account."""
    length = SIDE - 4
    out = [
        " "
        + paint(clean(row.get("plan")).upper() or "UNKNOWN PLAN", DIM)
        + (paint("   ● Default", GOOD) if row.get("active") else "")
    ]
    for minutes, label in LIMITS:
        data = window(row, minutes)
        left, tone = remaining(data)
        value = "No data" if left is None else f"{int(left)}% left"
        out.extend(
            [
                "",
                " " + fit(label, length - len(value)) + paint(value, tone),
                " " + bar(data, length, paint),
                paint(fit(" Resets " + reset(data), SIDE - 2), DIM),
            ]
        )
    return out


def brief(row, width, paint):
    """Reset times when there is no room for the side pane."""
    lines = [
        f"  {label}".ljust(10) + "resets " + reset(window(row, minutes))
        for minutes, label in LIMITS
    ]
    return [paint(fit(line, width).rstrip(), DIM) for line in lines]


def credit(line, width, paint):
    """Right-align the longest credit that fits after the key hints."""
    room = width - len(ANSI.sub("", line)) - 3
    text = next((c for c in CREDITS if len(c) <= room), "")
    return pad(line, width - len(text)) + paint(text, DIM) if text else line


def footer(width, search, preset, paint):
    out = []
    if search is not None:
        out.append(paint(fit("  / " + clean(search) + "▏", width).rstrip(), INK))
        hints = [("↑↓", "Move"), ("↵", "Switch"), ("esc", "Clear")]
    else:
        if preset:
            out.append(paint(fit("  ↵ " + PRESETS[preset], width).rstrip(), WARN))
        hints = [
            ("↑↓", "Move"),
            ("↵", "Switch"),
            ("→", "Tools"),
            ("/", "Find"),
            ("r", "Refresh"),
            ("q", "Quit"),
        ]
    return [*out, credit(keys(hints, width, paint), width, paint)]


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
    note="",
):
    paint = painter(color)
    width = min(110, max(1, width - 1))
    if width < 38 or height < 11:
        return "Resize to 39 × 11 or larger."[:width]
    interactive = selected is not None
    out = [
        header("Sandbox" if demo else "Accounts", note, width, paint),
        paint(fit("  " + status, width).rstrip(), DIM),
    ]
    count = f"{len(rows)} profiles"
    if interactive and rows:
        count = f"{selected + 1}/{len(rows)}"
    wide = interactive and rows and width >= 76 and height >= 16
    left = width - SIDE - 1 if wide else width
    # Header, borders and column titles, then reset times and key hints.
    capacity = height - (7 if wide else 9) if interactive else len(rows)
    body = table(rows, selected, left - 2, capacity, paint)
    if not rows:
        body.append(
            "  No matches" if search is not None else "  No profiles. Run csx login"
        )
    if wide:
        side = details(rows[selected], paint)
        size = max(len(body), len(side))
        body += [""] * (size - len(body))
        side += [""] * (size - len(side))
        out.extend(
            a + " " + b
            for a, b in zip(
                box("Profiles", body, left, paint, count),
                box(identity(rows[selected]), side, SIDE, paint),
                strict=True,
            )
        )
    else:
        out.extend(box("Profiles", body, width, paint, count))
        if interactive and rows:
            out.extend(brief(rows[selected], width, paint))
    if interactive:
        out.extend(footer(width, search, preset, paint))
    else:
        out.append(paint("  ● Default   — No quota data", DIM))
    return "\n".join(out)
