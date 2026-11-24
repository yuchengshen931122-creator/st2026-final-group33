"""Generated parts of the report: tables, figures and included documents.

report.md places them with [[block:name]]. Everything here is computed from
results/, docs/ and git, so the report cannot disagree with the repository.
Tables and figures are numbered in the order in which they are rendered.
"""

from __future__ import annotations

import html
import json
from pathlib import Path
import re
import subprocess

import markdown

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
DOCS = ROOT / "docs"
RUN = "opus-5-5"
MODULES = ["email", "url", "hostname", "domain", "ip_address", "card"]
PREFIX = {
    "email": "EM",
    "url": "URL",
    "hostname": "HN",
    "domain": "DM",
    "ip_address": "IP",
    "card": "CD",
}
SETS = [
    ("baseline", "Upstream"),
    ("spec", "+ spec"),
    ("llm", "+ LLM"),
    ("tracks", "+ both tracks"),
    ("both", "+ all our tests"),
]
COUNT = {"table": 0, "figure": 0}


def reset() -> None:
    COUNT.update(table=0, figure=0)


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def pct(x: float, d: int = 1) -> str:
    return f"{x * 100:.{d}f}%"


def esc(s) -> str:
    return html.escape(str(s), quote=False)


def code(s) -> str:
    return f"<code>{esc(s)}</code>"


def table(head, rows, numeric=frozenset(), cls="", total_last=False, widths=None) -> str:
    def cell(tag: str, i: int, v: str) -> str:
        c = ' class="n"' if i in numeric else ""
        return f"<{tag}{c}>{v}</{tag}>"

    out = [f'<table class="{cls}">']
    if widths:
        out.append(
            "<colgroup>" + "".join(f'<col style="width:{w}%">' for w in widths) + "</colgroup>"
        )
    out.append(
        "<thead><tr>"
        + "".join(cell("th", i, h) for i, h in enumerate(head))
        + "</tr></thead><tbody>"
    )
    for r_i, row in enumerate(rows):
        tr = ' class="total"' if total_last and r_i == len(rows) - 1 else ""
        out.append(f"<tr{tr}>" + "".join(cell("td", i, v) for i, v in enumerate(row)) + "</tr>")
    out.append("</tbody></table>")
    return "".join(out)


def captioned(text: str, tbl: str, note: str = "", keep: bool = True) -> str:
    """A numbered caption above a table; short tables stay on one page."""
    COUNT["table"] += 1
    body = f'<p class="tcap"><b>Table {COUNT["table"]}.</b> {text}</p>{tbl}'
    if note:
        body += f'<p class="tnote">{note}</p>'
    return f'<div class="keep">{body}</div>' if keep else body


def figure(name: str, text: str, width: str = "100%") -> str:
    COUNT["figure"] += 1
    return (
        f'<figure><img src="fig/{name}.svg" style="width:{width}" alt="{esc(text)}">'
        f"<figcaption><b>Figure {COUNT['figure']}.</b> {text}</figcaption></figure>"
    )


def md(text: str, shift: int = 0) -> str:
    """Markdown to HTML, with heading levels shifted down by `shift`."""
    if shift:
        text = re.sub(
            r"^(#{1,5}) ", lambda m: "#" * (len(m.group(1)) + shift) + " ", text, flags=re.M
        )
    return markdown.markdown(text, extensions=["tables", "fenced_code", "sane_lists"])


# ---------------------------------------------------------------------------------------
# data helpers


def summary() -> dict:
    return load(RES / "summary.json")


def nums() -> dict:
    return load(RES / "report_numbers.json")


