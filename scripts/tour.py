"""Build the README media from CSX's own screens.

Every screen comes from the real drawing code with the sample accounts, so no
account or daemon is touched. Only the shell prompt and the timing are scripted.
Requires Pillow and FFmpeg. Run from the repository root.
"""

import re
import subprocess
import sys
from functools import lru_cache
from html import escape
from itertools import groupby
from pathlib import Path
from textwrap import wrap

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from console import cli, modes, sessions, view  # noqa: E402

OUT = Path("media")
COLUMNS, ROWS = 97, 16
PHONE = 39, 15  # the narrow layout, for README readers on a phone
FPS = 30
STATUS = "Daemon running  ·  2 busy  ·  Live"
PROMPT = "\033[1;38;5;183m❯\033[0m "
MINT, INK = "#62e6be", "#0b1c17"
# 256-colour code -> role
ROLES = {"183": "violet", "247": "dim", "240": "line", "86": "good", "215": "warn", "210": "low"}  # fmt: skip
DARK = dict(
    bg="#14131c", ink="#f1f0f7", dim="#a5a5ba", line="#555468", violet="#c9b0ff",
    good="#62e6be", warn="#ffb566", low="#ff8f96", sel="#33324a",
)  # fmt: skip
LIGHT = dict(
    bg="#ffffff", ink="#16151f", dim="#5d5d70", line="#b9b9c6", violet="#5a35c8",
    good="#08785a", warn="#96530a", low="#bd2f3a", sel="#ebe7f8",
)  # fmt: skip
CELL, LEAD, PAD = 10, 24, 24
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"


def story(columns=COLUMNS, rows_shown=ROWS):
    """Return [(seconds, page)]: Studio is low, so move to Research and save it."""
    rows, _ = cli.sample(True)

    def listing(pos):
        return view.render(rows, pos, columns, rows_shown, STATUS, True, False)

    state = modes.probe(True)
    choices = modes.options(*state)

    def sheet(option):
        return modes.frame(rows[2], state, choices, option, columns, rows_shown, True, False)

    beats = [(0.6, PROMPT + "▏")]
    beats += [(0.13, f"{PROMPT}{'csx'[:n]}▏") for n in (1, 2)] + [(0.35, PROMPT + "csx▏")]
    beats += [(1.7, listing(0)), (0.45, listing(1)), (1.6, listing(2))]
    beats += [(1.1, sheet(0)), (1.4, sheet(1))]
    for i, row in enumerate(rows):
        row["active"] = i == 2
    lines = f"✓ Saved profile · {view.identity(rows[2])}", f"running  ·  {sessions.MESSAGES['running']}"
    saved = "\n".join(
        f"  {part}" for line in lines for part in wrap(line, columns - 2)
    )
    done = f"{PROMPT}csx\n{saved}\n{PROMPT}"
    beats += [(0.9, done + "▏")]
    beats += [(0.11, f"{done}{'csx -s'[:n]}▏") for n in range(1, 6)] + [(0.35, done + "csx -s▏")]
    table = view.render(rows, None, columns, 999, STATUS, True, False)
    beats += [(3.6, f"{done}csx -s\n{table}")]
    for _, page in beats:
        if len(page.splitlines()) > rows_shown:
            raise RuntimeError("A screen is taller than the recording")
        if max(map(len, cells(page))) > columns:
            raise RuntimeError("A screen is wider than the recording")
    return beats


@lru_cache(maxsize=64)
def cells(page):
    """Split a page into rows of (character, role, bold, selected)."""
    out = []
    for line in page.splitlines():
        row, role, bold, selected = [], "ink", False, False
        for chunk in re.split(r"(\x1b\[[\d;]*m)", line):
            if not chunk.startswith("\x1b"):
                row += [(char, role, bold, selected) for char in chunk]
                continue
            codes = chunk[2:-1].split(";")
            bold = codes[0] == "1"
            if "48" in codes:
                selected, role = True, "ink"
            elif codes == ["0"]:
                selected, role = False, "ink"
            else:
                role = ROLES.get(codes[-1], "ink")
        out.append(row)
    return out


# SVG -----------------------------------------------------------------------


