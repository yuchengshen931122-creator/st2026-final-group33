"""Run the four url bracket mutants on real CPython releases.

Four survivors in `url` (109.0, 109.3, 125.0, 125.3) strip the brackets of an
IPv6 host. Whether a malformed bracketed host ever reaches them depends on the
`urlsplit` of the interpreter: CPython 3.11.4 and 3.12.0 began to check the text
between the brackets, and 3.11.12, 3.12.9 and 3.13.2 check the whole netloc.
This script applies each mutant to a copy of the library and evaluates a set of
inputs on each interpreter, with and without the mutant.

Interpreters are found with `uv python find` (install them with
`uv python install 3.11.3 3.11.4 ...`).

Usage:   python -m pipeline.versions [--pythons 3.11.3 3.12.8 ...]
Output:  results/url_bracket_versions.json
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import subprocess

from .config import RESULTS, TARGET, WORK, module_file
from .mutants import get_mutant

MUTANTS = ["url:109.0", "url:109.3", "url:125.0", "url:125.3"]
PYTHONS = ["3.11.3", "3.11.4", "3.11.15", "3.12.8", "3.12.9", "3.13.1", "3.13.2", "3.14.6"]
INPUTS = [
    "http://[X::1]/",
    "http://[::1]]/",
    "http://[[::1]/",
    "http://u@[X::1]/",
    "http://u@[::1]]/",
    "http://[::1]@[X::1]/",
    "http://u@[[::1]/",
    "http://[::1]/",
    "http://u@[::1]/",
    "http://[::1]:80/",
]
CODE = """
import json, sys
sys.path.insert(0, sys.argv[1])
from validators import url
out = []
for v in json.loads(sys.argv[2]):
    try:
        out.append(bool(url(v)))
    except Exception as e:
        out.append(type(e).__name__)
print(json.dumps(out))
"""


def interpreter(version: str) -> str:
    found = subprocess.run(
        ["uv", "python", "find", "--python-preference", "only-managed", version],
        capture_output=True,
        text=True,
    )
    if found.returncode:
        raise SystemExit(f"Python {version} not found; run `uv python install {version}`")
    exe = found.stdout.strip()
    real = subprocess.run(
        [exe, "-c", "import sys; print(sys.version.split()[0])"], capture_output=True, text=True
    ).stdout.strip()
    if real != version:
        raise SystemExit(f"asked for Python {version}, found {real} at {exe}")
    return exe


def library(dest: Path, source: str | None) -> Path:
    shutil.rmtree(dest, ignore_errors=True)
    shutil.copytree(TARGET / "src", dest / "src")
    if source is not None:
        (dest / module_file("url")).write_text(source, encoding="utf-8")
    return dest / "src"


def evaluate(exe: str, lib: Path) -> list:
    p = subprocess.run(
        [exe, "-I", "-c", CODE, str(lib), json.dumps(INPUTS)],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if p.returncode:
        raise SystemExit(p.stderr[-800:])
    return json.loads(p.stdout)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--pythons", nargs="*", default=PYTHONS)
    args = ap.parse_args()
    base_dir = WORK / "versions"
    original = library(base_dir / "original", None)
    libs = {m: library(base_dir / m.replace(":", "_"), get_mutant(m).source) for m in MUTANTS}
    result: dict = {"inputs": INPUTS, "pythons": {}}
    for version in args.pythons:
        exe = interpreter(version)
        base = evaluate(exe, original)
        row = {}
        for m, lib in libs.items():
            mutated = evaluate(exe, lib)
            diff = [
                {"input": i, "original": b, "mutant": x}
                for i, b, x in zip(INPUTS, base, mutated)
                if b != x
            ]
            row[m] = {"differs": bool(diff), "examples": diff[:2]}
        result["pythons"][version] = row
    shutil.rmtree(base_dir, ignore_errors=True)
    (RESULTS / "url_bracket_versions.json").write_text(
        json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    print("CPython   " + "  ".join(f"{m:>10s}" for m in MUTANTS))
    for version, row in result["pythons"].items():
        cells = "  ".join(f"{('DIFFERS' if row[m]['differs'] else 'same'):>10s}" for m in MUTANTS)
        print(f"{version:9s} {cells}")


if __name__ == "__main__":
    main()
