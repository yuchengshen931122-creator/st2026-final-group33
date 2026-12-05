"""Live demo: one mutant through the whole pipeline, then one finding.

    python demo/demo.py                  # pauses between the steps (press Enter)
    python demo/demo.py --no-pause       # runs straight through (about 10 seconds)
    python demo/demo.py --delay 8        # waits 8 seconds between the steps (for recording)
    python demo/demo.py --mutant email:63.0

Steps:
  1. the mutant: one line of the library changed by mutmut
  2. the upstream suite (1,574 tests) still passes on it   -> it SURVIVES
  3. the prompt the model received and the test it answered with
  4. that test passes on the original and fails on the mutant -> KILLED
  5. a finding of the specification track, reproduced live
"""

from __future__ import annotations

import argparse
from pathlib import Path
import shutil
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pipeline.config import LLM_DIR, TARGET, WORK, slug, upstream_test_file  # noqa: E402
from pipeline.llm_filter import parse_answer  # noqa: E402
from pipeline.mutants import diff, get_mutant  # noqa: E402
from pipeline.pool import IGNORE, apply_mutant, restore, run_pytest  # noqa: E402
from pipeline.probe import evaluate  # noqa: E402

RUN = "opus-5-5"
BOLD, DIM, RED, GREEN, CYAN, END = (
    "\033[1m",
    "\033[2m",
    "\033[31m",
    "\033[32m",
    "\033[36m",
    "\033[0m",
)


DELAY = 0.0  # seconds to wait between the steps instead of waiting for Enter


def step(n: int, title: str, pause: bool) -> None:
    if n > 1:
        if DELAY:
            time.sleep(DELAY)
        elif pause:
            input(f"{DIM}  (Enter for the next step){END}")
    print(f"\n{BOLD}{CYAN}[{n}] {title}{END}\n", flush=True)


def show_diff(text: str) -> None:
    for line in text.splitlines()[2:]:
        colour = GREEN if line.startswith("+") else RED if line.startswith("-") else DIM
        print(f"  {colour}{line}{END}")


def last_line(run) -> str:
    lines = [ln for ln in run.tail.strip().splitlines() if ln.strip()]
    return lines[-1] if lines else run.status


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--mutant", default="hostname:62.0")
    ap.add_argument("--no-pause", action="store_true")
    ap.add_argument(
        "--delay", type=float, default=0.0, help="seconds between the steps instead of Enter"
    )
    args = ap.parse_args()
    pause = not args.no_pause
    global DELAY
    DELAY = args.delay
    if sys.platform == "win32":
        import os

        os.system("")  # switch on ANSI colours in the Windows console

    mutant = get_mutant(args.mutant)
    copy = WORK / "demo"
    shutil.rmtree(copy, ignore_errors=True)
    for part in ("src", "tests"):
        shutil.copytree(TARGET / part, copy / part, ignore=IGNORE)
    shutil.copy2(TARGET / "pyproject.toml", copy / "pyproject.toml")

    step(1, f"The mutant {mutant.id}: mutmut changed one line of {mutant.module}.py", pause)
    show_diff(diff(mutant))

    step(2, "Does the upstream test suite notice? (pytest . = 1,574 tests)", pause)
    first = upstream_test_file(mutant.module)
    apply_mutant(copy, mutant)
    run = run_pytest(copy, [*([first] if first else []), "."])
    print(f"  on the mutant:   {last_line(run)}")
    verdict = "SURVIVES" if run.status == "pass" else "is killed"
    print(f"  {BOLD}-> the mutant {verdict}: no upstream test checks this line{END}")
    restore(copy, mutant.module)

    step(3, "The LLM gets the source, this diff and the existing tests, and answers", pause)
    base = LLM_DIR / "runs" / RUN / slug(mutant.module) / f"{mutant.line}.{mutant.index}"
    answers = sorted(base.parent.glob(f"{base.name}.a*.response.md"))
    if not answers:
        raise SystemExit(f"no saved answer for {mutant.id}")
    prompt = answers[-1].with_name(answers[-1].name.replace("response", "prompt"))
    task = prompt.read_text(encoding="utf-8").split("## Your task")[1].split("Rules:")[0]
    print(
        f"  {DIM}prompt: {prompt.relative_to(ROOT)} "
        f"({len(prompt.read_text(encoding='utf-8')):,} characters){END}"
    )
    print("  " + " ".join(task.split()))
    kind, code = parse_answer(answers[-1].read_text(encoding="utf-8"))
    print(f"\n  {DIM}answer: {answers[-1].relative_to(ROOT)}{END}")
    if kind != "test":
        print(f"  the model answered {kind.upper()}: {code}")
        return
    for line in code.rstrip().splitlines():
        print(f"  {GREEN}{line}{END}")

    step(4, "Filters: the test must pass on the original and fail on the mutant", pause)
    cand = copy / "g33cand" / "test_demo.py"
    cand.parent.mkdir(exist_ok=True)
    cand.write_text(code, encoding="utf-8", newline="\n")
    clean = run_pytest(copy, ["g33cand"])
    print(f"  on the original: {GREEN}{last_line(clean)}{END}")
    apply_mutant(copy, mutant)
    mutated = run_pytest(copy, ["g33cand"])
    restore(copy, mutant.module)
    print(f"  on the mutant:   {RED}{last_line(mutated)}{END}")
    ok = clean.status == "pass" and mutated.status == "fail"
    print(f"  {BOLD}-> the mutant is {'KILLED' if ok else 'NOT killed'}{END}")

    step(5, "A finding of the specification track (F-09): private=False and IPv6", pause)
    print('  docstring: "Embedded IP address is public if False, private/local if True"\n')
    for expr, note in (
        ("url('http://127.0.0.1/', private=False)", "IPv4 loopback is refused, as documented"),
        ("url('http://[::1]/', private=False)", "IPv6 loopback passes"),
        ("url('http://[::ffff:127.0.0.1]/', private=False)", "IPv4-mapped loopback passes"),
        ("url('http://[fd00::1]/', private=False)", "unique local address passes"),
    ):
        value = evaluate(copy, expr)
        good = value.startswith("ValidationError")
        shown = "ValidationError" if good else value
        print(f"  {expr:50s} -> {GREEN if good else RED}{shown:16s}{END} {DIM}{note}{END}")
    print(
        f"\n  {BOLD}-> found by a decision table (kind of host x private flag), "
        f"not by any mutant{END}\n"
    )
    shutil.rmtree(copy, ignore_errors=True)


if __name__ == "__main__":
    main()
