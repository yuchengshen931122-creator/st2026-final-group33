# Progress log

What was done, when, and where the evidence is. Dates are the real dates of the work.

| Date | Step | Evidence |
|---|---|---|
| 2026-11-09 | Proposal: topic, goals G1–G3, plan, division of work, timeline | [`docs/proposal/Group33_proposal.pdf`](proposal/Group33_proposal.pdf) |
| 2026-11-21 | First iteration (exploratory, archived): measured the library with Cosmic Ray, wrote a first set of tests, found three defects and reported them upstream with fix pull requests | upstream issues [#582](https://github.com/python-validators/validators/issues/582), [#583](https://github.com/python-validators/validators/issues/583), [#584](https://github.com/python-validators/validators/issues/584); pull requests [#585](https://github.com/python-validators/validators/pull/585), [#586](https://github.com/python-validators/validators/pull/586), [#587](https://github.com/python-validators/validators/pull/587) |
| 2026-11-23 | Decision to redo the implementation: the first iteration had replaced mutmut (promised in the proposal) by another tool, and its report and slides were hard to read. Work restarted in this repository; plan entered as issues #1–#19 in five milestones | issues, milestones |
| 2026-11-23 | Repository with the upstream library pinned as a submodule; measurement pipeline on the mutmut 2.5.1 engine; baseline of all 29 modules (2,778 mutants); cross-check against `mutmut run` | PR #20, `results/mutation/baseline/`, `results/crosscheck.json` |
| 2026-11-23 | Test strategy: risk assessment of all modules, choice of six target modules, test design techniques, oracle policy | PR #27, `docs/strategy/00-general.md` |
| 2026-11-23 | Specification track: test design and 864 test cases for `email`, `url`, `hostname`, `domain`, `ip_address`, `card`; 26 raw findings | PRs #21–#26, `docs/strategy/`, `tests/spec/` |
| 2026-11-23 | LLM track: prompt template, generation, filters F0–F3, repair round; run with Claude Opus 5.5 (119 prompts); review of 70 tests and 49 claims; 57 tests accepted | PRs #28, #29, `llm/`, `tests/llm/` |
| 2026-11-23 | Evaluation: kill matrix (69 of 119 survivors killed), coverage for the four test sets, triage of the 50 remaining survivors, findings register with 21 findings | PR #30, `results/`, `docs/findings.md`, `docs/survivor-triage.json` |
| 2026-11-23 | Final report, assembled Test Strategy Document, slides, demo | PRs #31, #32, `report/`, `slides/`, `demo/` |
| 2026-11-24 | Finding F-09 (`private=False` ignored for IPv6 hosts) raised upstream through the channel named in the project's security policy | upstream discussion [#591](https://github.com/python-validators/validators/discussions/591) |

## Test results over time

| Test set | Mutants killed in the six target modules (of 423) | Mutation score | Branches covered, whole library |
|---|---|---|---|
| upstream suite (baseline) | 304 | 71.9% | 258/306 |
| + specification track | 355 | 83.9% | 268/306 |
| + LLM track | 369 | 87.2% | 266/306 |
| + both | 373 | 88.2% (95.6% without 33 equivalent mutants) | 268/306 |

CI on `main` re-runs the kill matrix on Linux and fails if fewer survivors are killed than
recorded; the run after the last merge reproduced 69 of 119.

## Open

- Team review and sign-off of the review decisions, findings and equivalence verdicts: issue #19, guide in [`docs/TEAM_REVIEW.zh-TW.md`](TEAM_REVIEW.zh-TW.md).
- Upstream: the three pull requests and discussion #591 are waiting for a maintainer. The
  remaining findings are in `docs/findings.md`, ready to be reported in small batches.
- The GitHub token used for this work has no `project` scope, so the plan is kept as
  issues and milestones instead of a Projects board.
