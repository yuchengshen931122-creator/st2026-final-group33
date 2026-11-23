"""Kill matrix: which of our tests kill which baseline survivor.

A baseline survivor already passed the whole upstream suite, so only our added
tests can change its verdict. Every survivor of the target modules is applied
to a worker copy and all tests under tests/ are run once with a JUnit report;
the failing tests are the ones that kill that mutant. One pass therefore gives
the result for every test set (specification track, LLM track, review follow-up
tests, and any combination). By default a mutant is
only run against the test files that can reach its module (config.importers);
`--all-tests` runs everything and gives the same matrix, more slowly.

Usage:   python -m pipeline.killmatrix [--modules email url] [--workers 16] [--all-tests]
Output:  results/killmatrix.json
         {"tests": {test id: track}, "mutants": {mutant id: [killing test ids]}}
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import time
from typing import Sequence

from .config import OUR_TESTS, RESULTS, TARGET_MODULES, importers, slug
from .mutants import Mutant, get_mutant
from .pool import Pool, apply_mutant, restore, run_pytest


def baseline_survivors(modules: Sequence[str]) -> list[Mutant]:
    out = []
    for mod in modules:
        data = json.loads(
            (RESULTS / "mutation" / "baseline" / f"{slug(mod)}.json").read_text(encoding="utf-8")
        )
        out += [get_mutant(r["id"]) for r in data["mutants"] if r["status"] == "survived"]
    return out


def clean_run(pool: Pool, test_paths: Sequence[str]) -> list[str]:
    """Run the tests on unmodified code; return the ids that pass (they must all pass)."""
    run = run_pytest(pool.copies[0], list(test_paths), junit=True, timeout=600)
    if run.status != "pass":
        raise SystemExit(f"tests do not pass on the original code:\n{run.tail}")
    return sorted(run.passed)


def kill_matrix(
    pool: Pool, test_paths, mutants: Sequence[Mutant], progress=None
) -> dict[str, dict]:
    """For every mutant: the tests that fail on it, or a timeout.

    `test_paths` is a list of pytest arguments, or a function mutant -> list.
    """
    paths_for = test_paths if callable(test_paths) else (lambda _m: list(test_paths))

    def job(copy: Path, mutant: Mutant) -> dict:
        apply_mutant(copy, mutant)
        try:
            run = run_pytest(copy, paths_for(mutant), junit=True, timeout=300)
        finally:
            restore(copy, mutant.module)
        if run.status == "error":
            raise RuntimeError(f"pytest misuse on {mutant.id}:\n{run.tail}")
        if run.status == "timeout":
            return {"killed_by": [], "timeout": True}
        if run.status == "fail" and not run.failed:
            # the mutant broke import/collection, so no test ran: every test "fails"
            return {"killed_by": ["<collection error>"], "timeout": False}
        return {"killed_by": sorted(run.failed), "timeout": False}

    results = pool.map(list(mutants), job, progress)
    return {m.id: r for m, r in zip(mutants, results)}


TRACKS = ("spec", "llm", "review")


def track_of(test_id: str) -> str:
    """The test set a test id belongs to, from its folder under tests/."""
    path = test_id.replace("\\", "/").replace(".", "/")
    for track in TRACKS:
        if f"/{track}/" in path:
            return track
    raise ValueError(f"test outside the known test sets: {test_id}")


def tests_reaching(module: str) -> list[str]:
    """Our test files that can reach a module (see config.importers)."""
    files = []
    for mod in importers(module):
        for track in TRACKS:
            f = OUR_TESTS / track / f"test_{track}_{slug(mod).replace('.', '_')}.py"
            if f.exists():
                files.append(f"g33tests/{track}/{f.name}")
    return files


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--modules", nargs="*", default=TARGET_MODULES)
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument(
        "--all-tests",
        action="store_true",
        help="run every test on every mutant instead of only the tests that can "
        "reach the mutated module (slower, same result)",
    )
    args = ap.parse_args()

    survivors = baseline_survivors(args.modules)
    pool = Pool("killmatrix", min(args.workers, max(1, len(survivors))), with_our_tests=True)
    tests = clean_run(pool, ["g33tests"])
    print(
        f"{len(tests)} tests pass on the original code; "
        f"{len(survivors)} baseline survivors to check",
        flush=True,
    )
    t0 = time.time()
    selection = ["g33tests"] if args.all_tests else (lambda m: tests_reaching(m.module))
    matrix = kill_matrix(
        pool,
        selection,
        survivors,
        lambda d, n: print(f"  {d}/{n}", flush=True) if d % 25 == 0 else None,
    )
    pool.close()

    out = {
        "tests": {t: track_of(t) for t in tests},
        "mutants": {
            mid: r["killed_by"] if not r["timeout"] else ["<timeout>"] for mid, r in matrix.items()
        },
    }
    (RESULTS / "killmatrix.json").write_text(
        json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    killed = sum(bool(v) for v in out["mutants"].values())
    print(f"{killed}/{len(survivors)} survivors killed by our tests ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()
