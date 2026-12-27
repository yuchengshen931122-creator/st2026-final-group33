"""Build report/Group33_final_report.pdf from report/report.md.

report.md is plain Markdown with two kinds of placeholders:

    {{name}}        a number or short text computed from results/ (see report/numbers.py)
    [[block:name]]  a generated table, figure or listing (see report/blocks.py)

so that no result is typed by hand. Headings are numbered here, the table of
contents is generated, and the PDF is printed twice with Microsoft Edge: the
first pass tells us on which page each section starts, the second pass writes
those page numbers into the contents.

Usage:   python report/build_report.py
         python report/build_report.py --ids IDS.json --out Group33_FinalReport.pdf

The second form builds the copy that is handed in: IDS.json maps each member's name
to a student ID, which is printed on the cover. The IDs are not kept in this repository.

Needs:   markdown, pymupdf, Microsoft Edge or Chrome
"""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

import markdown
import pymupdf

ROOT = Path(__file__).resolve().parents[1]
REP = ROOT / "report"
sys.path.insert(0, str(REP))

import blocks  # noqa: E402
import numbers_  # noqa: E402

OUT_HTML = REP / "Group33_final_report.html"
OUT_PDF = REP / "Group33_final_report.pdf"
MEMBERS = ["沈昱成", "謝宜宸", "曾彥熹"]  # the first one is the group leader


def browser() -> str:
    for cand in (
        "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
        "C:/Program Files/Microsoft/Edge/Application/msedge.exe",
        "C:/Program Files/Google/Chrome/Application/chrome.exe",
    ):
        if Path(cand).exists():
            return cand
    for name in ("microsoft-edge", "google-chrome", "chromium", "chromium-browser"):
        if shutil.which(name):
            return shutil.which(name)
    raise SystemExit("no Chromium-based browser found for printing the PDF")


