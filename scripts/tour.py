"""Record the sandbox in a pseudo-terminal and typeset it as README media.

The recording keeps the real timing of the interface. Only the shell prompt,
captions and closing card are added. Requires Pillow and FFmpeg.
"""

import os
import pty
import re
import select
import subprocess
import sys
import termios
import time
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path("media")
COLUMNS, ROWS = 104, 17
FPS = 30
# Key bytes, key label, caption, seconds to stay.
STEPS = [
    (b"", "csx", "Saved quota first, live quota moments later", 4.4),
    (b"s", "S", "Sort by the quota you have left", 2.6),
    (b"\t", "TAB", "See which projects are busy", 2.8),
    (b"\t", "TAB", "Back to your accounts", 1.2),
    (b"/", "/", "Find an account by name or plan", 0.7),
    (b"r", "/", "Find an account by name or plan", 0.18),
    (b"e", "/", "Find an account by name or plan", 0.18),
    (b"s", "/", "Find an account by name or plan", 1.8),
    (b"\r", "ENTER", "Choose how the switch happens", 2.8),
    (b"\x1b[B", "DOWN", "Save it for the next launch", 1.7),
    (b"\x1b[B", "DOWN", "Or open a separate CLI beside running work", 2.6),
    (b"\r", "ENTER", "Done. The demo never changes an account", 2.8),
]
PROMPT = "\033[1;38;5;86m❯\033[0m "
COMMAND = "./csx --demo"
CLOSING = 3.2
FRAME = re.compile(rb"\x1b\[\?2026h\x1b\[H(.*?)\x1b\[\?2026l", re.DOTALL)

BACK, WINDOW, EDGE = "#100e20", "#141621", "#3b3a52"
VIOLET, MINT, WHITE, MUTED = "#ceb2ff", "#60f2cb", "#f4f3ff", "#a7acc6"
FOCUS = "#33364f"
COLORS = {
    "183": VIOLET,
    "247": MUTED,
    "240": "#565a75",
    "86": MINT,
    "215": "#ffbf73",
    "210": "#ff8999",
}


def record():
    """Return [(seconds, page)] and [(seconds, key, caption)]."""
    master, slave = pty.openpty()
    termios.tcsetwinsize(slave, (ROWS, COLUMNS))
    env = dict(os.environ, TERM="xterm-256color", COLUMNS=str(COLUMNS), LINES=str(ROWS))
    env.pop("NO_COLOR", None)
    pages, captions, data = [], [], b""
    try:
        with subprocess.Popen(
            [sys.executable, "csx", "--demo"],
            env=env,
            stdin=slave,
            stdout=slave,
            stderr=slave,
        ) as proc:
            try:
                start = time.monotonic()
                for key, label, caption, seconds in STEPS:
                    now = time.monotonic()
                    captions.append((now - start, label, caption))
                    if key:
                        os.write(master, key)
                    while (left := now + seconds - time.monotonic()) > 0:
                        if not select.select([master], [], [], left)[0]:
                            break
                        data += os.read(master, 65536)
                        seen = time.monotonic() - start
                        end = 0
                        for match in FRAME.finditer(data):
                            page = re.sub(rb"\x1b\[[JK]|\r", b"", match[1]).decode()
                            pages.append((seen, page))
                            end = match.end()
                        data = data[end:]
                        if b"\x1b[?1049l" in data and data.endswith(b"\n"):
                            tail = data.split(b"\x1b[?1049l")[-1].decode()
                            tail = tail.replace("\r", "").rstrip()
                            pages.append((seen, f"{PROMPT}{COMMAND}\n{tail}\n{PROMPT}"))
                            data = b""
                if proc.wait(timeout=2) or "Research selected" not in pages[-1][1]:
                    raise RuntimeError("The sandbox did not finish as scripted")
            finally:
                if proc.poll() is None:
                    proc.terminate()
    finally:
        os.close(master)
        os.close(slave)
    return pages, captions, sum(step[3] for step in STEPS)


