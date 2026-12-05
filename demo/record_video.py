"""Record a real run of the demo and turn it into a video for the slides.

The demo is run once, with a pause of `--delay` seconds between its steps. Every piece of
output it writes is stored with the moment it arrived (demo/recording.json, in the manner
of an asciinema recording). The recording is then drawn frame by frame as a terminal and
encoded with ffmpeg (H.264, 1920x1080, no sound). Nothing is staged or edited: the video
shows what the run printed, at the time it printed it. The only additions are the typed
command line at the start, a title bar, subtitles that explain each step (in Traditional
Chinese; each appears when its step's output does) and a footer that says how the video
was made. The subtitles are also written to demo/demo.zh-TW.srt.

Usage:   python demo/record_video.py [--delay 8]      # run the demo, record, render
         python demo/record_video.py --render-only    # render demo/recording.json again
Output:  demo/recording.json, demo/demo.mp4, demo/demo_poster.png, demo/demo.zh-TW.srt
Needs:   ffmpeg on PATH, Pillow, the Consolas and Microsoft JhengHei fonts (Windows)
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
MARGIN_X, TOP, BOTTOM = 64, 84, 220
FONT_SIZE = 27
FONT_DIR = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
BG, BAR, FG, DIM_FG = (24, 26, 30), (40, 43, 50), (220, 222, 226), (140, 144, 152)
COLOURS = {31: (241, 90, 90), 32: (70, 210, 140), 36: (80, 190, 235)}
ANSI = re.compile("\x1b\\[([0-9;]*)m")
INTRO_TYPE, INTRO_HOLD, END_HOLD = 1.6, 0.8, 8.0
CAPTION_SIZE, CAPTION_LINE = 34, 48
# Subtitles. Each one starts when its trigger text has appeared in the output (searched in
# order, after the previous trigger) and stays until the next one starts.
CAPTIONS = [
    (None, "實際執行 demo：一個存活的 mutant 走完整個流程，最後重現一個 finding"),
    ("[1] ", "第 1 步｜mutmut 只改了一行：把 hostname() 的參數 rfc_1034 預設值從 False 改成 True"),
    ("[2] ", "第 2 步｜用上游專案自己的 1,574 個測試，跑這個改壞的版本……"),
    (
        "SURVIVES",
        "第 2 步｜1,574 個測試全部通過：mutant 存活，代表沒有任何測試在檢查這個預設值",
    ),
    (
        "[3] ",
        "第 3 步｜模型拿到原始碼、這個 diff 和現有測試，寫出一個測試：\n"
        "預設情況下，結尾有點的主機名稱必須被拒絕（播放的是存下來的回答，沒有連線呼叫模型）",
    ),
    ("[4] ", "第 4 步｜過濾器：這個測試必須在原始程式上通過、在 mutant 上失敗"),
    ("KILLED", "第 4 步｜原始程式 1 passed、mutant 1 failed：這個 mutant 被殺掉了"),
    (
        "[5] ",
        "第 5 步｜規格路線找到的 F-09：private=False 時，IPv4 的 127.0.0.1 被擋下，\n"
        "IPv6 的 ::1、IPv4-mapped loopback 和 fd00:: 卻全部通過。\n"
        "這是決策表找到的，沒有任何 mutant 能指出來",
    ),
]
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
    caption_font = ImageFont.truetype(str(FONT_DIR / "msjhbd.ttc"), CAPTION_SIZE)
    footer = (
        f"Recorded run of `{cast['command']}` on {cast['recorded']} (Python {cast['python']}); "
        f"the {cast['delay']:g}-second pauses between the steps leave time to explain them."
    )

    def wrap(text: str, width: float) -> list[str]:
        """Keep the line breaks given; break a line that is too wide between words."""
        lines = []
        for given in text.split("\n"):
            line = ""
            # an ASCII word stays whole; a CJK character or punctuation mark is its own token
            for token in re.findall(r"[\x21-\x7e]+|\s+|.", given):
                if line and caption_font.getlength(line + token) > width:
                    lines.append(line.rstrip())
                    line = token.lstrip()
                else:
                    line += token
            lines.append(line)
        return lines

    def frame(term: Terminal, cursor_on: bool, typed: str | None, caption: str) -> bytes:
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
        cap = wrap(caption, W - 2 * MARGIN_X - 48)
        box_h = len(cap) * CAPTION_LINE + 28
        box_top = H - 52 - box_h
        d.rounded_rectangle(
            [MARGIN_X - 8, box_top, W - MARGIN_X + 8, box_top + box_h], radius=10, fill=(8, 9, 11)
        )
        for i, line in enumerate(cap):
            d.text(
                (W // 2, box_top + 14 + i * CAPTION_LINE + CAPTION_LINE // 2),
                line,
                font=caption_font,
                fill=(255, 255, 255),
                anchor="mm",
            )
        d.text((MARGIN_X, H - 24), footer, font=small, fill=DIM_FG, anchor="lm")
        return img.tobytes()

    events = cast["events"]
    start = INTRO_TYPE + INTRO_HOLD
    total = start + events[-1][0] + END_HOLD
    # when each subtitle starts, in video time
    cap_times, seen, pos = [0.0], "", 0
    for t_ev, chunk in events:
        seen += chunk
        while len(cap_times) < len(CAPTIONS):
            hit = seen.find(CAPTIONS[len(cap_times)][0], pos)
            if hit < 0:
                break
            pos = hit + len(CAPTIONS[len(cap_times)][0])
            cap_times.append(start + t_ev)
    if len(cap_times) != len(CAPTIONS):
        raise SystemExit(f"subtitle {len(cap_times)} never triggered")

    def caption_at(t: float) -> int:
        return max(i for i, c in enumerate(cap_times) if c <= t)

    srt = []
    for i, (_, text) in enumerate(CAPTIONS):
        end = cap_times[i + 1] if i + 1 < len(CAPTIONS) else total

        def ts(x: float) -> str:
            ms = int(round(x * 1000))
            return (
                f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
            )

        srt += [str(i + 1), f"{ts(cap_times[i])} --> {ts(end)}", text, ""]
    (OUT / "demo.zh-TW.srt").write_text("\n".join(srt), encoding="utf-8")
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
        ci = caption_at(t)
        if t < INTRO_TYPE:
            typed = cast["command"][: int(len(cast["command"]) * t / INTRO_TYPE)]
            key = ("intro", typed, cursor_on, ci)
        elif t < start:
            typed, key = cast["command"], ("intro", cast["command"], cursor_on, ci)
        else:
            typed = None
            while applied < len(events) and events[applied][0] <= t - start:
                term.feed(events[applied][1])
                applied += 1
            key = ("run", applied, cursor_on, ci)
        if key not in cache:
            cache = {key: frame(term, cursor_on, typed, CAPTIONS[ci][1])}
        last = cache[key]
        ffmpeg.stdin.write(last)
        if poster is None and t >= start + POSTER_AT:
            poster = Image.frombytes("RGB", (W, H), frame(term, False, None, CAPTIONS[ci][1]))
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
