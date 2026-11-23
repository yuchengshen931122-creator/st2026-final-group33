"""LLM track, step 2: automatic filters for the generated tests.

Every answer is classified and, if it contains a test, pushed through four filters:

    F0  well-formed    one test function with the requested name, valid Python,
                       no private names / mocks / network / randomness
    F1  passes         passes on the original code
    F2  stable         passes 10 runs in a row on the original code
    F3  useful         kills at least one baseline survivor of the target modules,
                       or covers a branch the upstream suite does not cover

Answers `EQUIVALENT:` and `NO_SPEC_TEST:` are recorded as claims for the reviewer.
A test that fails a filter gets a one-paragraph `feedback` text, which
`llm_generate --attempt 2` sends back to the model once.

Usage:   python -m pipeline.llm_filter --run opus-5-5 [--attempt 1]
Output:  results/llm/<run>/<module>.json, results/llm/<run>/summary.json
"""

from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path
import re
import shutil

from .config import RESULTS, TARGET_MODULES, UPSTREAM_SUITE, WORK, slug
from .coverage_report import measure_args
from .killmatrix import baseline_survivors, kill_matrix
from .llm_generate import RUNS, stem, test_name
from .pool import Pool, run_pytest

STABLE_RUNS = 10
FORBIDDEN_MODULES = {
    "random",
    "secrets",
    "time",
    "datetime",
    "socket",
    "requests",
    "urllib",
    "http",
    "mock",
    "unittest",
    "subprocess",
    "os",
}
FORBIDDEN_NAMES = {"monkeypatch", "mocker", "capsys", "tmp_path"}


def parse_answer(text: str) -> tuple[str, str]:
    """-> (kind, payload); kind is test | equivalent | no_spec_test | unparseable."""
    body = text.strip()
    fence = re.search(r"```(?:python|py)?\s*\n(.*?)```", body, re.S)
    for kind, tag in (("equivalent", "EQUIVALENT:"), ("no_spec_test", "NO_SPEC_TEST:")):
        m = re.search(rf"^\W*{tag}\s*(.*)", body, re.S | re.M)
        if m and (not fence or m.start() < fence.start()):
            return kind, " ".join(m.group(1).split())
    if fence:
        return "test", fence.group(1).rstrip() + "\n"
    return "unparseable", body[:300]


