"""Cross-check our parallel runner against `mutmut run`.

Our runner (pipeline/baseline.py) asks the mutmut engine for the mutants but
executes them itself. This script runs the unmodified mutmut command line tool
on a few modules, with the same test command, and compares the verdict of every
mutant. If the two disagree anywhere, the numbers in the report cannot be
called "mutmut results", so the script exits with an error.

Usage:   python -m pipeline.crosscheck [--modules email hostname ip_address]
Output:  results/crosscheck.json
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import shutil
import subprocess

from .config import (
    PYTHON,
    RESULTS,
    TARGET,
    UPSTREAM_SUITE,
    WORK,
    module_file,
    slug,
    upstream_test_file,
)
from .mutants import changed_lines, enumerate_mutants
from .pool import IGNORE, _env


def mutmut_cli(module: str) -> dict:
    """Run `mutmut run` for one module in a private copy; return its verdicts."""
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
    verdicts: dict[str, list[tuple[str, str]]] = {}
    for status in ("killed", "survived", "timeout", "suspicious", "skipped"):
        changes = []
        for mutant_id in mutmut("result-ids", status).split():
            lines = mutmut("show", mutant_id).splitlines()
            old = "\n".join(
                ln[1:].strip() for ln in lines if ln.startswith("-") and not ln.startswith("---")
            )
            new = "\n".join(
                ln[1:].strip() for ln in lines if ln.startswith("+") and not ln.startswith("+++")
            )
            changes.append((old, new))
        verdicts[status] = sorted(changes)
    return verdicts


def ours(module: str) -> dict[str, list[tuple[str, str]]]:
    data = json.loads(
        (RESULTS / "mutation" / "baseline" / f"{slug(module)}.json").read_text(encoding="utf-8")
    )
    status = {r["id"]: r["status"] for r in data["mutants"]}
    out: dict[str, list[tuple[str, str]]] = {"killed": [], "survived": []}
    for m in enumerate_mutants(module):
        out[status[m.id]].append(changed_lines(m))
    return {k: sorted(v) for k, v in out.items()}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--modules", nargs="*", default=["email", "hostname", "ip_address"])
    args = ap.parse_args()
    with ThreadPoolExecutor(len(args.modules)) as pool:
        cli = dict(zip(args.modules, pool.map(mutmut_cli, args.modules)))
    report, ok = {}, True
    for mod in args.modules:
        mine = ours(mod)
        # mutmut counts timeouts and "suspicious" (slow) runs separately; a timeout is a kill.
        cli_killed = sorted(cli[mod]["killed"] + cli[mod]["timeout"])
        cli_survived = sorted(cli[mod]["survived"] + cli[mod]["suspicious"])
        same = cli_killed == mine["killed"] and cli_survived == mine["survived"]
        ok &= same
        report[mod] = {
            "mutmut_cli": {k: len(v) for k, v in cli[mod].items()},
            "our_runner": {k: len(v) for k, v in mine.items()},
            "identical_verdict_for_every_mutant": same,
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
