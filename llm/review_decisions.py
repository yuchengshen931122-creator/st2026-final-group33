"""Review decisions for the LLM track (run opus-5-5), written down as data.

Every test that passed the automatic filters F0-F3 and every EQUIVALENT /
NO_SPEC_TEST claim gets a verdict and a reason. Running this script writes
llm/review.json (read by pipeline/llm_assemble.py and the report) and
llm/REVIEW.md (the same decisions as a table).

Reject codes for tests:
    R1  asserts behaviour that contradicts the standard the module follows
    R2  duplicate: same input and same assertion as a test already accepted
    R4  asserts behaviour that the specification leaves open

Verdicts for claims:
    confirmed   the reason holds (checked by reading the code and, where an input
                could tell the versions apart, with `python -m pipeline.probe`)
    refuted     a distinguishing input exists; it is given in the note

First pass by Claude Code (AI assistant) on 2026-11-23. Sign-off by the team
members is tracked in issue #19.

Usage:  python llm/review_decisions.py
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUN = "opus-5-5"

REJECT = {
    # --- R2: duplicates ------------------------------------------------------------
    "email:68.0#a1": ("R2", "same input and assertion as email:67.0"),
    "email:68.1#a1": ("R2", "same input and assertion as email:67.0"),
    "email:70.2#a1": ("R2", "same input and assertion as email:67.0"),
    "url:82.0#a1": ("R2", "same input and assertion as url:78.0"),
    "url:102.3#a1": ("R2", "same input and assertion as url:102.1"),
    "url:102.4#a1": ("R2", "same input and assertion as url:102.1"),
    "url:124.2#a2": ("R2", "same input and assertion as url:124.0 (attempt 2)"),
    "url:125.2#a1": ("R2", "same input and assertion as url:125.1"),
    "url:150.1#a1": ("R2", "same input and assertion as url:150.0"),
    "url:158.1#a1": ("R2", "same input and assertion as url:158.0"),
    # --- R1: contradicts the standard ---------------------------------------------
    "url:20.1#a1": (
        "R1",
        "asserts that a raw non-ASCII user name is valid; RFC 3986 3.2.1 requires "
        "percent-encoding in userinfo",
    ),
    "url:82.1#a1": (
        "R1",
        "asserts that a raw non-ASCII password is valid; RFC 3986 3.2.1 requires "
        "percent-encoding in userinfo",
    ),
    # --- R4: specification leaves it open -----------------------------------------
    "domain:101.0#a1": (
        "R4",
        "asserts that the TLD '1X' is valid; RFC 1123 2.1 says a TLD 'will be alphabetic', "
        "RFC 3696 2 only says 'not all-numeric'",
    ),
}

POPULAR = ["COM", "ORG", "RU", "DE", "NET", "BR", "UK", "JP", "FR", "IT"]
REFUTED = {
    f"domain:20.{i}#a1": (
        f"not equivalent: the mutant adds 'XX{tld}XX' to the popular-TLD set, so "
        f"domain('example.xx{tld.lower()}xx', consider_tld=True) becomes True (original: "
        "ValidationError). Only an input that contains the mutation marker tells them apart."
    )
    for i, tld in enumerate(POPULAR)
}

UNREACHABLE = "inside `except TypeError`, unreachable on Python >= 3.9.2 (the project needs 3.11)"
CACHE_SWITCH = "PYVLD_CACHE_TLD only switches between two ways of reading the same list"
CONFIRMED_NOTES = {
    "domain:26.0#a1": "the extra entry is the header line of _tld.txt; it contains spaces, so "
    "no label can equal it and still pass the syntax check",
    "domain:35.0#a1": CACHE_SWITCH,
    "domain:35.1#a1": CACHE_SWITCH,
    "domain:35.2#a1": CACHE_SWITCH,
    "domain:36.0#a1": "only reachable with the undocumented PYVLD_CACHE_TLD switch",
    "domain:39.0#a1": "only reachable with the undocumented PYVLD_CACHE_TLD switch",
    "domain:135.0#a1": "only the wording of the error text changes (visible as .reason; "
    "probe: DIFFERENT), and the wording is not documented",
    "hostname:40.0#a1": "probe: differs only on 'X]:80' and '[X]:80', inputs the original "
    "wrongly accepts (finding F-07)",
    "hostname:40.1#a1": "differs only on bracketed non-IPv6 hosts, which the original wrongly "
    "accepts (finding F-07)",
    "email:63.3#a2": "differs only for a 253-character name plus root dot with rfc_1034=True, "
    "where the original contradicts RFC 1035 (finding F-06)",
    "url:109.0#a2": "probe: urlsplit() raises ValueError for every malformed bracket host, so "
    "the stripped value never differs",
    "url:109.3#a2": "probe: http://[::1]]/ is rejected by urlsplit() in both versions",
    "url:125.0#a2": "probe: urlsplit() raises ValueError for every malformed bracket host",
    "url:125.3#a2": "probe: http://u@[::1]]/ is rejected by urlsplit() in both versions",
    "url:153.0#a1": UNREACHABLE,
    "url:154.0#a1": UNREACHABLE,
    "url:154.1#a1": UNREACHABLE,
    "url:154.2#a1": UNREACHABLE,
}


def main() -> None:
    tests, claims = {}, {}
    for f in sorted((ROOT / "results" / "llm" / RUN).glob("*.json")):
        if f.name in ("summary.json", "funnel.json"):
            continue
        for c in json.loads(f.read_text(encoding="utf-8"))["candidates"]:
            key = f"{c['mutant']}#a{c['attempt']}"
            if c.get("F3"):
                if key in REJECT:
                    code, note = REJECT[key]
                    tests[key] = {"verdict": "reject", "code": code, "note": note}
                else:
                    tests[key] = {"verdict": "accept"}
            elif c["kind"] in ("equivalent", "no_spec_test"):
                if key in REFUTED:
                    claims[key] = {"claim": c["kind"], "verdict": "refuted", "note": REFUTED[key]}
                else:
                    note = CONFIRMED_NOTES.get(
                        key, "the reason given by the model was checked against the source"
                    )
                    claims[key] = {"claim": c["kind"], "verdict": "confirmed", "note": note}
    unknown = (set(REJECT) - set(tests)) | ((set(REFUTED) | set(CONFIRMED_NOTES)) - set(claims))
    if unknown:
        raise SystemExit(f"decisions for unknown candidates: {sorted(unknown)}")
    out = {
        RUN: {**tests, **claims},
        "_reviewed_by": "first pass: Claude Code (AI assistant), 2026-11-23; "
        "team sign-off pending (issue #19)",
    }
    (ROOT / "llm" / "review.json").write_text(
        json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )

    rows = [
        "# Review of the LLM track (run opus-5-5)",
        "",
        "Generated by `llm/review_decisions.py`; see that file for the meaning of the codes.",
        "",
        "## Tests that passed F0-F3",
        "",
        "| Candidate | Verdict | Code | Note |",
        "|---|---|---|---|",
    ]
    for key, v in tests.items():
        rows.append(f"| `{key}` | {v['verdict']} | {v.get('code', '')} | {v.get('note', '')} |")
    rows += [
        "",
        "## EQUIVALENT and NO_SPEC_TEST claims",
        "",
        "| Candidate | Claim | Verdict | Note |",
        "|---|---|---|---|",
    ]
    for key, v in claims.items():
        rows.append(f"| `{key}` | {v['claim']} | {v['verdict']} | {v['note']} |")
    (ROOT / "llm" / "REVIEW.md").write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
    acc = sum(v["verdict"] == "accept" for v in tests.values())
    conf = sum(v["verdict"] == "confirmed" for v in claims.values())
    print(
        f"tests: {acc} accepted, {len(tests) - acc} rejected; "
        f"claims: {conf} confirmed, {len(claims) - conf} refuted"
    )


if __name__ == "__main__":
    main()
