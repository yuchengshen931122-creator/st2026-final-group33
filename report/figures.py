"""Figures for the report (SVG) and the slides (PNG), drawn from results/.

One fixed colour per test set everywhere: grey = upstream baseline,
blue = specification track, orange = LLM track, dark = all our tests together,
green = follow-up tests of the second review.

Usage:   python report/figures.py
Output:  report/fig/*.svg and report/fig/*.png
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
OUT = ROOT / "report" / "fig"

BASE, SPEC, LLM, BOTH, REVIEW = "#8a8a8a", "#2b6cb0", "#dd6b20", "#2d3748", "#2f855a"
INK, MUTED, GRID = "#1a1a1a", "#5c5c5c", "#e4e4e0"

plt.rcParams.update(
    {
        "font.family": ["Segoe UI", "Calibri", "DejaVu Sans"],
        "font.size": 9.5,
        "axes.edgecolor": "#b0b0b0",
        "axes.linewidth": 0.7,
        "axes.labelcolor": MUTED,
        "xtick.color": MUTED,
        "ytick.color": INK,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "svg.fonttype": "none",
        "figure.facecolor": "white",
        "savefig.dpi": 300,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.04,
    }
)


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(fig, name: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{name}.svg")
    fig.savefig(OUT / f"{name}.png")
    plt.close(fig)


def baseline_modules(summary: dict) -> None:
    """Mutation score of every module under the upstream suite."""
    rows = sorted(load(RES / "mutation" / "baseline" / "summary.json"), key=lambda r: r["score"])
    targets = set(summary["targets"])
    names = [r["module"].replace("crypto_addresses/", "crypto/") for r in rows]
    scores = [r["score"] * 100 for r in rows]
    colors = [BOTH if r["module"] in targets else "#c4c4c0" for r in rows]
    fig, ax = plt.subplots(figsize=(6.7, 6.0))
    ax.barh(names, scores, color=colors, height=0.68)
    for y, r in enumerate(rows):
        ax.text(
            r["score"] * 100 + 1,
            y,
            f"{r['score'] * 100:.0f}%  ({r['survived']} of {r['total']} survive)",
            va="center",
            fontsize=8,
            color=INK if r["module"] in targets else MUTED,
        )
    for label, r in zip(ax.get_yticklabels(), rows):
        if r["module"] in targets:
            label.set_fontweight("bold")
    ax.set_xlim(0, 128)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xlabel("Mutation score with the upstream test suite (killed / all mutants)")
    ax.grid(axis="x", color=GRID, lw=0.7)
    ax.set_axisbelow(True)
    ax.margins(y=0.01)
    save(fig, "baseline_modules")


def coverage_vs_mutation(summary: dict) -> None:
    """Branch coverage against mutation score, one dot per module."""
    cov = load(RES / "coverage" / "baseline.json")["modules"]
    rows = load(RES / "mutation" / "baseline" / "summary.json")
    targets = set(summary["targets"])
    fig, ax = plt.subplots(figsize=(5.6, 3.5))
    offsets = {
        "hostname": (8, -1, "left"),
        "card": (9, -8, "left"),
        "email": (-8, 4, "right"),
        "domain": (-8, -6, "right"),
        "url": (8, -4, "left"),
        "ip_address": (-8, 0, "right"),
    }
    for r in rows:
        c = cov.get(r["module"])
        if not c or not c["branches"]:
            continue
        x = c["covered_branches"] / c["branches"] * 100
        y = r["score"] * 100
        is_target = r["module"] in targets
        ax.scatter(
            x,
            y,
            s=64 if is_target else 30,
            color=BOTH if is_target else "#c2c2bd",
            zorder=3 if is_target else 2,
            edgecolor="white",
            linewidth=1.0,
        )
        if is_target:
            dx, dy, ha = offsets[r["module"]]
            ax.annotate(
                r["module"],
                (x, y),
                xytext=(dx, dy),
                textcoords="offset points",
                ha=ha,
                va="center",
                fontsize=10,
                color=INK,
            )
    ax.set_xlabel("Branch coverage of the module (%)", fontsize=10)
    ax.set_ylabel("Mutation score (%)", fontsize=10)
    ax.set_xlim(45, 106)
    ax.set_ylim(0, 106)
    ax.grid(color=GRID, lw=0.7)
    ax.set_axisbelow(True)
    save(fig, "coverage_vs_mutation")


def scores(summary: dict) -> None:
    """Mutation score of the target modules: upstream, each track, all our tests."""
    mods = list(summary["targets"])
    rows = [summary["targets"][m] for m in mods] + [summary["totals"]]
    labels = mods + ["all six"]
    fig, ax = plt.subplots(figsize=(6.7, 3.5))
    y = list(range(len(rows)))[::-1]
    for yy, row in zip(y, rows):
        s = {k: v * 100 for k, v in row["score"].items()}
        ax.plot([s["baseline"], s["both"]], [yy, yy], color="#d6d6d2", lw=2.2, zorder=1)
        ax.scatter(s["baseline"], yy, s=58, color=BASE, zorder=3, edgecolor="white", lw=1.2)
        ax.scatter(s["spec"], yy + 0.13, s=44, color=SPEC, zorder=4, edgecolor="white", lw=1.0)
        ax.scatter(s["llm"], yy - 0.13, s=44, color=LLM, zorder=4, edgecolor="white", lw=1.0)
        ax.scatter(s["both"], yy, s=58, color=BOTH, zorder=5, edgecolor="white", lw=1.2)
        ax.text(
            s["baseline"] - 1.4,
            yy,
            f"{s['baseline']:.0f}%",
            ha="right",
            va="center",
            fontsize=8.5,
            color=MUTED,
        )
        ax.text(
            s["both"] + 1.4,
            yy,
            f"{s['both']:.0f}%",
            ha="left",
            va="center",
            fontsize=8.5,
            color=INK,
            fontweight="bold",
        )
    ax.set_yticks(y, labels)
    ax.get_yticklabels()[-1].set_fontweight("bold")
    lo = min(r["score"]["baseline"] for r in rows) * 100
    ax.set_xlim(max(0, lo - 9), 106)
    ax.set_xlabel("Mutation score (%)")
    ax.grid(axis="x", color=GRID, lw=0.7)
    ax.set_axisbelow(True)
    handles = [
        plt.Line2D([], [], marker="o", ls="", color=c, markersize=6.5, label=n)
        for c, n in (
            (BASE, "upstream suite"),
            (SPEC, "+ specification track"),
            (LLM, "+ LLM track"),
            (BOTH, "+ all our tests"),
        )
    ]
    ax.legend(
        handles=handles,
        loc="lower center",
        bbox_to_anchor=(0.5, 1.0),
        ncol=4,
        frameon=False,
        fontsize=8.5,
        handletextpad=0.2,
        columnspacing=1.4,
    )
    save(fig, "scores")


def survivor_fate(summary: dict) -> None:
    """What happened to the baseline survivors of each target module."""
    mods = list(summary["targets"])
    parts = [
        ("killed by both tracks", "shared", BOTH),
        ("specification track only", "spec_only", SPEC),
        ("LLM track only", "llm_only", LLM),
        ("review follow-up only", "review_only", REVIEW),
    ]
    fig, ax = plt.subplots(figsize=(6.7, 2.9))
    y = list(range(len(mods)))[::-1]
    left = [0] * len(mods)
    for name, key, color in parts:
        vals = [summary["targets"][m]["killed_survivors"][key] for m in mods]
        ax.barh(y, vals, left=left, color=color, height=0.62, label=name, edgecolor="white", lw=1)
        for yy, v, l0 in zip(y, vals, left):
            if v >= 2:
                ax.text(
                    l0 + v / 2, yy, str(v), ha="center", va="center", color="white", fontsize=8.5
                )
        left = [a + b for a, b in zip(left, vals)]
    for name, cats, color in (
        ("equivalent", True, "#d0d0cb"),
        ("not killed", False, "#f0f0ec"),
    ):
        vals = []
        for m in mods:
            rem = summary["targets"][m]["remaining"]
            vals.append(sum(v for k, v in rem.items() if k.startswith("equivalent") == cats))
        ax.barh(y, vals, left=left, color=color, height=0.62, label=name, edgecolor="white", lw=1)
        for yy, v, l0 in zip(y, vals, left):
            if v >= 2:
                ax.text(l0 + v / 2, yy, str(v), ha="center", va="center", color=INK, fontsize=8.5)
        left = [a + b for a, b in zip(left, vals)]
    ax.set_yticks(y, mods)
    ax.set_xlabel("Mutants that survive the upstream suite")
    ax.legend(
        loc="lower center",
        bbox_to_anchor=(0.5, 1.0),
        ncol=6,
        frameon=False,
        fontsize=7.6,
        handlelength=1.1,
        handletextpad=0.4,
        columnspacing=1.1,
    )
    ax.grid(axis="x", color=GRID, lw=0.7)
    ax.set_axisbelow(True)
    save(fig, "survivor_fate")


def llm_funnel(funnel: list[tuple[str, int]]) -> None:
    """Number of candidates left after each stage of the LLM pipeline."""
    labels = [f[0] for f in funnel][::-1]
    counts = [f[1] for f in funnel][::-1]
    fig, ax = plt.subplots(figsize=(6.7, 0.42 * len(funnel) + 0.7))
    colors = [LLM if i == 0 else "#f0b78a" for i in range(len(funnel))][::-1]
    colors[0] = BOTH
    ax.barh(labels, counts, color=colors, height=0.64)
    top = max(counts)
    for i, c in enumerate(counts):
        ax.text(c + top * 0.012, i, f"{c}  ({c / top:.0%})", va="center", fontsize=8.8, color=INK)
    ax.set_xlim(0, top * 1.16)
    ax.set_xlabel("Candidates")
    ax.grid(axis="x", color=GRID, lw=0.7)
    ax.set_axisbelow(True)
    save(fig, "llm_funnel")


def main() -> None:
    summary = load(RES / "summary.json")
    baseline_modules(summary)
    coverage_vs_mutation(summary)
    if summary["tracks"]["spec"]["tests"] or summary["tracks"]["llm"]["tests"]:
        scores(summary)
        survivor_fate(summary)
    funnel_file = RES / "llm" / "funnel.json"
    if funnel_file.exists():
        llm_funnel([tuple(x) for x in load(funnel_file)["stages"]])
    print(f"figures written to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
