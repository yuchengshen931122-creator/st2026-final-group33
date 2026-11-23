## Scope and test basis

**Test items.** Six modules of `python-validators/validators` at commit `22786cc`
(release 0.36.0): `email`, `url`, `hostname`, `domain`, `ip_address` (`ipv4`, `ipv6`) and
`card` (`card_number` and eight brand validators). Every function takes a string and
returns `True` or a falsy `ValidationError`.

**Test level and type.** Unit tests of the public functions. The specification track is
black-box: tests are derived from the documentation and the standards, not from the code.
The LLM track is white-box: tests are derived from mutants of the code.

**Test basis.** What the library is supposed to do is taken from three sources, in this
order of authority: (1) the function docstrings, (2) the standards the docstrings and
source comments cite, (3) the existing upstream tests, which record the maintainers'
intent where the first two are silent.

| Module | Standards used as test basis |
|---|---|
| `email` | RFC 5321 §4.1.2, §4.1.3, §4.5.3.1; RFC 5322 §3.2.3, §3.2.4, §3.4.1 |
| `url` | RFC 3986 §2.1, §3.1–3.5; RFC 8089 (file scheme) |
| `hostname` | RFC 952; RFC 1123 §2.1; RFC 1034 §3.1; RFC 1035 §2.3.4; RFC 2782; RFC 3986 §3.2.2–3.2.3 |
| `domain` | RFC 1034 §3.5; RFC 1035 §2.3.4; RFC 1123 §2.1; RFC 3696 §2; RFC 2782; RFC 3490 / RFC 5891 (IDNA); IANA TLD list |
| `ip_address` | RFC 791; RFC 4632 §3.1; RFC 4291 §2.2–2.3; RFC 5952; RFC 1918; RFC 3927; RFC 1122; RFC 5771 |
| `card` | ISO/IEC 7812-1 (PAN format, Luhn check digit, Annex B); published issuer ranges |

**Out of scope.** The other 23 modules (they are measured in the baseline only),
performance, packaging and documentation, and anything that needs the network. Defects
are reported upstream, not fixed in our copy.

## Risk assessment

**Method.** Risk = likelihood × impact, each on a scale of 1 to 3, scored for every module
of the library before any test was written.

*Likelihood* that a module hides a defect is scored from four indicators that can be
checked, one point each: (a) the upstream suite kills less than 80% of the module's
mutants; (b) at least two branches are not covered; (c) the function has three or more
option flags that interact; (d) upstream fixed at least two bugs in the module in the
last twelve months. Zero or one point gives likelihood 1, two points 2, three or four
points 3.

*Impact* is what a wrong verdict costs the application that calls the validator:
3 if the verdict guards a security or money decision (who may log in, which host a server
may contact, payment data), 2 if it protects data quality, 1 for format helpers.

<!--RISK-TABLE-->

**Selection.** The four modules with the highest score (`url`, `domain`, `email`,
`hostname`, all 9) and `ip_address` (6) were selected by rank. `uri` and `eth_address`
also score 6; `uri` mostly hands its input to `url` and `email`, and `eth_address` needs
an optional third-party package and chain-specific rules we could not check against an
authoritative specification, so `ip_address`, whose `private` flag is used as a security
filter, was preferred. The sixth module, `card`, was chosen **against** the ranking, on
purpose: it has the highest mutation score of all payment-related modules (98.8%) and
is our control for the question "is a module with almost no surviving mutants well
tested?". It also is the checksum validator for which the proposal promised
property-based tests.

**Product risks and the tests that address them.**

| # | Risk | Addressed by |
|---|---|---|
| R1 | An invalid value is accepted (false accept): bad data, injection, a request to an internal host | invalid equivalence classes, one per rule of the grammar; boundary values just outside each limit |
| R2 | A valid value is rejected (false reject): a real user or address is locked out | valid classes for every form the standard allows, including rare ones (quoted local parts, address literals, 63-character labels) |
| R3 | A limit is off by one (lengths 63/64/253, ports 0–65535, prefix 32/128, issuer ranges) | three-value boundary analysis for every ordered limit |
| R4 | Flags interact in a way nobody tested (`url` has ten) | decision tables per function |
| R5 | Unicode look-alikes pass as ASCII (fullwidth digits, IDNA mapping) | dedicated classes for non-ASCII digits and letters |
| R6 | A check exists but nothing verifies it (surviving mutants) | mutation-guided tests of the LLM track |
| R7 | A later upstream change silently reverts a behaviour | every test runs in CI; findings are pinned by strict-xfail tests |

## Test design techniques

**Equivalence partitioning (EP).** For each function the input is described by
independent *characteristics* (for `email`: number of `@`, form of the local part, its
characters, its length, form of the domain part, each flag). Each characteristic is cut
into blocks that the specification treats alike; every block becomes an equivalence class
with an id such as `EM-EP-07`, one representative value and an expected verdict. Invalid
classes are tested one at a time, so that a rejection has only one possible reason.
Classes the upstream suite already covers are marked and not repeated.

