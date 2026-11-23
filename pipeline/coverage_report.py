"""Statement and branch coverage of the library for each test set.

Test sets (all include the upstream suite, `pytest .`):
    baseline   upstream suite only
    spec       + tests/spec  (specification-based track)
    llm        + tests/llm   (LLM track)
    tracks     + tests/spec + tests/llm
    both       + all our tests (the two tracks and the review follow-up tests)

Usage:   python -m pipeline.coverage_report [--sets baseline spec llm tracks both]
Output:  results/coverage/<set>.json
"""

from __future__ import annotations

import argparse
import json
import subprocess

from .config import PYTHON, RESULTS, UPSTREAM_SUITE
from .pool import Pool, _env

# pytest arguments per test set, relative to a worker copy (our tests are copied to g33tests/).
TEST_SETS = {
    "baseline": [*UPSTREAM_SUITE, "--ignore=g33tests"],
    "spec": [*UPSTREAM_SUITE, "--ignore=g33tests/llm", "--ignore=g33tests/review"],
    "llm": [*UPSTREAM_SUITE, "--ignore=g33tests/spec", "--ignore=g33tests/review"],
    "tracks": [*UPSTREAM_SUITE, "--ignore=g33tests/review"],
    "both": [*UPSTREAM_SUITE],
}


def measure(copy, test_set: str) -> dict:
    return measure_args(copy, TEST_SETS[test_set], test_set)


def measure_args(copy, pytest_args: list[str], label: str) -> dict:
    """Coverage of the library for an arbitrary pytest selection inside a worker copy."""
    test_set = label
    data, out = copy / ".coverage", copy / "coverage.json"
    for f in (data, out):
        f.unlink(missing_ok=True)
    run = subprocess.run(
        [
            PYTHON,
            "-m",
            "coverage",
            "run",
            "--branch",
            "--source=src/validators",
            f"--data-file={data}",
            "-m",
            "pytest",
            "-q",
            "-p",
            "no:cacheprovider",
            *pytest_args,
        ],
        cwd=copy,
        env=_env(),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    last = run.stdout.strip().splitlines()[-1] if run.stdout.strip() else ""
    if run.returncode != 0:
        raise SystemExit(f"tests failed for set '{test_set}':\n{run.stdout[-3000:]}")
    subprocess.run(
        [PYTHON, "-m", "coverage", "json", f"--data-file={data}", "-o", str(out)],
        cwd=copy,
        env=_env(),
        check=True,
        capture_output=True,
    )
    report = json.loads(out.read_text(encoding="utf-8"))

    modules = {}
    for fname, info in report["files"].items():
        mod = fname.replace("\\", "/").split("src/validators/", 1)[1].removesuffix(".py")
        s = info["summary"]
        modules[mod] = {
            "statements": s["num_statements"],
            "covered_statements": s["covered_lines"],
            "branches": s["num_branches"],
            "covered_branches": s["covered_branches"],
            "missing_lines": info["missing_lines"],
            "missing_branches": info.get("missing_branches", []),
        }
    t = report["totals"]
    return {
        "test_set": test_set,
        "pytest": last,
        "totals": {
            "statements": t["num_statements"],
            "covered_statements": t["covered_lines"],
            "branches": t["num_branches"],
            "covered_branches": t["covered_branches"],
        },
        "modules": modules,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sets", nargs="*", default=list(TEST_SETS), choices=list(TEST_SETS))
    args = ap.parse_args()
    out_dir = RESULTS / "coverage"
    out_dir.mkdir(parents=True, exist_ok=True)
    pool = Pool("coverage", 1, with_our_tests=True)
    for test_set in args.sets:
        res = measure(pool.copies[0], test_set)
        (out_dir / f"{test_set}.json").write_text(
            json.dumps(res, indent=1) + "\n", encoding="utf-8", newline="\n"
        )
        t = res["totals"]
        print(
            f"{test_set:9s} {res['pytest']:32s} "
            f"statements {t['covered_statements']}/{t['statements']}  "
            f"branches {t['covered_branches']}/{t['branches']}",
            flush=True,
        )
    pool.close()


if __name__ == "__main__":
    main()
