"""Evaluate one expression on the original code and on a mutant.

Used during triage to check an equivalence claim: if any expression gives two
different results, the mutant is not equivalent.

Usage:
    python -m pipeline.probe domain:20.0 "domain('example.xxcomxx', consider_tld=True)"
Prints the value of the expression on the original and on the mutant.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess

from .config import PYTHON, TARGET, WORK
from .mutants import get_mutant
from .pool import IGNORE, _env, apply_mutant


def evaluate(copy, expression: str) -> str:
    code = f"from validators import *\nimport validators\nprint(repr({expression}))"
    env = _env()
    env["PYTHONPATH"] = str(copy / "src")
    run = subprocess.run(
        [PYTHON, "-c", code],
        cwd=copy,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )
    return (run.stdout.strip() or run.stderr.strip().splitlines()[-1])[:300]


def probe(mutant_id: str, expressions: list[str]) -> list[tuple[str, str, str]]:
    copy = WORK / "probe"
    shutil.rmtree(copy, ignore_errors=True)
    shutil.copytree(TARGET / "src", copy / "src", ignore=IGNORE)
    original = [evaluate(copy, e) for e in expressions]
    apply_mutant(copy, get_mutant(mutant_id))
    mutated = [evaluate(copy, e) for e in expressions]
    shutil.rmtree(copy, ignore_errors=True)
    return list(zip(expressions, original, mutated))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mutant")
    ap.add_argument("expression", nargs="+")
    args = ap.parse_args()
    for expr, a, b in probe(args.mutant, args.expression):
        verdict = "SAME" if a == b else "DIFFERENT"
        print(f"{expr}\n  original: {a}\n  mutant:   {b}\n  -> {verdict}")


if __name__ == "__main__":
    main()
