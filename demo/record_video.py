"""Record a real run of the demo and turn it into a video for the slides.

The demo is run once, with a pause of `--delay` seconds between its steps. Every piece of
output it writes is stored with the moment it arrived (demo/recording.json, in the manner
of an asciinema recording). The recording is then drawn frame by frame as a terminal and
encoded with ffmpeg (H.264, 1920x1080, no sound). Nothing is staged or edited: the video
shows what the run printed, at the time it printed it. The only additions are the typed
command line at the start, a title bar and a footer that says how the video was made.

Usage:   python demo/record_video.py [--delay 8]      # run the demo, record, render
         python demo/record_video.py --render-only    # render demo/recording.json again
Output:  demo/recording.json, demo/demo.mp4, demo/demo_poster.png
Needs:   ffmpeg on PATH, Pillow, the Consolas font (Windows)
"""

from __future__ import annotations

import argparse
import codecs
import datetime as dt
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "demo"
W, H, FPS = 1920, 1080, 15
MARGIN_X, TOP, BOTTOM = 64, 84, 70
FONT_SIZE = 27
FONT_DIR = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
BG, BAR, FG, DIM_FG = (24, 26, 30), (40, 43, 50), (220, 222, 226), (140, 144, 152)
COLOURS = {31: (241, 90, 90), 32: (70, 210, 140), 36: (80, 190, 235)}
ANSI = re.compile("\x1b\\[([0-9;]*)m")
INTRO_TYPE, INTRO_HOLD, END_HOLD = 1.6, 0.8, 5.0
POSTER_AT = 3.0  # the still shown before the video starts: step 1, a few seconds in


def record(delay: float) -> dict:
    """Run the demo and keep every chunk of its output with a time stamp."""
    cmd = [sys.executable, "-u", str(OUT / "demo.py"), "--delay", f"{delay:g}"]
    env = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONUTF8="1")
    proc = subprocess.Popen(
        cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env
    )
    decoder = codecs.getincrementaldecoder("utf-8")("replace")
    t0, events = time.monotonic(), []
    assert proc.stdout is not None
    fd = proc.stdout.fileno()
    while True:
        chunk = os.read(fd, 4096)
        if not chunk:
            break
        text = decoder.decode(chunk)
        if text:
            events.append([round(time.monotonic() - t0, 3), text])
    if proc.wait():
        raise SystemExit(f"the demo failed (exit {proc.returncode})")
    return {
        "command": f"python demo/demo.py --delay {delay:g}",
        "recorded": dt.date.today().isoformat(),
        "python": sys.version.split()[0],
        "delay": delay,
        "events": events,
    }


class Terminal:
    """Just enough of a terminal for the demo's output: text, newlines, SGR colours."""

    def __init__(self, cols: int):
        self.cols = cols
        self.lines: list[list[tuple[str, tuple]]] = [[]]
        self.style = (FG, False)

    def feed(self, text: str) -> None:
        pos = 0
        for m in ANSI.finditer(text):
            self._text(text[pos : m.start()])
            self._sgr(m.group(1))
            pos = m.end()
        self._text(text[pos:])

    def _sgr(self, params: str) -> None:
        colour, bold = self.style
        for p in [int(x) for x in params.split(";") if x] or [0]:
            if p == 0:
                colour, bold = FG, False
            elif p == 1:
                bold = True
            elif p == 2:
                colour = DIM_FG
            elif p in COLOURS:
                colour = COLOURS[p]
        self.style = (colour, bold)

    def _text(self, text: str) -> None:
        for ch in text.replace("\r\n", "\n").replace("\r", ""):
            if ch == "\n":
                self.lines.append([])
                continue
            if len(self.lines[-1]) >= self.cols:
                self.lines.append([])
            self.lines[-1].append((ch, self.style))