def static_check(code: str, expected: str) -> str | None:
    """F0. Returns the reason for rejection, or None if the code is acceptable."""
    try:
        tree = ast.parse(code)
    except SyntaxError as err:
        return f"not valid Python: {err.msg} (line {err.lineno})"
    tests = [
        n.name for n in tree.body if isinstance(n, ast.FunctionDef) and n.name.startswith("test")
    ]
    if tests != [expected]:
        return f"expected exactly one test function named {expected}, found {tests or 'none'}"
    for node in ast.walk(tree):
        if isinstance(node, ast.Import | ast.ImportFrom):
            mods = (
                [a.name for a in node.names]
                if isinstance(node, ast.Import)
                else [node.module or ""]
            )
            for mod in mods:
                if mod.split(".")[0] in FORBIDDEN_MODULES:
                    return f"imports '{mod}', which rule 2 forbids"
            for alias in node.names:
                if alias.name.startswith("_") and not alias.name.startswith("__"):
                    return f"imports the private name '{alias.name}'"
        elif isinstance(node, ast.Attribute):
            if node.attr.startswith("_") and not node.attr.startswith("__"):
                return f"uses the private attribute '{node.attr}'"
        elif isinstance(node, ast.arg) and node.arg in FORBIDDEN_NAMES:
            return f"uses the '{node.arg}' fixture, which rule 2 forbids"
    return None


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run", required=True)
    ap.add_argument("--attempt", type=int, default=1, choices=[1, 2])
    ap.add_argument("--modules", nargs="*", default=TARGET_MODULES)
    ap.add_argument("--workers", type=int, default=16)
    args = ap.parse_args()
    run_dir = RUNS / args.run
    survivors = baseline_survivors(TARGET_MODULES)

    # ---- classify the answers and stage the candidate tests -------------------
    stage = WORK / "candidates" / f"{args.run}-a{args.attempt}"
    shutil.rmtree(stage, ignore_errors=True)
    cands: list[dict] = []
    for mutant in baseline_survivors(args.modules):
        resp = run_dir / slug(mutant.module) / f"{stem(mutant, args.attempt)}.response.md"
        if not resp.exists():
            continue
        kind, payload = parse_answer(resp.read_text(encoding="utf-8"))
        c = {
            "mutant": mutant.id,
            "module": mutant.module,
            "attempt": args.attempt,
            "kind": kind,
            "answer": resp.relative_to(run_dir.parents[1]).as_posix(),
        }
        if kind in ("equivalent", "no_spec_test"):
            c["claim"] = payload
        elif kind == "unparseable":
            c.update(
                F0=False,
                reason="answer is neither a python code block nor a claim",
                feedback="Your answer could not be used: it is not in the required format.",
            )
        else:
            name = test_name(mutant)
            problem = static_check(payload, name)
            c.update(code=payload, test=name, F0=problem is None)
            if problem:
                c.update(reason=problem, feedback=f"Your answer could not be used: {problem}.")
            else:
                rel = Path(slug(mutant.module)) / f"{name}.py"
                (stage / rel).parent.mkdir(parents=True, exist_ok=True)
                (stage / rel).write_text(payload, encoding="utf-8", newline="\n")
                c["path"] = f"g33cand/{rel.as_posix()}"
        cands.append(c)

    staged = [c for c in cands if c.get("path")]
    print(
        f"{len(cands)} answers: {len(staged)} tests staged, "
        f"{sum(c['kind'] == 'equivalent' for c in cands)} EQUIVALENT, "
        f"{sum(c['kind'] == 'no_spec_test' for c in cands)} NO_SPEC_TEST, "
        f"{sum(c.get('F0') is False for c in cands)} rejected by F0",
        flush=True,
    )

    def by_test(run_ids: list[str], c: dict) -> bool:
        return any(c["test"] in t for t in run_ids)

    if staged:
        pool = Pool("llm-filter", min(args.workers, 16), extra_dirs={"g33cand": stage})
        extra = ["--continue-on-collection-errors"]

        # ---- F1: passes on the original code ----------------------------------
        clean = run_pytest(pool.copies[0], ["g33cand", *extra], junit=True, timeout=600)
        for c in staged:
            c["F1"] = by_test(clean.passed, c)
            if not c["F1"]:
                msg = next((m for t, m in clean.messages.items() if c["test"] in t), "")
                c.update(
                    reason="fails on the original code",
                    feedback="The test FAILS on the original (correct) code:\n\n"
                    f"```\n{msg.strip()[-900:]}\n```",
                )

        # ---- F2: stable over 10 runs ------------------------------------------
        f1 = [c for c in staged if c["F1"]]
        paths = [c["path"] for c in f1]
        if f1:
            runs = pool.map(
                list(range(STABLE_RUNS)),
                lambda copy, _i: run_pytest(copy, [*paths, *extra], junit=True),
            )
            for c in f1:
                fails = sum(not by_test(r.passed, c) for r in runs)
                c["F2"] = fails == 0
                if fails:
                    c.update(
                        reason=f"flaky: failed {fails} of {STABLE_RUNS} runs",
                        feedback=f"The test is flaky: it failed {fails} of {STABLE_RUNS} "
                        "runs on the original code.",
                    )

        # ---- F3: kills a survivor, or covers a new branch ---------------------
        f2 = [c for c in f1 if c["F2"]]
        if f2:
            paths = [c["path"] for c in f2]
            matrix = kill_matrix(pool, [*paths, *extra], survivors)
            for c in f2:
                c["kills"] = sorted(
                    m
                    for m, r in matrix.items()
                    if by_test(r["killed_by"], c)
                    or "<collection error>" in r["killed_by"]
                    or r["timeout"]
                )
                c["kills_target"] = c["mutant"] in c["kills"]
            base = json.loads((RESULTS / "coverage" / "baseline.json").read_text(encoding="utf-8"))
            base_missing = {
                m: {tuple(b) for b in v["missing_branches"]} for m, v in base["modules"].items()
            }
            no_kill = [c for c in f2 if not c["kills"]]

            def new_branches(copy: Path, c: dict) -> int:
                cov = measure_args(copy, [*UPSTREAM_SUITE, "--ignore=g33cand", c["path"]], "cand")
                return sum(
                    len(base_missing[m] - {tuple(b) for b in v["missing_branches"]})
                    for m, v in cov["modules"].items()
                )

            for c, n in zip(no_kill, pool.map(no_kill, new_branches)):
                c["new_branches"] = n
            for c in f2:
                c["F3"] = bool(c["kills"]) or c.get("new_branches", 0) > 0
                if not c["F3"]:
                    c.update(
                        reason="kills no surviving mutant and covers no new branch",
                        feedback="The test passes on the original code AND on the mutated "
                        f"code, so it does not detect the mutant {c['mutant']}.",
                    )
        pool.close()

    # ---- write results ---------------------------------------------------------
    out_dir = RESULTS / "llm" / args.run
    out_dir.mkdir(parents=True, exist_ok=True)
    for mod in args.modules:
        f = out_dir / f"{slug(mod)}.json"
        old = json.loads(f.read_text(encoding="utf-8"))["candidates"] if f.exists() else []
        merged = [c for c in old if c["attempt"] != args.attempt]
        merged += [c for c in cands if c["module"] == mod]
        merged.sort(key=lambda c: (_order(c["mutant"]), c["attempt"]))
        f.write_text(
            json.dumps(
                {"module": mod, "run": args.run, "candidates": merged}, indent=1, ensure_ascii=False
            )
            + "\n",
            encoding="utf-8",
            newline="\n",
        )
    kept = [c for c in cands if c.get("F3")]
    print(
        f"attempt {args.attempt}: F0 {sum(bool(c.get('F0')) for c in cands)}  "
        f"F1 {sum(bool(c.get('F1')) for c in cands)}  F2 {sum(bool(c.get('F2')) for c in cands)}  "
        f"F3 {len(kept)}  (kill their own target: {sum(bool(c.get('kills_target')) for c in kept)})"
    )


def _order(mutant_id: str) -> tuple:
    mod, pos = mutant_id.rsplit(":", 1)
    line, idx = pos.split(".")
    return (mod, int(line), int(idx))


if __name__ == "__main__":
    main()