**Boundary value analysis (BVA).** Every ordered limit in the test basis gets three
values: just inside, on the limit, just outside. Example, `EM-BV-02`: RFC 5321 §4.5.3.1.1
limits the local part to 64 octets, so the tests use 63, 64 and 65 characters and expect
valid, valid, invalid. For ranges with two ends both ends are treated this way, e.g. the
private block 172.16.0.0/12 in `ip_address`: 172.15.255.255, 172.16.0.0, 172.31.255.255,
172.32.0.0.

**Decision tables.** Where flags interact, the combinations are listed as rules. Example
from `hostname` (18 rules, `HN-DT-01`–`18`): the kind of host (simple, dotted, IPv4, IPv6)
is crossed with the flags that switch each kind off, with the presence of a port and
`may_have_port`, and with `rfc_1034` × `rfc_2782` in all four combinations.

**Property-based tests.** Where an independent oracle exists, Hypothesis generates the
inputs: the standard library `ipaddress` module for IP syntax and address classes, a Luhn
generator written for the tests for card numbers, the IANA list for top-level domains.
Example, `IP-PB-05`: `ipv4(a, private=True)` must hold exactly when `ipaddress` says the
address is loopback, link-local, reserved, unspecified or RFC 1918. All property tests run
with a fixed seed (`derandomize=True`), because a mutation score that depends on which
random examples were drawn cannot be reproduced.

**Mutation-guided tests.** EP and BVA start from the specification and cannot see
whether the *existing code* is exercised. The LLM track starts from the other end: one
test per mutant that the upstream suite does not kill. It is described in the Approach
section; here it matters as the technique that addresses risk R6.

## Test oracle and handling of disagreements

The expected result of a test comes from the test basis, never from running the code.
When the library disagrees with the test basis, the test still asserts the specified
behaviour and is marked `xfail(strict=True)` with the id of a finding. Such a test
documents the defect, keeps the suite green, and fails loudly on the day upstream fixes
the behaviour, which tells us to remove the marker. A finding is recorded only when the
standard is unambiguous; where the documentation is silent or two standards disagree,
nothing is asserted and the case is listed under "open questions" of the module. Findings
are classified as *defect* (contradicts the documentation or the standard, and nothing
indicates that this is intended) or *deviation* (stricter or looser than the standard where
there is evidence of a choice: an upstream test pins the behaviour, a maintainer has
confirmed it, or the code delegates or special-cases on purpose), see `docs/findings.md`.

The same rule is applied to the tests of the LLM track when they are reviewed. A second,
independent review (`docs/review/`) applied it again to both tracks and found three
verdicts that had been asserted although the test basis does not settle them: the IPv6
address literal without its `IPv6:` tag, an upper-case U-label, and a domain of one label.
Those assertions were removed from both tracks; the decisions are recorded under "open
questions" of `email` and `domain`.

## Test case design and traceability

Every parametrized case carries the id of the class, boundary, rule or property it
implements as its pytest id, e.g. `test_spec_email.py::test_returns_true_on_local_part_length[EM-BV-02-in-64]`.
A failing test therefore names the design element it belongs to, and the tables of the
per-module designs can be checked against the test files mechanically. Property tests are
not parametrized: they name their row in the docstring or in a comment above the function
(44 tests). Rows marked "yes" in the column "Covered by upstream?" are left to the upstream
suite and have no test of ours.

The follow-up tests in `tests/review/` are not part of this design. They were written after
the second review, with a surviving mutant in view, from inputs the reviewers found, and
are counted separately wherever the two tracks are compared.

<!--DESIGN-COUNTS-->

## Entry and exit criteria

**Entry.** The upstream suite passes on the pinned commit (1,574 tests); the baseline
(coverage and mutation verdicts of all mutants) is recorded.

**Exit**, taken from the goals of the proposal:

1. at least 95% branch coverage in every target module, or a written reason for each
   branch that stays uncovered;
2. at least half of the non-equivalent survivors of the target modules are killed;
3. every surviving mutant that is left has a recorded reason;
4. all tests pass (or strictly xfail) in ten consecutive runs and under the upstream lint
   rules;
5. every finding has a strict-xfail test and an entry in the findings register.

## Environment and tools

Python 3.13 on Windows 11 and on Ubuntu (GitHub Actions); pytest 9.2; coverage.py 7.17
(branch mode); mutmut 2.5.1; Hypothesis 6.170; ruff 0.17 with the upstream rule set. The
library is a git submodule pinned at one commit, tool versions are pinned in
`requirements.txt`, and every number in the report is produced by a script in `pipeline/`.