def draw_row(row, y):
    """Boxes and meters become paths so they join up in every font."""
    mid, bottom = y + LEAD / 2, y + LEAD
    marks, texts = [], []
    x = 0
    for selected, run in groupby(row, key=lambda cell: cell[3]):
        n = len(list(run))
        if selected:
            marks.append(f'<path class="sel" d="M{x} {y}h{n * CELL}v{LEAD}H{x}z"/>')
        x += n * CELL
    x = 0
    kinds = {"─": "h", "━": "H", "│": "v", "╭": "a", "╮": "b", "╰": "c", "╯": "d", "▏": "t", " ": " "}

    def key(cell):
        return kinds.get(cell[0], "x"), cell[1] if cell[0] != " " else "", cell[2] and cell[0] != " "

    for (kind, role, bold), run in groupby(row, key=key):
        run = "".join(cell[0] for cell in run)
        width, cx = len(run) * CELL, x + CELL / 2
        path = {
            "h": f"M{x} {mid}h{width}",
            "H": f"M{x} {mid}h{width}",
            "v": f"M{cx} {y}V{bottom}",
            "a": f"M{cx} {bottom}V{mid + 5}q0-5 5-5",
            "b": f"M{x} {mid}q5 0 5 5V{bottom}",
            "c": f"M{cx} {y}V{mid - 5}q0 5 5 5",
            "d": f"M{x} {mid}q5 0 5-5V{y}",
            "t": f"M{x + 1} {y + 4}V{bottom - 4}",
        }.get(kind)
        if path:
            style = role + (" m" if kind == "H" else " t" if kind == "t" else "")
            marks.append(f'<path class="s {style}" d="{path}"/>')
        elif kind == "x":
            # Pin each word to the grid whatever monospace font is installed.
            style = role + (" b" if bold else "")
            texts.append(
                f'<text class="{style}" x="{x}" y="{y + 16.5}" textLength="{width}">{escape(run)}</text>'
            )
        x += width
    return "".join(marks + texts)


def svg(beats, theme, label, still, columns=COLUMNS, rows=ROWS):
    """One group per screen, shown in turn. Reduced motion shows one still."""
    total = sum(seconds for seconds, _ in beats)
    width, height = columns * CELL + 2 * PAD, rows * LEAD + 2 * PAD
    rules, groups, start = [], [], 0.0
    for i, (seconds, page) in enumerate(beats):
        a, b = 100 * start / total, 100 * (start + seconds) / total
        start += seconds
        before = "0%{visibility:hidden}" if i else ""
        after = f"{b:.3f}%{{visibility:hidden}}" if i + 1 < len(beats) else ""
        rules.append(f"@keyframes k{i}{{{before}{a:.3f}%{{visibility:visible}}{after}}}")
        rules.append(f"#f{i}{{animation-name:k{i}}}")
        body = "".join(draw_row(row, n * LEAD) for n, row in enumerate(cells(page)))
        groups.append(f'<g id="f{i}" class="f">{body}</g>')
    tones = "".join(
        f".{role}{{fill:{tone}}}.s.{role}{{stroke:{tone}}}"
        for role, tone in theme.items()
        if role not in ("bg", "sel")
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="{escape(label)}">'
        f"<style>text{{font:16.6px {MONO};white-space:pre}}.b{{font-weight:700}}{tones}"
        f".sel{{fill:{theme['sel']}}}.s{{fill:none;stroke-width:1.2}}.m{{stroke-width:5}}.t{{stroke-width:2}}"
        f".f{{visibility:hidden;animation:{total:.2f}s step-end infinite}}{''.join(rules)}"
        f"@media(prefers-reduced-motion:reduce){{.f{{animation:none}}#f{still}{{visibility:visible}}}}</style>"
        f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="12" fill="{theme["bg"]}" stroke="{theme["line"]}"/>'
        f'<g transform="translate({PAD} {PAD})">{"".join(groups)}</g></svg>\n'
    )


# Images and video ----------------------------------------------------------


@lru_cache
def mono(size, bold=False):
    return ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", size, index=int(bold))


@lru_cache
def sans(size):
    return ImageFont.truetype("/System/Library/Fonts/HelveticaNeue.ttc", size, index=1)


def glyph(d, char, x, y, w, h, tone, bold):
    """Draw line art by geometry so borders and meters join between cells."""
    cx, cy, thin = x + w / 2, y + h / 2, max(2, round(w / 9))
    half = thin / 2
    if char in "─━":
        half = half if char == "─" else w * 0.22
        d.rectangle((x, cy - half, x + w - 1, cy + half - 1), tone)
    elif char == "│":
        d.rectangle((cx - half, y, cx + half - 1, y + h - 1), tone)
    elif char == "▏":
        d.rectangle((x, y + h * 0.16, x + w / 6, y + h * 0.84), tone)
    elif char in "╭╮╰╯":
        r, right, down = w / 2, char in "╭╰", char in "╭╮"
        left = cx - half if right else cx + half - 1 - 2 * r
        top = cy - half if down else cy + half - 1 - 2 * r
        turn = {"╭": 180, "╮": 270, "╯": 0, "╰": 90}[char]
        d.arc((left, top, left + 2 * r, top + 2 * r), turn, turn + 90, tone, thin)
        ends = (cy + r - 1, y + h - 1) if down else (y, cy - r + 1)
        d.rectangle((cx - half, ends[0], cx + half - 1, ends[1]), tone)
    elif char != " ":
        d.text((x, cy), char, font=mono(w / 0.602, bold), fill=tone, anchor="lm")


