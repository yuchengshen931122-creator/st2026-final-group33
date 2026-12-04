"""Cross-check our parallel runner against `mutmut run`.

Our runner (pipeline/baseline.py) asks the mutmut engine for the mutants but
executes them itself. This script runs the unmodified mutmut command line tool
on the target modules, with the same test command, and compares the verdict of every
mutant. A mutant is identified in both runs by its unified diff against the
original file: the first line it changes and the text before and after the
change. If the two disagree anywhere, the numbers in the report cannot be called
"mutmut results", so the script exits with an error.

Usage:   python -m pipeline.crosscheck [--modules email url ...]   (default: the six target modules)
Output:  results/crosscheck.json
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import difflib
import json
import re
import shutil
import subprocess

from .config import (
    PYTHON,
    RESULTS,
    TARGET,
    TARGET_MODULES,
    UPSTREAM_SUITE,
    WORK,
    module_file,
    slug,
    upstream_test_file,
)
from .mutants import enumerate_mutants, original_source
from .pool import IGNORE, _env

Key = tuple[int, str, str]  # (line number, text before, text after)


def first_changed_line(diff: list[str]) -> int:
    """Line number, in the original file, of the first line a unified diff removes."""
    line = 0
    for ln in diff:
        hunk = re.match(r"@@ -(\d+)", ln)
        if hunk:
            line = int(hunk.group(1))
        elif ln.startswith("-") and not ln.startswith("---"):
            return line
        elif line and not ln.startswith("+"):
            line += 1
    raise ValueError("diff without a removed line:\n" + "\n".join(diff))


def key_of(diff: list[str]) -> Key:
    """Identify a mutant by a unified diff of the original file against the mutated one.

    Empty lines, and lines at the end of the change that are the same on both sides, are
    left out: they come from how the end of the file is written (this checkout has CRLF
    line ends and mutmut writes LF), not from the mutation.
    """
    old = [ln[1:].strip() for ln in diff if ln.startswith("-") and not ln.startswith("---")]
    new = [ln[1:].strip() for ln in diff if ln.startswith("+") and not ln.startswith("+++")]
    old, new = [x for x in old if x], [x for x in new if x]
    while old and new and old[-1] == new[-1]:
        old.pop()
        new.pop()
    return (first_changed_line(diff), "\n".join(old), "\n".join(new))


def mutmut_cli(module: str) -> dict[Key, str]:
    """Run `mutmut run` for one module in a private copy; return the verdict per mutant."""
    copy = WORK / "crosscheck" / slug(module)
    shutil.rmtree(copy, ignore_errors=True)
    copy.mkdir(parents=True)
    for part in ("src", "tests"):
        shutil.copytree(TARGET / part, copy / part, ignore=IGNORE)
    shutil.copy2(TARGET / "pyproject.toml", copy / "pyproject.toml")
    python = PYTHON.replace("\\", "/")
    first = upstream_test_file(module) or ""
    runner = f"{python} -m pytest -x -q -p no:cacheprovider {first} {' '.join(UPSTREAM_SUITE)}"

    def mutmut(*args: str) -> str:
        return subprocess.run(
            [PYTHON, "-W", "ignore", "-m", "mutmut", *args],
            cwd=copy,
            env=_env(),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        ).stdout

    mutmut(
        "run",
        f"--paths-to-mutate={module_file(module).as_posix()}",
        "--tests-dir=tests",
        f"--runner={runner}",
        "--no-progress",
    )
    verdicts: dict[Key, str] = {}
    for status in ("killed", "survived", "timeout", "suspicious", "skipped"):
        for mutant_id in mutmut("result-ids", status).split():
            key = key_of(mutmut("show", mutant_id).splitlines())
            if key in verdicts:
                raise SystemExit(f"{module}: two mutmut mutants make the same change: {key}")
            verdicts[key] = status
    return verdicts


def ours(module: str) -> dict[Key, tuple[str, str]]:
    """(mutant id, recorded verdict) of our runner, under the same key as `mutmut_cli`."""
    data = json.loads(
        (RESULTS / "mutation" / "baseline" / f"{slug(module)}.json").read_text(encoding="utf-8")
    )
    status = {r["id"]: r["status"] for r in data["mutants"]}
    out: dict[Key, tuple[str, str]] = {}
    original = original_source(module).splitlines()
    for m in enumerate_mutants(module):
        key = key_of(list(difflib.unified_diff(original, m.source.splitlines(), lineterm="")))
        if key in out:
            raise SystemExit(f"{module}: two mutants make the same change: {key}")
        out[key] = (m.id, status[m.id])
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--modules", nargs="*", default=TARGET_MODULES)
    args = ap.parse_args()
    with ThreadPoolExecutor(len(args.modules)) as pool:
        cli = dict(zip(args.modules, pool.map(mutmut_cli, args.modules)))
    report, ok = {}, True
    # mutmut reports a kill that took unusually long as "suspicious" (OK_SUSPICIOUS: the
    # tests failed, but slowly), and a timeout separately; both are kills.
    as_ours = {"killed": "killed", "timeout": "killed", "suspicious": "killed"}
    as_ours["survived"] = "survived"
    for mod in args.modules:
        mine = ours(mod)
        unmatched = sorted(str(k) for k in set(cli[mod]) ^ set(mine))
        per_mutant = {
            mine[key][0]: {"mutmut_run": cli[mod][key], "our_runner": mine[key][1]}
            for key in sorted(set(cli[mod]) & set(mine))
        }
        differ = [
            mid for mid, v in per_mutant.items() if as_ours.get(v["mutmut_run"]) != v["our_runner"]
        ]
        same = not unmatched and not differ
        ok &= same

        def counts(statuses) -> dict[str, int]:
            statuses = list(statuses)
            return {s: statuses.count(s) for s in sorted(set(statuses))}

        report[mod] = {
            "mutmut_cli": counts(cli[mod].values()),
            "our_runner": counts(v[1] for v in mine.values()),
            "mutants_compared": len(per_mutant),
            "mutants_without_counterpart": unmatched,
            "different_verdict": differ,
            "identical_verdict_for_every_mutant": same,
            "verdicts": per_mutant,
        }
        print(
            f"{mod:12s} mutmut run: {report[mod]['mutmut_cli']}  "
            f"our runner: {report[mod]['our_runner']}  identical: {same}",
            flush=True,
        )
    (RESULTS / "crosscheck.json").write_text(
        json.dumps(report, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    shutil.rmtree(WORK / "crosscheck", ignore_errors=True)
    if not ok:
        raise SystemExit("MISMATCH between mutmut run and our runner")


if __name__ == "__main__":
    main()
