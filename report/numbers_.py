"""Every number that appears in the prose of the report, computed from results/.

report.md refers to these as {{name}}. Keeping them here means the text cannot
drift away from the data: rebuild the report and the numbers follow.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def pct(x: float, digits: int = 1) -> str:
    return f"{x * 100:.{digits}f}%"


def n(x: int) -> str:
    return f"{x:,}"


def values() -> dict[str, str]:
    s = load(RES / "summary.json")
    lib, t, tr = s["library"], s["totals"], s["tracks"]
    k = t["killed_survivors"]
    cov = lib["coverage"]
    v: dict[str, str] = {
        "lib_modules": n(lib["modules"]),
        "lib_mutants": n(lib["mutants"]),
        "lib_killed": n(lib["killed"]),
        "lib_survived": n(lib["mutants"] - lib["killed"]),
        "lib_score": pct(lib["score"]),
        "t_mutants": n(t["mutants"]),
        "t_survivors": n(t["survivors"]),
        "t_baseline_killed": n(t["baseline_killed"]),
        "t_score_baseline": pct(t["score"]["baseline"]),
        "t_score_spec": pct(t["score"]["spec"]),
        "t_score_llm": pct(t["score"]["llm"]),
        "t_score_both": pct(t["score"]["both"]),
        "t_adjusted": pct(t["adjusted_both"]),
        "t_killed_spec": n(k["spec"]),
        "t_killed_llm": n(k["llm"]),
        "t_killed_both": n(k["both"]),
        "t_killed_tracks": n(k["tracks"]),
        "t_review_only": n(k["review_only"]),
        "t_score_tracks": pct(t["score"]["tracks"]),
        "t_adjusted_here": pct(t["adjusted_both_here"]),
        "t_equivalent_here": n(t["remaining"].get("equivalent on current CPython", 0)),
        "t_non_equivalent_here": n(t["non_equivalent_survivors_here"]),
        "t_share_killed_here": pct(t["share_of_non_equivalent_killed_here"], 0),
        "t_marker_only": n(t["remaining"].get("marker-only", 0)),
        "t_outside_spec": n(t["remaining"].get("outside the specification", 0)),
        "review_tests": n(tr["review"]["tests"]),
        "t_spec_only": n(k["spec_only"]),
        "t_llm_only": n(k["llm_only"]),
        "t_shared": n(k["shared"]),
        "t_equivalent": n(t["remaining"].get("equivalent", 0)),
        "t_remaining": n(sum(t["remaining"].values())),
        "t_non_equivalent": n(t["non_equivalent_survivors"]),
        "t_share_killed": pct(t["share_of_non_equivalent_killed"], 0),
        "spec_tests": n(tr["spec"]["tests"]),
        "llm_tests": n(tr["llm"]["tests"]),
        "spec_kills_per_test": f"{tr['spec']['killed_per_test']:.2f}",
        "llm_kills_per_test": f"{tr['llm']['killed_per_test']:.2f}",
        "spec_tests_that_kill": n(tr["spec"]["tests_that_kill"]),
        "llm_tests_that_kill": n(tr["llm"]["tests_that_kill"]),
    }
    for name, c in cov.items():
        v[f"cov_stmt_{name}"] = pct(c["covered_statements"] / c["statements"])
        v[f"cov_branch_{name}"] = pct(c["covered_branches"] / c["branches"])
        v[f"cov_branches_{name}"] = f"{c['covered_branches']}/{c['branches']}"
    for mod, row in s["targets"].items():
        key = mod.replace("/", "_")
        v[f"{key}_mutants"] = n(row["mutants"])
        v[f"{key}_survivors"] = n(row["survivors"])
        v[f"{key}_score_baseline"] = pct(row["score"]["baseline"])
        v[f"{key}_score_both"] = pct(row["score"]["both"])
        for name, (c, total) in row["branches"].items():
            v[f"{key}_branches_{name}"] = f"{c}/{total}"
    base = load(RES / "mutation" / "baseline" / "summary.json")
    rest = [r for r in base if r["module"] != "country"]
    v["lib_score_no_country"] = pct(sum(r["killed"] for r in rest) / sum(r["total"] for r in rest))
    v["lib_mutants_no_country"] = n(sum(r["total"] for r in rest))
    v["country_mutants"] = n(next(r["total"] for r in base if r["module"] == "country"))
    # kills that happen because a strict-xfail test unexpectedly passes on the mutant
    km = load(RES / "killmatrix.json")
    passing = set(km["tests"])
    flips = [m for m, ids in km["mutants"].items() if ids and any(t not in passing for t in ids)]
    only = [m for m in flips if all(t not in passing for t in km["mutants"][m])]
    spec_pass = sum(
        any(t in passing and km["tests"][t] == "spec" for t in ids)
        for ids in km["mutants"].values()
    )
    passing_kills = sum(any(t in passing for t in ids) for ids in km["mutants"].values())
    v["t_killed_passing"] = n(passing_kills)
    v["t_score_passing"] = pct((t["baseline_killed"] + passing_kills) / t["mutants"])
    v["xfail_flip_kills"] = n(len(only))
    v["spec_kills_passing_tests"] = n(spec_pass)
    v["spec_kills_xfail_only"] = n(int(v["t_killed_spec"]) - spec_pass)
    v["spec_tests_passing"] = v["spec_tests"]
    extra = RES / "report_numbers.json"  # numbers from other stages (LLM funnel, review, ...)
    if extra.exists():
        v.update({k2: str(v2) for k2, v2 in load(extra).items()})
        v["llm_noanswer_a1"] = n(int(v["llm_equiv_a1"]) + int(v["llm_nospec_a1"]))
    return v


if __name__ == "__main__":
    for key, val in values().items():
        print(f"{key:28s} {val}")
