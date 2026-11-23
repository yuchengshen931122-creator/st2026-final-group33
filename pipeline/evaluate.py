"""Turn the raw measurements into the numbers used in the README, report and slides.

Reads   results/mutation/baseline/*.json, results/killmatrix.json,
        results/coverage/*.json, docs/survivor-triage.json
Writes  results/summary.json

Usage:
    python -m pipeline.evaluate                     # write summary.json, print an overview
    python -m pipeline.evaluate --coverage-table    # Markdown table (used by CI)
    python -m pipeline.evaluate --mutation-table    # Markdown table (used by CI)
    python -m pipeline.evaluate --check-regression  # fail if a survivor that
                                                    # results/summary.json records as
                                                    # killed is not killed any more

Test sets: `spec` and `llm` are the two tracks of the comparison, `tracks` is the two
together, `both` is everything we added (the two tracks plus the follow-up tests of the
review in tests/review).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re

from .config import RESULTS, ROOT, TARGET_MODULES, slug
from .killmatrix import TRACKS, track_of

SETS = ["baseline", "spec", "llm", "tracks", "both"]
TRIAGE = ROOT / "docs" / "survivor-triage.json"
LABELS = {
    "baseline": "upstream",
    "spec": "+ spec",
    "llm": "+ llm",
    "tracks": "+ both tracks",
    "both": "+ all our tests",
}
# equivalent on every supported Python / only on interpreters with the urlsplit bracket check
EQUIVALENT, EQUIVALENT_HERE = "equivalent", "equivalent on current CPython"


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def pct(x: float | None) -> str:
    return "-" if x is None else f"{x * 100:.1f}%"


def module_of_test(test_id: str) -> str:
    m = re.search(r"test_(?:spec|llm|review)_([a-z_]+?)\.py", test_id.replace("\\", "/"))
    return m.group(1) if m else "?"


def build() -> dict:
    base_all = {r["module"]: r for r in load(RESULTS / "mutation" / "baseline" / "summary.json")}
    km_file = RESULTS / "killmatrix.json"
    km = load(km_file) if km_file.exists() else {"tests": {}, "mutants": {}}
    track = km["tests"]
    triage = load(TRIAGE) if TRIAGE.exists() else {}
    cov = {
        s: load(RESULTS / "coverage" / f"{s}.json")
        for s in SETS
        if (RESULTS / "coverage" / f"{s}.json").exists()
    }

    def killers(mutant_id: str) -> set[str]:
        ids = km["mutants"].get(mutant_id, [])
        if "<timeout>" in ids:
            raise SystemExit(
                f"{mutant_id}: the kill matrix recorded a timeout, which says nothing about "
                "which test kills the mutant; run pipeline.killmatrix again"
            )
        if "<collection error>" in ids:
            # the mutant breaks the import, so every test of both tracks fails
            return {"spec", "llm"}
        return {track.get(t) or track_of(t) for t in ids}

    def two(v: set[str]) -> set[str]:
        return v & {"spec", "llm"}

    killed_ids: list[str] = []

    targets = {}
    for mod in TARGET_MODULES:
        data = load(RESULTS / "mutation" / "baseline" / f"{slug(mod)}.json")
        survivors = [r["id"] for r in data["mutants"] if r["status"] == "survived"]
        by = {m: killers(m) for m in survivors}
        k = {
            "spec": sum("spec" in v for v in by.values()),
            "llm": sum("llm" in v for v in by.values()),
            "review": sum("review" in v for v in by.values()),
            "tracks": sum(bool(two(v)) for v in by.values()),
            "both": sum(bool(v) for v in by.values()),
            "spec_only": sum(two(v) == {"spec"} for v in by.values()),
            "llm_only": sum(two(v) == {"llm"} for v in by.values()),
            "shared": sum(two(v) == {"spec", "llm"} for v in by.values()),
            "review_only": sum(v == {"review"} for v in by.values()),
        }
        killed_ids += [m for m in survivors if by[m]]
        left = [m for m in survivors if not by[m]]
        cats: dict[str, int] = {}
        for m in left:
            cat = triage.get("mutants", {}).get(m, {}).get("category", "untriaged")
            cats[cat] = cats.get(cat, 0) + 1
        equivalent = cats.get(EQUIVALENT, 0)
        total, killed0 = data["total"], data["killed"]
        score = {"baseline": killed0 / total}
        for s in ("spec", "llm", "tracks", "both"):
            score[s] = (killed0 + k[s]) / total
        row = {
            "mutants": total,
            "baseline_killed": killed0,
            "survivors": len(survivors),
            "killed_survivors": k,
            "remaining": cats,
            "score": {s: round(v, 4) for s, v in score.items()},
            "adjusted_both": round((killed0 + k["both"]) / (total - equivalent), 4),
            "tests": {
                t: sum(
                    1
                    for i, tr in track.items()
                    if tr == t and module_of_test(i) == slug(mod).replace(".", "_")
                )
                for t in TRACKS
            },
        }
        row["branches"] = {
            s: [c["modules"][mod]["covered_branches"], c["modules"][mod]["branches"]]
            for s, c in cov.items()
        }
        targets[mod] = row

    def tot(path: list[str]) -> int:
        out = 0
        for row in targets.values():
            v = row
            for key in path:
                v = v.get(key, 0) if isinstance(v, dict) else 0
            out += v
        return out

    mutants, killed0, surv = tot(["mutants"]), tot(["baseline_killed"]), tot(["survivors"])
    kk = {
        key: tot(["killed_survivors", key])
        for key in (
            "spec",
            "llm",
            "review",
            "tracks",
            "both",
            "spec_only",
            "llm_only",
            "shared",
            "review_only",
        )
    }
    remaining: dict[str, int] = {}
    for row in targets.values():
        for cat, n in row["remaining"].items():
            remaining[cat] = remaining.get(cat, 0) + n
    equivalent = remaining.get(EQUIVALENT, 0)
    equivalent_here = equivalent + remaining.get(EQUIVALENT_HERE, 0)
    totals = {
        "mutants": mutants,
        "baseline_killed": killed0,
        "survivors": surv,
        "killed_survivors": kk,
        "remaining": remaining,
        "score": {
            "baseline": round(killed0 / mutants, 4),
            **{s: round((killed0 + kk[s]) / mutants, 4) for s in ("spec", "llm", "tracks", "both")},
        },
        # without the mutants that are equivalent on every supported Python version
        "adjusted_both": round((killed0 + kk["both"]) / (mutants - equivalent), 4),
        "non_equivalent_survivors": surv - equivalent,
        "share_of_non_equivalent_killed": round(kk["both"] / (surv - equivalent), 4)
        if surv
        else None,
        # also without those that are equivalent on the interpreter of the measurements
        "adjusted_both_here": round((killed0 + kk["both"]) / (mutants - equivalent_here), 4),
        "non_equivalent_survivors_here": surv - equivalent_here,
        "share_of_non_equivalent_killed_here": round(kk["both"] / (surv - equivalent_here), 4)
        if surv
        else None,
    }

    tracks = {}
    for t in TRACKS:
        ids = [i for i, tr in track.items() if tr == t]
        kills = {i: 0 for i in ids}
        for killed_by in km["mutants"].values():
            for i in killed_by:
                if i in kills:
                    kills[i] += 1
        tracks[t] = {
            "tests": len(ids),
            "tests_that_kill": sum(v > 0 for v in kills.values()),
            "survivors_killed": kk[t],
            "killed_per_test": round(kk[t] / len(ids), 3) if ids else None,
        }

    library = {
        "modules": len(base_all),
        "mutants": sum(r["total"] for r in base_all.values()),
        "killed": sum(r["killed"] for r in base_all.values()),
    }
    library["score"] = round(library["killed"] / library["mutants"], 4)
    library["coverage"] = {s: c["totals"] for s, c in cov.items()}
    return {
        "library": library,
        "targets": targets,
        "totals": totals,
        "tracks": tracks,
        "killed": sorted(killed_ids),
    }


def coverage_table(s: dict) -> str:
    sets = [x for x in SETS if x in s["library"]["coverage"]]
    out = [
        "### Branch coverage (covered / all branches)",
        "",
        "| Module | " + " | ".join(LABELS[x] for x in sets) + " |",
        "|---|" + "---|" * len(sets),
    ]
    for mod, row in s["targets"].items():
        out.append(
            f"| `{mod}` | "
            + " | ".join(f"{row['branches'][x][0]}/{row['branches'][x][1]}" for x in sets)
            + " |"
        )
    lib = s["library"]["coverage"]
    out.append(
        "| **whole library** | "
        + " | ".join(f"**{pct(lib[x]['covered_branches'] / lib[x]['branches'])}**" for x in sets)
        + " |"
    )
    return "\n".join(out) + "\n"


def mutation_table(s: dict) -> str:
    out = [
        "### Mutation score (mutmut 2.5.1)",
        "",
        "| Module | Mutants | Survive upstream | upstream | + spec | + llm | + both tracks |"
        " + all our tests | Equivalent | all, adjusted |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    rows = list(s["targets"].items()) + [("**all six**", s["totals"])]
    for mod, row in rows:
        name = mod if mod.startswith("**") else f"`{mod}`"
        out.append(
            f"| {name} | {row['mutants']} | {row['survivors']} | "
            + " | ".join(pct(row["score"][x]) for x in SETS)
            + f" | {row['remaining'].get(EQUIVALENT, 0)} | {pct(row['adjusted_both'])} |"
        )
    return "\n".join(out) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--coverage-table", action="store_true")
    ap.add_argument("--mutation-table", action="store_true")
    ap.add_argument("--check-regression", action="store_true")
    args = ap.parse_args()
    summary = build()
    if args.coverage_table:
        print(coverage_table(summary))
    elif args.mutation_table:
        print(mutation_table(summary))
    elif args.check_regression:
        recorded = set(load(RESULTS / "summary.json")["killed"])
        now = set(summary["killed"])
        print(f"survivors killed: recorded {len(recorded)}, this run {len(now)}")
        if recorded - now:
            raise SystemExit(
                "REGRESSION: recorded as killed, not killed in this run: "
                + ", ".join(sorted(recorded - now))
            )
        if now - recorded:
            print("killed in this run only: " + ", ".join(sorted(now - recorded)))
    else:
        (RESULTS / "summary.json").write_text(
            json.dumps(summary, indent=1) + "\n", encoding="utf-8", newline="\n"
        )
        t = summary["totals"]
        print(
            f"library: {summary['library']['mutants']} mutants, "
            f"score {pct(summary['library']['score'])}"
        )
        print(
            f"targets: {t['mutants']} mutants, {t['survivors']} baseline survivors; "
            f"killed by spec {t['killed_survivors']['spec']}, "
            f"llm {t['killed_survivors']['llm']}, the two tracks "
            f"{t['killed_survivors']['tracks']}, review follow-up only "
            f"{t['killed_survivors']['review_only']}, all {t['killed_survivors']['both']}"
        )
        print(
            "score: "
            + ", ".join(f"{k} {pct(v)}" for k, v in t["score"].items())
            + f", adjusted {pct(t['adjusted_both'])} (here {pct(t['adjusted_both_here'])})"
        )
        print(f"remaining: {t['remaining']}")


if __name__ == "__main__":
    main()