def render(cast: dict) -> None:
    regular = ImageFont.truetype(str(FONT_DIR / "consola.ttf"), FONT_SIZE)
    bold = ImageFont.truetype(str(FONT_DIR / "consolab.ttf"), FONT_SIZE)
    small = ImageFont.truetype(str(FONT_DIR / "consola.ttf"), 22)
    cw = regular.getlength("M")
    lh = round(FONT_SIZE * 1.32)
    cols = int((W - 2 * MARGIN_X) // cw)
    rows = (H - TOP - BOTTOM) // lh
    footer = (
        f"Recorded run of `{cast['command']}` on {cast['recorded']} (Python {cast['python']}); "
        f"the {cast['delay']:g}-second pauses between the steps leave time to explain them."
    )

    def frame(term: Terminal, cursor_on: bool, typed: str | None) -> bytes:
        img = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(img)
        d.rectangle([0, 0, W, 52], fill=BAR)
        for i, c in enumerate([(237, 106, 94), (245, 191, 79), (98, 197, 84)]):
            d.ellipse([24 + i * 30, 17, 42 + i * 30, 35], fill=c)
        d.text(
            (W // 2, 26),
            "Group33 demo: one mutant through the pipeline, then one finding",
            font=small,
            fill=DIM_FG,
            anchor="mm",
        )
        lines = [[("$", (FG, True)), (" ", (FG, False))]]
        lines[0] += [(ch, (FG, False)) for ch in (typed or "")]
        if typed is None:
            lines[0] += [(ch, (FG, False)) for ch in cast["command"]]
            lines += term.lines
        shown = lines[-rows:]
        for r, line in enumerate(shown):
            y = TOP + r * lh
            for c, (ch, (colour, is_bold)) in enumerate(line):
                if ch != " ":
                    d.text(
                        (MARGIN_X + c * cw, y), ch, font=bold if is_bold else regular, fill=colour
                    )
        if cursor_on:
            r = len(shown) - 1
            x = MARGIN_X + len(shown[-1]) * cw
            d.rectangle([x, TOP + r * lh + 4, x + cw - 2, TOP + r * lh + lh - 6], fill=FG)
        d.text((MARGIN_X, H - BOTTOM // 2), footer, font=small, fill=DIM_FG, anchor="lm")
        return img.tobytes()

    events = cast["events"]
    start = INTRO_TYPE + INTRO_HOLD
    total = start + events[-1][0] + END_HOLD
    ffmpeg = subprocess.Popen(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{W}x{H}",
            "-r",
            str(FPS),
            "-i",
            "-",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-crf",
            "18",
            "-preset",
            "medium",
            "-tune",
            "stillimage",
            "-movflags",
            "+faststart",
            str(OUT / "demo.mp4"),
        ],
        stdin=subprocess.PIPE,
    )
    assert ffmpeg.stdin is not None
    term, applied, cache, last, poster = Terminal(cols), 0, {}, b"", None
    for n in range(int(total * FPS) + 1):
        t = n / FPS
        cursor_on = int(t * 2) % 2 == 0
        if t < INTRO_TYPE:
            typed = cast["command"][: int(len(cast["command"]) * t / INTRO_TYPE)]
            key = ("intro", typed, cursor_on)
        elif t < start:
            typed, key = cast["command"], ("intro", cast["command"], cursor_on)
        else:
            typed = None
            while applied < len(events) and events[applied][0] <= t - start:
                term.feed(events[applied][1])
                applied += 1
            key = ("run", applied, cursor_on)
        if key not in cache:
            cache = {key: frame(term, cursor_on, typed)}
        last = cache[key]
        ffmpeg.stdin.write(last)
        if poster is None and t >= start + POSTER_AT:
            poster = Image.frombytes("RGB", (W, H), frame(term, False, None))
    ffmpeg.stdin.close()
    if ffmpeg.wait():
        raise SystemExit("ffmpeg failed")
    assert poster is not None
    poster.resize((1280, 720), Image.LANCZOS).save(OUT / "demo_poster.png")
    print(
        f"demo/demo.mp4: {total:.1f} s, {cols} columns x {rows} rows; poster demo/demo_poster.png"
    )


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--delay", type=float, default=8.0)
    ap.add_argument("--render-only", action="store_true")
    args = ap.parse_args()
    path = OUT / "recording.json"
    if args.render_only:
        cast = json.loads(path.read_text(encoding="utf-8"))
    else:
        cast = record(args.delay)
        path.write_text(json.dumps(cast, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"recorded {len(cast['events'])} chunks, {cast['events'][-1][0]:.1f} s")
    render(cast)


if __name__ == "__main__":
    main()