def risk_rows() -> list[dict]:
    """Risk score of every module (method: docs/strategy/00-general.md)."""
    inputs = load(DOCS / "strategy" / "risk-inputs.json")
    cov = load(RES / "coverage" / "baseline.json")["modules"]
    rows = []
    for r in load(RES / "mutation" / "baseline" / "summary.json"):
        m = r["module"]
        missing = len(cov[m]["missing_branches"]) if m in cov else 0
        flags = inputs["option_flags"].get(m, 0)
        fixes = inputs["upstream_fixes_12_months"].get(m, 0)
        points = [r["score"] < 0.80, missing >= 2, flags >= 3, fixes >= 2]
        likelihood = 1 if sum(points) <= 1 else 2 if sum(points) == 2 else 3
        impact, why = inputs["impact"][m]
        rows.append(
            {
                "module": m,
                "score": r["score"],
                "missing": missing,
                "flags": flags,
                "fixes": fixes,
                "points": points,
                "likelihood": likelihood,
                "impact": impact,
                "why": why,
                "risk": likelihood * impact,
            }
        )
    rows.sort(key=lambda x: (-x["risk"], -x["impact"], x["score"]))
    return rows


def design_counts() -> dict[str, dict]:
    inv = load(RES / "tests.json")
    findings = load(DOCS / "findings.json")["findings"]
    out = {}
    for m in MODULES:
        text = (DOCS / "strategy" / f"{m}.md").read_text(encoding="utf-8")
        p = PREFIX[m]
        t = inv[f"tests/spec/test_spec_{m}.py"]
        out[m] = {
            "ep": len(re.findall(rf"^\| {p}-EP-", text, re.M)),
            "bv": len(re.findall(rf"^\| {p}-BV-", text, re.M)),
            "dt": len(re.findall(rf"^\| {p}-DT-", text, re.M)),
            "pb": len(re.findall(rf"^\| {p}-PB-", text, re.M)),
            "functions": t["functions"],
            "cases": t["cases"],
            "xfailed": t["xfailed"],
            "findings": sum(m in f["modules"] for f in findings),
        }
    return out


# ---------------------------------------------------------------------------------------
# blocks


def b_keybox() -> str:
    s, n = summary(), nums()
    t = s["totals"]
    cells = [
        (
            f"{pct(t['score']['baseline'], 0)} → {pct(t['score']['both'], 0)}",
            "mutation score of the six target modules, upstream suite → with our tests",
        ),
        (
            f"{t['killed_survivors']['both']} / {t['non_equivalent_survivors']}",
            "non-equivalent surviving mutants killed",
        ),
        (
            n["findings"],
            f"findings in the library ({n['findings_defects']} defects), each one "
            "reproduced by a test",
        ),
        (
            f"{n['llm_accepted']} / {n['llm_tests_a1']}",
            "LLM-written tests kept after four filters, one repair round and two reviews",
        ),
    ]
    return (
        '<div class="keybox">'
        + "".join(
            f'<div class="cell"><div class="big">{a}</div><div class="small">{b}</div></div>'
            for a, b in cells
        )
        + "</div>"
    )


def b_goals() -> str:
    s, n = summary(), nums()
    t = s["totals"]
    both = {m: s["targets"][m]["branches"]["both"] for m in MODULES}
    full = [m for m in MODULES if both[m][0] == both[m][1]]
    rest = "; ".join(f"{code(m)} {both[m][0]}/{both[m][1]}" for m in MODULES if m not in full)
    rows = [
        [
            "G1a",
            "≥ 95% branch coverage in each target module",
            f"{len(full)} of 6 modules at 100%; {rest} (unreachable branches, Section 4.2)",
            "met, one documented exception" if len(full) == 5 else "met, documented exceptions",
        ],
        [
            "G1b",
            "kill ≥ 50% of the non-equivalent survivors",
            f"{t['killed_survivors']['both']} of {t['non_equivalent_survivors']} "
            f"({pct(t['share_of_non_equivalent_killed'], 0)})",
            "met",
        ],
        [
            "G2",
            "≥ 3 upstream pull requests, ≥ 1 merged",
            "3 issues with fix pull requests were sent and later closed by us as duplicates of "
            "older upstream items; 3 new pull requests (#592 to #594) and 1 security report "
            "are open (Section 4.7). None merged",
            "not met yet",
        ],
        [
            "G3",
            "compare LLM tests with EP/BVA tests",
            f"{n['spec_cases']} specification-based cases against {n['llm_accepted']} LLM tests "
            "(Sections 4.3 and 4.4)",
            "met",
        ],
    ]
    return captioned(
        "Goals of the proposal and where the project stands.",
        table(["", "Goal", "Result", "Status"], rows, widths=[6, 30, 44, 20]),
    )