def print_pdf(src: Path, dest: Path) -> None:
    dest.unlink(missing_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        # a private profile, so that a browser window that is already open cannot take the job
        subprocess.run(
            [
                browser(),
                "--headless=new",
                "--disable-gpu",
                "--no-pdf-header-footer",
                f"--user-data-dir={profile}",
                f"--print-to-pdf={dest}",
                src.resolve().as_uri(),
            ],
            capture_output=True,
            timeout=180,
        )
        # the browser can return before the file is complete: wait until its size settles
        size, deadline = -1, time.monotonic() + 60
        while time.monotonic() < deadline:
            now = dest.stat().st_size if dest.exists() else -1
            if now > 0 and now == size:
                return
            size = now
            time.sleep(1)
    raise SystemExit("printing the PDF failed")


def colour_diffs(doc: str) -> str:
    """Give + / - / @@ lines of ```diff blocks a class."""

    def repl(m: re.Match) -> str:
        out = []
        for line in m.group(1).split("\n"):
            cls = (
                "add"
                if line.startswith("+")
                else "del"
                if line.startswith("-")
                else "hd"
                if line.startswith("@@")
                else ""
            )
            out.append(f'<span class="{cls}">{line}</span>' if cls else line)
        return "<pre>" + "\n".join(out) + "</pre>"

    return re.sub(r'<pre><code class="language-diff">(.*?)</code></pre>', repl, doc, flags=re.S)


def number_headings(doc: str) -> tuple[str, list[tuple[int, str, str, str]]]:
    """Number h2-h4, give them ids; return the document and the contents entries."""
    counters = [0, 0, 0]
    appendix = 0
    toc: list[tuple[int, str, str, str]] = []

    def repl(m: re.Match) -> str:
        nonlocal appendix
        level, attrs, title = int(m.group(1)) - 2, m.group(2), m.group(3)
        classes = re.search(r'class="([^"]*)"', attrs)
        cls = classes.group(1).split() if classes else []
        if "nonum" in cls:
            num = ""
        elif "appendix" in cls and level == 0:
            appendix += 1
            counters[:] = [0, 0, 0]
            num = "Appendix " + chr(64 + appendix)
        else:
            counters[level] += 1
            for i in range(level + 1, 3):
                counters[i] = 0
            head = chr(64 + appendix) if appendix else str(counters[0])
            num = ".".join([head] + [str(c) for c in counters[1 : level + 1]])
        anchor = "sec-" + (
            re.sub(r"\W+", "-", num.lower())
            if num
            else re.sub(r"\W+", "-", html.unescape(title).lower()).strip("-")
        )
        plain = re.sub(r"<[^>]+>", "", title)
        if (level == 0 or (level == 1 and not appendix)) and "notoc" not in cls:
            toc.append((level, num, plain, anchor))
        keep = " ".join(c for c in cls if c in ("newpage",))
        span = f'<span class="num">{num}</span>' if num else ""
        return (
            f'<h{level + 2} id="{anchor}"'
            + (f' class="{keep}"' if keep else "")
            + f">{span}{title}</h{level + 2}>"
        )

    doc = re.sub(r"<h([234])([^>]*)>(.*?)</h\1>", repl, doc, flags=re.S)
    return doc, toc


def toc_html(toc: list[tuple[int, str, str, str]], pages: dict[str, int]) -> str:
    rows = []
    for level, num, title, anchor in toc:
        label = f"{num}&ensp;{title}" if num else title
        page = pages.get(anchor, "")
        rows.append(
            f'<div class="l{level + 1}"><a class="t" href="#{anchor}">{label}</a>'
            f'<span class="p">{page}</span></div>'
        )
    return '<div class="toc">' + "".join(rows) + "</div>"


def heading_pages(pdf: Path, anchors: list[str]) -> dict[str, int]:
    """Read the target page of every contents link from the first-pass PDF."""
    doc = pymupdf.open(pdf)
    links = []
    for page in doc:
        for link in page.get_links():
            if link.get("kind") in (pymupdf.LINK_GOTO, pymupdf.LINK_NAMED) and "page" in link:
                r = link["from"]
                column = 0 if r.x0 < page.rect.width / 2 else 1
                links.append((page.number, column, round(r.y0, 1), link["page"] + 1))
    links.sort()
    if len(links) != len(anchors):
        raise SystemExit(f"contents: {len(anchors)} entries but {len(links)} links in the PDF")
    return {a: target for a, (_, _, _, target) in zip(anchors, links)}


def members(ids: dict[str, str]) -> str:
    names = [f"{name} {ids[name]}" if ids else name for name in MEMBERS]
    return ", ".join([names[0] + " (leader)"] + names[1:])


def render(pages: dict[str, int], ids: dict[str, str], out_html: Path) -> list[str]:
    blocks.reset()
    md = (REP / "report.md").read_text(encoding="utf-8")
    values = numbers_.values() | {"members": members(ids)}
    missing = set(re.findall(r"\{\{([a-z0-9_.]+)\}\}", md)) - set(values)
    if missing:
        raise SystemExit(f"report.md uses unknown numbers: {sorted(missing)}")
    md = re.sub(r"\{\{([a-z0-9_.]+)\}\}", lambda m: values[m.group(1)], md)
    body = markdown.markdown(
        md, extensions=["tables", "fenced_code", "attr_list", "md_in_html", "sane_lists"]
    )
    body = re.sub(r"<p>\[\[block:([a-z0-9_]+)\]\]</p>", lambda m: blocks.render(m.group(1)), body)
    left = re.findall(r"\[\[block:[^\]]*\]\]", body)
    if left:
        raise SystemExit(f"unplaced blocks: {left}")
    if "<h1" in body:
        raise SystemExit("report.md: a line starts with # and became a heading")
    body = colour_diffs(body)
    body, toc = number_headings(body)
    body = body.replace("<p>[[contents]]</p>", toc_html(toc, pages))
    css = (REP / "style.css").read_text(encoding="utf-8")
    out_html.write_text(
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        "<title>Group33 Final Report</title>"
        f"<style>{css}</style></head><body>{body}</body></html>",
        encoding="utf-8",
        newline="\n",
    )
    return [anchor for _, _, _, anchor in toc]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids", type=Path, help="JSON file: member name -> student ID")
    ap.add_argument("--out", type=Path, default=OUT_PDF)
    args = ap.parse_args()
    if args.ids and args.out.resolve().is_relative_to(ROOT):
        raise SystemExit("--ids needs an --out outside the repository")
    ids = json.loads(args.ids.read_text(encoding="utf-8")) if args.ids else {}
    out_pdf = args.out.resolve()
    # the HTML has to stand in report/ because it refers to fig/
    out_html = REP / "submission.tmp.html" if ids else OUT_HTML
    try:
        anchors = render({}, ids, out_html)
        print_pdf(out_html, out_pdf)
        pages = heading_pages(out_pdf, anchors)
        render(pages, ids, out_html)
        print_pdf(out_html, out_pdf)
        if heading_pages(out_pdf, anchors) != pages:
            raise SystemExit("page numbers moved between the two passes")
    finally:
        if ids:
            out_html.unlink(missing_ok=True)
    print(f"wrote {out_pdf.name} ({len(pymupdf.open(out_pdf))} pages)")


if __name__ == "__main__":
    main()
