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
| 2026-11-24 | Reproduction from a fresh clone in a fresh virtual environment: lint, 921 test cases, 21 findings, kill matrix (69 of 119), coverage, cross-check with `mutmut run` and the full baseline (2,778 of 2,778 verdicts identical) | `python -m pipeline.*` as listed in the README; CI run on `main` |
| 2026-11-24 | Second, independent review by two fresh AI agent sessions (measurement and survivors; findings, upstream reports, LLM test review, test design): 188 items checked, 20 disagreements, 3 unsure | `docs/review/mutation-review.md`, `docs/review/findings-and-llm-review.md` |
| 2026-11-24 | Follow-up of the review: 4 more LLM tests rejected and the same assertions removed from the specification track; 7 follow-up tests (`tests/review/`) kill 8 more survivors; 4 equivalence verdicts limited to current CPython; findings F-01, F-02, F-06, F-21 corrected; 8 findings marked as known upstream; three duplicate drafts deleted; cross-check made mutant by mutant and re-run (140 of 140 identical); report and slides rebuilt | `docs/review/summary.json`, `llm/REVIEW.md`, `docs/findings.md`, `docs/upstream/README.md`, `results/crosscheck.json` |
| 2026-11-24 | Upstream corrections posted: our three duplicate issue and pull-request pairs (#582/#585, #583/#586, #584/#587) closed with comments that point to the older items and name the two faults; history added to discussion #591 | `docs/upstream/corrections.md` |
| 2026-11-24 | Three upstream fixes prepared on local branches (F-09 `private` for IPv6 hosts; F-13 IDN labels with an edge hyphen; F-11 and F-12 card number length), each with tests, checked with upstream's pytest, Ruff, Pyright and Bandit, and tested for merge conflicts with the open upstream pull requests | `docs/upstream/prepared/` |
| 2026-11-24 | The three prepared fixes opened upstream: #592 (F-09), #593 (F-13), #594 (F-11, F-12); upstream's CI waits for a maintainer's approval | [#592](https://github.com/python-validators/validators/pull/592), [#593](https://github.com/python-validators/validators/pull/593), [#594](https://github.com/python-validators/validators/pull/594), `docs/upstream/README.md` |
| 2026-12-04 | The presentation is moved to 8 December. Final checks: 謝宜宸 and 曾彥熹 each directed an AI session for their part of the team guide (cross-check and kill matrix re-run in a fresh clone; twelve survivors spot-checked; findings and LLM review re-checked; 32 design rows traced, seven documentation fixes, three proposals decided by the group leader) | PR #40, `docs/review/xie-yichen-checks.md`, `docs/review/zeng-yanxi-checks.md` |
| 2026-12-04 | The three upstream branches pass upstream's suite on Python 3.11 to 3.14; the four url mutants measured on eight real CPython releases; the cross-check with `mutmut run` extended to all six modules (two faults of the cross-check script fixed); the runner no longer counts an interrupted session as a kill; one boundary test added (EM-BV-08, 62 characters); future work added to the report and the slides; speaker notes for all three presenters | `results/url_bracket_versions.json`, `results/crosscheck.json`, `slides/notes/` |
| 2026-12-04 | Upstream, with the account owner's approval: the tests suggested in the review of #592 pushed to #592 (`38f7e44`, passes on Python 3.11 to 3.14); both contributor reviews answered | [#592](https://github.com/python-validators/validators/pull/592#issuecomment-7415667288), [#594](https://github.com/python-validators/validators/pull/594#issuecomment-7415667904) |
| 2026-12-04 | Discussion #591 points to the fix, pull request #592 | [comment](https://github.com/python-validators/validators/discussions/591#discussioncomment-20140249) |
| 2026-12-05 | Demo recorded for the presentation: one real run of `python demo/demo.py --delay 8`, output stored with time stamps and rendered to a 50-second video, embedded in the Demo slide (checked in PowerPoint) | `demo/demo.mp4`, `demo/recording.json`, `demo/record_video.py` |
| 2026-12-05 | Subtitles in Traditional Chinese added to the demo video, one per step, each shown when its step's output appears (video 53 s; same recording) | `demo/demo.mp4`, `demo/demo.zh-TW.srt` |
| 2026-12-27 | Report checked against the course guidelines and revised: structure of Section 4.7 (contribution log, interaction, impact), AI process statement with two prompts, reflections, single spacing; detail tables moved to appendices, main text from 24 to 16 pages; state of the upstream reviews updated | `report/`, `docs/upstream/review-replies.md` |

## Test results over time

| Test set | Mutants killed in the six target modules (of 423) | Mutation score | Branches covered, whole library |
|---|---|---|---|
| upstream suite (baseline) | 304 | 71.9% | 258/306 |
| + specification track | 355 | 83.9% | 268/306 |
| + LLM track | 365 | 86.3% | 266/306 |
| + both tracks | 371 | 87.7% | 268/306 |
| + all our tests (with the review follow-up tests) | 379 | 89.6% (96.2% without the 29 equivalent mutants) | 270/306 |

Before the second review the figures were 369 for the LLM track and 373 for both tracks
(88.2%): four LLM tests have since been rejected, and the follow-up tests were added.

CI on `main` re-runs the kill matrix on Linux and fails if a survivor that is recorded as
killed is not killed any more.

## Open

- Upstream: pull requests #592, #593 and #594 and discussion #591 wait for a maintainer;
  goal G2 (one merged) depends on that.
- No review decision has been confirmed by hand by a team member. The second review was
  made by AI agents (`docs/review/`); [`docs/TEAM_REVIEW.zh-TW.md`](TEAM_REVIEW.zh-TW.md)
  says how a member can spot-check and record it under their own name (issue #19).
- The GitHub token used for this work has no `project` scope, so the plan is kept as
  issues and milestones instead of a Projects board.