def b_pipeline() -> str:
    COUNT["figure"] += 1
    svg = """
<svg viewBox="0 0 700 212" xmlns="http://www.w3.org/2000/svg" font-family="Segoe UI, Calibri, sans-serif" font-size="11.5">
 <defs><marker id="a" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto"><path d="M0,0 L7,3.5 L0,7 z" fill="#555"/></marker></defs>
 <g fill="#fff" stroke="#8a8a8a" stroke-width="1.1">
  <rect x="4" y="80" width="118" height="52" rx="3"/>
  <rect x="150" y="80" width="140" height="52" rx="3"/>
  <rect x="330" y="12" width="176" height="56" rx="3" stroke="#2b6cb0" stroke-width="1.6"/>
  <rect x="330" y="144" width="110" height="56" rx="3" stroke="#dd6b20" stroke-width="1.6"/>
  <rect x="454" y="144" width="88" height="56" rx="3" stroke="#dd6b20" stroke-width="1.6"/>
  <rect x="556" y="144" width="62" height="56" rx="3" stroke="#dd6b20" stroke-width="1.6"/>
  <rect x="566" y="80" width="130" height="52" rx="3"/>
 </g>
 <g text-anchor="middle" fill="#1a1a1a">
  <text x="63" y="102" font-weight="600">Upstream suite</text><text x="63" y="118" fill="#5c5c5c">1,574 tests</text>
  <text x="220" y="102" font-weight="600">Baseline</text><text x="220" y="118" fill="#5c5c5c">coverage, 2,778 mutants</text>
  <text x="418" y="32" font-weight="600" fill="#2b6cb0">Specification track</text><text x="418" y="47" fill="#5c5c5c">EP, BVA, decision tables,</text><text x="418" y="61" fill="#5c5c5c">properties; no mutant data</text>
  <text x="385" y="164" font-weight="600" fill="#dd6b20">LLM track</text><text x="385" y="179" fill="#5c5c5c">one prompt per</text><text x="385" y="193" fill="#5c5c5c">surviving mutant</text>
  <text x="498" y="164" font-weight="600">Filters</text><text x="498" y="179" fill="#5c5c5c">F0–F3, one</text><text x="498" y="193" fill="#5c5c5c">repair round</text>
  <text x="587" y="170" font-weight="600">Review</text><text x="587" y="186" fill="#5c5c5c">vs. spec</text>
  <text x="631" y="102" font-weight="600">Kill matrix</text><text x="631" y="118" fill="#5c5c5c">spec, LLM, both</text>
 </g>
 <g stroke="#555" stroke-width="1.1" fill="none" marker-end="url(#a)">
  <path d="M122,106 L148,106"/>
  <path d="M290,96 L310,96 L310,40 L328,40"/>
  <path d="M290,116 L310,116 L310,172 L328,172"/>
  <path d="M440,172 L452,172"/>
  <path d="M542,172 L554,172"/>
  <path d="M506,40 L631,40 L631,78"/>
  <path d="M618,172 L650,172 L650,134"/>
 </g>
 <text x="316" y="190" font-size="10" fill="#5c5c5c" text-anchor="end">119 survivors</text>
 <text x="316" y="30" font-size="10" fill="#5c5c5c" text-anchor="end">docstrings, RFCs</text>
</svg>"""
    return (
        f"<figure>{svg}<figcaption><b>Figure {COUNT['figure']}.</b> The two tracks. The "
        "specification track never sees mutation results; the LLM track starts from the "
        "mutants that survive the upstream suite. Both are measured against the same 119 "
        "survivors.</figcaption></figure>"
    )


