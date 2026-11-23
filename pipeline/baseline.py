"""Baseline mutation run: every mutmut mutant against the upstream test suite.

A mutant is run against the same command upstream CI uses (`pytest .`, i.e. the
tests plus the doctests), with `-x` and the module's own test file first so that
a killed mutant stops early. Verdicts:

    killed    a test failed, the module no longer imports, or the run timed out
    survived  the whole upstream suite passed on the mutant

Usage:
    python -m pipeline.baseline                      # all modules
    python -m pipeline.baseline --modules email url  # a subset
Output:
    results/mutation/baseline/<module>.json   one record per mutant (+ diff if it survived)
    results/mutation/baseline/summary.json    one row per module
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import time

from .config import RESULTS, UPSTREAM_SUITE, all_modules, slug, upstream_test_file
from .mutants import Mutant, changed_lines, diff, enumerate_mutants
from .pool import Pool, apply_mutant, restore, run_pytest

OUT = RESULTS / "mutation" / "baseline"


def check(copy: Path, mutant: Mutant) -> dict:
    first = upstream_test_file(mutant.module)
    args = ["-x", *([first] if first else []), *UPSTREAM_SUITE]
    apply_mutant(copy, mutant)
    try:
        run = run_pytest(copy, args)
    finally:
        restore(copy, mutant.module)
    if run.status == "error":
        raise RuntimeError(f"pytest misuse on {mutant.id} (exit {run.exit_code}):\n{run.tail}")
    old, new = changed_lines(mutant)
    rec = {
        "id": mutant.id,
        "line": mutant.line,
        "old": old,
        "new": new,
        "status": "survived" if run.status == "pass" else "killed",
        "how": {
            "pass": "",
            "fail": "test" if run.exit_code == 1 else "import",
            "timeout": "timeout",
        }[run.status],
        "seconds": round(run.seconds, 2),
    }
    if rec["status"] == "survived":
        rec["diff"] = diff(mutant)
    return rec


def summarize(module: str, records: list[dict]) -> dict:
    killed = sum(r["status"] == "killed" for r in records)
    return {
        "module": module,
        "total": len(records),
        "killed": killed,
        "survived": len(records) - killed,
        "timeouts": sum(r["how"] == "timeout" for r in records),
        "score": round(killed / len(records), 4) if records else None,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--modules", nargs="*", help="default: every module")
    ap.add_argument("--workers", type=int, default=16)
    args = ap.parse_args()
    modules = args.modules or all_modules()

    jobs = [m for mod in modules for m in enumerate_mutants(mod)]
    print(f"{len(jobs)} mutants in {len(modules)} modules", flush=True)
    pool = Pool("baseline", min(args.workers, max(1, len(jobs))))
    t0 = time.time()

    def progress(done: int, total: int) -> None:
        if done % 100 == 0 or done == total:
            print(f"  {done}/{total}  ({time.time() - t0:.0f}s)", flush=True)

    records = pool.map(jobs, check, progress)
    pool.close()

    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for mod in modules:
        recs = [r for r in records if r["id"].rsplit(":", 1)[0] == mod]
        row = summarize(mod, recs)
        rows.append(row)
        (OUT / f"{slug(mod)}.json").write_text(
            json.dumps({**row, "mutants": recs}, indent=1, ensure_ascii=False) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        print(
            f"{mod:32s} mutants={row['total']:4d} killed={row['killed']:4d} "
            f"survived={row['survived']:3d} score={row['score']}",
            flush=True,
        )

    summary_file = OUT / "summary.json"
    merged = {}
    if summary_file.exists():
        merged = {r["module"]: r for r in json.loads(summary_file.read_text(encoding="utf-8"))}
    merged.update({r["module"]: r for r in rows})
    summary_file.write_text(
        json.dumps([merged[k] for k in sorted(merged)], indent=1) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"done in {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