@lru_cache(maxsize=64)
def terminal(page, w, h, rows=ROWS, back=MINT):
    """The dark window, drawn at twice the size for smooth curves and text."""
    w, h = w * 2, h * 2
    pad = w * 2
    size = (COLUMNS * w + 2 * pad, rows * h + 2 * pad)
    im = Image.new("RGB", size, back)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), w * 1.4, DARK["bg"])
    for n, row in enumerate(cells(page)):
        for i, (char, role, bold, selected) in enumerate(row):
            x, y = pad + i * w, pad + n * h
            if selected:
                d.rectangle((x, y, x + w - 1, y + h - 1), DARK["sel"])
            glyph(d, char, x, y, w, h, DARK[role], bold)
    return im.resize((size[0] // 2, size[1] // 2), Image.Resampling.LANCZOS)


def logo(d, x, y, size):
    for i in range(3):
        left = x + i * size * 0.42
        points = [(0, size), (0.34 * size, 0), (0.62 * size, 0), (0.28 * size, size)]
        d.polygon([(left + px, y + py) for px, py in points], INK)
    d.text((x + size * 1.72, y + size / 2), "CSX", INK, sans(size * 1.2), "lm")


@lru_cache(maxsize=64)
def scene(page):
    im = Image.new("RGB", (1920, 1080), MINT)
    window = terminal(page, 17, 41)
    left = (1920 - window.width) // 2
    d = ImageDraw.Draw(im)
    logo(d, left, 88, 56)
    d.text((1920 - left, 116), "Switch Codex accounts before you hit the limit", INK, sans(38), "rm")  # fmt: skip
    im.paste(window, (left, 210))
    return im


def cover(page):
    """2:1 so the same file works as a social preview."""
    im = Image.new("RGB", (2560, 1280), MINT)
    window = terminal(page, 23, 54, 14)
    left = (2560 - window.width) // 2
    d = ImageDraw.Draw(im)
    d.text((left - 8, 184), "Switch Codex accounts", INK, sans(132), "lm")
    logo(d, 2560 - left - 358, 142, 84)
    im.paste(window, (left, 330))
    return im


def encoder(*arguments):
    return subprocess.Popen(
        ["ffmpeg", "-loglevel", "error", "-y", *arguments], stdin=subprocess.PIPE
    )


def main():
    OUT.mkdir(exist_ok=True)
    beats, phone = story(), story(*PHONE)
    label = (
        "Opening csx, moving from Studio with 18% of its 5-hour quota left to Research "
        "with 96%, and saving Research as the default account"
    )
    research, option = beats[6][1], beats[8][1]
    for name, theme in (("light", LIGHT), ("dark", DARK)):
        (OUT / f"tour-{name}.svg").write_text(svg(beats, theme, label, still=6))
        (OUT / f"tour-phone-{name}.svg").write_text(svg(phone, theme, label, 6, *PHONE))
    cover(research).save(OUT / "cover.png", optimize=True)
    terminal(option, 20, 48, len(option.splitlines()), DARK["bg"]).save(
        OUT / "switch.png", optimize=True
    )
    raw = ["-f", "rawvideo", "-pix_fmt", "rgb24"]
    palette = (
        "split[a][b];[a]palettegen=max_colors=96:stats_mode=diff[p];"
        "[b][p]paletteuse=dither=none:diff_mode=rectangle"
    )
    video = encoder(
        *raw, "-s", "1920x1080", "-r", str(FPS), "-i", "-",
        *["-c:v", "libx264", "-threads", "4", "-preset", "medium", "-tune", "animation", "-crf", "18"],
        *["-pix_fmt", "yuv420p", "-movflags", "+faststart"], str(OUT / "tour.mp4"),
    )  # fmt: skip
    gif = encoder(
        *raw, "-s", "1280x720", "-r", "10", "-i", "-",
        "-vf", palette, "-loop", "0", str(OUT / "tour.gif"),
    )  # fmt: skip
    ends, end = [], 0.0
    for seconds, page in beats:
        end += seconds
        ends.append((end, scene(page)))
    previous = data = small = None
    for n in range(round(end * FPS)):
        im = next((im for stop, im in ends if n / FPS < stop), ends[-1][1])
        if im is not previous:
            data, previous = im.tobytes(), im
            small = im.resize((1280, 720), Image.Resampling.LANCZOS).tobytes()
        video.stdin.write(data)
        if n % (FPS // 10) == 0:
            gif.stdin.write(small)
    for process in (video, gif):
        process.stdin.close()
        if process.wait():
            raise RuntimeError("Encoding failed")


if __name__ == "__main__":
    main()