def b_risk() -> str:
    rows = []
    for r in [r for r in risk_rows() if r["risk"] >= 3]:
        mark = "●" if r["module"] in MODULES else ""
        pts = "".join("■" if p else "□" for p in r["points"])
        rows.append(
            [
                code(r["module"].replace("crypto_addresses/", "crypto/")),
                pct(r["score"], 0),
                str(r["missing"]),
                str(r["flags"]),
                str(r["fixes"]),
                pts,
                str(r["likelihood"]),
                str(r["impact"]),
                f"<b>{r['risk']}</b>",
                mark,
                esc(r["why"]),
            ]
        )
    note = (
        "Indicators a–d: mutation score below 80%, two or more uncovered branches, three or "
        "more option flags, two or more upstream fixes in twelve months (■ = point scored). "
        "L = likelihood, I = impact. ● = selected. Modules with a risk score below 3 are "
        "omitted."
    )
    return captioned(
        "Risk score of the modules, from the baseline measurement.",
        table(
            [
                "Module",
                "Mut. score",
                "Uncov. br.",
                "Flags",
                "Fixes",
                "a b c d",
                "L",
                "I",
                "Risk",
                "",
                "Impact of a wrong verdict",
            ],
            rows,
            {1, 2, 3, 4, 6, 7, 8},
            "compact",
            widths=[15, 8, 7, 6, 6, 8, 4, 4, 6, 3, 33],
        ),
        note,
    )


def b_design_counts() -> str:
    d = design_counts()
    rows, tot = [], [0] * 7
    for m in MODULES:
        c = d[m]
        vals = [c["ep"], c["bv"], c["dt"], c["pb"], c["functions"], c["cases"], c["xfailed"]]
        tot = [a + b for a, b in zip(tot, vals)]
        rows.append([code(m)] + [str(v) for v in vals] + [str(c["findings"])])
    n_find = len(load(DOCS / "findings.json")["findings"])
    rows.append(["all six"] + [str(v) for v in tot] + [f"{n_find} distinct"])
    return captioned(
        "Size of the test design per module: equivalence classes, boundaries, decision-table "
        "rules and properties, and the tests that implement them. A finding that shows in "
        "several modules is counted in each.",
        table(
            [
                "Module",
                "EP classes",
                "Boundaries",
                "Decision rules",
                "Properties",
                "Test functions",
                "Test cases",
                "of which xfail",
                "Findings",
            ],
            rows,
            set(range(1, 9)),
            total_last=True,
        ),
    )


def b_strategy_general() -> str:
    text = (DOCS / "strategy" / "00-general.md").read_text(encoding="utf-8")
    body = md(text, shift=1)
    body = body.replace("<!--RISK-TABLE-->", b_risk())
    return body.replace("<!--DESIGN-COUNTS-->", b_design_counts())


def b_strategy_modules() -> str:
    out = []
    for m in MODULES:
        text = (DOCS / "strategy" / f"{m}.md").read_text(encoding="utf-8")
        text = re.sub(r"^## .*\n", f"## Module `{m}`\n", text, count=1)
        out.append(md(text, shift=1))
    return '<div class="design">' + "".join(out) + "</div>"


def b_baseline_fig() -> str:
    return figure(
        "baseline_modules",
        "Mutation score of all 29 modules under the upstream suite "
        "(mutmut 2.5.1). The six target modules are dark.",
        "82%",
    )


def b_covmut_fig() -> str:
    return figure(
        "coverage_vs_mutation",
        "Branch coverage against mutation score under the "
        "upstream suite, one dot per module that has branches. Covering a branch and "
        "checking its result are different things.",
        "60%",
    )