@lru_cache
def font(size, bold=False):
    return ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", size, index=int(bold))


def glyph(d, char, x, y, w, h, tone, face):
    """Draw line art by geometry so borders and meters join between cells."""
    cx, cy, thin = x + w / 2, y + h / 2, max(2, round(w / 9))
    half = thin / 2
    if char in "─━":
        half = half if char == "─" else w * 0.16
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
        d.rectangle(
            (cx - half, cy + r - 1, cx + half - 1, y + h - 1)
            if down
            else (cx - half, y, cx + half - 1, cy - r + 1),
            tone,
        )
    elif "\u2800" <= char <= "\u28ff":
        dots = [(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2), (0, 3), (1, 3)]
        for bit, (column, row) in enumerate(dots):
            if ord(char) >> bit & 1:
                px, py = cx + (column - 0.5) * w * 0.44, cy + (row - 1.5) * w * 0.44
                r = w * 0.13
                d.ellipse((px - r, py - r, px + r, py + r), tone)
    elif char != " ":
        d.text((x, cy), char, font=face, fill=tone, anchor="lm")


def paint_page(d, page, left, top, w, h):
    face = w / 0.602
    for i, line in enumerate(page.splitlines()):
        x, y = left, top + i * h
        tone, selected, bold = WHITE, False, False
        for chunk in re.split(r"(\x1b\[[\d;]*m)", line):
            if chunk.startswith("\x1b"):
                codes = chunk[2:-1].split(";")
                bold = codes[0] == "1"
                if "48" in codes:
                    selected, tone = True, WHITE
                elif codes == ["0"]:
                    selected, tone = False, WHITE
                else:
                    tone = COLORS.get(codes[-1], WHITE)
                continue
            if selected and chunk:
                d.rectangle((x, y, x + len(chunk) * w - 1, y + h - 1), FOCUS)
            for char in chunk:
                glyph(d, char, x, y, w, h, tone, font(face, bold))
                x += w


