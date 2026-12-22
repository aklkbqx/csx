"""Record the sandbox in a pseudo-terminal and typeset its ANSI output for video."""

import os
import pty
import re
import select
import subprocess
import sys
import termios
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path("media")
FRAMES = [
    (b"", "CSX", "Compare remaining quota", 3),
    (b"\x1b[B", "DOWN", "Browse profiles", 1.4),
    (b"\x1b[B", "DOWN", "Check both reset times", 2.6),
    (b"\t", "TAB", "See work in progress", 2.8),
    (b"\t", "TAB", "Return to Research", 1.6),
    (b"\r", "ENTER", "Choose how to switch", 2.8),
    (b"\x1b[B", "DOWN", "Save without restarting", 2),
    (b"\x1b[B", "DOWN", "Open a separate CLI", 2.7),
    (b"\r", "ENTER", "Preview complete", 2.5),
]
VIOLET = "#ceb2ff"
MINT = "#60f2cb"
WHITE = "#f4f3ff"
COLORS = {
    "183": VIOLET,
    "247": "#a7acc6",
    "86": MINT,
    "215": "#ffbf73",
    "210": "#ff8999",
}


def capture():
    master, slave = pty.openpty()
    termios.tcsetwinsize(slave, (21, 87))
    env = dict(os.environ, TERM="xterm-256color", COLUMNS="87", LINES="21")
    env.pop("NO_COLOR", None)
    frames = []
    try:
        with subprocess.Popen(
            [sys.executable, "csx", "--demo"],
            env=env,
            stdin=slave,
            stdout=slave,
            stderr=slave,
        ) as proc:
            try:
                for key, *_ in FRAMES:
                    if key:
                        os.write(master, key)
                    data = b""
                    while select.select([master], [], [], 0.18 if data else 3)[0]:
                        data += os.read(master, 65536)
                    if not data:
                        raise RuntimeError("No frame from sandbox")
                    page = re.split(rb"\x1b(?:\[2J|\[\?1049l)", data)[-1]
                    frames.append(page.decode().replace("\r", "").strip("\n"))
                assert proc.wait(timeout=2) == 0 and "Research selected" in frames[-1]
            finally:
                if proc.poll() is None:
                    proc.terminate()
    finally:
        os.close(master)
        os.close(slave)
    return frames


@lru_cache
def font(size, bold=False):
    return ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", size, index=int(bold))


def paint_page(d, page):
    for i, line in enumerate(page.splitlines()):
        y = 207 + i * 32
        x = 94
        tone = WHITE
        selected = bold = False
        for chunk in re.split(r"(\x1b\[[\d;]*m)", line):
            if chunk.startswith("\x1b"):
                codes = chunk[2:-1].split(";")
                selected = "48" in codes
                bold = codes[0] == "1"
                tone = "#171425" if selected else COLORS.get(codes[-1], WHITE)
                continue
            if selected:
                d.rounded_rectangle(
                    (x - 3, y - 3, x + len(chunk) * 14, y + 26), 5, VIOLET
                )
            for c in chunk:
                d.text((x, y), c, font=font(23, bold), fill=tone)
                x += 14


def compose(page, key, caption):
    im = Image.new("RGB", (1440, 900), "#100e20")
    d = ImageDraw.Draw(im)
    for i in range(36):
        d.ellipse(
            (865 + i * 13, -500 + i * 6, 1820 + i * 13, 418 + i * 6),
            outline=(60 + i * 2, 43 + i, 105 + i * 3),
            width=2,
        )
        d.ellipse(
            (-810 + i * 13, 604 + i * 6, 370 + i * 13, 1440 + i * 6),
            outline=(23, 58 + i * 2, 70 + i * 2),
            width=2,
        )
    for i in range(3):
        x = 70 + i * 19
        d.polygon(
            [(x, 87), (x + 16, 41), (x + 28, 41), (x + 12, 87)],
            [MINT, WHITE, VIOLET][i],
        )
    d.text((159, 29), "CSX", font=font(54, True), fill=WHITE)
    d.text((307, 55), "PROFILE SWITCHER   /   macOS", font=font(19), fill=VIOLET)
    d.rounded_rectangle((64, 126, 1376, 752), 24, "#141621", "#48455e", 2)
    for i, c in enumerate(["#fe8689", "#ffd274", MINT]):
        d.ellipse((99 + i * 27, 154, 113 + i * 27, 168), fill=c)
    d.text((1138, 148), "SANDBOX   DEMO", font=font(19), fill="#9999b6")
    d.line((65, 188, 1375, 188), "#34364b")
    paint_page(d, page)
    d.rounded_rectangle((66, 787, 207, 850), 13, MINT)
    d.text((136, 818), key, font=font(26, True), fill="#102025", anchor="mm")
    d.text((237, 817), caption, font=font(33, True), fill=WHITE, anchor="lm")
    return im


def main():
    OUT.mkdir(exist_ok=True)
    pages = capture()
    fps = 24
    total = sum(round(fps * f[3]) for f in FRAMES)
    index = 0
    command = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1440x900",
        "-r",
        str(fps),
        "-i",
        "-",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-preset",
        "veryfast",
        "-tune",
        "zerolatency",
        "-crf",
        "16",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(OUT / "tour.mp4"),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as video:
        previous = None
        for page, (_, key, title, seconds) in zip(pages, FRAMES, strict=True):
            im = compose(page, key, title)
            if previous is None:
                im.save(OUT / "cover.png")
            for k in range(round(fps * seconds)):
                frame = (
                    Image.blend(previous, im, (k + 1) / 5)
                    if previous and k < 5
                    else im.copy()
                )
                index += 1
                draw = ImageDraw.Draw(frame)
                draw.line((69, 880, 1372, 880), "#302c45", 4)
                draw.line((69, 880, 69 + 1303 * index / total, 880), MINT, 4)
                video.stdin.write(frame.tobytes())
            previous = im
        video.stdin.close()
        if video.wait():
            raise RuntimeError("Encoding failed")


if __name__ == "__main__":
    main()