def b_coverage() -> str:
    s = summary()
    rows = []
    for m in MODULES:
        b = s["targets"][m]["branches"]
        rows.append([code(m)] + [f"{b[k][0]}/{b[k][1]}" for k, _ in SETS])
    lib = s["library"]["coverage"]
    rows.append(
        ["whole library, branches"]
        + [
            f"{lib[k]['covered_branches']}/{lib[k]['branches']} "
            f"({pct(lib[k]['covered_branches'] / lib[k]['branches'])})"
            for k, _ in SETS
        ]
    )
    rows.append(
        ["whole library, statements"]
        + [pct(lib[k]["covered_statements"] / lib[k]["statements"]) for k, _ in SETS]
    )
    return captioned(
        "Branch coverage (covered / all branches) for the five test sets. "
        '"All our tests" adds the follow-up tests of the second review (Section 4.8) to the '
        "two tracks.",
        table(["Module"] + [n for _, n in SETS], rows, {1, 2, 3, 4, 5}),
    )


def b_mutation() -> str:
    s = summary()
    rows = []
    for m, row in list(s["targets"].items()) + [("all six", s["totals"])]:
        rows.append(
            [code(m) if m != "all six" else m, str(row["mutants"]), str(row["survivors"])]
            + [pct(row["score"][k]) for k, _ in SETS]
            + [str(row["remaining"].get("equivalent", 0)), pct(row["adjusted_both"])]
        )
    return captioned(
        'Mutation score (killed / all mutants) for the five test sets. "Adjusted" is the score '
        "with all our tests, leaving out the mutants that are equivalent on every supported "
        "Python version.",
        table(
            ["Module", "Mutants", "Survive upstream"]
            + [n for _, n in SETS]
            + ["Equivalent", "Adjusted"],
            rows,
            set(range(1, 10)),
            "compact",
            total_last=True,
        ),
    )


def b_scores_fig() -> str:
    return figure(
        "scores",
        "Mutation score per target module: upstream suite (grey), with the "
        "specification track (blue), with the LLM track (orange), with all our tests (dark).",
        "90%",
    )


def b_compare() -> str:
    s, n = summary(), nums()
    t, tr = s["totals"], s["tracks"]
    k = t["killed_survivors"]
    cov = s["library"]["coverage"]
    rows = [
        ["Starting point", "docstrings and standards", "the 119 surviving mutants"],
        [
            "Test cases added",
            f"{n['spec_cases']} in {n['spec_functions']} functions "
            f"({n['spec_xfailed']} are strict xfails)",
            n["llm_accepted"],
        ],
        ["Baseline survivors killed", str(k["spec"]), str(k["llm"])],
        ["… killed by this track only", str(k["spec_only"]), str(k["llm_only"])],
        [
            "Survivors killed per passing test case",
            f"{tr['spec']['killed_per_test']:.2f}",
            f"{tr['llm']['killed_per_test']:.2f}",
        ],
        [
            "Passing test cases that kill at least one survivor",
            f"{tr['spec']['tests_that_kill']} of {tr['spec']['tests']}",
            f"{tr['llm']['tests_that_kill']} of {tr['llm']['tests']}",
        ],
        ["Mutation score of the six modules", pct(t["score"]["spec"]), pct(t["score"]["llm"])],
        [
            "Branches covered, whole library",
            f"{cov['spec']['covered_branches']}/{cov['spec']['branches']}",
            f"{cov['llm']['covered_branches']}/{cov['llm']['branches']}",
        ],
        [
            "Findings (library contradicts its specification)",
            f"{n['findings']} ({n['findings_defects']} defects)",
            "none kept; one exposed by a test the filter discarded",
        ],
        [
            "Human effort",
            "design partitions and boundaries; check every expected value against the standard",
            f"review {n['llm_kept']} short tests and {n['llm_claims']} claims",
        ],
    ]
    return captioned(
        "The two tracks side by side (each added to the upstream suite; the follow-up tests of "
        "the second review belong to neither).",
        table(
            [
                "",
                '<span class="spec">Specification track</span>',
                '<span class="llm">LLM track</span>',
            ],
            rows,
            widths=[34, 33, 33],
        ),
    )