@lru_cache(maxsize=256)
def terminal(page, w, h, rows, columns=COLUMNS):
    """A window at twice the size, scaled down for smooth curves and text."""
    w, h, pad, bar = w * 2, h * 2, w * 3, h * 5 // 2
    size = (columns * w + 2 * pad, bar + rows * h + pad)
    im = Image.new("RGB", size, BACK)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((1, 1, size[0] - 2, size[1] - 2), w, WINDOW, EDGE, 3)
    for i, tone in enumerate(["#fe8689", "#ffd274", MINT]):
        x, r = pad + i * w * 1.7, w * 0.42
        d.ellipse((x, bar / 2 - r, x + 2 * r, bar / 2 + r), tone)
    label = font(w * 1.4)
    d.text((size[0] / 2, bar / 2), "csx", font=label, fill=MUTED, anchor="mm")
    end = (size[0] - pad, bar / 2)
    d.text(end, "sample accounts", font=label, fill="#8587a3", anchor="rm")
    d.line((3, bar - h // 3, size[0] - 4, bar - h // 3), "#2a2b3d", 2)
    paint_page(d, page, pad, bar, w, h)
    return im.resize((size[0] // 2, size[1] // 2), Image.Resampling.LANCZOS)


def logo(d, x, y, size):
    for i, tone in enumerate([MINT, WHITE, VIOLET]):
        left = x + i * size * 0.42
        d.polygon(
            [
                (left, y + size),
                (left + size * 0.34, y),
                (left + size * 0.62, y),
                (left + size * 0.28, y + size),
            ],
            tone,
        )
    d.text((x + size * 1.72, y + size / 2), "CSX", WHITE, font(size * 1.12, True), "lm")


@lru_cache(maxsize=256)
def scene(page, key, caption):
    im = Image.new("RGB", (1920, 1080), BACK)
    d = ImageDraw.Draw(im)
    window = terminal(page, 16, 39, ROWS)
    left = (1920 - window.width) // 2
    logo(d, left + 4, 52, 52)
    d.text((1920 - left, 78), "Codex accounts on macOS", MUTED, font(26), "rm")
    im.paste(window, (left, 142))
    y = 142 + window.height + 72
    width = 44 + font(30, True).getlength(key)
    d.rounded_rectangle((left, y - 32, left + width, y + 32), 13, MINT)
    d.text((left + width / 2, y), key, "#102025", font(30, True), "mm")
    d.text((left + width + 30, y), caption, WHITE, font(36, True), "lm")
    return im


def closing():
    im = Image.new("RGB", (1920, 1080), BACK)
    d = ImageDraw.Draw(im)
    logo(d, 712, 330, 150)
    line = "Switch Codex accounts with the arrow keys and Enter."
    d.text((960, 610), line, WHITE, font(38, True), "mm")
    d.text((960, 700), "github.com/aklkbqx/csx", MINT, font(34), "mm")
    return im


def cover(page):
    """2:1 so the same file works as a repository social preview."""
    im = Image.new("RGB", (2560, 1280), BACK)
    d = ImageDraw.Draw(im)
    window = terminal(page, 22, 53, len(page.splitlines()))
    left = (2560 - window.width) // 2
    logo(d, left + 6, 92, 92)
    d.text((2560 - left, 118), "Know your quota.", WHITE, font(44, True), "rm")
    d.text((2560 - left, 178), "Switch Codex accounts.", MUTED, font(36), "rm")
    im.paste(window, (left, 262 + (1280 - 262 - 60 - window.height) // 2))
    return im


def timeline(pages, captions, length):
    """Yield one image per video frame, reusing images that do not change."""
    typing = 1.4
    for n in range(round(typing * FPS)):
        count = min(len(COMMAND), int(n / FPS / 0.07))
        yield scene(f"{PROMPT}{COMMAND[:count]}▏", "csx", STEPS[0][2])
    page = caption = 0
    last = None
    for n in range(round(length * FPS)):
        now = n / FPS
        while page + 1 < len(pages) and pages[page + 1][0] <= now:
            page += 1
        while caption + 1 < len(captions) and captions[caption + 1][0] <= now:
            caption += 1
        last = scene(pages[page][1], *captions[caption][1:])
        yield last
    end = closing()
    for n in range(round(CLOSING * FPS)):
        yield Image.blend(last, end, (n + 1) / 10) if n < 9 else end


def stills(pages):
    def pick(*words):
        return next(p for _, p in reversed(pages) if all(w in p for w in words))

    cover(pick("Updated", "5h ↓", "Quit")).save(OUT / "cover.png", optimize=True)
    page = pick("Switch to")
    terminal(page, 20, 48, len(page.splitlines())).save(
        OUT / "switch.png", optimize=True
    )


def encoder(*arguments):
    return subprocess.Popen(
        ["ffmpeg", "-loglevel", "error", "-y", *arguments], stdin=subprocess.PIPE
    )


def main():
    OUT.mkdir(exist_ok=True)
    pages, captions, length = record()
    stills(pages)
    raw = ["-f", "rawvideo", "-pix_fmt", "rgb24"]
    palette = (
        "split[a][b];[a]palettegen=max_colors=128:stats_mode=diff[p];"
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
    previous = data = small = None
    for n, im in enumerate(timeline(pages, captions, length)):
        if im is not previous:
            data, small, previous = im.tobytes(), None, im
        video.stdin.write(data)
        if n % (FPS // 10) == 0:
            small = small or im.resize((1280, 720), Image.Resampling.LANCZOS).tobytes()
            gif.stdin.write(small)
    for process in (video, gif):
        process.stdin.close()
        if process.wait():
            raise RuntimeError("Encoding failed")


if __name__ == "__main__":
    main()
