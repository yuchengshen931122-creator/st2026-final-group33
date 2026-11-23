"""Numbers of the LLM track and an inventory of our tests, for the report.

Reads   results/llm/<run>/*.json, llm/review.json, docs/findings.json, tests/
Writes  results/llm/funnel.json        stages of the LLM pipeline (for the funnel figure)
        results/tests.json             test functions / cases / xfails per test file
        results/report_numbers.json    flat name -> value, used as {{name}} in report.md

Usage:   python -m pipeline.llm_stats --run opus-5-5
"""

from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET

from .config import LLM_DIR, OUR_TESTS, PYTHON, RESULTS, ROOT, TARGET_MODULES, slug


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def candidates(run: str) -> list[dict]:
    out = []
    for mod in TARGET_MODULES:
        out += load(RESULTS / "llm" / run / f"{slug(mod)}.json")["candidates"]
    return out


def test_inventory() -> dict:
    """Functions, collected cases, passes and strict xfails of every test file."""
    with tempfile.TemporaryDirectory() as tmp:
        xml = Path(tmp) / "junit.xml"
        subprocess.run(
            [
                PYTHON,
                "-m",
                "pytest",
                "-q",
                "-p",
                "no:cacheprovider",
                str(OUR_TESTS),
                f"--junitxml={xml}",
                "-o",
                "junit_family=xunit1",
            ],
            cwd=ROOT,
            capture_output=True,
            check=True,
        )
        cases = list(ET.parse(xml).getroot().iter("testcase"))
    inv: dict[str, dict] = {}
    for f in sorted(OUR_TESTS.glob("*/test_*.py")):
        tree = ast.parse(f.read_text(encoding="utf-8"))
        funcs = [
            n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name.startswith("test")
        ]
        inv[f.relative_to(ROOT).as_posix()] = {
            "functions": len(funcs),
            "cases": 0,
            "passed": 0,
            "xfailed": 0,
        }
    for case in cases:
        key = (case.get("file") or "").replace("\\", "/")
        if key not in inv:
            continue
        inv[key]["cases"] += 1
        skipped = case.find("skipped")
        if skipped is not None and "xfail" in (skipped.get("type") or ""):
            inv[key]["xfailed"] += 1
        else:
            inv[key]["passed"] += 1
    return inv


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run", required=True)
    args = ap.parse_args()
    cands = candidates(args.run)
    review = load(LLM_DIR / "review.json")[args.run]
    a1 = [c for c in cands if c["attempt"] == 1]
    a2 = [c for c in cands if c["attempt"] == 2]

    def count(cs, **conds) -> int:
        return sum(all(c.get(k) == v for k, v in conds.items()) for c in cs)

    kept1, kept2 = count(a1, F3=True), count(a2, F3=True)
    verdicts = [review[f"{c['mutant']}#a{c['attempt']}"] for c in cands if c.get("F3")]
    claims = [
        review[f"{c['mutant']}#a{c['attempt']}"]
        for c in cands
        if c["kind"] in ("equivalent", "no_spec_test")
        and f"{c['mutant']}#a{c['attempt']}" in review
    ]
    # a mutant that got a claim in attempt 1 keeps it; attempt-2 claims replace failed tests
    accepted = sum(v["verdict"] == "accept" for v in verdicts)
    stages = [
        ["Surviving mutants (one prompt each)", len(a1)],
        ["Answered with a test", count(a1, kind="test")],
        ["F1  passes on the original code", count(a1, F1=True)],
        ["F2  stable over 10 runs", count(a1, F2=True)],
        ["F3  kills a survivor", kept1],
        ["After one repair round", kept1 + kept2],
        [
            "Accepted in the first review",
            accepted
            + sum(bool(v.get("second_review")) and v["verdict"] == "reject" for v in verdicts),
        ],
        ["Accepted after the second review", accepted],
    ]
    (RESULTS / "llm" / "funnel.json").write_text(
        json.dumps({"run": args.run, "stages": stages}, indent=1) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    inv = test_inventory()
    (RESULTS / "tests.json").write_text(
        json.dumps(inv, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    spec = [v for k, v in inv.items() if "/spec/" in k]
    llm = [v for k, v in inv.items() if "/llm/" in k]
    follow_up = [v for k, v in inv.items() if "/review/" in k]
    findings = load(ROOT / "docs" / "findings.json")["findings"]

    def codes(code: str) -> int:
        return sum(v.get("code") == code for v in verdicts)

    eq = [c for c in claims if c["claim"] == "equivalent"]
    nospec = [c for c in claims if c["claim"] != "equivalent"]
    numbers = {
        "llm_prompts": len(a1),
        "llm_tests_a1": count(a1, kind="test"),
        "llm_equiv_a1": count(a1, kind="equivalent"),
        "llm_nospec_a1": count(a1, kind="no_spec_test"),
        "llm_f0_fail": sum(c.get("F0") is False for c in a1),
        "llm_f1_a1": count(a1, F1=True),
        "llm_f1_fail_a1": count(a1, kind="test") - count(a1, F1=True),
        "llm_f2_a1": count(a1, F2=True),
        "llm_f3_a1": kept1,
        "llm_f3_fail_a1": count(a1, F2=True) - kept1,
        "llm_own_target_a1": count(a1, kills_target=True),
        "llm_repair_prompts": len(a2),
        "llm_repair_tests": count(a2, kind="test"),
        "llm_repair_kept": kept2,
        "llm_repair_equiv": count(a2, kind="equivalent"),
        "llm_repair_nospec": count(a2, kind="no_spec_test"),
        "llm_kept": kept1 + kept2,
        "llm_accepted": accepted,
        "llm_rejected": len(verdicts) - accepted,
        "llm_rejected_pct": f"{round(100 * (len(verdicts) - accepted) / len(verdicts))}%",
        "llm_rejected_first_review": len(verdicts)
        - accepted
        - sum(bool(v.get("second_review")) for v in verdicts),
        "llm_r1": codes("R1"),
        "llm_r2": codes("R2"),
        "llm_r4": codes("R4"),
        "llm_claims": len(claims),
        "llm_equiv_claims": len(eq),
        "llm_equiv_confirmed": sum(c["verdict"] == "confirmed" for c in eq),
        "llm_equiv_refuted": sum(c["verdict"] == "refuted" for c in eq),
        "llm_nospec_claims": len(nospec),
        "llm_nospec_confirmed": sum(c["verdict"] == "confirmed" for c in nospec),
        "llm_nospec_refuted": sum(c["verdict"] == "refuted" for c in nospec),
        "llm_second_review_tests": sum(bool(v.get("second_review")) for v in verdicts),
        "llm_second_review_claims": sum(bool(c.get("second_review")) for c in claims),
        "llm_accepted_first_review": accepted
        + sum(bool(v.get("second_review")) and v["verdict"] == "reject" for v in verdicts),
        "review_functions": sum(v["functions"] for v in follow_up),
        "review_cases": sum(v["cases"] for v in follow_up),
        "our_cases": sum(v["cases"] for v in inv.values()),
        "spec_functions": sum(v["functions"] for v in spec),
        "spec_cases": sum(v["cases"] for v in spec),
        "spec_passed": sum(v["passed"] for v in spec),
        "spec_xfailed": sum(v["xfailed"] for v in spec),
        "llm_functions": sum(v["functions"] for v in llm),
        "findings": len(findings),
        "findings_defects": sum(f["class"] == "defect" for f in findings),
        "findings_deviations": sum(f["class"] == "deviation" for f in findings),
        "findings_raw": sum(len(f["raw"]) for f in findings),
        "findings_reported": sum(bool(f.get("reported")) for f in findings),
        "findings_known_upstream": sum(bool(f.get("known_upstream")) for f in findings),
        "findings_new_upstream": sum(not f.get("known_upstream") for f in findings),
    }
    numbers = {k: f"{v:,}" if isinstance(v, int) else v for k, v in numbers.items()}
    (RESULTS / "report_numbers.json").write_text(
        json.dumps(numbers, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    for row in stages:
        print(f"{row[1]:5d}  {row[0]}")
    print(
        {
            k: numbers[k]
            for k in (
                "llm_accepted",
                "llm_rejected",
                "llm_equiv_confirmed",
                "llm_equiv_refuted",
                "spec_cases",
                "spec_xfailed",
            )
        }
    )


if __name__ == "__main__":
    main()