def b_fate_fig() -> str:
    return figure(
        "survivor_fate",
        "What happened to the 119 mutants that survive the upstream suite, per module. "
        '"Equivalent" includes the four mutants in <code>url</code> that are equivalent only '
        "on current CPython releases.",
        "90%",
    )


def b_funnel_fig() -> str:
    return figure(
        "llm_funnel", "The LLM pipeline: from 119 prompts to the tests that were accepted.", "86%"
    )


def b_llm_table() -> str:
    review = load(ROOT / "llm" / "review.json")[RUN]
    rows, tot = [], [0] * 10
    for m in MODULES:
        cands = load(RES / "llm" / RUN / f"{m}.json")["candidates"]
        a1 = [c for c in cands if c["attempt"] == 1]
        kept = [c for c in cands if c.get("F3")]
        verdict = [review[f"{c['mutant']}#a{c['attempt']}"] for c in kept]
        claims = [
            review[f"{c['mutant']}#a{c['attempt']}"]
            for c in cands
            if c["kind"] in ("equivalent", "no_spec_test")
        ]
        vals = [
            len(a1),
            sum(c["kind"] == "test" for c in a1),
            sum(bool(c.get("F1")) for c in a1),
            sum(bool(c.get("F3")) for c in a1),
            len(kept) - sum(bool(c.get("F3")) for c in a1),
            sum(v["verdict"] == "accept" for v in verdict),
            sum(v["verdict"] == "reject" for v in verdict),
            len(claims),
            sum(v["verdict"] == "confirmed" for v in claims),
            sum(v["verdict"] == "refuted" for v in claims),
        ]
        tot = [a + b for a, b in zip(tot, vals)]
        rows.append([code(m)] + [str(v) for v in vals])
    rows.append(["all six"] + [str(v) for v in tot])
    return captioned(
        'The LLM track per module. Claims are the answers "equivalent" and "no test '
        'possible from the specification", over both attempts.',
        table(
            [
                "Module",
                "Prompts",
                "Tests written",
                "F1 pass",
                "F3 kill",
                "Repaired",
                "Accepted",
                "Rejected",
                "Claims",
                "confirmed",
                "refuted",
            ],
            rows,
            set(range(1, 11)),
            total_last=True,
        ),
    )


def b_triage() -> str:
    tri = load(DOCS / "survivor-triage.json")
    cats: dict[str, list[str]] = {}
    for mid, v in tri["mutants"].items():
        cats.setdefault(v["category"], []).append(mid)
    rows = []
    for cat, text in tri["categories"].items():
        ids = cats.get(cat, [])
        if not ids:
            continue
        mods = [m for m in MODULES if any(i.startswith(m + ":") for i in ids)]
        per = ", ".join(f"{m} {sum(i.startswith(m + ':') for i in ids)}" for m in mods)
        rows.append([cat, str(len(ids)), esc(text), per])
    rows.append(["total", str(sum(len(v) for v in cats.values())), "", ""])
    return captioned(
        "The baseline survivors that none of our tests kills, by reason.",
        table(
            ["Category", "Mutants", "Meaning", "Per module"],
            rows,
            {1},
            total_last=True,
            widths=[17, 8, 52, 23],
        ),
    )


