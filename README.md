# Mutation-Guided LLM Test Generation for `validators`

NYCU Software Testing (Fall 2026) final project · **Group33**: 沈昱成 (leader), 謝宜宸, 曾彥熹
Category 1 – Open Source Testing Contribution, with the AI-Assisted Software Testing theme.

We measured the test suite of [python-validators/validators](https://github.com/python-validators/validators)
(pinned at commit `22786cc`) with mutation testing and added tests to six of its modules in
two independent ways:

- **Specification track** (`tests/spec/`): tests designed from the docstrings and the RFCs
  with equivalence partitioning, boundary value analysis, decision tables and
  property-based testing. Designed without access to mutation results.
- **LLM track** (`tests/llm/`): one prompt per mutant that survives the upstream suite; a
  generated test is kept only after four automatic filters, one repair round and a review
  against the specification.

The review decisions were then checked again by two independent AI agent sessions that
started from scratch ([`docs/review/`](docs/review/)). What they found is part of the
results: 20 of 188 recorded decisions were changed, and a few follow-up tests were added
(`tests/review/`), which belong to neither track.

**Deliverables:** [final report (PDF)](report/Group33_final_report.pdf) ·
[slides](slides/Group33_final_presentation.pptx) ·
[Test Strategy Document](docs/test-strategy.md) · [findings](docs/findings.md) ·
[review of the LLM output](llm/REVIEW.md) · [second review](docs/review/) ·
[demo](demo/README.md) ·
[progress log](docs/progress.md) · [組員複核指南](docs/TEAM_REVIEW.zh-TW.md)

## Results at a glance

- Baseline: mutmut 2.5.1 generates 2,778 mutants in 29 modules; the upstream suite
  (1,574 tests) kills 1,080. The six target modules hold 423 mutants, 119 of which survive.
- Our tests kill 75 of the 119 survivors: the two tracks 67, the follow-up tests of the
  second review 8 more. Mutation score of the six modules **71.9% → 89.6%**, and 96.2%
  once the 29 mutants that are equivalent on every supported Python version are left out
  (83% of the other survivors killed; the goal was 50%). Four of the kills happen because
  a strict-xfail test unexpectedly passes on the mutant; with passing tests alone the
  figures are 71 survivors and 88.7%.
- The LLM track kills more mutants with far fewer tests (61 survivors with 53 tests,
  against 51 with 865 specification-based cases).
- The specification track found all **21 findings** (17 defects, 4 deviations), among
  them `url(..., private=False)` accepting every IPv6 address, and three missing checks
  in `card`, the module with the best mutation score. 8 of the 21 were already known
  upstream; for those the project confirms a known problem and adds tests.
- Of 70 LLM tests that passed the filters, review rejected 17 (13 in the first review,
  4 more in the second); of 43 "equivalent mutant" claims by the model, 10 were wrong.

### Mutation score (killed / all mutants)

| Module | Mutants | Survive upstream | upstream | + spec | + llm | + both tracks | + all our tests | Equivalent | all, adjusted |
|---|---|---|---|---|---|---|---|---|---|
| `email` | 47 | 16 | 66.0% | 93.6% | 91.5% | 95.7% | 97.9% | 1 | 100.0% |
| `url` | 120 | 53 | 55.8% | 75.0% | 80.8% | 83.3% | 84.2% | 15 | 96.2% |
| `hostname` | 52 | 14 | 73.1% | 82.7% | 90.4% | 90.4% | 94.2% | 3 | 100.0% |
| `domain` | 82 | 29 | 64.6% | 70.7% | 70.7% | 72.0% | 76.8% | 8 | 85.1% |
| `ip_address` | 41 | 6 | 85.4% | 95.1% | 95.1% | 95.1% | 95.1% | 2 | 100.0% |
| `card` | 81 | 1 | 98.8% | 100.0% | 100.0% | 100.0% | 100.0% | 0 | 100.0% |
| **all six** | 423 | 119 | 71.9% | 83.9% | 86.3% | 87.7% | 89.6% | 29 | 96.2% |

"Equivalent" counts the mutants that are equivalent on every supported Python version;
four more in `url` are equivalent only on current CPython releases and are not counted.

### Branch coverage (covered / all branches)

| Module | upstream | + spec | + llm | + both tracks | + all our tests |
|---|---|---|---|---|---|
| `email` | 5/8 | 8/8 | 8/8 | 8/8 | 8/8 |
| `url` | 17/20 | 18/20 | 18/20 | 18/20 | 18/20 |
| `hostname` | 16/16 | 16/16 | 16/16 | 16/16 | 16/16 |
| `domain` | 15/18 | 16/18 | 16/18 | 16/18 | 18/18 |
| `ip_address` | 12/16 | 16/16 | 14/16 | 16/16 | 16/16 |
| `card` | 1/2 | 2/2 | 2/2 | 2/2 | 2/2 |
| **whole library** | **84.3%** | **87.6%** | **86.9%** | **87.6%** | **88.2%** |

These tables are produced by `python -m pipeline.evaluate --mutation-table` and
`--coverage-table`; CI prints them for every run. "All our tests" is the two tracks plus
the follow-up tests of the second review.

## Repository layout

| Path | Content |
|---|---|
| `target/validators/` | The library under test: a git submodule pinned at one upstream commit. Never edited. |
| `tests/spec/` | Specification track: 865 test cases; each parametrized case carries the id of its equivalence class, boundary, decision rule or property. |
| `tests/llm/` | LLM track: the 53 accepted tests, bodies exactly as the model wrote them. |
| `tests/review/` | 7 follow-up tests written after the second review, from inputs the reviewers found. Counted separately; not part of either track. |
| `docs/review/` | The two independent review reports and a summary of what was changed. |
| `docs/strategy/` | Test Strategy Document: general part, risk inputs, and the detailed design of each module. `docs/test-strategy.md` is the assembled document. |
| `docs/findings.json`, `docs/findings.md` | Register of findings with a runnable reproduction for each. |
| `docs/survivor-triage.json` | Reason for every surviving mutant our tests do not kill. |
| `pipeline/` | Measurement and LLM pipeline (see below). |
| `llm/` | Prompt template, every prompt and raw answer (`llm/runs/`), review decisions. |
| `results/` | Raw measurement data: baseline verdict of every mutant, kill matrix, coverage, summaries. |
| `report/`, `slides/`, `demo/` | Final report, presentation and live demo, each built by a script. |
| `.github/workflows/ci.yml` | Lint, upstream suite, our tests, coverage; mutation re-check on `main`. |

## How to run

Python 3.11 or later and git are needed. The commands install the pinned tools, run our
tests and then reproduce the measurements.

```bash
git clone --recurse-submodules https://github.com/yuchengshen931122-creator/st2026-final-group33.git
cd st2026-final-group33
python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python -m pytest tests                       # our tests against the pinned library
python -m pipeline.baseline                  # every mutant vs. the upstream suite (~20 min, 18 workers)
python -m pipeline.crosscheck                # same verdicts as `mutmut run` on the six target modules
python -m pipeline.coverage_report           # branch coverage for the five test sets
python -m pipeline.killmatrix                # which of our tests kills which survivor
python -m pipeline.evaluate                  # results/summary.json
python -m pipeline.findings                  # re-run the reproduction of every finding
```

The LLM track can be re-run from the saved answers without calling a model:

```bash
python -m pipeline.llm_filter --run opus-5-5 --attempt 1    # filters F0-F3
python -m pipeline.llm_filter --run opus-5-5 --attempt 2    # repair round
python llm/review_decisions.py                              # recorded review -> llm/review.json
python -m pipeline.llm_assemble --run opus-5-5              # accepted tests -> tests/llm/
```

To generate new answers, `python -m pipeline.llm_generate --run <name> --model <model>`
calls the Anthropic API if `ANTHROPIC_API_KEY` is set, `claude -p` if Claude Code is logged
in, and otherwise only writes the prompt files (`--backend files`).

### Why a runner of our own around mutmut

`mutmut run` checks one mutant at a time and rewrites the source file in place (about three
seconds per mutant here, and mutmut 3 does not run on Windows at all). `pipeline/mutants.py`
asks the mutmut 2.5.1 engine for the mutants, and `pipeline/pool.py` runs them in parallel
on private copies of the library against the command upstream CI uses (`pytest .`).
`pipeline/crosscheck.py` runs the unmodified `mutmut run` on all six target modules and
compares the two verdicts mutant by mutant (a mutant is identified by its diff against
the original file): all 423 are identical, and the pairs are stored in
`results/crosscheck.json`.

## Use of AI tools

This project is about AI-assisted testing and was itself built with heavy AI assistance.
The LLM track is the experiment (Claude Opus 5.5 wrote the tests; prompts and raw answers
are in `llm/runs/`). Claude Code was also used as an implementation assistant for the
pipeline, the specification-based tests, the report and the slides, and as a first-pass
reviewer of the generated tests. The second review, which the plan had assigned to two
team members (issue #19), was carried out by two independent AI agent sessions instead
and is recorded as such in `docs/review/`; nothing is committed or signed in the members'
names, and no review decision has been confirmed by hand. Sections 4.8, 6.2 and 6.3 of
the report describe this in full.

## Upstream

Three issues with fix pull requests were opened in python-validators/validators on 21
November 2026 (#582/#585, #583/#586, #584/#587), and finding F-09 was raised in its
Security discussions on 24 November (#591). The second review found that each of the
three pairs repeated an older upstream item (#580/#581, #535, #538) and that two of the
pull requests had a fault. We closed all three on 24 November with a comment that says
so ([`docs/upstream/corrections.md`](docs/upstream/corrections.md)).

Three pull requests were then opened the way it should have been done: tracker searched
first, one problem each, regression tests, upstream's own checks passed before sending
([`docs/upstream/prepared/`](docs/upstream/prepared/README.md)):
[#592](https://github.com/python-validators/validators/pull/592) applies the `private` flag to IPv6 hosts (F-09, the pull request a
maintainer asked for), [#593](https://github.com/python-validators/validators/pull/593) rejects IDN labels with a hyphen at either end
(F-13), and [#594](https://github.com/python-validators/validators/pull/594) checks the length of card numbers (F-11, F-12). They are open
and wait for a maintainer; [`docs/upstream/README.md`](docs/upstream/README.md) has the
state.