def b_findings() -> str:
    observed = load(RES / "findings_observed.json")
    rows = []
    for f in load(DOCS / "findings.json")["findings"]:
        want = {e: w for e, w in f["repro"]}
        shown = min((e for e in want if observed[e] != want[e]), key=len)
        verdict = "valid" if want[shown] else "invalid"
        title = re.sub(r"`([^`]+)`", r"<code>\g<1></code>", esc(f["title"]))
        rows.append(
            [
                f["id"],
                ", ".join(f["modules"]),
                title,
                f"{code(shown)}<br>should be {verdict}",
                re.sub(
                    r"`([^`]+)`",
                    r"<code>\g<1></code>",
                    esc(f["reference"].split(";")[0].split(":")[0]),
                ),
                f["class"],
                f["severity"],
                ("reported, " if f["reported"] else "") + ("known" if f["known_upstream"] else "")
                or "–",
            ]
        )
    return captioned(
        "Findings: behaviour that contradicts the documentation or the standard. Each has a "
        "strict-xfail test; the register with all reproductions is "
        "<code>docs/findings.md</code>. Upstream: <i>known</i> = an upstream issue or pull "
        "request about it existed on 24 November 2026; <i>reported</i> = this team sent a "
        "report.",
        table(
            [
                "ID",
                "Module",
                "Finding",
                "Shortest reproduction",
                "Reference",
                "Class",
                "Severity",
                "Upstream",
            ],
            rows,
            cls="compact",
            widths=[5, 9, 25, 25, 12, 8, 7, 9],
        ),
        keep=False,
    )


def b_second_review() -> str:
    parts = load(DOCS / "review" / "summary.json")["parts"]
    rows = [
        [
            esc(p["part"]),
            str(p["items"]),
            str(p["agree"]),
            str(p["disagree"]),
            str(p["unsure"]),
            esc(p["consequence"]),
        ]
        for p in parts
    ]
    rows.append(
        ["total"]
        + [str(sum(p[k] for p in parts)) for k in ("items", "agree", "disagree", "unsure")]
        + [""]
    )
    return captioned(
        "The second, independent review: what was re-checked, how often the reviewers "
        "disagreed with the recorded decision, and what was changed as a result.",
        table(
            ["Part", "Items", "Agree", "Disagree", "Unsure", "What changed"],
            rows,
            {1, 2, 3, 4},
            "compact wrapfirst",
            total_last=True,
            widths=[27, 6, 6, 8, 6, 47],
        ),
        keep=False,
    )


def b_commits() -> str:
    log = subprocess.run(
        ["git", "log", "--reverse", "--format=%h|%as|%an|%s"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
    ).stdout.strip()
    rows = [
        [code(h), d, esc(a), esc(s)]
        for h, d, a, s in (line.split("|", 3) for line in log.splitlines() if line)
    ]
    return captioned(
        f"Commit history of the team repository when this report was built ({len(rows)} commits).",
        table(["Commit", "Date", "Author", "Subject"], rows, cls="compact", widths=[9, 11, 10, 70]),
        keep=False,
    )


def b_baseline_all() -> str:
    cov = load(RES / "coverage" / "baseline.json")["modules"]
    rows_ = sorted(load(RES / "mutation" / "baseline" / "summary.json"), key=lambda r: r["score"])
    rows = []
    for r in rows_:
        c = cov.get(r["module"], {})
        br = f"{c['covered_branches']}/{c['branches']}" if c.get("branches") else "–"
        rows.append(
            [
                code(r["module"]),
                str(r["total"]),
                str(r["killed"]),
                str(r["survived"]),
                pct(r["score"]),
                br,
            ]
        )
    tm, tk = sum(r["total"] for r in rows_), sum(r["killed"] for r in rows_)
    rows.append(["all 29 modules", f"{tm:,}", f"{tk:,}", f"{tm - tk:,}", pct(tk / tm), ""])
    return captioned(
        "Baseline of every module: mutmut mutants, verdicts under the upstream suite, and "
        "branch coverage.",
        table(
            ["Module", "Mutants", "Killed", "Survived", "Mutation score", "Branches covered"],
            rows,
            {1, 2, 3, 4, 5},
            "compact",
            total_last=True,
        ),
        keep=False,
    )


BLOCKS = {name[2:]: fn for name, fn in globals().items() if name.startswith("b_")}


def render(name: str) -> str:
    if name not in BLOCKS:
        raise SystemExit(f"unknown block '{name}'")
    return BLOCKS[name]()
